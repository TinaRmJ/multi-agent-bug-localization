# Coordinated Multi-Agent Reasoning with LLMs for Automated Bug Localization

Code, data and results of the M.Sc. thesis by **Tina Ramezani**
(M.Sc. Artificial Intelligence, Department of Computer Engineering, Istinye University, Istanbul, 2026;
advisor: Dr. Ali Asghar Pourhaji Kazem).

The thesis asks whether a **team of LLM agents with different roles** (Trace Interpreter, Static Code Inspector,
Hypothesis Formulator, Verifier and an Adversarial Critic that debates with the Verifier) localizes the faulty
**method** of a Java bug better than a **single LLM agent**, on real bugs from [Defects4J](https://github.com/rjust/defects4j).

## Main findings

1. **Solvable without code.** Without seeing *any* source code (only the failing test's name, its code and the stack trace), the
   model localized **81% (Top-5)** of 268 public Defects4J bugs (stable over three runs: 81.0%, 82.1%, 81.3%). For 68% of these the failing test or its stack
   trace names the faulty method (the test gives the answer away); the other 70 bugs (26% of all) were found with
   no such clue, which points to memorization of the public benchmark ([`results/clue_analysis.md`](results/clue_analysis.md)). All main experiments therefore use the
   **51 "hard" bugs** that the model could *not* localize without code.
2. **Team vs. single agent (51 hard bugs, 3 runs each, bug-level paired tests).** The team is slightly better at
   Top-1 (56.9% vs 52.9%; 5 vs 1 discordant bugs, exact McNemar p = 0.22). **No comparison in this study is
   statistically significant**; with 51 bugs the sample cannot detect small differences, which is not the same as
   showing that the methods are equal. Findings 3-6 are therefore *tendencies*, not proven effects.
3. **The small gain appears to come mostly from file selection.** A single agent given *the same files the team
   chose* (SA-sameFiles) performs about like the team (Top-1 56.2% vs 56.9%, 3 vs 1 discordant bugs, p = 0.63) at
   less than half the cost. Caveat: this control is not fully equal-information, because the team's orchestrator can
   also fetch the body of any *named* method from the whole project (e.g. Cli-14, whose faulty file the team never
   read), while SA-sameFiles sees only the chosen files.
4. **Verification and debate show no measurable benefit.** The ranking before verification is as good as after it,
   and the debate changes many rankings with no net effect on accuracy.
5. **Information is lost inside the team.** Some agent named a correct method in ~72% of the bugs, but the final
   answer contained it in only ~64%. In 6 cases the Critic proposed the correct method and was overruled.
6. **Top-5 mostly measures list length.** The prompts allow *up to* 5 methods, but the systems return on average
   about 1.8 (SA), 1.5 (MA-coop) and 2.3 (MA-debate), and no correct method was ever found at rank 4 or 5, so Top-3 =
   Top-5 everywhere. SA-budget (rank voting over 3 SA runs) has the highest Top-5 (74.5%) mainly because merging three
   lists gives a longer list: its Top-5 equals the share of bugs found in at least one of the 3 SA runs (38/51). The
   same count for the team runs is 38 (MA-coop) and 39 (MA-debate), and SA-budget does not improve Top-1 (52.9%).
   Top-1 is the most meaningful metric in this study.

| Configuration (51 hard bugs) | Runs | Top-1 | Top-5 | MRR | Found in >= 1 run | Mean list length | Relative cost |
|---|---|---|---|---|---|---|---|
| Single agent (SA) | 3 | 52.9% | 60.8% | 0.565 | 38/51 | ~1.8 | 1.00 |
| SA-budget (rank vote of 3 SA runs) | 1 | 52.9% | 74.5% | 0.624 | 38/51 | longer (merged) | 3.00 |
| SA-sameFiles (SA reads the team's files) | 3 | 56.2% | 64.1% | 0.598 | 37/51 | | 1.45 |
| Multi-agent, cooperative (MA-coop) | 3 | 56.9% | 62.1% | 0.593 | 38/51 | ~1.5 | 3.35 |
| Multi-agent, with debate (MA-debate) | 3 | 55.6% | 64.1% | 0.592 | 39/51 | ~2.3 | 3.35 |

"Found in >= 1 run" = bugs with a correct method in the top 5 of at least one of the 3 runs (`colab/cell22_robustness.py`).

Relative cost = input tokens + 6 x output/thinking tokens, single agent = 1 (the factor 6 is the Vertex AI list-price
ratio for Gemini 3.5 Flash: USD 9.00 per 1M output tokens, including thinking, vs USD 1.50 per 1M input tokens).
Full statistics are in
[`results/analysis_report.md`](results/analysis_report.md).

![Where bugs are lost](results/figures/fig_funnel.png)
![Accuracy versus cost](results/figures/fig_accuracy_cost.png)

## Contributions

1. **A role-based multi-agent framework for method-level bug localization** (Trace Interpreter, Code Inspector,
   Hypothesis Formulator, Verifier, Adversarial Critic) with a deterministic orchestrator, evaluated as a cooperative
   variant and a debate variant on real Defects4J bugs.
2. **A contamination-aware evaluation.** A no-code control on 268 bugs shows how much of the benchmark the model can
   solve from the test alone; the main comparison uses only the 51 bugs it cannot.
3. **Controls that separate the ingredients of the team**: the same files given to a single agent (SA-sameFiles), the
   ranking before verification (MA-hyp) and before the debate (MA-coop), and a cost-matched ensemble (SA-budget).
4. **An analysis of which ingredients matter**: the tendencies point to file selection (rather than verification or
   debate) as the useful part of the team, show that correct answers are lost inside the team, and show that Top-5
   is limited by short answer lists. Reported with bug-level paired statistics and token costs; none of the
   differences is statistically significant with 51 bugs.

## How it works

The study:

```mermaid
flowchart LR
    A["268 Defects4J bugs<br/>11 Java projects"] --> B["No-code control<br/>test + trace only"]
    B -->|"found in top 5: 217"| X["excluded<br/>(memorized or given away by the test)"]
    B -->|"not found: 51"| H["51 hard bugs"]
    H --> SA["Single agent<br/>3 runs"]
    H --> MA["Multi-agent team<br/>3 runs"]
    SA --> SB["SA-budget<br/>rank vote of the 3 runs"]
    MA --> SF["SA-sameFiles<br/>single agent reads the team's files"]
    SA --> E["Top-1/3/5, MRR, cost<br/>paired tests per bug"]
    SB --> E
    MA --> E
    SF --> E
```

The multi-agent team (one bug):

```mermaid
flowchart TD
    IN["Failing test + test code + stack trace<br/>+ list of all project files"]
    IN --> TI["Trace Interpreter<br/>reads the stack trace<br/>picks up to 3 files"]
    IN --> IF["Code Inspector, file choice<br/>does NOT see the trace<br/>picks up to 3 files"]
    TI --> U["Union of the chosen files (up to 6)"]
    IF --> U
    U --> IC["Code Inspector, code reading<br/>up to 8 suspicious methods"]
    IC --> HF["Hypothesis Formulator<br/>up to 5 ranked hypotheses"]
    TI --> HF
    HF --> V["Verifier<br/>checks each hypothesis against the code"]
    V --> COOP(["MA-coop ranking"])
    V <-->|"up to 2 debate rounds"| C["Adversarial Critic<br/>objections + alternative methods"]
    V -->|"after the debate"| DEB(["MA-debate ranking"])
    T[["Orchestrator tools: method bodies and method lists<br/>from the buggy code snapshot"]] -.-> HF
    T -.-> V
    T -.-> C
```

All agents use the same model and settings. The orchestrator never uses the answer key.

## Setup used

- Model: `gemini-3.5-flash` through Google Cloud Vertex AI (`google-genai` SDK 2.12.1), temperature 1.0,
  JSON output; the same model and settings for every agent and configuration.
- Benchmark: Defects4J (Java 11 version), 268 bugs from 11 projects -> 51 hard bugs after the no-code filter.
- Evaluation at method level: a prediction is correct if the file name and method name match a method changed by
  the developer's fix (answer key built from the Defects4J patches with a Java parser). Metrics: Top-1/3/5, MRR,
  file recall, tokens, latency. Statistics use the bug as the unit (exact McNemar, Wilcoxon, bootstrap 95% CI).
- Experiments ran between 2026-11-10 and 2026-11-25 in Google Colab. Total cost about EUR 85 of Google Cloud credit.
- All results come from one model; they may not transfer to other LLMs.

## Limitations

- **51 hard bugs**: enough to show the direction of effects, too few to detect small differences. "Not significant"
  here means the sample cannot show a small difference, not that the configurations are equal.
- **One model** (gemini-3.5-flash), **one language and benchmark** (Java, Defects4J); results may not transfer.
- **The hard set** was chosen with one no-code run at temperature 1.0. Two repeated runs (`cell20_control_reruns.py`)
  found 14 of the 51 bugs at least once without code. On the 37 bugs unsolved in all three runs, accuracies drop by
  4-9 points; no comparison becomes significant and the Top-1 order is unchanged, but at Top-5 MA-coop falls slightly
  below SA (55.0% vs 55.9%; majority outcome 5/5). Computed by `colab/cell22_robustness.py`. The set is "hard for this
  model", not hard in general.
- **Pilot bugs inside the test set**: the 5 bugs of the multi-agent pilot (Chart-15, Cli-14, Closure-12, Jsoup-2,
  Lang-9) are part of the 51. The pilot was used only to check the code and measure cost; no prompt or code was
  changed after it, and the pilot run itself is not part of any reported result.
- **Proposal vs. study**: the approved proposal also listed Tarantula and other LLMs (GPT-4, LLaMA-3, DeepSeek-Coder);
  without a paid API budget for them or a GPU, only Gemini and Ochiai (27 bugs) were evaluated.
- **Answer key** derived automatically from the developers' patches; method names are matched without overloads.
- **Inputs**: only the first failing test is used; stack traces are cut at 8,000 characters.
- **Reproducibility**: a hosted API model can change over time; temperature 1.0 is handled with 3 runs per configuration,
  and all raw model outputs are published so every analysis can be repeated without model calls.
- **SBFL baseline** (Ochiai) was planned but not run.

## Notes on the data

- **Bug selection**: Lang and Math: the first 20 active bugs whose fix changes a method (Lang-2/18 deprecated, Math-12
  only changes a class declaration). Other projects: the first N active bugs, fixed before any model run (all active
  bugs of the smaller projects - Chart 26, Time 26, Gson 18, Csv 16, JacksonCore 26 - and the first 30 of Cli,
  Compress, Jsoup and 40 of Closure) = 242 bugs; 14 were excluded (12 without any change inside a method, 2 whose
  patch did not match the buggy source) -> 228 + 40 = 268.
- **Inputs of the 40 Lang/Math bugs** were prepared before the Colab cells (they also contain the source files, keys
  `files` / `files_source`); `inputs/` in `data/raw_outputs.zip` holds them as used.
- **`control_results_new_run1.csv`** starts with 228 rows with status `error` ("call_model is not defined": the cell
  was first started before the model client cell). They were re-run; only `ok` rows are used everywhere.
- **File-name normalisation**: Cells 14-19 cut file names at `$` (inner classes), Cells 12, 13 and 20 do not; for
  Gson's `$Gson$Types.java` the cut gives an empty name. An independent re-check of the raw outputs found that this
  did not change any reported result; the code is kept as it was run.
- **Cell 18** uses the Top-1/Top-5 means from Cell 15's report (copied into the cell).

## Repository layout

```
colab/   the Colab cells, in the order they were run (paste each "=== Cell N" block into its own cell)
data/    ground_truth_all.csv (answer key of all 268 bugs: file, method, changed line),
         ground_truth_v2.csv (the 40 Lang/Math pilot bugs only), hard_bugs.csv (the 51 hard bugs),
         raw_outputs.zip (every model answer, the full team transcripts, usage logs and the model inputs)
results/ analysis_report.md (all tables and tests), extra_analyses.md, error_analysis_excerpts.md, figures/
```

| File | What it does |
|---|---|
| `cell01_06_setup_and_baseline.py` | Drive, Defects4J, code snapshots, Gemini client, single-agent baseline on 40 Lang/Math bugs |
| `cell07_10_inspection_answer_key_control.py` | inspect misses, show patches, rebuild the answer key from patches, no-code control |
| `cell11_12_more_bugs_memorization_filter.py` | add 228 bugs from 9 more projects, no-code control on all 268, select the 51 hard bugs |
| `cell13_single_agent.py` | single agent (SA) on the hard bugs (`RUN_ID` hard_run1/2/3) |
| `cell14_multi_agent.py` | the multi-agent framework (`RUN_ID` ma_run, ma_run2, ma_run3) |
| `cell15_analysis_statistics.py` | all configurations, paired statistics, consistency, subgroups, per-bug table |
| `cell16_sa_samefiles.py` | control: single agent given exactly the files the team chose |
| `cell17_error_excerpts.py` | transcript excerpts for the error analysis |
| `cell18_extra_analyses.py` | "named but lost" analysis, funnel and accuracy-vs-cost figures |
| `cell19_clue_analysis_and_export.py` | does the test name / test code / stack trace name the faulty method? + export of raw outputs |
| `cell20_control_reruns.py` | two repeated no-code runs: stability of the hard-bug filter |
| `cell21_ochiai.py` | SBFL Ochiai baseline from the published GZoltar coverage data (27 of the 51 bugs) |
| `cell22_robustness.py` | strict 37-bug set, "found in >= 1 run", rank 4-5 check (reads `results/analysis_report.md`, runs anywhere) |

Run names: team run 1 is stored as `ma_run` (without the 1), runs 2 and 3 as `ma_run2` and `ma_run3`; the
single-agent runs are `hard_run1..3` and the SA-sameFiles runs `same_ma_run1..3` (paired with `ma_run`, `ma_run2`, `ma_run3`).

## How to reproduce

1. Create a Google Cloud project with Vertex AI enabled and put its id in `PROJECT_ID` (Cell 1).
2. In Colab, install the client: `!pip -q install google-genai==2.12.1 javalang scipy pandas matplotlib`.
3. Run Cells 1-4, then the cells in the table above in order. Every model cell is resumable: after a Colab reset,
   run Cell 1 and Cell 4 again and re-run the same cell. All files are written to `MyDrive/thesis` in Google Drive.

Results will not be identical (temperature 1.0, model updates), which is why every configuration was run 3 times.
All analyses (Cells 15, 17, 18, 19) can be repeated **without any model calls** from `data/raw_outputs.zip`:
unzip it into `MyDrive/thesis/` (it contains `results_L2/` and `inputs/`) together with `data/ground_truth_all.csv`
and `data/hard_bugs.csv`. Cell 15's subgroup part also needs the code snapshots (rebuild them with Cells 2, 3 and 11).

## Citation

> T. Ramezani. *Coordinated Multi-Agent Reasoning with Large Language Models for Automated Bug Localization.*
> M.Sc. thesis, Istinye University, Istanbul, 2026.

## License

Code: MIT (see `LICENSE`). Defects4J and the projects it contains keep their own licenses.
