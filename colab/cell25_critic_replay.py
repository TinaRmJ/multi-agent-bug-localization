# === Cell 25: debate replay with a DIFFERENT model as the Adversarial Critic (paid, ~EUR 5-7, budget-capped) ===
# Needs Cell 1, Cell 4 and Cell 26 (router for non-Gemini models). Question: the Critic was the same model as everyone else and only 4% of its
# alternatives were correct (Cell 23). Does a critic from a different (stronger) model bring new information?
# Design (paired, cheap): for every bug of team run 1 ('ma_run') we START FROM THE STORED cooperative result
# (same files, same hypotheses, same Verifier ranking and verdicts) and replay ONLY the debate:
#   Critic = CRITIC_MODEL (different model), Verifier reply = the usual model (call_model, same as before).
# Prompts, tools and rules are copied unchanged from Cell 14 (max 2 rounds, stop when the ranking is stable).
# Compared with the original MA-debate result of the same run (critic = same model).
# Resumable (one state file per bug); stops before the cost estimate passes BUDGET_EUR.
import subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'javalang'], check=True)

import csv, gzip, json, re, time
from itertools import zip_longest
from collections import defaultdict, Counter
import javalang

assert 'call_model' in globals(), 'Run Cell 4 first (Gemini client)'

import statistics

MAX_FILES_PER_AGENT = 3      # same as the single agent's file step
MAX_DEBATE_ROUNDS = 2
MAX_RANK = 5                 # final answer: at most 5 methods (same as single agent)
MAX_BODIES = 12              # method bodies shown to an agent at once
MAX_BODY_CHARS = 6000        # per method (all overloads together)
MAX_OUTLINE_PER_FILE = 300   # method names listed per file

# ================================================================ small helpers
def jsonl(path, obj):
    with open(path, 'a') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


def used_tokens():
    if not USAGE.exists():
        return 0
    with open(USAGE) as f:
        return sum(json.loads(l)['input_tokens'] for l in f)


def as_dict(x):
    return x if isinstance(x, dict) else {}


def as_list(x):
    return [i for i in x if isinstance(i, dict)] if isinstance(x, list) else []


def norm_file(f):
    """'src/a/b/Foo.java' or 'Foo' -> 'Foo'."""
    return str(f).strip().rsplit('/', 1)[-1].replace('.java', '').split('$')[0]


def norm_method(m):
    """'Foo.bar(int)' -> 'bar'."""
    return str(m).strip().split('(')[0].rsplit('.', 1)[-1].strip()


def key_of(item):
    return (norm_file(item.get('file', '')), norm_method(item.get('method', '')))


def short(items, fields=('file', 'method')):
    """Compact JSON of a list of dicts, keeping only some fields (saves tokens)."""
    return json.dumps([{k: i.get(k, '') for k in fields} for i in items], ensure_ascii=False)


def match_files(picked, all_files, k):
    """Map the model's file answers to real paths (exact path or same basename)."""
    by_base = {}
    for p in all_files:
        by_base.setdefault(p.rsplit('/', 1)[-1], []).append(p)
    out = []
    for p in picked if isinstance(picked, list) else []:
        p = str(p).strip()
        if p in all_files:
            out.append(p)
        else:
            base = p.rsplit('/', 1)[-1]
            if not base.endswith('.java'):
                base += '.java'
            out.extend(by_base.get(base, [])[:1])
    return list(dict.fromkeys(out))[:k]


# ================================================================ code tools (from the snapshot)
def skip_literal_or_comment(src, i):
    if src.startswith('//', i):
        j = src.find('\n', i)
        return len(src) if j < 0 else j
    if src.startswith('/*', i):
        j = src.find('*/', i + 2)
        return len(src) if j < 0 else j + 2
    if src[i] in '"\'':
        q, j = src[i], i + 1
        while j < len(src) and src[j] != q:
            j += 2 if src[j] == '\\' else 1
        return j + 1
    return None


def match_close(src, i, open_ch, close_ch):
    depth = 0
    while i < len(src):
        nxt = skip_literal_or_comment(src, i)
        if nxt is not None:
            i = nxt
            continue
        if src[i] == open_ch:
            depth += 1
        elif src[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(src) - 1


def method_spans(src):
    """(first_line, last_line, name) of every method/constructor with a body."""
    tree = javalang.parse.parse(src)
    line_start = [0] + [i + 1 for i, ch in enumerate(src) if ch == '\n']
    spans = []
    for kind in (javalang.tree.MethodDeclaration, javalang.tree.ConstructorDeclaration):
        for path, node in tree.filter(kind):
            if node.position is None or getattr(node, 'body', None) is None:
                continue
            if any(isinstance(p, javalang.tree.ClassCreator) for p in path):
                continue
            pos = line_start[node.position.line - 1] + node.position.column - 1
            m = re.compile(r'\b' + re.escape(node.name) + r'\s*\(').search(src, pos)
            if not m:
                continue
            close_paren = match_close(src, m.end() - 1, '(', ')')
            brace = src.find('{', close_paren)
            end = match_close(src, brace, '{', '}')
            spans.append((node.position.line, src.count('\n', 0, end) + 1, node.name))
    return sorted(spans)


class CodeTools:
    """Gives agents method bodies and method-name outlines of the buggy version."""

    def __init__(self, snap):
        self.files = snap['files']
        self.cache = {}

    def spans(self, path):
        if path not in self.cache:
            try:
                self.cache[path] = method_spans(self.files[path])
            except Exception:
                self.cache[path] = []
        return self.cache[path]

    def resolve(self, file_name, preferred):
        base = norm_file(file_name) + '.java'
        for p in list(preferred) + list(self.files):
            if p.rsplit('/', 1)[-1] == base:
                return p
        return None

    def outline(self, paths):
        lines = []
        for p in paths:
            names = list(dict.fromkeys(n for _, _, n in self.spans(p)))[:MAX_OUTLINE_PER_FILE]
            lines.append(f'{p.rsplit("/", 1)[-1]}: ' + ', '.join(names))
        return '\n'.join(lines) or '(none)'

    def bodies(self, candidates, preferred):
        out, seen = [], set()
        for c in candidates:
            f, m = key_of(c)
            if not m or (f, m) in seen:
                continue
            seen.add((f, m))
            path = self.resolve(f, preferred)
            parts = []
            if path:
                src_lines = self.files[path].split('\n')
                parts = ['\n'.join(src_lines[s - 1:e]) for s, e, n in self.spans(path) if n == m]
            if parts:
                out.append(f'=== {f}.java :: {m} ===\n' + '\n\n'.join(parts)[:MAX_BODY_CHARS])
            else:
                out.append(f'=== {f}.java :: {m} === (NOT FOUND in the project code)')
            if len(out) >= MAX_BODIES:
                break
        return '\n\n'.join(out) or '(none)'


# ================================================================ prompts
def ctx(inp, with_trace=True):
    s = f"Failing test: {inp['test']}\n\nTest code:\n{inp.get('test_code', '')}\n\n"
    if with_trace:
        s += f"Error and stack trace:\n{inp['trace']}\n\n"
    return s


def p_trace_interpreter(inp, file_list):
    return f"""You are the Dynamic Trace Interpreter in a debugging team that must find the method containing a bug in a Java project.
Your job: understand the failure from the failing test and its stack trace. You do not see the project code, only the list of its source files.

{ctx(inp)}All source files of the project:
{file_list}

Tasks:
1. In one or two sentences each, say what the test expects and what actually happened.
2. List the project methods (not test methods) that are on the execution path of the failure.
3. Pick at most {MAX_FILES_PER_AGENT} source files that most likely contain the bug, most likely first.
Answer ONLY with JSON:
{{"expected_behavior": "...", "observed_failure": "...", "methods_on_path": [{{"file": "Name.java", "method": "methodName"}}], "files": ["path/one.java"]}}
"""


def p_inspector_files(inp, file_list):
    return f"""You are the Static Code Inspector in a debugging team that must find the method containing a bug in a Java project.
Another teammate analyses the stack trace; you work independently from the test code and the project structure.
First you must choose which source files to read.

{ctx(inp, with_trace=False)}All source files of the project:
{file_list}

Pick at most {MAX_FILES_PER_AGENT} source files whose code is most likely responsible for the behaviour this test checks, most likely first.
Answer ONLY with JSON: {{"files": ["path/one.java"]}}
"""


def p_inspector_code(inp, sources):
    return f"""You are the Static Code Inspector in a debugging team that must find the method containing a bug in a Java project.
Read the code below and find methods with suspicious logic (wrong conditions, missing cases, boundary errors, wrong state handling) related to what the test checks.

{ctx(inp, with_trace=False)}Source code:
{sources}

List at most 8 suspicious methods, most suspicious first, each with a short reason (max 25 words) that points to the suspicious code.
For a constructor, use the class name as the method name.
Answer ONLY with JSON: {{"suspicious": [{{"file": "Name.java", "method": "methodName", "reason": "..."}}]}}
"""


def p_hypothesis(inp, ti, ins, outline, bodies):
    return f"""You are the Hypothesis Formulator in a debugging team that must find the method containing a bug in a Java project.
Combine the evidence of your teammates and formulate hypotheses about the root cause.

{ctx(inp)}Trace Interpreter report:
{json.dumps(ti, ensure_ascii=False)}

Static Code Inspector report:
{json.dumps(ins, ensure_ascii=False)}

Methods available in the inspected files:
{outline}

Code of the candidate methods:
{bodies}

Give at most {MAX_RANK} hypotheses, most likely first. Each names ONE method that contains the bug and says what is wrong in it (max 30 words) and which evidence supports it.
Answer ONLY with JSON: {{"hypotheses": [{{"file": "Name.java", "method": "methodName", "hypothesis": "...", "evidence": "..."}}]}}
"""


def p_verifier(inp, hyps, outline, bodies):
    return f"""You are the Verification and Validation Agent in a debugging team that must find the method containing a bug in a Java project.
Check every hypothesis against the actual code and the test expectation. Reject hypotheses that name methods that do not exist or that contradict the code.

{ctx(inp)}Hypotheses:
{json.dumps(hyps, ensure_ascii=False)}

Methods available in the inspected files:
{outline}

Code of the hypothesised methods:
{bodies}

Give a verdict for each hypothesis, then the final ranking of at most {MAX_RANK} methods most likely to contain the bug, most likely first.
Answer ONLY with JSON:
{{"verdicts": [{{"file": "Name.java", "method": "methodName", "verdict": "supported|weak|rejected", "reason": "..."}}], "ranking": [{{"file": "Name.java", "method": "methodName"}}]}}
"""


def p_critic(inp, ranking, verdicts, outline, bodies):
    return f"""You are the Adversarial Critic in a debugging team that must find the method containing a bug in a Java project.
Your job is to challenge the team's current ranking. Look for counter-evidence against the top-ranked methods and for other methods that could explain the failure better. Be specific and refer to the code. Do not agree just to be polite.

{ctx(inp)}Current ranking (most likely first):
{json.dumps(ranking, ensure_ascii=False)}

Verifier's verdicts:
{json.dumps(verdicts, ensure_ascii=False)}

Methods available in the inspected files:
{outline}

Code of the ranked methods:
{bodies}

Give objections against ranked methods and at most 3 alternative methods (they must exist in the project).
Answer ONLY with JSON:
{{"objections": [{{"file": "Name.java", "method": "methodName", "argument": "..."}}], "alternatives": [{{"file": "Name.java", "method": "methodName", "argument": "..."}}]}}
"""


def p_verifier_reply(inp, ranking, critique, outline, bodies):
    return f"""You are the Verification and Validation Agent in a debugging team that must find the method containing a bug in a Java project.
The Adversarial Critic challenged your ranking. Answer each objection and alternative using the code: accept it only if the code supports it. Then give your revised ranking.

{ctx(inp)}Your current ranking (most likely first):
{json.dumps(ranking, ensure_ascii=False)}

Critic's objections and alternatives:
{json.dumps(critique, ensure_ascii=False)}

Methods available in the inspected files:
{outline}

Code of the ranked and alternative methods:
{bodies}

Answer ONLY with JSON:
{{"responses": [{{"file": "Name.java", "method": "methodName", "decision": "accept|reject", "reason": "..."}}], "ranking": [{{"file": "Name.java", "method": "methodName"}}]}}
"""



# ================================================================ settings of this cell
SOURCE_RUN = 'ma_run'                     # team run 1
CRITIC_PREFERENCE = ['openai/gpt-oss-120b-maas']   # different model FAMILY; 'gemini-2.5-pro' = different Gemini generation
BUDGET_EUR = 10.0                         # safety cap for this cell (estimate; the Gemini verifier replies cost most)
USD_TO_EUR = 0.95
PRICES = {'openai/gpt-oss-120b-maas': (0.09, 0.36), 'gemini-2.5-pro': (1.25, 10.0)}   # USD per 1M in / out
MODEL = GEMINI_MODEL if 'GEMINI_MODEL' in globals() else 'gemini-3.5-flash'   # the Verifier stays Gemini
GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
SRC_DIR = OUT_DIR / f'MA_states_{SOURCE_RUN}'


def safe_parse(text):
    try:
        return as_dict(parse_json(text))
    except Exception:
        return {}


def call_with_model(model_name, prompt):
    """call_model (Cell 4: same retries and settings) with another model name."""
    global MODEL
    old = MODEL
    MODEL = model_name
    try:
        return call_model(prompt)
    finally:
        MODEL = old


# ---- choose the critic model (a short test call)
CRITIC_MODEL = None
for name in CRITIC_PREFERENCE:
    try:
        t, u = call_with_model(name, 'Reply with JSON: {"ok": true}')
        CRITIC_MODEL = name
        print(f'Critic model: {name} (test answer: {t.strip()[:40]})')
        break
    except Exception as e:
        print(f'{name}: not available ({str(e)[:120]})')
assert CRITIC_MODEL, 'No critic model available - send this output to Claude'
REPLAY_ID = 'critic_replay_' + re.sub(r'[^a-z0-9]+', '_', CRITIC_MODEL.split('/')[-1].lower().replace('-maas', '')).strip('_')
REP_DIR = OUT_DIR / f'MA_states_{REPLAY_ID}'
REP_DIR.mkdir(exist_ok=True)
USAGE = OUT_DIR / f'MA_usage_{REPLAY_ID}.jsonl'
PRICE = {'critic': PRICES.get(CRITIC_MODEL, (1.25, 10.0)), 'base': (1.50, 9.00)}


def spent_eur():
    if not USAGE.exists():
        return 0.0
    usd = 0.0
    with open(USAGE) as f:
        for l in f:
            u = json.loads(l)
            pi, po = PRICE['critic' if u.get('agent', '').startswith('critic') else 'base']
            usd += u.get('input_tokens', 0) / 1e6 * pi + (u.get('output_tokens', 0) + u.get('thinking_tokens', 0)) / 1e6 * po
    return usd * USD_TO_EUR


def replay(project, bug_id, src):
    with open(INPUTS_DIR / f'{project}_{bug_id}.json') as f:
        inp = json.load(f)
    with gzip.open(SNAP_DIR / f'{project}_{bug_id}.json.gz', 'rt', encoding='utf-8') as f:
        snap = json.load(f)
    tools = CodeTools(snap)
    files = src['files']
    outline = tools.outline(files)
    stored = {c['agent']: safe_parse(c.get('answer', '')) for c in src['calls']}
    verdicts = as_list(stored.get('verifier', {}).get('verdicts'))
    ranking = src['ranking_coop']
    state = {'project': project, 'bug_id': bug_id, 'run_id': REPLAY_ID, 'source_run': SOURCE_RUN,
             'critic_model': CRITIC_MODEL, 'files': files, 'ranking_coop': ranking, 'calls': [], 'debate': []}

    def agent(name, prompt, model=None):
        text, usage = call_with_model(model, prompt) if model else call_model(prompt)
        state['calls'].append({'agent': name, 'answer': text, **usage})
        jsonl(USAGE, {'project': project, 'bug_id': bug_id, 'agent': name, **usage})
        return as_dict(parse_json(text))       # a parse error fails the bug -> retried on the next run (as in Cell 14)

    for rnd in range(1, MAX_DEBATE_ROUNDS + 1):
        crit = agent(f'critic_r{rnd}', p_critic(inp, json.loads(short(ranking)), verdicts, outline,
                                                tools.bodies(ranking, files)), model=CRITIC_MODEL)
        alts = as_list(crit.get('alternatives'))[:3]
        reply = agent(f'verifier_r{rnd}', p_verifier_reply(inp, json.loads(short(ranking)), crit, outline,
                                                            tools.bodies(ranking + alts, files)))
        new = as_list(reply.get('ranking'))[:MAX_RANK] or ranking
        changed = [key_of(x) for x in new] != [key_of(x) for x in ranking]
        state['debate'].append({'round': rnd, 'changed': changed,
                                'n_objections': len(as_list(crit.get('objections'))), 'n_alternatives': len(alts)})
        ranking = new
        if not changed:
            break
    state['ranking_debate'] = [{'file': r.get('file', ''), 'method': r.get('method', '')} for r in ranking]
    return state


with open(HARD_PATH) as f:
    HARD = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]
todo = [b for b in HARD if not (REP_DIR / f'{b[0]}_{b[1]}.json').exists()]
print(f'{REPLAY_ID}: {len(HARD)} bugs, {len(todo)} still to run; estimated cost so far EUR {spent_eur():.2f}')
for i, (p, b) in enumerate(todo, 1):
    if spent_eur() > BUDGET_EUR:
        print(f'BUDGET EUR {BUDGET_EUR} REACHED - stopping (finished bugs are kept).')
        break
    t0 = time.time()
    try:
        st = replay(p, b, json.loads((SRC_DIR / f'{p}_{b}.json').read_text()))
        (REP_DIR / f'{p}_{b}.json').write_text(json.dumps(st, ensure_ascii=False))
        print(f'[{i}/{len(todo)}] {p}-{b}: ok rounds={len(st["debate"])} {time.time() - t0:.0f}s  EUR {spent_eur():.2f}')
    except Exception as e:
        # API or parsing errors are NOT counted as misses; rerun the cell to retry
        print(f'[{i}/{len(todo)}] {p}-{b}: ERROR {str(e)[:150]}')

# ================================================================ comparison (same bugs, same starting point)
truth = defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add(key_of({'file': r['file'], 'method': r['method']}))


def rank(lst, bug):
    for i, it in enumerate(lst[:MAX_RANK], 1):
        if key_of(it) in truth[bug]:
            return i
    return None


done_b = [b for b in HARD if (REP_DIR / f'{b[0]}_{b[1]}.json').exists()]
rows = []
crit = Counter()
for b in done_b:
    new = json.loads((REP_DIR / f'{b[0]}_{b[1]}.json').read_text())
    old = json.loads((SRC_DIR / f'{b[0]}_{b[1]}.json').read_text())
    rows.append((b, rank(old['ranking_coop'], b), rank(old['ranking_debate'], b), rank(new['ranking_debate'], b),
                 len(old['ranking_debate']), len(new['ranking_debate'])))
    ncalls = {c['agent']: safe_parse(c.get('answer', '')) for c in new['calls']}
    before = new['ranking_coop']
    for d in new['debate']:
        after = as_list(ncalls.get(f'verifier_r{d["round"]}', {}).get('ranking'))[:MAX_RANK] or before
        bk, ak = [key_of(x) for x in before], [key_of(x) for x in after]
        for alt in as_list(ncalls.get(f'critic_r{d["round"]}', {}).get('alternatives'))[:3]:
            k = key_of(alt)
            if k[1] and k not in bk:
                crit[('alt', k in truth[b])] += 1
                crit[('taken', k in truth[b])] += k in ak
        before = after
n = len(rows)
print(f'\nDEBATE REPLAY ({n} bugs of {SOURCE_RUN}); critic = {CRITIC_MODEL}, verifier = {MODEL}')
for name, idx in (('MA-coop (start)', 1), ('MA-debate, same-model critic (original)', 2),
                  (f'MA-debate, {CRITIC_MODEL} critic', 3)):
    rs = [r[idx] for r in rows]
    print(f'  {name:45s} Top-1 {sum(x == 1 for x in rs)}/{n}  Top-5 {sum(x is not None for x in rs)}/{n}  '
          f'MRR {sum(1 / x for x in rs if x) / max(1, n):.3f}')
print(f'  mean list length: original debate {statistics.mean(r[4] for r in rows):.2f}, '
      f'replay {statistics.mean(r[5] for r in rows):.2f}')
g1 = sum(1 for r in rows if r[3] == 1 and r[2] != 1)
l1 = sum(1 for r in rows if r[2] == 1 and r[3] != 1)
print(f'  Top-1 vs original debate: replay-only {g1}, original-only {l1}')
na, nr = crit[('alt', True)] + crit[('alt', False)], crit[('alt', True)]
print(f'  new critic: {na} new alternatives, correct {nr} ({nr / max(1, na):.0%}); '
      f'correct taken {crit[("taken", True)]}/{nr}, wrong taken {crit[("taken", False)]}/{na - nr}')
print(f'  estimated cost of this cell: EUR {spent_eur():.2f}')
print('Per bug (coop / original debate / replay):')
print('  ' + '; '.join(f'{p}-{b} {c or "-"}/{o or "-"}/{r or "-"}' for (p, b), c, o, r, _, _ in rows))
