# === Cell 32: no-code control with gpt-oss on the EXTENDED pool -> a larger hard set (cost ~EUR 1) ===
# Needs Cell 1, Cell 4, Cell 26 and Cell 31 finished. Same prompt as Cells 10/12/20/27 (no source code).
# Continues the gpt-oss control run of Cell 27 (same file), so the 268 bugs already answered are not repeated.
# Writes hard_bugs_gptoss_ext.csv = bugs gpt-oss can NOT localize in its top 5 without code (the main
# study's hard_bugs.csv is not touched). Resumable. MODEL is switched back to Gemini at the end.
import csv, json, time
from collections import defaultdict, Counter

assert 'call_model_maas' in globals(), 'Run Cell 26 first (other models setup)'
OTHER_MODEL = 'openai/gpt-oss-120b-maas'
GT_EXT = BASE / 'ground_truth_all_ext.csv'
assert GT_EXT.exists(), 'Run Cell 31 first (extended bug pool)'
RUN = 'control_gpt_oss_120b'                    # same run name as in Cell 27
RES_P = OUT_DIR / f'control_results_{RUN}.csv'
RAW_P, USE_P = OUT_DIR / f'raw_answers_{RUN}.jsonl', OUT_DIR / f'usage_log_{RUN}.jsonl'
HARD_EXT = BASE / 'hard_bugs_gptoss_ext.csv'
BUDGET_EUR = 4.0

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
with open(GT_EXT) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add((norm_file(r['file']), norm_method(r['method'])))
ALL = sorted(truth)


def ranks_from(path):
    res = {}
    if path.exists():
        with open(path) as f:
            for r in csv.DictReader(f):
                if r['status'] != 'ok':
                    continue
                b = (r['project'], int(r['bug_id']))
                res[b] = next((i for i, m in enumerate(json.loads(r['methods']), 1)
                               if (norm_file(m.get('file', '')), norm_method(m.get('method', ''))) in truth[b]), None)
    return res


def spent_eur():
    i = o = 0
    if USE_P.exists():
        with open(USE_P) as f:
            for l in f:
                u = json.loads(l)
                i += u.get('input_tokens', 0)
                o += u.get('output_tokens', 0) + u.get('thinking_tokens', 0)
    return (i / 1e6 * 0.09 + o / 1e6 * 0.36) * 0.95


MODEL = OTHER_MODEL
done = set(ranks_from(RES_P))
todo = [b for b in ALL if b not in done]
print(f'{RUN}: extended pool {len(ALL)} bugs, {len(todo)} still to run (cost so far ~EUR {spent_eur():.2f})')
for i, (project, bug_id) in enumerate(todo, 1):
    if spent_eur() > BUDGET_EUR:
        print(f'BUDGET EUR {BUDGET_EUR} REACHED - stopping.')
        break
    with open(INPUTS_DIR / f'{project}_{bug_id}.json') as f:
        inp = json.load(f)
    row = {'project': project, 'bug_id': bug_id, 'status': 'ok', 'methods': '', 'error': '', 'latency_s': 0}
    t0 = time.time()
    try:
        text, usage = call_model(PROMPT_CONTROL.format(test=inp['test'], test_code=inp.get('test_code', ''),
                                                       trace=inp['trace'], k=MAX_METHODS))
        with open(USE_P, 'a') as f:
            f.write(json.dumps({'project': project, 'bug_id': bug_id, **usage}) + '\n')
        with open(RAW_P, 'a') as f:
            f.write(json.dumps({'project': project, 'bug_id': bug_id, 'answer': text}, ensure_ascii=False) + '\n')
        row['methods'] = json.dumps(parse_json(text).get('methods', [])[:MAX_METHODS], ensure_ascii=False)
    except Exception as e:
        row['status'], row['error'] = 'error', str(e)[:300]      # retried on the next run, never a miss
    row['latency_s'] = round(time.time() - t0, 1)
    new = not RES_P.exists()
    with open(RES_P, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
    if i % 25 == 0 or row['status'] != 'ok':
        print(f'  [{i}/{len(todo)}] {project}-{bug_id}: {row["status"]} {row["error"][:100]}')
MODEL = GEMINI_MODEL

# ---------------------------------------------------------------- summary + extended hard set
r = ranks_from(RES_P)
ans = [b for b in ALL if b in r]
hard = [b for b in ans if r[b] is None]
with open(HARD_EXT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['project', 'bug_id'])
    w.writerows(hard)
print(f'\nNO-CODE CONTROL gpt-oss, extended pool: answered {len(ans)}/{len(ALL)}  '
      f'Top-1 {sum(r[b] == 1 for b in ans) / max(1, len(ans)):.1%}  Top-5 {sum(r[b] is not None for b in ans) / max(1, len(ans)):.1%}')
per = defaultdict(lambda: [0, 0, 0])
for b in ans:
    per[b[0]][0] += 1
    per[b[0]][1] += r[b] is not None
    per[b[0]][2] += r[b] is None
print('per project (bugs / found Top-5 / hard): ' + '; '.join(f'{p} {v[0]}/{v[1]}/{v[2]}' for p, v in sorted(per.items())))
with open(BASE / 'hard_bugs.csv') as f:
    gem_hard = {(x['project'], int(x['bug_id'])) for x in csv.DictReader(f)}
print(f'HARD for gpt-oss: {len(hard)} bugs -> {HARD_EXT.name}; of Gemini\'s 51 hard bugs, '
      f'{len(gem_hard & set(hard))} are also hard for gpt-oss')
print(f'estimated cost of this cell so far: EUR {spent_eur():.2f}; MODEL is back to {MODEL}')
