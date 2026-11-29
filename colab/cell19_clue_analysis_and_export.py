# === Cell 19: (A) test/trace clue analysis for the no-code control + (B) export for GitHub (no model calls, no cost) ===
# Needs only Cell 1.
# (A) Is "found without code" memorization, or did the test itself give the answer away?
#     For every bug of the 268-bug pool: does a faulty method name appear in the test NAME, is it CALLED in the
#     test CODE, or does it appear as a frame in the STACK TRACE? Cross-tabulated with the no-code control result.
# (B) Copies ground_truth_all.csv + hard_bugs.csv and zips all raw outputs (model answers, team transcripts,
#     usage logs, inputs, analysis) into MyDrive/thesis/export/ so they can be published with the code.
import csv, json, re, os, zipfile, shutil, statistics
from collections import defaultdict, Counter

GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
CTRL_FILES = [OUT_DIR / 'control_results_control_run1.csv', OUT_DIR / 'control_results_new_run1.csv']
AN_DIR = OUT_DIR / 'analysis'
AN_DIR.mkdir(exist_ok=True)
LINES = []


def out(s=''):
    print(s)
    LINES.append(s)


def norm_file(f):
    return str(f).strip().rsplit('/', 1)[-1].replace('.java', '').split('$')[0]


def norm_method(m):
    return str(m).strip().split('(')[0].rsplit('.', 1)[-1].strip()


truth = defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add((norm_file(r['file']), norm_method(r['method'])))
with open(HARD_PATH) as f:
    HARD = {(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)}

# no-code control rank per bug (run 1, the run used for the filter)
ctrl = {}
for p in CTRL_FILES:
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
            ctrl[b] = rank
BUGS = sorted(b for b in truth if b in ctrl)


def clues(b):
    """Which clues point at a faulty method: test name / call in test code / frame in stack trace."""
    with open(INPUTS_DIR / f'{b[0]}_{b[1]}.json') as fh:
        inp = json.load(fh)
    test_name = str(inp.get('test', '')).split('::')[-1].lower()
    code, trace = inp.get('test_code', '') or '', inp.get('trace', '') or ''
    c = set()
    for f, m in truth[b]:
        is_ctor = m == f
        ml = m.lower()
        # test name: the method name (>= 4 letters) occurs inside the test method name, e.g. testCreateNumber
        if len(ml) >= 4 and ml in test_name:
            c.add('test name')
        # test code: the method is called (m(...) or .m(...)); a constructor: new F(...)
        if (is_ctor and re.search(r'\bnew\s+' + re.escape(f) + r'\s*[(<]', code)) or \
                (not is_ctor and re.search(r'\b' + re.escape(m) + r'\s*\(', code)):
            c.add('test code')
        # stack trace: a frame F.m( (constructors appear as F.<init>()
        meth = '<init>' if is_ctor else re.escape(m)
        if re.search(r'\b' + re.escape(f) + r'(\$\w+)*\.' + meth + r'\(', trace):
            c.add('stack trace')
    return c


CL = {b: clues(b) for b in BUGS}

out('# Clue analysis for the no-code control (Cell 19)')
out(f'Bugs with a control answer: {len(BUGS)}; found without code (Top-5): {sum(ctrl[b] is not None for b in BUGS)}; '
    f'Top-1: {sum(ctrl[b] == 1 for b in BUGS)}')
out('\nA faulty method name is "visible" if it occurs in the test method name (>= 4 letters), is called in the test '
    'code, or is a frame of the stack trace.')


def row(name, group):
    n = len(group)
    t5 = sum(ctrl[b] is not None for b in group)
    t1 = sum(ctrl[b] == 1 for b in group)
    return f'| {name} | {n} | {t1} ({t1 / n:.0%}) | {t5} ({t5 / n:.0%}) |' if n else f'| {name} | 0 | - | - |'


out('\n## 1. No-code result by clue (all bugs)')
out('| clue | bugs | found Top-1 | found Top-5 |')
out('|---|---|---|---|')
for name in ('test name', 'test code', 'stack trace'):
    out(row(f'method in {name}', [b for b in BUGS if name in CL[b]]))
out(row('ANY clue', [b for b in BUGS if CL[b]]))
out(row('NO clue', [b for b in BUGS if not CL[b]]))
out(row('all bugs', BUGS))

found = [b for b in BUGS if ctrl[b] is not None]
with_clue = [b for b in found if CL[b]]
out('\n## 2. Bugs found WITHOUT code (Top-5): how many had a clue?')
out(f'- found without code: {len(found)}')
out(f'- of these, a faulty method name was visible in the test or trace: {len(with_clue)} ({len(with_clue) / len(found):.0%})')
for name in ('test name', 'test code', 'stack trace'):
    k = sum(name in CL[b] for b in found)
    out(f'    method in {name}: {k}')
out(f'- found although NO clue was visible (stronger sign of memorization): {len(found) - len(with_clue)} '
    f'({(len(found) - len(with_clue)) / len(found):.0%}); as share of all bugs: {(len(found) - len(with_clue)) / len(BUGS):.0%}')

out('\n## 3. Per project (bugs / found Top-5 / found with a clue / found with no clue)')
out('| project | bugs | found Top-5 | with clue | no clue |')
out('|---|---|---|---|---|')
for p in sorted({b[0] for b in BUGS}):
    g = [b for b in BUGS if b[0] == p]
    fg = [b for b in g if ctrl[b] is not None]
    out(f'| {p} | {len(g)} | {len(fg)} | {sum(bool(CL[b]) for b in fg)} | {sum(not CL[b] for b in fg)} |')

hard_cl = [b for b in BUGS if b in HARD]
out(f'\n## 4. The 51 hard bugs: a clue was visible in {sum(bool(CL[b]) for b in hard_cl)} of {len(hard_cl)} '
    f'(test name {sum("test name" in CL[b] for b in hard_cl)}, test code {sum("test code" in CL[b] for b in hard_cl)}, '
    f'stack trace {sum("stack trace" in CL[b] for b in hard_cl)})')
out('Note: the clue check is a simple text match (a lower bound on visible hints: a test can also hint at the '
    'class or behaviour without naming the method).')

(AN_DIR / 'clue_analysis.md').write_text('\n'.join(LINES), encoding='utf-8')
print(f'\nSaved: {AN_DIR / "clue_analysis.md"}')

# ================================================================ (B) export for GitHub / Zenodo
EXP = BASE / 'export'
EXP.mkdir(exist_ok=True)
shutil.copy(GT_ALL, EXP / 'ground_truth_all.csv')
shutil.copy(HARD_PATH, EXP / 'hard_bugs.csv')
zpath = EXP / 'raw_outputs.zip'
n_files = 0
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT_DIR.rglob('*')):                 # every result file (answers, transcripts, usage, analysis)
        if p.is_file():
            z.write(p, 'results_L2/' + str(p.relative_to(OUT_DIR)))
            n_files += 1
    for p in sorted(INPUTS_DIR.glob('*.json')):          # model inputs: test name, test code, stack trace
        z.write(p, 'inputs/' + p.name)
        n_files += 1
size = zpath.stat().st_size / 1e6
print(f'Export: {EXP}/ground_truth_all.csv, hard_bugs.csv, raw_outputs.zip ({n_files} files, {size:.1f} MB)')
print('GitHub web upload limit is 25 MB per file:', 'OK' if size < 25 else 'TOO BIG -> use Zenodo for raw_outputs.zip')
