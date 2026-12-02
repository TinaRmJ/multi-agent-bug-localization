# === Cell 22: robustness checks from the per-bug ranks (no model calls, no cost; runs anywhere, no Colab needed) ===
# Input: the per-bug rank table of Cell 15 (section 8 of analysis_report.md).
# Usage in Colab after Cell 1:  REPORT = OUT_DIR / 'analysis' / 'analysis_report.md'
# Usage locally:                REPORT = 'results/analysis_report.md'
#  (1) strict set: the 37 hard bugs that stayed unsolved in all three no-code control runs (Cell 20)
#  (2) "found in at least one of 3 runs" per configuration (the upper bound that SA-budget voting approaches)
#  (3) how often a correct method appears at rank 4 or 5 (are Top-3 and Top-5 different at all?)
import re
from scipy.stats import binomtest

try:
    REPORT
except NameError:
    REPORT = OUT_DIR / 'analysis' / 'analysis_report.md'

COLS = ['SA', 'SA-budget', 'SA-sameFiles', 'MA-hyp', 'MA-coop', 'MA-debate']
# found without code in at least one repeated control run (Cell 20 output)
NOT_STRICT = set('Cli-15 Cli-27 Closure-4 Closure-5 Csv-15 Gson-2 Gson-3 JacksonCore-7 Jsoup-23 Lang-8 Lang-9 '
                 'Time-3 Compress-3 Jsoup-12'.split())

data = {}
for line in open(REPORT, encoding='utf-8'):
    if not re.match(r'\| [A-Za-z]+-\d+ \|', line):
        continue
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    data[c[0]] = {k: [None if v == '-' else int(v) for v in c[i + 1].split('/')] for i, k in enumerate(COLS)}
print(f'{len(data)} bugs read from {REPORT}')


def hit(r, k):
    return r is not None and r <= k


def maj(ranks, k):
    return sum(hit(r, k) for r in ranks) * 2 > len(ranks) if len(ranks) > 1 else hit(ranks[0], k)


def table(bugs, title):
    n = len(bugs)
    print(f'\n## {title} ({n} bugs): mean over runs')
    print('| config | Top-1 | Top-5 | MRR | found in >= 1 run (Top-5) |')
    print('|---|---|---|---|---|')
    for k in COLS:
        t1 = sum(sum(hit(r, 1) for r in data[b][k]) / len(data[b][k]) for b in bugs) / n
        t5 = sum(sum(hit(r, 5) for r in data[b][k]) / len(data[b][k]) for b in bugs) / n
        mrr = sum(sum(1 / r for r in data[b][k] if r) / len(data[b][k]) for b in bugs) / n
        anyrun = sum(any(hit(r, 5) for r in data[b][k]) for b in bugs)
        print(f'| {k} | {t1:.1%} | {t5:.1%} | {mrr:.3f} | {anyrun}/{n} ({anyrun / n:.1%}) |')
    print('Exact McNemar on majority outcomes (A-only / B-only, p):')
    for a, b in [('MA-coop', 'SA'), ('MA-debate', 'SA'), ('MA-coop', 'SA-sameFiles'), ('SA-sameFiles', 'SA'),
                 ('MA-debate', 'SA-budget')]:
        parts = []
        for K in (1, 5):
            x = sum(maj(data[q][a], K) and not maj(data[q][b], K) for q in bugs)
            y = sum(maj(data[q][b], K) and not maj(data[q][a], K) for q in bugs)
            p = binomtest(x, x + y, 0.5).pvalue if x + y else 1.0
            parts.append(f'Top-{K} {x}/{y} p={p:.3f}')
        print(f'- {a} vs {b}: ' + '; '.join(parts))


table(list(data), 'All hard bugs')
table([b for b in data if b not in NOT_STRICT], 'Strict set: unsolved without code in all 3 control runs')
r45 = {k: sum(any(r in (4, 5) for r in data[b][k]) for b in data) for k in COLS}
print('\nBugs with a correct method at rank 4 or 5 in any run:', r45, '-> Top-3 = Top-5 everywhere' if not any(r45.values()) else '')
