# === Cell 38: export the data of the extension experiments for GitHub (no model calls, no cost, ~1 min) ===
# Needs only Cell 1. Writes MyDrive/thesis/export/raw_outputs_extension.zip with:
#   data/      extended answer key (812 bugs), gpt-oss hard bugs, the pre-registered 100-bug sample
#   results_L2/ every raw answer, team transcript (MA_states_*), usage log and per-bug table of the runs with
#              gpt-oss-120b, the mixed team, the critic replay, the 100-bug replication and SA-sameFiles,
#              plus the analysis reports (Cells 34, 35, 37)
#   inputs/    the model inputs (failing test, test code, stack trace) of the 100 sampled bugs
# Download the zip from Drive and upload it to the GitHub repository as data/raw_outputs_extension.zip.
import csv, zipfile

EXPORT = BASE / 'export'
EXPORT.mkdir(exist_ok=True)
ZIP = EXPORT / 'raw_outputs_extension.zip'
RUN_TAGS = ('gptoss_', 'mixed_', 'critic_replay_', 'ext_gptoss_', 'same_ext_gptoss_', 'control_gpt_oss')
DATA_FILES = ['ground_truth_all_ext.csv', 'ground_truth_newext.csv', 'hard_bugs_gptoss_ext.csv',
              'hard_bugs_gptoss_ext_sample100.csv']
REPORTS = ['cross_model_cell34.md', 'replication_cell35.md', 'validation_cell37.md']

n = 0
with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in DATA_FILES:
        if (BASE / name).exists():
            z.write(BASE / name, f'data/{name}')
            n += 1
    for p in sorted(OUT_DIR.rglob('*')):
        if p.is_file() and any(t in p.name or t in p.parent.name for t in RUN_TAGS):
            z.write(p, f'results_L2/{p.relative_to(OUT_DIR)}')
            n += 1
    for name in REPORTS:
        p = OUT_DIR / 'analysis' / name
        if p.exists():
            z.write(p, f'results_L2/analysis/{name}')
            n += 1
    with open(BASE / 'hard_bugs_gptoss_ext_sample100.csv') as f:
        for r in csv.DictReader(f):
            p = INPUTS_DIR / f'{r["project"]}_{r["bug_id"]}.json'
            if p.exists():
                z.write(p, f'inputs/{p.name}')
                n += 1
print(f'{n} files -> {ZIP} ({ZIP.stat().st_size / 1e6:.1f} MB)')
print('Download it from Google Drive (MyDrive/thesis/export) and upload it to GitHub as data/raw_outputs_extension.zip')
