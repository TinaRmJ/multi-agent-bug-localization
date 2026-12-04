# === Cell 37: three validation checks from stored data (NO model calls, no cost, ~5 min) ===
# Needs only Cell 1. Downloads the Defects4J metadata with git (no init.sh, no project repos) if it is missing.
#   (1) Answer key vs the official Defects4J list of modified classes (modified_classes/<id>.src), all bugs.
#   (2) Oracle candidate recall: for every configuration, how many bugs still have a correct method after each
#       stage (file selection -> candidate generation -> hypotheses -> verification -> debate -> rank 1),
#       absolute and conditional on the previous stage.
#   (3) Effect of re-running bugs after malformed JSON answers: extra calls, tokens, cost and time, and whether
#       the re-run bugs differ from the others (comparability).
# Writes results_L2/analysis/validation_cell37.md (send it to Claude).
import csv, json, os, re, statistics, subprocess
from collections import defaultdict, Counter

AN_DIR = OUT_DIR / 'analysis'
AN_DIR.mkdir(exist_ok=True)
LINES = []


def out(s=''):
    print(s)
    LINES.append(s)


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


def first_rank(items, truth_b, k=5):
    seen = []
    for it in items:
        kk = key_of(it)
        if kk[1] and kk not in seen:
            seen.append(kk)
    for i, kk in enumerate(seen[:k], 1):
        if kk in truth_b:
            return i
    return None


def load_truth(path):
    t, tf, files = defaultdict(set), defaultdict(set), defaultdict(set)
    with open(path) as f:
        for r in csv.DictReader(f):
            b = (r['project'], int(r['bug_id']))
            tf[b].add(norm_file(r['file']))
            files[b].add(r['file'].strip())
            if r['method']:
                t[b].add((norm_file(r['file']), norm_method(r['method'])))
    return t, tf, files


TRUTH_EXT, TRUTH_FILES_EXT, GT_PATHS = load_truth(BASE / 'ground_truth_all_ext.csv')

# ================================================================ (1) answer key vs Defects4J modified classes
out('# Validation checks (Cell 37)')
out('\n## 1. Answer key vs the official Defects4J list of modified classes')
D4J = globals().get('D4J', '/content/defects4j')
if not os.path.exists(f'{D4J}/framework/projects'):
    subprocess.run(['git', 'clone', '-q', '--depth', '1', 'https://github.com/rjust/defects4j', D4J], check=True)
agree, extra_in_key, missing_in_key, no_list = 0, [], [], []
for b, paths in sorted(GT_PATHS.items()):
    p = f'{D4J}/framework/projects/{b[0]}/modified_classes/{b[1]}.src'
    if not os.path.exists(p):
        no_list.append(b)
        continue
    official = {l.strip().split('$')[0] for l in open(p) if l.strip()}
    off_path = {c: c.replace('.', '/') + '.java' for c in official}
    key_classes = set()
    for fp in paths:
        hit = [c for c, op in off_path.items() if fp.endswith(op)]
        key_classes.add(hit[0] if hit else fp)
    in_key_not_official = sorted(c for c in key_classes if c not in official)
    official_not_in_key = sorted(c for c in official if c not in key_classes)
    if not in_key_not_official and not official_not_in_key:
        agree += 1
    if in_key_not_official:
        extra_in_key.append((b, in_key_not_official))
    if official_not_in_key:
        missing_in_key.append((b, official_not_in_key))
n_checked = len(GT_PATHS) - len(no_list)
out(f'Bugs in the answer key: {len(GT_PATHS)}; with an official list: {n_checked}; no official list: {len(no_list)}')
out(f'- identical set of modified (top-level) classes: {agree}/{n_checked} ({agree / max(1, n_checked):.1%})')
out(f'- a file in our key that is NOT in the official list: {len(extra_in_key)} bugs')
for b, cs in extra_in_key[:30]:
    out(f'    {b[0]}-{b[1]}: {", ".join(cs)}')
out(f'- an official class that is NOT in our key: {len(missing_in_key)} bugs')
for b, cs in missing_in_key[:30]:
    out(f'    {b[0]}-{b[1]}: {", ".join(cs)}')
out('Note: both lists come from the same developer patch, so this checks our patch parsing and file mapping, '
    'not the assumption "fixed method = faulty method". Our key additionally names the METHOD; the official list '
    'stops at the class.')

# ================================================================ (2) oracle candidate recall per stage
CONFIGS = [  # name, answer key, bug list, SA runs, team runs
    ('Gemini, 51 hard bugs', 'ground_truth_all.csv', 'hard_bugs.csv',
     ['hard_run1', 'hard_run2', 'hard_run3'], ['ma_run', 'ma_run2', 'ma_run3']),
    ('gpt-oss, 51 hard bugs', 'ground_truth_all.csv', 'hard_bugs.csv', ['gptoss_sa_run1'], ['gptoss_ma_run1']),
    ('mixed team, 51 hard bugs', 'ground_truth_all.csv', 'hard_bugs.csv', [], ['mixed_ma_run1']),
    ('gpt-oss, 100 new hard bugs', 'ground_truth_all_ext.csv', 'hard_bugs_gptoss_ext_sample100.csv',
     ['ext_gptoss_sa_run1', 'ext_gptoss_sa_run2', 'ext_gptoss_sa_run3'],
     ['ext_gptoss_ma_run1', 'ext_gptoss_ma_run2', 'ext_gptoss_ma_run3']),
]
STAGES = [('file', 'faulty file among the files read'),
          ('ti', 'correct method named by the Trace Interpreter'),
          ('insp', 'correct method among the Inspector\'s suspicious methods'),
          ('cand', 'candidate generation: named by Trace Interpreter OR Inspector'),
          ('hyp', 'in the Hypothesis Formulator\'s top 5'),
          ('ver', 'in the Verifier\'s top 5 (MA-coop)'),
          ('crit', 'Critic proposed a correct NEW method (any round)'),
          ('deb', 'in the final top 5 after the debate (MA-debate)'),
          ('top1', 'rank 1 after the debate')]
out('\n## 2. Oracle candidate recall: bugs (mean over runs) that still have a correct method after each stage')
out('Change = difference to the previous stage of the main chain (file -> candidates -> hypotheses -> verification '
    '-> debate top 5 -> rank 1). It can be positive: methods can be named from the stack trace without reading the file '
    '(project-wide method-body tool), and the debate can add a Critic proposal.')
CHAIN = ['file', 'cand', 'hyp', 'ver', 'deb', 'top1']
for name, gt, bl, sa_runs, ma_runs in CONFIGS:
    if not (BASE / bl).exists():
        continue
    truth, truth_files, _ = load_truth(BASE / gt)
    with open(BASE / bl) as f:
        bugs = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]
    n = len(bugs)
    team = defaultdict(list)
    for run in ma_runs:
        d = OUT_DIR / f'MA_states_{run}'
        if not d.exists():
            continue
        c = Counter()
        for b in bugs:
            p = d / f'{b[0]}_{b[1]}.json'
            if not p.exists():
                continue
            st = json.loads(p.read_text())
            calls = defaultdict(list)
            for call in st['calls']:
                calls[call['agent']].append(tolerant_json(call['answer']))
            tb = truth[b]
            ti = any(key_of(x) in tb for a in calls['trace_interpreter'] for x in as_list(a.get('methods_on_path')))
            insp = any(key_of(x) in tb for a in calls['inspector_code'] for x in as_list(a.get('suspicious')))
            hyps = [x for a in calls['hypothesis'] for x in as_list(a.get('hypotheses'))]
            crit = False
            for agent, answers in calls.items():
                if agent.startswith('critic'):
                    crit = crit or any(key_of(x) in tb for a in answers for x in as_list(a.get('alternatives')))
            r_deb = first_rank(as_list(st.get('ranking_debate')), tb)
            flags = {'file': any(norm_file(x) in truth_files[b] for x in st.get('files', [])), 'ti': ti, 'insp': insp,
                     'cand': ti or insp, 'hyp': first_rank(hyps, tb) is not None,
                     'ver': first_rank(as_list(st.get('ranking_coop')), tb) is not None, 'crit': crit,
                     'deb': r_deb is not None, 'top1': r_deb == 1}
            for k, v in flags.items():
                c[k] += bool(v)
        for k, _ in STAGES:
            team[k].append(c[k])
    sa = defaultdict(list)
    for run in sa_runs:
        p = OUT_DIR / f'SA_results_{run}.csv'
        if not p.exists():
            continue
        c = Counter()
        with open(p) as f:
            rows = {(r['project'], int(r['bug_id'])): r for r in csv.DictReader(f) if r['status'] == 'ok'}
        for b in bugs:
            r = rows.get(b)
            if not r:
                continue
            rr = first_rank(as_list(json.loads(r['methods'] or '[]')), truth[b])
            c['file'] += any(norm_file(x) in truth_files[b] for x in json.loads(r['picked_files'] or '[]'))
            c['deb'] += rr is not None
            c['top1'] += rr == 1
        for k in ('file', 'deb', 'top1'):
            sa[k].append(c[k])
    out(f'\n### {name} ({n} bugs; team runs {len(team["file"])}, single-agent runs {len(sa["file"])})')
    out('| stage | team: bugs | team: % of all | team: change vs previous stage | single agent: bugs |')
    out('|---|---|---|---|---|')
    prev = None
    for k, label in STAGES:
        v = statistics.mean(team[k]) if team[k] else None
        cond = ''
        if k in CHAIN and v is not None:
            cond = f'{v - prev:+.1f}' if prev is not None else ''
            prev = v
        s = statistics.mean(sa[k]) if sa.get(k) else None
        sa_label = '' if s is None else f'{s:.1f}' + (' (SA top 5)' if k == 'deb' else '')
        out(f'| {label} | {"" if v is None else f"{v:.1f}"} | {"" if v is None else f"{v / n:.1%}"} | {cond} | {sa_label} |')

# ================================================================ (3) re-runs after malformed JSON answers
out('\n## 3. Re-runs after malformed JSON answers (errors are never counted as misses; the bug is run again)')
out('Extra calls = calls in the usage log beyond the calls of the stored final run (failed or interrupted attempts of a bug). '
    'Calls that were re-asked INSIDE the model function (answer without JSON) log only their final attempt, so '
    'the tokens of those discarded attempts are NOT in the logs; their number is reported separately.')
PRICE = {'gemini': (1.50, 9.00), 'gpt-oss': (0.09, 0.36)}


def eur(u):
    fam = 'gpt-oss' if 'gpt-oss' in str(u.get('model', '')) else 'gemini'
    pi, po = PRICE[fam]
    return (u.get('input_tokens', 0) / 1e6 * pi + (u.get('output_tokens', 0) + u.get('thinking_tokens', 0)) / 1e6 * po) * 0.95


out('| run | bugs re-run | extra calls | extra input / output tokens | extra EUR | share of run cost | '
    'extra model time (s) | calls re-asked inside the call (attempts > 1) |')
out('|---|---|---|---|---|---|---|---|')
RERUN = {}
for kind, runs in (('MA', ['gptoss_ma_run1', 'mixed_ma_run1', 'ext_gptoss_ma_run1', 'ext_gptoss_ma_run2',
                           'ext_gptoss_ma_run3']),
                   ('SA', ['gptoss_sa_run1', 'ext_gptoss_sa_run1', 'ext_gptoss_sa_run2', 'ext_gptoss_sa_run3'])):
    for run in runs:
        up = OUT_DIR / (f'MA_usage_{run}.jsonl' if kind == 'MA' else f'SA_usage_{run}.jsonl')
        if not up.exists():
            continue
        per_bug = defaultdict(list)
        with open(up) as f:
            for l in f:
                u = json.loads(l)
                per_bug[(u['project'], int(u['bug_id']))].append(u)
        stored = {}
        if kind == 'MA':
            for b in per_bug:
                p = OUT_DIR / f'MA_states_{run}' / f'{b[0]}_{b[1]}.json'
                stored[b] = len(json.loads(p.read_text())['calls']) if p.exists() else 0
        else:
            stored = {b: 2 for b in per_bug}
        rerun = [b for b, us in per_bug.items() if len(us) > stored[b]]
        RERUN[run] = rerun
        extra = [u for b in rerun for u in per_bug[b][:len(per_bug[b]) - stored[b]]]
        all_u = [u for us in per_bug.values() for u in us]
        e_extra, e_all = sum(eur(u) for u in extra), sum(eur(u) for u in all_u)
        reask = sum(1 for u in all_u if (u.get('attempts') or 1) > 1)
        out(f'| {run} | {len(rerun)} | {len(extra)} | {sum(u.get("input_tokens", 0) for u in extra):,} / '
            f'{sum(u.get("output_tokens", 0) + u.get("thinking_tokens", 0) for u in extra):,} | {e_extra:.3f} | '
            f'{e_extra / max(e_all, 1e-9):.1%} | {sum(u.get("latency_s", 0) or 0 for u in extra):.0f} | {reask} |')

out('\nComparability: Top-1 of the re-run bugs in that run vs the same bugs in the other runs of the same '
    'configuration (a re-run is a fresh sample at temperature 1.0, like any other run).')
GROUPS = {'gpt-oss team (100 new bugs)': ('MA', ['ext_gptoss_ma_run1', 'ext_gptoss_ma_run2', 'ext_gptoss_ma_run3']),
          'gpt-oss SA (100 new bugs)': ('SA', ['ext_gptoss_sa_run1', 'ext_gptoss_sa_run2', 'ext_gptoss_sa_run3'])}
for gname, (kind, runs) in GROUPS.items():
    res = {}
    for run in runs:
        d = {}
        if kind == 'MA':
            sd = OUT_DIR / f'MA_states_{run}'
            for p in sd.glob('*.json') if sd.exists() else []:
                st = json.loads(p.read_text())
                b = (st.get('project') or p.stem.rsplit('_', 1)[0], int(st.get('bug_id') or p.stem.rsplit('_', 1)[1]))
                d[b] = first_rank(as_list(st.get('ranking_debate')), TRUTH_EXT[b]) == 1
        else:
            p = OUT_DIR / f'SA_results_{run}.csv'
            if p.exists():
                with open(p) as f:
                    for r in csv.DictReader(f):
                        if r['status'] == 'ok':
                            b = (r['project'], int(r['bug_id']))
                            d[b] = first_rank(as_list(json.loads(r['methods'] or '[]')), TRUTH_EXT[b]) == 1
        res[run] = d
    rerun_cases = [(run, b) for run in runs for b in RERUN.get(run, [])]
    if not rerun_cases:
        continue
    same_run = [res[run].get(b, False) for run, b in rerun_cases]
    others = [res[o].get(b, False) for run, b in rerun_cases for o in runs if o != run]
    all_rate = statistics.mean(v for d in res.values() for v in d.values()) if res else 0
    out(f'- {gname}: {len(rerun_cases)} re-run bug-runs ({len(set(b for _, b in rerun_cases))} distinct bugs: '
        + ', '.join(sorted({f"{b[0]}-{b[1]}" for _, b in rerun_cases})) + ')')
    out(f'    Top-1 of these bugs in the re-run: {sum(same_run)}/{len(same_run)} ({statistics.mean(same_run):.0%}); '
        f'same bugs in the other runs: {sum(others)}/{len(others)} ({statistics.mean(others) if others else 0:.0%}); '
        f'all bugs of this configuration: {all_rate:.0%}')

(AN_DIR / 'validation_cell37.md').write_text('\n'.join(LINES), encoding='utf-8')
print(f'\nSaved: {AN_DIR / "validation_cell37.md"}')
