# === Cell 21: SBFL baseline (Ochiai) from published GZoltar coverage data (no model calls, no cost) ===
# Needs only Cell 1 (Drive + settings). Uses the per-bug GZoltar coverage matrices published by Pearson et al.
# ("Evaluating and Improving Fault Localization", ICSE 2017): https://fault-localization.cs.washington.edu
# They cover the Defects4J v1 projects Chart, Closure, Lang, Math, Time = 27 of our 51 hard bugs.
#   1. download gzoltar-files.tar.gz per bug (only the hard bugs of those projects)
#   2. Ochiai score per statement: ef / sqrt(total_failed * (ef + ep))
#   3. statement -> method of the BUGGY snapshot (same javalang spans as the answer key / Cell 14;
#      methods of anonymous classes count for the enclosing method); method score = max statement score
#   4. rank all methods; ties get the mean rank of the tied group; score Top-1/3/5 and MRR like the LLM systems
# Results: results_L2/SBFL_ochiai.csv + analysis/sbfl_report.md. Resumable (downloads are kept in Drive).
import csv, gzip, json, math, os, re, subprocess, sys, tarfile, urllib.request, shutil, statistics
from collections import defaultdict
import numpy as np

subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'javalang'], check=True)
import javalang

GT_ALL = BASE / 'ground_truth_all.csv'
HARD_PATH = BASE / 'hard_bugs.csv'
SBFL_DIR = BASE / 'sbfl'                      # downloaded archives (kept, so a rerun does not download again)
SBFL_DIR.mkdir(exist_ok=True)
AN_DIR = OUT_DIR / 'analysis'
AN_DIR.mkdir(exist_ok=True)
RES_PATH = OUT_DIR / 'SBFL_ochiai_v2.csv'      # v2: fixed nested-class statement names
URL = 'http://fault-localization.cs.washington.edu/data/{p}/{b}/gzoltar-files.tar.gz'
COVERED = {'Chart', 'Closure', 'Lang', 'Math', 'Time'}
LINES = []


def out(s=''):
    print(s)
    LINES.append(s)


def norm_file(f):
    return str(f).strip().rsplit('/', 1)[-1].replace('.java', '').split('$')[0]


def norm_method(m):
    return str(m).strip().split('(')[0].rsplit('.', 1)[-1].strip()


# ---------------------------------------------------------------- method spans (same logic as Cell 14)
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
    """(first_line, last_line, name) of every method/constructor with a body (anonymous classes excluded)."""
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


# ---------------------------------------------------------------- GZoltar statement names
def parse_statement(s):
    """GZoltar statement -> (path suffix of the .java file, line). Formats seen:
    'org.pkg.Outer$Inner#123'            (Pearson et al. data: class name, '$' = nested class, line)
    'org.pkg$Outer$Inner#method(args):123' (older GZoltar: package$Class#method:line)
    'org/pkg/Outer.java#123'              (path#line)"""
    s = s.strip()
    m = re.search(r'[:#](\d+)\s*$', s)
    if not m:
        return None, None
    line = int(m.group(1))
    head = s[:m.start()]
    if head.endswith('.java'):                                  # path/To/File.java#line
        return head, line
    if '(' in head or ('$' in head and head.split('$', 1)[0].split('.')[-1][:1].islower()):
        # older GZoltar: package$Class[$Inner]#method(...)
        pkg, rest = head.split('$', 1)
        outer = re.split(r'[$#]', rest)[0]
        return pkg.replace('.', '/') + '/' + outer + '.java', line
    cls = head.split('#')[0].split('$')[0]                      # org.pkg.Outer[$Inner] -> org/pkg/Outer.java
    return cls.replace('.', '/') + '.java', line


class Snapshot:
    def __init__(self, project, bug_id):
        with gzip.open(SNAP_DIR / f'{project}_{bug_id}.json.gz', 'rt', encoding='utf-8') as f:
            self.files = json.load(f)['files']
        self.cache = {}

    def find(self, suffix):
        if suffix in self.cache:
            return self.cache[suffix]
        hit = next((p for p in self.files if p.endswith('/' + suffix) or p == suffix), None)
        if hit is None:                                # fall back to the basename
            base = suffix.rsplit('/', 1)[-1]
            cands = [p for p in self.files if p.rsplit('/', 1)[-1] == base]
            hit = cands[0] if len(cands) == 1 else None
        spans = None
        if hit:
            try:
                spans = method_spans(self.files[hit])
            except Exception:
                spans = None
        self.cache[suffix] = (hit, spans)
        return hit, spans

    def method_of(self, suffix, line):
        """(file basename, method name) of the innermost method containing the line, or None."""
        hit, spans = self.find(suffix)
        if not hit or not spans:
            return None
        inside = [s for s in spans if s[0] <= line <= s[1]]
        if not inside:
            return None
        first, last, name = min(inside, key=lambda s: s[1] - s[0])
        return norm_file(hit), name


# ---------------------------------------------------------------- data
truth = defaultdict(set)
with open(GT_ALL) as f:
    for r in csv.DictReader(f):
        if r['method']:
            truth[(r['project'], int(r['bug_id']))].add((norm_file(r['file']), norm_method(r['method'])))
with open(HARD_PATH) as f:
    HARD = [(r['project'], int(r['bug_id'])) for r in csv.DictReader(f)]
TODO = [b for b in HARD if b[0] in COVERED]
print(f'{len(TODO)} of {len(HARD)} hard bugs are in the published GZoltar data projects ({", ".join(sorted(COVERED))})')

done = {}
if RES_PATH.exists():
    with open(RES_PATH) as f:
        done = {(r['project'], int(r['bug_id'])): r for r in csv.DictReader(f)}


def find_file(root, name):
    for dirpath, _, files in os.walk(root):
        if name in files:
            return os.path.join(dirpath, name)
    return None


def write_row(row):
    new = not RES_PATH.exists()
    with open(RES_PATH, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)


shown_format = False
for p, b in TODO:
    if (p, b) in done and done[(p, b)]['status'] == 'ok':
        continue
    row = {'project': p, 'bug_id': b, 'status': 'ok', 'rank': '', 'n_methods': '', 'n_tests': '',
           'n_failed': '', 'unmapped_share': '', 'top5': '', 'error': ''}
    try:
        tgz = SBFL_DIR / f'{p}_{b}_gzoltar-files.tar.gz'
        if not tgz.exists():
            urllib.request.urlretrieve(URL.format(p=p, b=b), tgz)
        work = f'/content/sbfl_tmp/{p}_{b}'
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        with tarfile.open(tgz) as t:
            try:
                t.extractall(work, filter='data')     # safe extraction (Python >= 3.12)
            except TypeError:
                t.extractall(work)
        mpath, spath = find_file(work, 'matrix'), find_file(work, 'spectra')
        if not mpath or not spath:
            raise RuntimeError(f'matrix/spectra not found in archive: {os.listdir(work)}')
        with open(spath, encoding='utf-8', errors='replace') as f:
            stmts = [l.rstrip('\n') for l in f if l.strip()]
        if not shown_format:
            print(f'  example statement names ({p}-{b}): {stmts[:2]}')
            shown_format = True
        # count executions per statement in failing (ef) and passing (ep) tests
        n = len(stmts)
        ef, ep = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
        n_tests = n_failed = 0
        with open(mpath) as f:
            for l in f:
                parts = l.split()
                if not parts:
                    continue
                cov = np.frombuffer(''.join(parts[:-1]).encode(), dtype=np.uint8) == ord('1')
                if cov.size != n:
                    raise RuntimeError(f'matrix row has {cov.size} columns, spectra has {n} statements')
                n_tests += 1
                if parts[-1] == '-':
                    ef += cov
                    n_failed += 1
                else:
                    ep += cov
        if n_failed == 0:
            raise RuntimeError('no failing test in the matrix')
        with np.errstate(divide='ignore', invalid='ignore'):
            score = np.where(ef > 0, ef / np.sqrt(n_failed * (ef + ep)), 0.0)
        # statement -> method, method score = max
        snap = Snapshot(p, b)
        meth_score, unmapped = {}, 0
        for i in np.nonzero(score > 0)[0]:
            suffix, line = parse_statement(stmts[i])
            key = snap.method_of(suffix, line) if suffix else None
            if key is None:
                unmapped += 1
                continue
            meth_score[key] = max(meth_score.get(key, 0.0), float(score[i]))
        ranked = sorted(meth_score.items(), key=lambda kv: -kv[1])
        # rank of the best faulty method; ties = mean rank of the tied group
        best = None
        for key, sc in ranked:
            if key in truth[(p, b)]:
                higher = sum(1 for _, s2 in ranked if s2 > sc + 1e-12)
                tied = sum(1 for _, s2 in ranked if abs(s2 - sc) <= 1e-12)
                r = higher + (tied + 1) / 2
                best = r if best is None else min(best, r)
        row.update(rank=best if best is not None else '', n_methods=len(ranked), n_tests=n_tests,
                   n_failed=n_failed, unmapped_share=round(unmapped / max(1, int((score > 0).sum())), 3),
                   top5=json.dumps([f'{k[0]}.{k[1]}={s:.3f}' for k, s in ranked[:5]]))
        shutil.rmtree(work, ignore_errors=True)
    except Exception as e:
        row['status'], row['error'] = 'error', str(e)[:300]
    write_row(row)
    print(f'{p}-{b}: {row["status"]} rank={row["rank"] or "-"} methods={row["n_methods"]} '
          f'tests={row["n_tests"]} failing={row["n_failed"]} unmapped={row["unmapped_share"]} {row["error"][:120]}')

# ---------------------------------------------------------------- summary vs the LLM configurations
rows = {}
with open(RES_PATH) as f:
    for r in csv.DictReader(f):
        if r['status'] == 'ok':
            rows[(r['project'], int(r['bug_id']))] = float(r['rank']) if r['rank'] else None
bugs = [b for b in TODO if b in rows]
out('# SBFL baseline (Ochiai, method level) from published GZoltar data (Cell 21)')
out(f'Bugs: {len(bugs)} of the {len(TODO)} hard bugs in Chart/Closure/Lang/Math/Time '
    f'({len(TODO) - len(bugs)} failed: see SBFL_ochiai_v2.csv)')
if bugs:
    def summ(ranks):
        n = len(ranks)
        return (sum(1 for r in ranks if r is not None and r <= 1) / n, sum(1 for r in ranks if r is not None and r <= 3) / n,
                sum(1 for r in ranks if r is not None and r <= 5) / n, sum(1 / r for r in ranks if r) / n)
    t1, t3, t5, mrr = summ([rows[b] for b in bugs])
    out('| Config (same bugs) | Top-1 | Top-3 | Top-5 | MRR |')
    out('|---|---|---|---|---|')
    out(f'| SBFL Ochiai | {t1:.1%} | {t3:.1%} | {t5:.1%} | {mrr:.3f} |')
    out('Note: ties are scored with the mean rank of the tied group; Ochiai ranks ALL methods of the project, '
        'the LLM systems return at most 5. Coverage data: Pearson et al., ICSE 2017.')
    out('\nPer bug (rank of the first faulty method; - = not ranked):')
    for b in bugs:
        out(f'- {b[0]}-{b[1]}: {rows[b] if rows[b] is not None else "-"}')
(AN_DIR / 'sbfl_report.md').write_text('\n'.join(LINES), encoding='utf-8')
print(f'\nSaved: {RES_PATH} and {AN_DIR / "sbfl_report.md"}')
