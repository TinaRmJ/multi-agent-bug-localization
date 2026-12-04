# Coordinated Multi-Agent Reasoning with LLMs for Automated Bug Localization

Code, data and results of the M.Sc. thesis by **Tina Ramezani**
(M.Sc. Artificial Intelligence, Department of Computer Engineering, Istinye University, Istanbul, 2026;
advisor: Dr. Ali Asghar Pourhaji Kazem).

The thesis asks whether a **team of LLM agents with different roles** (Trace Interpreter, Static Code Inspector,
Hypothesis Formulator, Verifier and an Adversarial Critic that debates with the Verifier) localizes the faulty
**method** of a Java bug better than a **single LLM agent**, on real bugs from [Defects4J](https://github.com/rjust/defects4j).
The main study uses `gemini-3.5-flash`; all key comparisons were repeated with a second model family,
OpenAI's open-weight `gpt-oss-120b`, including a pre-registered replication on 100 new bugs.

## Main findings

1. **Solvable without code.** Without seeing *any* source code (only the failing test's name, its code and the stack
   trace), Gemini localized **81% (Top-5)** of 268 public Defects4J bugs (stable over three runs: 81.0%, 82.1%, 81.3%);
   gpt-oss-120b localized 62% of the same bugs and 49% of all 812 usable Defects4J bugs. When the test or stack trace
   names the faulty method, both models find it (94% vs 90%); the difference between the models lies in the bugs
   without such a clue (62% vs 23%), which is consistent with memorization of the public benchmark
   ([`results/clue_analysis.md`](results/clue_analysis.md)). All main experiments therefore use **no-code-filtered
   "hard" bugs** that the model could *not* localize without code.
2. **Team vs. single agent - the same small, non-significant tendency everywhere.**
   - Gemini, 51 hard bugs, 3 runs each: team 56.9% vs single agent 52.9% Top-1 (5 vs 1 discordant bugs, exact McNemar p = 0.22).
   - gpt-oss-120b, **100 new hard bugs** (random sample with a fixed seed, drawn before any run, not used in the main
     study), 3 runs each: team 43.0% vs single agent 39.0% Top-1 (6 vs 3, p = 0.51); the team was ahead in every run.
   - **No comparison between a team and its own single agent is statistically significant.** With 51 or 100 bugs the
     exact McNemar test (alpha 0.05, power 80%) can only detect differences of roughly 8-16 points; a 4-point
     difference would need about 400-800 bugs. The results therefore do not show that the configurations are equal;
     the confidence intervals only exclude large advantages of the team.
3. **The small gain appears to be associated with file selection.** A single agent given *the same files the team
   chose* (SA-sameFiles) reaches most of the team's accuracy: Gemini 56.2% vs team 56.9% Top-1; gpt-oss on the 100 new
   bugs 41.7% vs team 43.0% (single agent alone 39.0%), and the same Top-5 as the team (64.0%). Caveat: not a full
   equal-information control, because the team's orchestrator can also fetch the body of any *named* method from the
   whole project.
4. **Verification and debate show no measurable benefit** for either model: the debate changes many rankings
   (up to 235 of 300) with no net effect at Top-1 (e.g. 21 gains, 21 losses). Only 3-9% of the Critic's proposed
   alternatives are correct, also with a Critic from another model family; the Verifier's model decides how the debate
   behaves (Gemini rarely changes its answer, gpt-oss changes it easily).
5. **The model matters far more than the coordination.** All-Gemini team vs all-gpt-oss team on the same 51 bugs:
   55.6% vs 31.4% Top-1 (16 vs 2 discordant bugs, p = 0.001). A mixed team (Gemini as Trace Interpreter and Critic,
   gpt-oss in the other roles) lifted the gpt-oss team clearly but did not beat the Gemini single agent.
6. **Where bugs are lost.** Stage by stage, the team loses bugs mainly between reading the faulty file and naming the
   faulty method (7-9 bugs) and between the final top-5 list and rank 1; hypotheses, verification and debate each
   change the number of bugs with a correct candidate by at most three.
7. **Top-5 partly measures list length.** Gemini returns about 1.5-2.3 methods per answer (Top-3 = Top-5 everywhere),
   gpt-oss about 4. Top-1 is the most meaningful metric in this study.
8. **When to trust the answer.** If at least 5 of 6 independent runs agree on the same top-1 method, it was correct
   75% of the time (16% otherwise) - exploratory, 51 bugs.

| Configuration | Bugs | Runs | Top-1 | Top-5 | MRR |
|---|---|---|---|---|---|
| Gemini single agent (SA) | 51 | 3 | 52.9% | 60.8% | 0.565 |
| Gemini SA-budget (rank vote of 3 SA runs) | 51 | 1 | 52.9% | 74.5% | 0.624 |
| Gemini SA-sameFiles | 51 | 3 | 56.2% | 64.1% | 0.598 |
| Gemini team, cooperative (MA-coop) | 51 | 3 | 56.9% | 62.1% | 0.593 |
| Gemini team, with debate (MA-debate) | 51 | 3 | 55.6% | 64.1% | 0.592 |
| gpt-oss SA / team (coop / debate) | 51 | 1 | 37.3% / 33.3% / 31.4% | 56.9% / 52.9% / 47.1% | 0.445 / 0.410 / 0.386 |
| Mixed team (coop / debate) | 51 | 1 | 45.1% / 47.1% | 62.7% / 68.6% | 0.525 / 0.559 |
| gpt-oss SA, 100 new bugs | 100 | 3 | 39.0% | 59.3% | 0.468 |
| gpt-oss SA-sameFiles, 100 new bugs | 100 | 3 | 41.7% | 64.0% | 0.500 |
| gpt-oss team coop / debate, 100 new bugs | 100 | 3 | 43.0% / 43.0% | 64.0% / 63.0% | 0.515 / 0.513 |

Full statistics: [`results/analysis_report.md`](results/analysis_report.md) (Gemini main study),
[`results/cross_model_cell34.md`](results/cross_model_cell34.md) (other models, mixed team, critic replay),
[`results/replication_cell35.md`](results/replication_cell35.md) (100 new bugs),
[`results/validation_cell37.md`](results/validation_cell37.md) (answer-key check, stage-by-stage recall, re-runs).

![Single agent vs team across models and bug sets](results/figures/fig_replication_top1.png)
![Where bugs are lost, by model](results/figures/fig_funnel_crossmodel.png)
![Accuracy versus cost](results/figures/fig_accuracy_cost_v2.png)

## Contributions

1. **A role-based multi-agent framework for method-level bug localization** (Trace Interpreter, Code Inspector,
   Hypothesis Formulator, Verifier, Adversarial Critic) with a deterministic orchestrator, evaluated as a cooperative
   variant and a debate variant on real Defects4J bugs.
2. **A contamination-aware evaluation.** A no-code control shows how much of the benchmark a model can solve from the
   test alone (two models, up to 812 bugs); comparisons use only no-code-filtered bugs.
3. **Controls that separate the ingredients of the team**: SA-sameFiles, the ranking before verification (MA-hyp) and
   before the debate (MA-coop), a cost-matched ensemble (SA-budget), a Critic from another model family and a mixed
   team.
4. **Replication** with a second model family and on a pre-registered sample of 100 new bugs, with a power/sensitivity
   analysis, bug-level paired statistics, project-level robustness checks and token costs.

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
    P["All 812 usable Defects4J bugs<br/>17 projects"] --> Q["No-code control with gpt-oss<br/>412 hard"]
    Q --> R["Random sample of 100 new hard bugs<br/>(fixed seed, before any run)"]
    R --> E2["gpt-oss: SA x3, team x3,<br/>SA-sameFiles x3"]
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

Within a configuration all agents use the same model and settings (except the mixed team and the critic replay).
The orchestrator never uses the answer key. The Critic sees the code of the ranked methods only.

## Setup used

- Models: `gemini-3.5-flash` through Google Cloud Vertex AI (`google-genai` SDK 2.12.1), temperature 1.0, JSON output;
  `openai/gpt-oss-120b-maas` through the OpenAI-compatible Vertex AI endpoint (temperature 1.0, JSON mode off,
  tolerant parser). Prompts were written once and used unchanged for both models.
- Benchmark: Defects4J (Java 11 version). Main study: 268 bugs from 11 projects -> 51 hard bugs. Extension: all 812
  usable bugs of 17 projects -> 412 hard for gpt-oss -> random sample of 100.
- Evaluation at method level: a prediction is correct if the file name and method name match a method changed by
  the developer's fix (answer key built from the Defects4J patches with a Java parser; it agrees with the official
  Defects4J lists of modified classes for all 812 bugs). Metrics: Top-1/3/5, MRR, file recall, tokens, latency.
  Statistics use the bug as the unit (exact McNemar on majority outcomes, Wilcoxon, bootstrap 95% CI, project-level
  checks). API or format errors are never counted as misses: the bug is run again.
- Experiments ran between 2026-11-10 and 2026-12-04 in Google Colab. Total cost about EUR 118 of Google Cloud
  free-trial credit (list-price estimates in the cells), of which about EUR 19 for the experiments with gpt-oss.

## Limitations

- **Sample size**: 51 and 100 hard bugs can only detect differences of roughly 8-16 points; "not significant" does not
  mean "equal".
- **Two model families**, **one language and benchmark** (Java, Defects4J); the mixed team and the critic replay were
  run once each; prompts were not tuned per model.
- **The hard set** was chosen with one no-code run at temperature 1.0. Two repeated runs found 14 of the 51 bugs at
  least once without code; on the 37 bugs unsolved in all three runs no comparison becomes significant and the Top-1
  order is unchanged (`colab/cell22_robustness.py`). "Hard" means hard for that model.
- **SA-sameFiles** is not a full equal-information control (project-wide method-body tool of the team).
- **Pilot bugs inside the test set**: the 5 bugs of the multi-agent pilot are part of the 51; no prompt or code was
  changed after the pilot, and the pilot run is not part of any reported result.
- **Proposal vs. study**: the proposal listed Tarantula and GPT-4 / LLaMA-3 / DeepSeek-Coder; without a paid API
  budget or a GPU, Gemini, gpt-oss-120b and Ochiai (27 bugs with public coverage data) were evaluated.
- **Answer key**: method names are matched without overloads; the fixed method is taken as the faulty method.
- **Inputs**: only the first failing test is used; stack traces are cut at 8,000 characters.
- **Reproducibility**: hosted API models can change; temperature 1.0 is handled with 3 runs per main configuration,
  and all raw model outputs are published so every analysis can be repeated without model calls.

## Repository layout

```
colab/   the Colab cells, in the order they were run (paste each "=== Cell N" block into its own cell)
data/    ground_truth_all.csv (answer key of the 268 main-study bugs), ground_truth_v2.csv (40 pilot bugs),
         hard_bugs.csv (the 51 hard bugs), raw_outputs.zip (main study: every model answer, team transcripts,
         usage logs and inputs), raw_outputs_extension.zip (extension: 812-bug answer key, gpt-oss hard bugs,
         the 100-bug sample, all runs with gpt-oss / mixed team / critic replay, inputs of the 100 bugs)
results/ analysis reports and figures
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
| `cell19_clue_analysis_and_export.py` | does the test / stack trace name the faulty method? + export of raw outputs |
| `cell20_control_reruns.py` | two repeated no-code runs: stability of the hard-bug filter |
| `cell21_ochiai.py` | SBFL Ochiai baseline from the published GZoltar coverage data (27 of the 51 bugs) |
| `cell22_robustness.py` | strict 37-bug set, "found in >= 1 run", rank 4-5 check, project clustering |
| `cell23_trust_and_critic.py` | agreement between runs as a trust signal; was the Critic heard; hybrid with Ochiai |
| `cell25_critic_replay.py` | debate of team run 1 replayed with a gpt-oss-120b Critic |
| `cell26_other_models_setup.py` | router: `call_model` also reaches Vertex AI MaaS models (gpt-oss-120b) |
| `cell27_control_other_models.py` | no-code control with gpt-oss-120b on the 268 bugs |
| `cell28_sa_other_model.py` / `cell29_team_other_model.py` | Cell 13 / Cell 14 unchanged, with gpt-oss-120b |
| `cell30_mixed_team.py` | mixed team: one model per role |
| `cell31_extend_pool.py` | build all 812 usable Defects4J bugs (same rules as Cell 11) |
| `cell32_control_ext_gptoss.py` | no-code control with gpt-oss on all 812 bugs -> 412 hard bugs |
| `cell33_sample_gptoss.py` | pre-registered random sample of 100 new hard bugs; SA x3 and team x3 (Cell 13/14 code embedded unchanged) |
| `cell34_cross_model_analysis.py` | cross-model analysis (main table, paired tests, funnel, critic, cost, clue split) |
| `cell35_replication_analysis.py` | the same analysis for the 100-bug replication, with project clustering |
| `cell36_samefiles_ext_gptoss.py` | SA-sameFiles with gpt-oss on the 100 new bugs (Cell 16 code embedded unchanged) |
| `cell37_validation_checks.py` | answer key vs Defects4J modified classes; stage-by-stage candidate recall; effect of re-runs |
| `cell38_export_extension.py` | export of the extension data (`data/raw_outputs_extension.zip`) |

Run names: Gemini team run 1 is stored as `ma_run` (without the 1), runs 2 and 3 as `ma_run2`, `ma_run3`; Gemini SA
runs `hard_run1..3`, SA-sameFiles `same_ma_run1..3`; gpt-oss on the 51 bugs `gptoss_sa_run1`, `gptoss_ma_run1`; mixed
team `mixed_ma_run1`; critic replay `critic_replay_gpt_oss_120b`; 100-bug replication `ext_gptoss_sa_run1..3`,
`ext_gptoss_ma_run1..3`, `same_ext_gptoss_run1..3`. (Cell 24, a planned "exactly five answers" variant, was not run.)

## How to reproduce

1. Create a Google Cloud project with Vertex AI enabled and put its id in `PROJECT_ID` (Cell 1). For gpt-oss, enable
   the `openai/gpt-oss-120b-maas` model in Vertex AI Model Garden.
2. In Colab, install the client: `!pip -q install google-genai==2.12.1 openai javalang scipy pandas matplotlib`.
3. Run Cells 1-4 (and Cell 26 for gpt-oss), then the cells in the table above in order. Every model cell is
   resumable: after a Colab reset, run Cell 1, Cell 4 (and Cell 26) again and re-run the same cell.

Results will not be identical (temperature 1.0, model updates), which is why main configurations were run 3 times.
All analyses can be repeated **without any model calls** from `data/raw_outputs.zip` and
`data/raw_outputs_extension.zip`: unzip both into `MyDrive/thesis/` together with the CSV files in `data/`.

## Citation

> T. Ramezani. *Coordinated Multi-Agent Reasoning with Large Language Models for Automated Bug Localization.*
> M.Sc. thesis, Istinye University, Istanbul, 2026.

## License

Code: MIT (see `LICENSE`). Defects4J and the projects it contains keep their own licenses.
