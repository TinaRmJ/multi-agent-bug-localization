# === Cell 20: repeat the no-code control (runs 2 and 3) on all 268 bugs - robustness of the memorization filter ===
# Needs Cell 1 and Cell 4. Same prompt and settings as Cells 10/12. ~EUR 5-6 per run, 1-3 h per run (429 waits).
# The 51-bug hard set is NOT changed (all main experiments used it); this only measures how stable the filter is:
#   - how many of the 51 "hard" bugs are found without code in a repeated run (hard partly by chance?)
#   - mean no-code Top-1 / Top-5 over 3 runs on all 268 bugs.
# Resumable: rerun the cell after a Colab stop.
import csv, json, time
from collections import defaultdict

assert 'call_model' in globals(), 'Run Cell 4 first (Gemini client)'
GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
RERUNS = ['control_rerun2', 'control_rerun3']
RUN1_FILES = [OUT_DIR / 'control_results_control_run1.csv', OUT_DIR / 'control_results_new_run1.csv']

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
    res_p = OUT_DIR / f'control_results_{run}.csv'
    raw_p, use_p = OUT_DIR / f'raw_answers_{run}.jsonl', OUT_DIR / f'usage_log_{run}.jsonl'
    done = set(ranks_from([res_p]))
    todo = [b for b in ALL if b not in done]
    print(f'{run}: {len(ALL)} bugs, {len(todo)} still to run')
    for i, (project, bug_id) in enumerate(todo, 1):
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

# ---------------------------------------------------------------- summary
R = {'control_run1': ranks_from(RUN1_FILES)}
for run in RERUNS:
    R[run] = ranks_from([OUT_DIR / f'control_results_{run}.csv'])
complete = [run for run, r in R.items() if all(b in r for b in ALL)]
print(f'\nNO-CODE CONTROL over runs (complete: {", ".join(complete)})')
for run in complete:
    r = R[run]
    print(f'  {run}: Top-1 {sum(r[b] == 1 for b in ALL) / len(ALL):.1%}  Top-5 {sum(r[b] is not None for b in ALL) / len(ALL):.1%}')
if len(complete) >= 2:
    t1 = [sum(R[run][b] == 1 for b in ALL) / len(ALL) for run in complete]
    t5 = [sum(R[run][b] is not None for b in ALL) / len(ALL) for run in complete]
    print(f'  mean: Top-1 {sum(t1) / len(t1):.1%}  Top-5 {sum(t5) / len(t5):.1%}')
    nev = [b for b in ALL if all(R[run][b] is None for run in complete)]
    alw = [b for b in ALL if all(R[run][b] is not None for run in complete)]
    print(f'  bugs never found without code in any run: {len(nev)}; always found: {len(alw)}; '
          f'unstable: {len(ALL) - len(nev) - len(alw)}')
    print(f'\nThe 51 hard bugs (selected with control_run1 only):')
    for run in complete[1:]:
        f5 = [b for b in HARD if R[run][b] is not None]
        print(f'  found without code in {run}: {len(f5)}/51 ({", ".join(f"{p}-{b}" for p, b in f5)})')
    still = [b for b in HARD if all(R[run][b] is None for run in complete)]
    print(f'  hard in ALL complete runs: {len(still)}/51')
    lucky = [b for b in HARD if sum(R[run][b] is not None for run in complete[1:]) == len(complete) - 1]
    print(f'  found in every repeated run (likely hard only by chance in run 1): {len(lucky)} '
          f'({", ".join(f"{p}-{b}" for p, b in lucky)})')
