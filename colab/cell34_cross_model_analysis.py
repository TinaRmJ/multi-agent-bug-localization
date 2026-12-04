# === Cell 34: cross-model analysis - Gemini vs gpt-oss vs mixed team (no model calls, no cost) ===
# Needs only Cell 1 (BASE, OUT_DIR, INPUTS_DIR). Reads the stored outputs of Cells 13/14 (Gemini), 27 (gpt-oss
# no-code control), 28/29 (gpt-oss single agent / team), 30 (mixed team) and 25 (critic replay).
# Answers research_map W1 (why the gpt-oss team is not better), W4 (no-code with / without clues) and
# W5 (mixed team) with the SAME metrics for every configuration:
#   A main table   B paired tests   C funnel   D debate + critic   E retries / format failures   F cost   G no-code clues
# Writes results_L2/analysis/cross_model_cell34.md (send it to Claude).
import csv, json, re, random, statistics
from collections import defaultdict, Counter
from scipy.stats import binomtest

GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
AN_DIR = OUT_DIR / 'analysis'
AN_DIR.mkdir(exist_ok=True)

# configuration -> (kind, runs). SA = Cell 13 format, MA = Cell 14 state folders.
CONFIGS = {
    'Gemini SA': ('SA', ['hard_run1', 'hard_run2', 'hard_run3']),
    'Gemini team': ('MA', ['ma_run', 'ma_run2', 'ma_run3']),          # team run 1 was stored as 'ma_run'
    'Gemini team run 1': ('MA', ['ma_run']),                          # paired reference for the critic replay
    'gpt-oss SA': ('SA', ['gptoss_sa_run1']),
    'gpt-oss team': ('MA', ['gptoss_ma_run1']),
    'mixed team': ('MA', ['mixed_ma_run1']),
    'critic replay (gpt-oss critic)': ('MA', ['critic_replay_gpt_oss_120b']),   # debate only, coop = ma_run
}
CONTROL_FILES = {'gemini-3.5-flash': [OUT_DIR / 'control_results_control_run1.csv',
                                      OUT_DIR / 'control_results_new_run1.csv'],
                 'gpt-oss-120b': [OUT_DIR / 'control_results_control_gpt_oss_120b.csv']}
USD_TO_EUR = 0.95
PRICES = {'gemini': (1.50, 9.00), 'gpt-oss': (0.09, 0.36)}   # USD per 1M input / output(+thinking) tokens (list prices)
GEMINI_MODEL_NAME = 'gemini-3.5-flash'
LINES = []


def out(s=''):
    print(s)
    LINES.append(s)


# ---------------------------------------------------------------- helpers (same matching rules as Cells 15/23)
def norm_file(f):
    name = str(f).strip().rsplit('/', 1)[-1].replace('.java', '')
    return name if name.startswith('$') else name.split('$')[0]


def norm_method(m):
    return str(m).strip().split('(')[0].rsplit('.', 1)[-1].strip()


def key_of(it):
    return (norm_file(it.get('file', '')), norm_method(it.get('method', '')))


def tolerant_json(text):
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', str(text).strip())
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r'\{.*\}', t, re.S)
        try:
            return json.loads(m.group(0)) if m else {}
        except Exception:
            return {}


def as_list(x):
    return [i for i in x if isinstance(i, dict)] if isinstance(x, list) else []


def dedup(items):
    seen, res = set(), []
    for it in items:
        k = key_of(it)
        if k[1] and k not in seen:
            seen.add(k)
            res.append(it)
    return res


truth, truth_files = defaultdict(set), defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        b = (r['project'], int(r['bug_id']))
        truth_files[b].add(norm_file(r['file']))
        if r['method']:
            truth[b].add((norm_file(r['file']), norm_method(r['method'])))
with open(HARD_PATH) as f:
    HARD = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]
N = len(HARD)


def rank_of(items, b, k=5):
    for i, it in enumerate(dedup(items)[:k], 1):
        if key_of(it) in truth[b]:
            return i
    return None


def bname(b):
    return f'{b[0]}-{b[1]}'


# ---------------------------------------------------------------- load every run
# per run: bug -> {'files': [...], 'coop': [...], 'debate': [...] (MA) or 'final': [...] (SA), 'state': {...}}
def load_sa(run):
    p = OUT_DIR / f'SA_results_{run}.csv'
    if not p.exists():
        return None
    res = {}
    with open(p) as f:
        for r in csv.DictReader(f):
            if r['status'] == 'ok':
                b = (r['project'], int(r['bug_id']))
                res[b] = {'files': json.loads(r['picked_files'] or '[]'), 'final': as_list(json.loads(r['methods']))}
    return res


def load_ma(run):
    d = OUT_DIR / f'MA_states_{run}'
    if not d.exists():
        return None
    res = {}
    for b in HARD:
        p = d / f'{b[0]}_{b[1]}.json'
        if p.exists():
            st = json.loads(p.read_text())
            res[b] = {'files': st.get('files', []), 'coop': as_list(st.get('ranking_coop')),
                      'final': as_list(st.get('ranking_debate')), 'state': st}
    return res


DATA = {}                          # config -> list of (run, per-bug dict)
for name, (kind, runs) in CONFIGS.items():
    loaded = []
    for run in runs:
        d = load_sa(run) if kind == 'SA' else load_ma(run)
        if d is None:
            continue
        if len(d) < N:
            print(f'NOTE: {name} / {run}: only {len(d)} of {N} bugs - missing ones are counted as not found')
        loaded.append((run, d))
    if loaded:
        DATA[name] = loaded
    else:
        print(f'NOTE: {name}: no files found, skipped')

out('# Cross-model analysis (Cell 34)')
out(f'Hard bugs: {N}. Configurations found: ' + ', '.join(f'{k} ({len(v)} run{"s" if len(v) > 1 else ""})'
                                                       for k, v in DATA.items()))
out('Matching rules as in Cells 15/23 (file basename + bare method name; a bug counts when ANY faulty method is '
    'found; lists cut at 5). Multi-run configurations: mean over runs; paired tests use the majority outcome.')


def variants(name):
    """Rows of a configuration: SA -> one ranking; team -> before (coop) and after (debate) the debate."""
    kind = CONFIGS[name][0]
    if kind == 'SA':
        return [(name, 'final')]
    if name.startswith('critic replay'):
        return [(name + ' / debate', 'final')]
    return [(name + ' / coop', 'coop'), (name + ' / debate', 'final')]


def ranks(name, field):
    """bug -> list of ranks over runs (None = not in top 5)."""
    res = {b: [] for b in HARD}
    for run, d in DATA[name]:
        for b in HARD:
            res[b].append(rank_of(d[b][field], b) if b in d else None)
    return res


ROWS = {}                          # row label -> bug -> ranks over runs
for name in DATA:
    for label, field in variants(name):
        ROWS[label] = ranks(name, field)

# ================================================================ A. main table
out('\n## A. Main table (51 hard bugs; mean over runs)')
out('| configuration | runs | Top-1 | Top-3 | Top-5 | MRR | file recall | mean list length |')
out('|---|---|---|---|---|---|---|---|')
for name in DATA:
    for label, field in variants(name):
        rk = ROWS[label]
        nr = len(DATA[name])
        t = {K: statistics.mean(sum(r is not None and r <= K for r in rk[b]) / nr for b in HARD) for K in (1, 3, 5)}
        mrr = statistics.mean(sum(1 / r for r in rk[b] if r) / nr for b in HARD)
        frec = statistics.mean(sum(any(norm_file(x) in truth_files[b] for x in d[b]['files']) for b in HARD if b in d)
                               for _, d in DATA[name])
        llen = statistics.mean(len(dedup(d[b][field])[:5]) for _, d in DATA[name] for b in d)
        out(f'| {label} | {nr} | {t[1]:.1%} | {t[3]:.1%} | {t[5]:.1%} | {mrr:.3f} | {frec:.1f}/{N} | {llen:.2f} |')
out('(Top-5 differs from Top-3 only when correct methods appear at ranks 4-5, which needs longer lists.)')


# ================================================================ B. paired tests
def majority(rk, K):
    return {b: sum(r is not None and r <= K for r in v) * 2 > len(v) for b, v in rk.items()}


def mean_rr(rk):
    return {b: sum(1 / r for r in v if r) / len(v) for b, v in rk.items()}


PAIRS = [('gpt-oss team / coop', 'gpt-oss SA'), ('gpt-oss team / debate', 'gpt-oss SA'),
         ('mixed team / coop', 'gpt-oss team / coop'), ('mixed team / debate', 'gpt-oss team / debate'),
         ('mixed team / debate', 'gpt-oss SA'), ('mixed team / debate', 'Gemini SA'),
         ('mixed team / debate', 'Gemini team / debate'), ('gpt-oss SA', 'Gemini SA'),
         ('gpt-oss team / debate', 'Gemini team / debate'),
         ('critic replay (gpt-oss critic) / debate', 'Gemini team run 1 / debate')]
out('\n## B. Paired comparisons (unit = bug; majority outcome over runs; exact McNemar; A-only / B-only)')
out('| A vs B | Top-1 A/B | p | Top-5 A/B | p | MRR A-B | 95% CI Top-1 diff (pts) |')
out('|---|---|---|---|---|---|---|')
rng = random.Random(12345)
for a, b in PAIRS:
    if a not in ROWS or b not in ROWS:
        continue
    cells = []
    for K in (1, 5):
        ma_, mb_ = majority(ROWS[a], K), majority(ROWS[b], K)
        x = sum(ma_[q] and not mb_[q] for q in HARD)
        y = sum(mb_[q] and not ma_[q] for q in HARD)
        p = binomtest(x, x + y, 0.5).pvalue if x + y else 1.0
        cells += [f'{x}/{y}', f'{p:.3f}']
    ra, rb = mean_rr(ROWS[a]), mean_rr(ROWS[b])
    mrr_d = statistics.mean(ra[q] - rb[q] for q in HARD)
    d1 = {q: (sum(r == 1 for r in ROWS[a][q]) / len(ROWS[a][q])) - (sum(r == 1 for r in ROWS[b][q]) / len(ROWS[b][q]))
          for q in HARD}
    boots = sorted(statistics.mean(d1[rng.choice(HARD)] for _ in HARD) for _ in range(10000))
    out(f'| {a} vs {b} | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} | {mrr_d:+.3f} | '
        f'[{boots[250] * 100:+.1f}, {boots[9750] * 100:+.1f}] |')
out('(Single-run configurations: one run each, so these tests are indicative only.)')

# per-bug Top-5 ranks of the cross-model configurations (for the text / error analysis)
out('\n### Per-bug ranks (runs separated by /; - = not in top 5)')
show = [r for r in ('Gemini SA', 'Gemini team / debate', 'gpt-oss SA', 'gpt-oss team / coop', 'gpt-oss team / debate',
                    'mixed team / coop', 'mixed team / debate') if r in ROWS]
out('| bug | ' + ' | '.join(show) + ' |')
out('|---' * (len(show) + 1) + '|')
for q in HARD:
    out(f'| {bname(q)} | ' + ' | '.join('/'.join(str(r) if r else '-' for r in ROWS[c][q]) for c in show) + ' |')

# ================================================================ C. funnel per team configuration
FIELDS = {'trace_interpreter': ['methods_on_path'], 'inspector_code': ['suspicious'], 'hypothesis': ['hypotheses'],
          'verifier': ['verdicts', 'ranking'], 'critic': ['objections', 'alternatives'],
          'verifier_reply': ['responses', 'ranking']}


def role(agent):
    if agent.startswith('critic_r'):
        return 'critic'
    if agent.startswith('verifier_r'):
        return 'verifier_reply'
    return agent


STAGES = ['faulty file read', 'correct method named by any agent', 'in hypotheses (top 5)',
          'MA-coop top 5', 'MA-debate top 5', 'MA-debate top 1']
out('\n## C. Funnel: where are bugs lost? (number of bugs of 51; mean over runs)')
team_cfgs = [c for c in ('Gemini team', 'gpt-oss team', 'mixed team') if c in DATA]
fun = {}
first_named = {}
for name in team_cfgs:
    per_run = defaultdict(list)
    firsts = Counter()
    for run, d in DATA[name]:
        c = Counter()
        for b in HARD:
            if b not in d:
                continue
            st = d[b]['state']
            named, first = False, None
            hyps = []
            for call in st['calls']:
                r = role(call['agent'])
                ans = tolerant_json(call['answer'])
                if r == 'hypothesis':
                    hyps = as_list(ans.get('hypotheses'))
                items = [it for fld in FIELDS.get(r, []) for it in as_list(ans.get(fld))]
                if any(key_of(it) in truth[b] for it in items):
                    named = True
                    first = first or r
            if first:
                firsts[first] += 1
            r_c, r_d = rank_of(d[b]['coop'], b), rank_of(d[b]['final'], b)
            c['faulty file read'] += any(norm_file(x) in truth_files[b] for x in d[b]['files'])
            c['correct method named by any agent'] += named
            c['in hypotheses (top 5)'] += rank_of(hyps, b) is not None
            c['MA-coop top 5'] += r_c is not None
            c['MA-debate top 5'] += r_d is not None
            c['MA-debate top 1'] += r_d == 1
        for s in STAGES:
            per_run[s].append(c[s])
    fun[name] = per_run
    first_named[name] = {k: v / len(DATA[name]) for k, v in firsts.items()}


def sa_funnel(name):
    if name not in DATA:
        return {}
    res = defaultdict(list)
    for _, d in DATA[name]:
        res['faulty file read'].append(sum(any(norm_file(x) in truth_files[b] for x in d[b]['files'])
                                           for b in HARD if b in d))
        res['MA-coop top 5'].append(sum(rank_of(d[b]['final'], b) is not None for b in HARD if b in d))
        res['MA-debate top 1'].append(sum(rank_of(d[b]['final'], b) == 1 for b in HARD if b in d))
    return res


sa_f = {'Gemini SA': sa_funnel('Gemini SA'), 'gpt-oss SA': sa_funnel('gpt-oss SA')}
cols = team_cfgs + [k for k in sa_f if sa_f[k]]
out('| stage | ' + ' | '.join(cols) + ' |')
out('|---' * (len(cols) + 1) + '|')
for s in STAGES:
    cells = []
    for c in cols:
        v = fun[c].get(s) if c in fun else sa_f[c].get(s)
        cells.append(f'{statistics.mean(v):.1f}' if v else '')
    label = s + (' (SA: top 5)' if s == 'MA-coop top 5' else ' (SA: top 1)' if s == 'MA-debate top 1' else '')
    out(f'| {label} | ' + ' | '.join(cells) + ' |')
out('Note: "named by any agent" can exceed "faulty file read" (methods named from the stack trace; the method-body '
    'tool looks up named methods in the whole project).')
out('Agent that FIRST named a correct method (bugs, mean over runs): ' + '; '.join(
    f'{c}: ' + ', '.join(f'{k} {v:.1f}' for k, v in sorted(first_named[c].items(), key=lambda t: -t[1]))
    for c in team_cfgs))

# ================================================================ D. debate + critic
out('\n## D. Debate and Critic (all debate rounds)')
out('| configuration | rankings changed | Top-1 gains / losses (coop -> debate) | Critic alternatives (new) | '
    'correct | correct taken by Verifier | wrong taken by Verifier | objections to a correct top-1: kept | '
    'objections to a wrong top-1: dropped |')
out('|---|---|---|---|---|---|---|---|---|')
for name in [c for c in ('Gemini team', 'gpt-oss team', 'mixed team', 'critic replay (gpt-oss critic)') if c in DATA]:
    changed = gains = losses = 0
    alt, obj = Counter(), Counter()
    for run, d in DATA[name]:
        for b in HARD:
            if b not in d:
                continue
            st = d[b]['state']
            changed += any(x.get('changed') for x in st.get('debate', []))
            r_c, r_d = rank_of(d[b]['coop'], b), rank_of(d[b]['final'], b)
            gains += r_c != 1 and r_d == 1
            losses += r_c == 1 and r_d != 1
            calls = {c['agent']: tolerant_json(c['answer']) for c in st['calls']}
            before = d[b]['coop']
            for x in st.get('debate', []):
                rnd = x['round']
                crit, reply = calls.get(f'critic_r{rnd}', {}), calls.get(f'verifier_r{rnd}', {})
                after = as_list(reply.get('ranking'))[:5] or before
                bk, ak = [key_of(i) for i in before], [key_of(i) for i in after]
                for a in as_list(crit.get('alternatives'))[:3]:
                    k = key_of(a)
                    if not k[1] or k in bk:
                        continue
                    alt[(k in truth[b], k in ak)] += 1
                if bk and any(key_of(o) == bk[0] for o in as_list(crit.get('objections'))):
                    obj[(bk[0] in truth[b], bool(ak) and ak[0] == bk[0])] += 1
                before = after
    nr = len(DATA[name])
    right, wrong = alt[(True, True)] + alt[(True, False)], alt[(False, True)] + alt[(False, False)]
    pct = lambda a, b: f'{a}/{b} ({a / b:.0%})' if b else '0/0'
    out(f'| {name} ({nr} run{"s" if nr > 1 else ""}) | {changed}/{N * nr} | {gains} / {losses} | {right + wrong} | '
        f'{pct(right, right + wrong)} | {pct(alt[(True, True)], right)} | {pct(alt[(False, True)], wrong)} | '
        f'{pct(obj[(True, True)], obj[(True, True)] + obj[(True, False)])} | '
        f'{pct(obj[(False, False)], obj[(False, True)] + obj[(False, False)])} |')
out('(Critic replay: Gemini team run 1 state, gpt-oss Critic, Gemini Verifier. Mixed team: Gemini Critic, '
    'gpt-oss Verifier.)')


# ================================================================ E + F. usage: retries, format failures, cost
def usage_file(kind, run):
    return OUT_DIR / (f'SA_usage_{run}.jsonl' if kind == 'SA' else f'MA_usage_{run}.jsonl')


def family(u, default):
    m = str(u.get('model') or default).lower()
    return 'gpt-oss' if 'gpt-oss' in m else 'gemini'


STAGE_OF = {'trace_interpreter': 'file choice', 'inspector_files': 'file choice', 'inspector_code': 'code reading',
            'hypothesis': 'hypotheses', 'verifier': 'verification'}
DEFAULT_MODEL = {'Gemini SA': GEMINI_MODEL_NAME, 'Gemini team': GEMINI_MODEL_NAME, 'Gemini team run 1': GEMINI_MODEL_NAME,
                 'gpt-oss SA': 'gpt-oss', 'gpt-oss team': 'gpt-oss', 'mixed team': GEMINI_MODEL_NAME,
                 'critic replay (gpt-oss critic)': GEMINI_MODEL_NAME}

out('\n## E. Robustness of the calls (usage logs; includes calls of bugs that failed and were re-run)')
out('| configuration | calls | calls that needed a retry (API error or answer without JSON) | stored answers not '
    'parseable as JSON |')
out('|---|---|---|---|')
COST = {}
for name, (kind, runs) in CONFIGS.items():
    if name not in DATA or name == 'Gemini team run 1':
        continue
    calls = retried = 0
    eur = defaultdict(float)                 # stage -> EUR (all runs)
    eur_model = defaultdict(float)
    tok = defaultdict(lambda: [0, 0])        # model family -> tokens
    for run in runs:
        p = usage_file(kind, run)
        if not p.exists():
            continue
        with open(p) as f:
            for l in f:
                u = json.loads(l)
                calls += 1
                retried += (u.get('attempts') or 1) > 1
                fam = family(u, DEFAULT_MODEL[name])
                if name == 'critic replay (gpt-oss critic)' and str(u.get('agent', '')).startswith('critic'):
                    fam = 'gpt-oss'          # older replay logs may lack the model name of the critic
                i, o = u.get('input_tokens', 0) or 0, (u.get('output_tokens', 0) or 0) + (u.get('thinking_tokens', 0) or 0)
                pi, po = PRICES[fam]
                e = (i / 1e6 * pi + o / 1e6 * po) * USD_TO_EUR
                ag = str(u.get('agent', ''))
                st = 'debate' if ag.startswith(('critic', 'verifier_r')) else STAGE_OF.get(ag, f'step {u.get("step", "?")}')
                eur[st] += e
                eur_model[fam] += e
                tok[fam][0] += i
                tok[fam][1] += o
    bad = 0
    if kind == 'MA':
        for _, d in DATA[name]:
            for b in d:
                bad += sum(1 for c in d[b]['state']['calls'] if not tolerant_json(c['answer']))
    COST[name] = (eur, eur_model, tok, len(runs))
    out(f'| {name} | {calls} | {retried} | {bad if kind == "MA" else "-"} |')
out('(Gemini calls have no attempt counter in their usage log, so their retries show as 0.)')

out('\n## F. Cost at list prices (USD 1.50 / 9.00 per 1M tokens for Gemini, 0.09 / 0.36 for gpt-oss; EUR = 0.95 USD)')
out('| configuration | EUR per run | EUR per bug | by model | by stage (share) | tokens in / out+thinking per bug |')
out('|---|---|---|---|---|---|')
for name, (eur, eur_model, tok, nr) in COST.items():
    total = sum(eur.values())
    if not total:
        continue
    by_model = ', '.join(f'{k} {v / nr:.2f}' for k, v in eur_model.items())
    by_stage = ', '.join(f'{k} {v / total:.0%}' for k, v in sorted(eur.items(), key=lambda t: -t[1]))
    tin = sum(t[0] for t in tok.values()) / nr / N
    tout = sum(t[1] for t in tok.values()) / nr / N
    out(f'| {name} | {total / nr:.2f} | {total / nr / N:.3f} | {by_model} | {by_stage} | {tin:,.0f} / {tout:,.0f} |')

# ================================================================ G. no-code control: clues (W4)
out('\n## G. No-code control: bugs found with and without a visible clue (all bugs answered by both models)')


def control_ranks(paths):
    res = {}
    for p in paths:
        if not p.exists():
            continue
        with open(p) as f:
            for r in csv.DictReader(f):
                if r['status'] == 'ok':
                    b = (r['project'], int(r['bug_id']))
                    res[b] = rank_of(as_list(json.loads(r['methods'] or '[]')), b)
    return res


def clues(b):
    """Same rule as Cell 19: the name of a faulty method is visible in the test name, test code or stack trace."""
    p = INPUTS_DIR / f'{b[0]}_{b[1]}.json'
    if not p.exists():
        return None
    inp = json.loads(p.read_text())
    test_name = str(inp.get('test', '')).split('::')[-1].lower()
    code, trace = inp.get('test_code', '') or '', inp.get('trace', '') or ''
    for f, m in truth[b]:
        is_ctor = m == f
        if len(m) >= 4 and m.lower() in test_name:
            return True
        if (is_ctor and re.search(r'\bnew\s+' + re.escape(f) + r'\s*[(<]', code)) or \
                (not is_ctor and re.search(r'\b' + re.escape(m) + r'\s*\(', code)):
            return True
        meth = '<init>' if is_ctor else re.escape(m)
        if re.search(r'\b' + re.escape(f) + r'(\$\w+)*\.' + meth + r'\(', trace):
            return True
    return False


CTRL = {m: control_ranks(ps) for m, ps in CONTROL_FILES.items()}
common = sorted(set.intersection(*(set(v) for v in CTRL.values()))) if all(CTRL.values()) else []
if common:
    CL = {b: clues(b) for b in common}
    groups = {'clue visible': [b for b in common if CL[b]], 'no clue': [b for b in common if CL[b] is False]}
    out(f'{len(common)} bugs answered by both models.')
    out('| group | bugs | ' + ' | '.join(f'{m} Top-5' for m in CTRL) + ' |')
    out('|---|---|' + '---|' * len(CTRL))
    for g, bs in groups.items():
        out(f'| {g} | {len(bs)} | ' + ' | '.join(
            f'{sum(CTRL[m][b] is not None for b in bs)} ({sum(CTRL[m][b] is not None for b in bs) / max(1, len(bs)):.0%})'
            for m in CTRL) + ' |')
    gm, om = list(CTRL)
    both = Counter((CTRL[gm][b] is not None, CTRL[om][b] is not None, bool(CL[b])) for b in common)
    out(f'Found by Gemini but NOT by gpt-oss: {both[(True, False, True)]} with a clue, {both[(True, False, False)]} '
        f'without a clue. Found by gpt-oss but not Gemini: {both[(False, True, True)] + both[(False, True, False)]}.')
else:
    out('(control files of both models not found - skipped)')

(AN_DIR / 'cross_model_cell34.md').write_text('\n'.join(LINES), encoding='utf-8')
print(f'\nSaved: {AN_DIR / "cross_model_cell34.md"}')
