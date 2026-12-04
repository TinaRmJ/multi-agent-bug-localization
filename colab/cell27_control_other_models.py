# === Cell 27: is Defects4J "known" to OTHER model families too? No-code control with non-Gemini models ===
# Needs Cell 1, Cell 4 and Cell 26. Same prompt as Cells 10/12/20 (test name + test code + stack trace, NO source code),
# on all 268 bugs, once per available other model (Cell 26's AVAILABLE). Cost: well below EUR 1 per model.
# Questions: (1) Do other model families also localize most public bugs without code (memorization / leakage)?
# (2) Are the 51 bugs that were hard for Gemini also hard for the other models?
# Resumable (rerun after a Colab stop). MODEL is switched back to Gemini at the end.
import csv, json, time, re
from collections import defaultdict

assert 'call_model_maas' in globals(), 'Run Cell 26 first (other models setup)'
GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
RUN1_FILES = [OUT_DIR / 'control_results_control_run1.csv', OUT_DIR / 'control_results_new_run1.csv']
CONTROL_MODELS = list(AVAILABLE)                 # e.g. ['openai/gpt-oss-120b-maas', ...]


def slug(m):
    return re.sub(r'[^a-z0-9]+', '_', m.split('/')[-1].lower().replace('-maas', '')).strip('_')


RUN_MODEL = {f'control_{slug(m)}': m for m in CONTROL_MODELS}
BUDGET_EUR = 5.0                                 # safety cap for this whole cell (estimate)
PRICES = {'openai/gpt-oss-120b-maas': (0.09, 0.36)}   # USD per 1M input / output tokens (others: assume 1.5 / 9)


def usage_totals(run):
    p = OUT_DIR / f'usage_log_{run}.jsonl'
    i = o = 0
    if p.exists():
        with open(p) as f:
            for l in f:
                u = json.loads(l)
                i += u.get('input_tokens', 0)
                o += u.get('output_tokens', 0) + u.get('thinking_tokens', 0)
    return i, o


def spent_eur():
    total = 0.0
    for run, m in RUN_MODEL.items():
        i, o = usage_totals(run)
        pi, po = PRICES.get(m, (1.5, 9.0))
        total += (i / 1e6 * pi + o / 1e6 * po) * 0.95
    return total
RERUNS = list(RUN_MODEL)
print('Runs:', RUN_MODEL)

# Exactly the prompt of Cells 10 and 12
PROMPT_CONTROL = """You are an expert Java debugger. A test fails in a Java project.
You do NOT have access to the source code. Use only the information below.

Failing test: {test}

Test code:
{test_code}

Error and stack trace:
{trace}

Which methods of the project (not the test) most likely contain the bug?
Give at most {k} methods, most likely first.
For a constructor, use the class name as the method name.
Answer ONLY with JSON: {{"methods": [{{"file": "Name.java", "method": "methodName"}}]}}
"""


def norm_file(f):
    return str(f).strip().rsplit('/', 1)[-1].replace('.java', '')


def norm_method(m):
    return str(m).strip().split('(')[0].rsplit('.', 1)[-1].strip()


truth = defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add((norm_file(r['file']), norm_method(r['method'])))
with open(HARD_PATH) as f:
    HARD = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]
ALL = sorted(truth)


def ranks_from(paths):
    res = {}
    for p in paths:
        if not p.exists():
            continue
        with open(p) as f:
            for r in csv.DictReader(f):
                if r['status'] != 'ok':
                    continue
                b = (r['project'], int(r['bug_id']))
                rank = None
                for i, m in enumerate(json.loads(r['methods']), 1):
                    if (norm_file(m.get('file', '')), norm_method(m.get('method', ''))) in truth[b]:
                        rank = i
                        break
                res[b] = rank
    return res


def jsonl(path, obj):
    with open(path, 'a') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')


for run in RERUNS:
    MODEL = RUN_MODEL[run]                       # switch model for this run (Cell 26 router)
    res_p = OUT_DIR / f'control_results_{run}.csv'
    raw_p, use_p = OUT_DIR / f'raw_answers_{run}.jsonl', OUT_DIR / f'usage_log_{run}.jsonl'
    done = set(ranks_from([res_p]))
    todo = [b for b in ALL if b not in done]
    print(f'{run}: {len(ALL)} bugs, {len(todo)} still to run')
    for i, (project, bug_id) in enumerate(todo, 1):
        if spent_eur() > BUDGET_EUR:
            print(f'BUDGET EUR {BUDGET_EUR} REACHED - stopping (finished bugs are kept).')
            break
        with open(INPUTS_DIR / f'{project}_{bug_id}.json') as f:
            inp = json.load(f)
        row = {'project': project, 'bug_id': bug_id, 'status': 'ok', 'methods': '', 'error': '', 'latency_s': 0}
        t0 = time.time()
        try:
            text, usage = call_model(PROMPT_CONTROL.format(test=inp['test'], test_code=inp.get('test_code', ''),
                                                           trace=inp['trace'], k=MAX_METHODS))
            jsonl(use_p, {'project': project, 'bug_id': bug_id, **usage})
            jsonl(raw_p, {'project': project, 'bug_id': bug_id, 'answer': text})
            row['methods'] = json.dumps(parse_json(text).get('methods', [])[:MAX_METHODS], ensure_ascii=False)
        except Exception as e:
            # API or parsing errors are NOT counted as misses; rerun the cell to retry them
            row['status'], row['error'] = 'error', str(e)[:300]
        row['latency_s'] = round(time.time() - t0, 1)
        new = not res_p.exists()
        with open(res_p, 'a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(row.keys()))
            if new:
                w.writeheader()
            w.writerow(row)
        if i % 20 == 0 or row['status'] != 'ok':
            print(f'  [{i}/{len(todo)}] {project}-{bug_id}: {row["status"]} {row["error"][:100]}')


MODEL = GEMINI_MODEL
# ---------------------------------------------------------------- summary
R = {'control_run1 (gemini-3.5-flash)': ranks_from(RUN1_FILES)}
for run in RERUNS:
    R[f'{run} ({RUN_MODEL[run]})'] = ranks_from([OUT_DIR / f'control_results_{run}.csv'])
for rerun in ('control_rerun2', 'control_rerun3'):
    p = OUT_DIR / f'control_results_{rerun}.csv'
    if p.exists():
        R[f'{rerun} (gemini-3.5-flash)'] = ranks_from([p])
print(f'\nNO-CODE CONTROL, {len(ALL)} bugs (errors = bugs without an answer, e.g. prompt too long)')
for name, r in R.items():
    n = sum(b in r for b in ALL)
    print(f'  {name:55s} answered {n}/{len(ALL)}  Top-1 {sum(r.get(b) == 1 for b in ALL) / len(ALL):.1%}  '
          f'Top-5 {sum(b in r and r[b] is not None for b in ALL) / len(ALL):.1%}  '
          f'hard-51 found (Top-5): {sum(b in r and r[b] is not None for b in HARD)}/51')
g = R['control_run1 (gemini-3.5-flash)']
for run in RERUNS:
    o = R[f'{run} ({RUN_MODEL[run]})']
    both = [b for b in ALL if b in o]
    gy = {b for b in both if g.get(b) is not None}
    oy = {b for b in both if o.get(b) is not None}
    print(f'  overlap with Gemini run 1 ({RUN_MODEL[run]}): found by both {len(gy & oy)}, only Gemini {len(gy - oy)}, '
          f'only {RUN_MODEL[run].split("/")[-1]} {len(oy - gy)}, neither {len(set(both) - gy - oy)}')
    per = defaultdict(lambda: [0, 0])
    for b in both:
        per[b[0]][0] += 1
        per[b[0]][1] += o.get(b) is not None
    print('    per project Top-5: ' + ', '.join(f'{p} {v[1]}/{v[0]}' for p, v in sorted(per.items())))
for run, m in RUN_MODEL.items():
    i, o = usage_totals(run)
    print(f'  tokens {m}: input {i:,}, output (incl. reasoning) {o:,}')
print(f'  estimated cost of this cell: EUR {spent_eur():.2f} (list prices; check the Credits page tomorrow)')
print('MODEL is back to', MODEL)
