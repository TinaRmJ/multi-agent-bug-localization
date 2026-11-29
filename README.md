# Coordinated Multi-Agent Reasoning with LLMs for Automated Bug Localization

Code, data and results of the M.Sc. thesis by **Tina Ramezani**
(M.Sc. Artificial Intelligence, Department of Computer Engineering, Istinye University, Istanbul, 2026;
advisor: Dr. Ali Asghar Pourhaji Kazem).

The thesis asks whether a **team of LLM agents with different roles** (Trace Interpreter, Static Code Inspector,
Hypothesis Formulator, Verifier and an Adversarial Critic that debates with the Verifier) localizes the faulty
**method** of a Java bug better than a **single LLM agent**, on real bugs from [Defects4J](https://github.com/rjust/defects4j).

## Main findings

1. **Solvable without code.** Without seeing *any* source code (only the failing test and the stack trace), the
   model localized **81% (Top-5)** of 268 public Defects4J bugs (stable over three runs: 81.0%, 82.1%, 81.3%). For 68% of these the failing test or its stack
   trace names the faulty method (the test gives the answer away); the other 70 bugs (26% of all) were found with
   no such clue, which points to memorization of the public benchmark ([`results/clue_analysis.md`](results/clue_analysis.md)). All main experiments therefore use the
   **51 "hard" bugs** that the model could *not* localize without code.
2. **Team vs. single agent (51 hard bugs, 3 runs each, bug-level paired tests).** The team is slightly better at
   Top-1 (56.9% vs 52.9%; 5 vs 1 discordant bugs, exact McNemar p = 0.22). No comparison is statistically
   significant. With 51 bugs this means the sample cannot detect a small difference, not that the methods are equal.
3. **Where the gain comes from.** A single agent that reads *the same files the team chose* (SA-sameFiles) matches
   the team (Top-1 56.2%, Top-5 64.1%) at less than half the cost. The useful part of the team is choosing files from
   two views (with and without the stack trace), not the verification or the debate.
4. **Verification and debate add nothing measurable.** The ranking before verification is as good as after it,
   and the debate changes many rankings but has no net effect on accuracy.
5. **Information is lost inside the team.** Some agent named a correct method in ~72% of the bugs, but the final
   answer contained it in only ~64%. In 6 cases the Critic proposed the correct method and was overruled.
6. **Cheap diversity wins.** Rank voting over 3 independent single-agent runs (SA-budget) reached the best
   Top-5 (74.5%) and MRR (0.624) of all configurations.

| Configuration (51 hard bugs) | Runs | Top-1 | Top-5 | MRR | Relative cost |
|---|---|---|---|---|---|
| Single agent (SA) | 3 | 52.9% | 60.8% | 0.565 | 1.00 |
| SA-budget (rank vote of 3 SA runs) | 1 | 52.9% | 74.5% | 0.624 | 3.00 |
| SA-sameFiles (SA reads the team's files) | 3 | 56.2% | 64.1% | 0.598 | 1.45 |
| Multi-agent, cooperative (MA-coop) | 3 | 56.9% | 62.1% | 0.593 | 3.35 |
| Multi-agent, with debate (MA-debate) | 3 | 55.6% | 64.1% | 0.592 | 3.35 |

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
4. **An analysis of what actually helps**: two-view file selection and independent runs help; verification and debate
   do not, and correct answers are lost inside the team. Reported with bug-level paired statistics and token costs.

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
  found 14 of the 51 bugs at least once without code; on the 37 bugs unsolved in all three runs every accuracy drops
  by 5-8 points but all comparisons and conclusions stay the same. The set is "hard for this model", not hard in general.
- **Answer key** derived automatically from the developers' patches; method names are matched without overloads.
- **Inputs**: only the first failing test is used; stack traces are cut at 8,000 characters.
- **Reproducibility**: a hosted API model can change over time; temperature 1.0 is handled with 3 runs per configuration,
  and all raw model outputs are published so every analysis can be repeated without model calls.
- **SBFL baseline** (Ochiai) was planned but not run.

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
