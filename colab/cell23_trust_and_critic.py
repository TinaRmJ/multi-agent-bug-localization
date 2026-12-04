# === Cell 23: three extra analyses from stored outputs (no model calls, no cost) ===
# Needs only Cell 1. Uses SA runs (Cell 13), team transcripts (Cell 14) and the Ochiai results (Cell 21).
#  (A) When can a developer TRUST the answer? Agreement between independent runs as a confidence signal:
#      accuracy of the most frequent top-1 answer when 3/3, 2/3 or 1/3 runs agree (SA, team, SA + team together).
#  (B) Was the Critic heard? For every alternative the Critic proposed: was it correct, and did the Verifier
#      put it into its revised ranking? For every correct top-1 the Critic objected to: did the Verifier keep it?
#  (C) Hybrid LLM + SBFL: fill the free places of the team's short list (<= 5) with Ochiai's top methods.
# Writes results_L2/analysis/trust_and_critic.md (send it to Claude).
import csv, json, re, statistics
from collections import defaultdict, Counter

GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
AN_DIR = OUT_DIR / 'analysis'
AN_DIR.mkdir(exist_ok=True)
SA_RUNS = ['hard_run1', 'hard_run2', 'hard_run3']
MA_RUNS = ['ma_run', 'ma_run2', 'ma_run3']          # team run 1 was stored as 'ma_run'
LINES = []


def out(s=''):
    print(s)
    LINES.append(s)


def norm_file(f):
    name = str(f).strip().rsplit('/', 1)[-1].replace('.java', '')
    return name if name.startswith('$') else name.split('$')[0]     # keep e.g. $Gson$Types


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
        if k not in seen and k[1]:
            seen.add(k)
            res.append(it)
    return res


truth = defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add((norm_file(r['file']), norm_method(r['method'])))
with open(HARD_PATH) as f:
    HARD = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]

# ---------------------------------------------------------------- load rankings
sa = defaultdict(dict)          # bug -> run -> ranked list
for run in SA_RUNS:
    with open(OUT_DIR / f'SA_results_{run}.csv') as f:
        for r in csv.DictReader(f):
            if r['status'] == 'ok':
                sa[(r['project'], int(r['bug_id']))][run] = dedup(as_list(json.loads(r['methods'])))
ma = defaultdict(dict)          # bug -> run -> state
for run in MA_RUNS:
    for b in HARD:
        p = OUT_DIR / f'MA_states_{run}' / f'{b[0]}_{b[1]}.json'
        if p.exists():
            ma[b][run] = json.loads(p.read_text())


def top1(lst):
    return key_of(lst[0]) if lst else None


# ================================================================ (A) agreement as confidence
out('# Trust, critic and hybrid analyses (Cell 23)')
out('\n## A. Agreement between independent runs as a confidence signal (top-1 answers)')
out('For each bug: the most frequent top-1 method over the runs and how many runs gave it. '
    '"Correct" = that answer is a faulty method.')


def agreement_table(name, answers_per_bug):
    groups = defaultdict(list)
    for b, answers in answers_per_bug.items():
        answers = [a for a in answers if a]
        if not answers:
            groups['no answer'].append(False)
            continue
        ans, n = Counter(answers).most_common(1)[0]
        groups[f'{n}/{len(answers_per_bug[b])} agree'].append(ans in truth[b])
    out(f'\n{name}:')
    out('| agreement | bugs | answer correct |')
    out('|---|---|---|')
    for g in sorted(groups, reverse=True):
        v = groups[g]
        out(f'| {g} | {len(v)} | {sum(v)} ({sum(v) / len(v):.0%}) |')


agreement_table('Single agent, 3 runs', {b: [top1(sa[b].get(r, [])) for r in SA_RUNS] for b in HARD})
agreement_table('Team (MA-debate), 3 runs', {b: [top1(ma[b][r]['ranking_debate']) if r in ma[b] else None
                                                 for r in MA_RUNS] for b in HARD})
agreement_table('Single agent + team, 6 runs', {b: [top1(sa[b].get(r, [])) for r in SA_RUNS] +
                                                   [top1(ma[b][r]['ranking_debate']) if r in ma[b] else None
                                                    for r in MA_RUNS] for b in HARD})

# ================================================================ (B) was the Critic heard?
out('\n## B. Was the Critic heard? (all debate rounds of the 3 team runs)')
alt_stats = Counter()
obj_stats = Counter()
for b in HARD:
    for run, st in ma[b].items():
        calls = {c['agent']: tolerant_json(c['answer']) for c in st['calls']}
        before = st['ranking_coop']
        for d in st['debate']:
            rnd = d['round']
            crit, reply = calls.get(f'critic_r{rnd}', {}), calls.get(f'verifier_r{rnd}', {})
            after = as_list(reply.get('ranking'))[:5] or before
            before_keys, after_keys = [key_of(x) for x in before], [key_of(x) for x in after]
            for alt in as_list(crit.get('alternatives'))[:3]:
                k = key_of(alt)
                if not k[1] or k in before_keys:
                    continue                          # only NEW proposals
                right = k in truth[b]
                taken = k in after_keys
                alt_stats[(right, taken)] += 1
                if taken and after_keys and after_keys[0] == k:
                    alt_stats[(right, 'top1')] += 1
            if before_keys:
                top = before_keys[0]
                objected = any(key_of(o) == top for o in as_list(crit.get('objections')))
                if objected:
                    obj_stats[(top in truth[b], 'kept top1' if after_keys and after_keys[0] == top else 'dropped top1')] += 1
            before = after
right_n = alt_stats[(True, True)] + alt_stats[(True, False)]
wrong_n = alt_stats[(False, True)] + alt_stats[(False, False)]
out(f'- New alternatives proposed by the Critic: {right_n + wrong_n}; correct: {right_n} '
    f'({right_n / max(1, right_n + wrong_n):.0%})')
out(f'- Correct alternatives taken into the revised ranking: {alt_stats[(True, True)]}/{right_n} '
    f'({alt_stats[(True, True)] / max(1, right_n):.0%}); made rank 1: {alt_stats[(True, "top1")]}')
out(f'- Wrong alternatives taken into the revised ranking: {alt_stats[(False, True)]}/{wrong_n} '
    f'({alt_stats[(False, True)] / max(1, wrong_n):.0%}); made rank 1: {alt_stats[(False, "top1")]}')
out('- Critic objected to the current top-1:')
for corr in (True, False):
    kept, dropped = obj_stats[(corr, 'kept top1')], obj_stats[(corr, 'dropped top1')]
    out(f'    top-1 was {"CORRECT" if corr else "WRONG"}: {kept + dropped} objections -> Verifier kept it {kept}, '
        f'dropped it {dropped}')

# ================================================================ (C) hybrid LLM + SBFL
sb_path = OUT_DIR / 'SBFL_ochiai_v2.csv'
if sb_path.exists():
    sbfl = {}
    with open(sb_path) as f:
        for r in csv.DictReader(f):
            if r['status'] == 'ok' and r['top5']:
                lst = []
                for x in json.loads(r['top5']):
                    name = x.split('=')[0]
                    fl, _, me = name.rpartition('.')
                    lst.append({'file': fl, 'method': me})
                sbfl[(r['project'], int(r['bug_id']))] = lst
    bugs = [b for b in HARD if b in sbfl]
    out(f'\n## C. Hybrid: team list (MA-debate) filled up to 5 with Ochiai\'s top methods ({len(bugs)} bugs, mean over 3 runs)')
    res = defaultdict(list)
    for run in MA_RUNS:
        h1 = h5 = t1 = t5 = s1 = s5 = 0
        for b in bugs:
            team = dedup(ma[b][run]['ranking_debate'])[:5]
            hyb = dedup(team + sbfl[b])[:5]
            for lst, name in ((team, 'team'), (hyb, 'hybrid'), (sbfl[b], 'sbfl')):
                ks = [key_of(x) for x in lst[:5]]
                res[(name, 1)].append(bool(ks) and ks[0] in truth[b])
                res[(name, 5)].append(any(k in truth[b] for k in ks))
    out('| list | Top-1 | Top-5 |')
    out('|---|---|---|')
    for name in ('sbfl', 'team', 'hybrid'):
        out(f'| {name} | {statistics.mean(res[(name, 1)]):.1%} | {statistics.mean(res[(name, 5)]):.1%} |')
    out('(Top-1 of the hybrid = team top-1; the gain can only come from the free places 2-5.)')

(AN_DIR / 'trust_and_critic.md').write_text('\n'.join(LINES), encoding='utf-8')
print(f'\nSaved: {AN_DIR / "trust_and_critic.md"}')
