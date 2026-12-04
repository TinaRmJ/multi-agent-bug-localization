# === Cell 31: EXTEND the bug pool to all of Defects4J (no model calls, no cost; 1-3 hours of Colab time) ===
# Needs Cell 1 and Cell 2 (Java 11 + Defects4J install) in this Colab session.
# Same code and rules as Cell 11 (one checkout per bug; inputs, code snapshot, answer key from the real patch),
# applied to EVERY active bug of EVERY project. The 268 bugs of the main study are skipped and the main
# files (ground_truth_all.csv, hard_bugs.csv) are NOT changed; the extended key is ground_truth_all_ext.csv.
# Resumable: rerun after a Colab stop (finished bugs are skipped). Checkout errors are retried next time.
import subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'javalang'], check=True)

import csv, gzip, json, os, re, shutil, pathlib, time
from collections import defaultdict, Counter
import javalang

D4J = '/content/defects4j'
assert os.path.exists(f'{D4J}/framework/bin/defects4j'), 'Run Cell 2 first (Defects4J install)'
os.environ['PATH'] = f'{D4J}/framework/bin:' + os.environ['PATH']

NEW_DIR = BASE / 'new_bugs'
NEW_DIR.mkdir(exist_ok=True)
NEW_GT = BASE / 'ground_truth_newext.csv'          # all bugs built by Cell 11 or this cell (the old file is kept)

# Extension (2026-12-03): every active bug of every project. Bugs that already have inputs (the 268 of the
# main study) are skipped, so nothing of the main study is changed.
PROJECTS = {p: 10**6 for p in ['Chart', 'Cli', 'Closure', 'Codec', 'Collections', 'Compress', 'Csv', 'Gson',
                                'JacksonCore', 'JacksonDatabind', 'JacksonXml', 'Jsoup', 'JxPath', 'Lang', 'Math',
                                'Mockito', 'Time']}   # ALL active bugs of ALL Defects4J projects
MAX_TRACE_CHARS = 8000   # very long traces are cut (same rule for every bug)


# ---------------------------------------------------------------- helpers
def active_ids(project):
    """Active (non-deprecated) bug ids of a project, sorted."""
    path = f'{D4J}/framework/projects/{project}/active-bugs.csv'
    with open(path) as f:
        return sorted(int(r['bug.id']) for r in csv.DictReader(f))


def export(work, prop):
    return subprocess.run(['defects4j', 'export', '-p', prop, '-w', work],
                          check=True, capture_output=True, text=True).stdout.strip()


def patch_lines(project, bug_id):
    """({file: [(kind, buggy_line)]}, [(file, line, text)]). Patches go FIXED -> BUGGY."""
    path = f'{D4J}/framework/projects/{project}/patches/{bug_id}.src.patch'
    text = open(path, encoding='utf-8', errors='replace').read()
    changes, checks = defaultdict(list), []
    cur, new, in_hunk = None, 0, False
    for line in text.split('\n'):
        if line.startswith('diff '):
            in_hunk = False
            continue
        if line.startswith('+++ '):
            cur = line[4:].split('\t')[0].strip()
            cur = cur[2:] if cur.startswith('b/') else cur
            continue
        if line.startswith('--- '):
            continue
        m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@', line)
        if m:
            new, in_hunk = int(m.group(1)), True
            continue
        if not in_hunk or cur is None:
            continue
        tag = line[:1]
        if tag == '+':
            changes[cur].append(('add', new))
            checks.append((cur, new, line[1:]))
            new += 1
        elif tag == '-':
            changes[cur].append(('del', new))
        elif tag in (' ', ''):
            new += 1
    return changes, checks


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
    """(first_line, last_line, name) of every method/constructor with a body
    (methods of anonymous classes are skipped; their enclosing method counts)."""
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
    return spans


def enclosing(spans, line):
    inside = [s for s in spans if s[0] <= line <= s[1]]
    return max(inside, key=lambda s: s[0])[2] if inside else None


def find_key(files, patch_path):
    if patch_path in files:
        return patch_path
    for k in files:
        if k.endswith(patch_path) or patch_path.endswith(k):
            return k
    return None


def first_trigger(project, bug_id):
    """Name and stack trace of the FIRST trigger (failing) test stored by Defects4J."""
    path = f'{D4J}/framework/projects/{project}/trigger_tests/{bug_id}'
    text = open(path, encoding='utf-8', errors='replace').read()
    blocks = [b for b in re.split(r'(?m)^(?=--- )', text) if b.startswith('--- ')]
    first = blocks[0].rstrip()
    test = first.split('\n', 1)[0][4:].strip()
    return test, first[:MAX_TRACE_CHARS]


def test_method_code(work, test_dir, test):
    """Source code of the failing test method ('' if it is inherited / not found)."""
    cls, _, meth = test.partition('::')
    path = pathlib.Path(work) / test_dir / (cls.split('$')[0].replace('.', '/') + '.java')
    if not path.exists():
        return ''
    src = path.read_text(encoding='utf-8', errors='replace')
    try:
        spans = method_spans(src)
    except Exception:
        return ''
    lines = src.split('\n')
    for s, e, name in spans:
        if name == meth:
            return '\n'.join(lines[s - 1:e])
    return ''


def answer_key(project, bug_id, files):
    """Answer key rows from the real patch, or (None, reason) if the bug must be excluded."""
    changes, checks = patch_lines(project, bug_id)
    for pfile, ln, txt in checks:
        key = find_key(files, pfile)
        lines = files[key].split('\n') if key else []
        if not key or ln > len(lines) or lines[ln - 1].strip() != txt.strip():
            return None, 'patch_mismatch'
    rows, has_method = [], False
    for pfile, items in changes.items():
        key = find_key(files, pfile)
        if key is None:
            return None, 'file_not_found'
        try:
            spans = method_spans(files[key])
        except Exception:
            return None, 'parse_error'
        for kind, ln in items:
            meth = enclosing(spans, ln)
            if meth is None and kind == 'del':
                meth = enclosing(spans, ln - 1)
            has_method = has_method or bool(meth)
            rows.append({'project': project, 'bug_id': bug_id, 'file': key,
                         'method': meth or '', 'changed_line': ln})
    if not has_method:
        return None, 'no_method_change'
    # drop exact duplicates
    uniq = {tuple(r.values()): r for r in rows}
    return list(uniq.values()), ''


def process(project, bug_id):
    meta_path = NEW_DIR / f'{project}_{bug_id}.json'
    if meta_path.exists():
        return json.loads(meta_path.read_text())['status']
    work = f'/content/work/{project}_{bug_id}'
    shutil.rmtree(work, ignore_errors=True)
    meta = {'project': project, 'bug_id': bug_id, 'status': 'ok', 'reason': '', 'gt': []}
    try:
        subprocess.run(['defects4j', 'checkout', '-p', project, '-v', f'{bug_id}b', '-w', work],
                       check=True, capture_output=True, text=True, timeout=1200)
        src_dir, test_dir = export(work, 'dir.src.classes'), export(work, 'dir.src.tests')
        root = pathlib.Path(work)
        files = {str(p.relative_to(root)): p.read_text(encoding='utf-8', errors='replace')
                 for p in sorted((root / src_dir).rglob('*.java'))}
        rows, reason = answer_key(project, bug_id, files)
        if rows is None:
            meta.update(status='excluded', reason=reason)
        else:
            test, trace = first_trigger(project, bug_id)
            code = test_method_code(work, test_dir, test)
            with gzip.open(SNAP_DIR / f'{project}_{bug_id}.json.gz', 'wt', encoding='utf-8') as f:
                json.dump({'project': project, 'bug_id': bug_id, 'src_dir': src_dir, 'files': files}, f)
            with open(INPUTS_DIR / f'{project}_{bug_id}.json', 'w') as f:
                json.dump({'test': test, 'trace': trace, 'test_code': code,
                           'test_code_found': bool(code), 'n_source_files': len(files)}, f)
            meta['gt'] = rows
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        # checkout/export problems are NOT saved, so the bug is retried next time
        err = getattr(e, 'stderr', '') or str(e)
        print(f'  {project}-{bug_id}: checkout ERROR (will retry next run): {str(err)[-200:]}')
        return 'error'
    finally:
        shutil.rmtree(work, ignore_errors=True)
    meta_path.write_text(json.dumps(meta))
    return meta['status']


# ---------------------------------------------------------------- run
INPUTS_DIR.mkdir(exist_ok=True)
def _ids(p):
    try:
        return active_ids(p)
    except FileNotFoundError:
        print(f'  project {p} not in this Defects4J version - skipped')
        return []


ALL_SELECTED = [(p, b) for p, n in PROJECTS.items() for b in _ids(p)[:n]]
EXISTING = {(p, b) for p, b in ALL_SELECTED if (INPUTS_DIR / f'{p}_{b}.json').exists() and not (NEW_DIR / f'{p}_{b}.json').exists()}
todo = [x for x in ALL_SELECTED if x not in EXISTING]       # main-study pilot bugs (Lang/Math) are not rebuilt
print(f'{len(todo)} new bugs selected')
t0 = time.time()
for i, (p, b) in enumerate(todo, 1):
    try:
        st = process(p, b)
    except Exception as e:                       # unexpected problem with one bug: skip it, keep going
        st = f'error ({type(e).__name__}: {str(e)[:80]})'
    if i % 5 == 0 or st != 'ok':
        el = (time.time() - t0) / 60
        print(f'[{i}/{len(todo)}] {p}-{b}: {st}   ({el:.0f} min so far)')

# ---------------------------------------------------------------- summary + combined answer key
status, reasons, gt_rows = Counter(), Counter(), []
for p, b in todo:
    mp = NEW_DIR / f'{p}_{b}.json'
    if not mp.exists():
        status[(p, 'error')] += 1
        continue
    m = json.loads(mp.read_text())
    status[(p, m['status'])] += 1
    if m['status'] == 'excluded':
        reasons[m['reason']] += 1
    gt_rows.extend(m['gt'])
with open(NEW_GT, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['project', 'bug_id', 'file', 'method', 'changed_line'])
    w.writeheader()
    w.writerows(gt_rows)

print(f'\n{"project":<12}{"ok":>5}{"excluded":>10}{"error":>7}')
for p in PROJECTS:
    print(f'{p:<12}{status[(p, "ok")]:>5}{status[(p, "excluded")]:>10}{status[(p, "error")]:>7}')
print(f'{"TOTAL":<12}{sum(v for (p, s), v in status.items() if s == "ok"):>5}'
      f'{sum(v for (p, s), v in status.items() if s == "excluded"):>10}'
      f'{sum(v for (p, s), v in status.items() if s == "error"):>7}')
print('exclusion reasons:', dict(reasons) or 'none')
print(f'saved {len(gt_rows)} answer-key rows to {NEW_GT.name}')


# ---------------------------------------------------------------- extended answer key (main files are NOT touched)
GT_EXT = BASE / 'ground_truth_all_ext.csv'
with open(BASE / 'ground_truth_v2.csv') as f:
    v2 = list(csv.DictReader(f))
rows = [{k: r[k] for k in ('project', 'bug_id', 'file', 'method', 'changed_line')} for r in v2] + gt_rows
with open(GT_EXT, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['project', 'bug_id', 'file', 'method', 'changed_line'])
    w.writeheader()
    w.writerows(rows)
n_bugs = len({(r['project'], int(r['bug_id'])) for r in rows})
print(f'Extended pool: {n_bugs} usable bugs, {len(rows)} answer-key rows -> {GT_EXT.name}')
