# Validation checks (Cell 37)

## 1. Answer key vs the official Defects4J list of modified classes
Bugs in the answer key: 812; with an official list: 812; no official list: 0
- identical set of modified (top-level) classes: 809/812 (99.6%)
- a file in our key that is NOT in the official list: 3 bugs
    Gson-14: gson/src/main/java/com/google/gson/internal/$Gson$Types.java
    Gson-16: gson/src/main/java/com/google/gson/internal/$Gson$Types.java
    Gson-18: gson/src/main/java/com/google/gson/internal/$Gson$Types.java
- an official class that is NOT in our key: 3 bugs
    Gson-14: com.google.gson.internal.
    Gson-16: com.google.gson.internal.
    Gson-18: com.google.gson.internal.
Note: both lists come from the same developer patch, so this checks our patch parsing and file mapping, not the assumption "fixed method = faulty method". Our key additionally names the METHOD; the official list stops at the class.

## 2. Oracle candidate recall: bugs (mean over runs) that still have a correct method after each stage
Change = difference to the previous stage of the main chain (file -> candidates -> hypotheses -> verification -> debate top 5 -> rank 1). It can be positive: methods can be named from the stack trace without reading the file (project-wide method-body tool), and the debate can add a Critic proposal.

### Gemini, 51 hard bugs (51 bugs; team runs 3, single-agent runs 3)
| stage | team: bugs | team: % of all | team: change vs previous stage | single agent: bugs |
|---|---|---|---|---|
| faulty file among the files read | 41.0 | 80.4% |  | 39.0 |
| correct method named by the Trace Interpreter | 13.0 | 25.5% |  |  |
| correct method among the Inspector's suspicious methods | 31.3 | 61.4% |  |  |
| candidate generation: named by Trace Interpreter OR Inspector | 33.7 | 66.0% | -7.3 |  |
| in the Hypothesis Formulator's top 5 | 33.0 | 64.7% | -0.7 |  |
| in the Verifier's top 5 (MA-coop) | 31.7 | 62.1% | -1.3 |  |
| Critic proposed a correct NEW method (any round) | 5.3 | 10.5% |  |  |
| in the final top 5 after the debate (MA-debate) | 32.7 | 64.1% | +1.0 | 31.0 (SA top 5) |
| rank 1 after the debate | 28.3 | 55.6% | -4.3 | 27.0 |

### gpt-oss, 51 hard bugs (51 bugs; team runs 1, single-agent runs 1)
| stage | team: bugs | team: % of all | team: change vs previous stage | single agent: bugs |
|---|---|---|---|---|
| faulty file among the files read | 36.0 | 70.6% |  | 34.0 |
| correct method named by the Trace Interpreter | 6.0 | 11.8% |  |  |
| correct method among the Inspector's suspicious methods | 26.0 | 51.0% |  |  |
| candidate generation: named by Trace Interpreter OR Inspector | 28.0 | 54.9% | -8.0 |  |
| in the Hypothesis Formulator's top 5 | 27.0 | 52.9% | -1.0 |  |
| in the Verifier's top 5 (MA-coop) | 27.0 | 52.9% | +0.0 |  |
| Critic proposed a correct NEW method (any round) | 14.0 | 27.5% |  |  |
| in the final top 5 after the debate (MA-debate) | 24.0 | 47.1% | -3.0 | 29.0 (SA top 5) |
| rank 1 after the debate | 16.0 | 31.4% | -8.0 | 19.0 |

### mixed team, 51 hard bugs (51 bugs; team runs 1, single-agent runs 0)
| stage | team: bugs | team: % of all | team: change vs previous stage | single agent: bugs |
|---|---|---|---|---|
| faulty file among the files read | 41.0 | 80.4% |  |  |
| correct method named by the Trace Interpreter | 10.0 | 19.6% |  |  |
| correct method among the Inspector's suspicious methods | 29.0 | 56.9% |  |  |
| candidate generation: named by Trace Interpreter OR Inspector | 32.0 | 62.7% | -9.0 |  |
| in the Hypothesis Formulator's top 5 | 30.0 | 58.8% | -2.0 |  |
| in the Verifier's top 5 (MA-coop) | 32.0 | 62.7% | +2.0 |  |
| Critic proposed a correct NEW method (any round) | 15.0 | 29.4% |  |  |
| in the final top 5 after the debate (MA-debate) | 35.0 | 68.6% | +3.0 |  |
| rank 1 after the debate | 24.0 | 47.1% | -11.0 |  |

### gpt-oss, 100 new hard bugs (100 bugs; team runs 3, single-agent runs 3)
| stage | team: bugs | team: % of all | team: change vs previous stage | single agent: bugs |
|---|---|---|---|---|
| faulty file among the files read | 72.7 | 72.7% |  | 67.0 |
| correct method named by the Trace Interpreter | 16.7 | 16.7% |  |  |
| correct method among the Inspector's suspicious methods | 63.0 | 63.0% |  |  |
| candidate generation: named by Trace Interpreter OR Inspector | 65.7 | 65.7% | -7.0 |  |
| in the Hypothesis Formulator's top 5 | 64.0 | 64.0% | -1.7 |  |
| in the Verifier's top 5 (MA-coop) | 64.0 | 64.0% | +0.0 |  |
| Critic proposed a correct NEW method (any round) | 24.3 | 24.3% |  |  |
| in the final top 5 after the debate (MA-debate) | 63.0 | 63.0% | -1.0 | 59.3 (SA top 5) |
| rank 1 after the debate | 43.0 | 43.0% | -20.0 | 39.0 |

## 3. Re-runs after malformed JSON answers (errors are never counted as misses; the bug is run again)
Extra calls = calls in the usage log beyond the calls of the stored final run (failed or interrupted attempts of a bug). Calls that were re-asked INSIDE the model function (answer without JSON) log only their final attempt, so the tokens of those discarded attempts are NOT in the logs; their number is reported separately.
| run | bugs re-run | extra calls | extra input / output tokens | extra EUR | share of run cost | extra model time (s) | calls re-asked inside the call (attempts > 1) |
|---|---|---|---|---|---|---|---|
| gptoss_ma_run1 | 7 | 29 | 270,195 / 29,647 | 0.033 | 6.7% | 117 | 2 |
| mixed_ma_run1 | 3 | 11 | 88,949 / 28,022 | 0.225 | 2.5% | 109 | 16 |
| ext_gptoss_ma_run1 | 4 | 5 | 21,048 / 4,052 | 0.003 | 0.4% | 15 | 12 |
| ext_gptoss_ma_run2 | 4 | 9 | 63,847 / 8,734 | 0.008 | 0.9% | 29 | 14 |
| ext_gptoss_ma_run3 | 3 | 12 | 104,225 / 10,232 | 0.012 | 1.4% | 53 | 14 |
| gptoss_sa_run1 | 1 | 1 | 5,940 / 728 | 0.001 | 0.6% | 3 | 0 |
| ext_gptoss_sa_run1 | 2 | 2 | 9,717 / 1,478 | 0.001 | 0.5% | 6 | 1 |
| ext_gptoss_sa_run2 | 2 | 2 | 11,689 / 2,620 | 0.002 | 0.7% | 10 | 1 |
| ext_gptoss_sa_run3 | 4 | 4 | 25,167 / 4,481 | 0.004 | 1.5% | 18 | 3 |

Comparability: Top-1 of the re-run bugs in that run vs the same bugs in the other runs of the same configuration (a re-run is a fresh sample at temperature 1.0, like any other run).
- gpt-oss team (100 new bugs): 11 re-run bug-runs (11 distinct bugs: Closure-128, Closure-144, Closure-56, Closure-72, Closure-77, JacksonDatabind-12, JacksonDatabind-72, JacksonXml-1, Jsoup-74, Lang-52, Math-30)
    Top-1 of these bugs in the re-run: 7/11 (64%); same bugs in the other runs: 11/22 (50%); all bugs of this configuration: 43%
- gpt-oss SA (100 new bugs): 8 re-run bug-runs (7 distinct bugs: Collections-26, Compress-34, JacksonDatabind-102, Jsoup-49, Math-79, Math-95, Math-96)
    Top-1 of these bugs in the re-run: 3/8 (38%); same bugs in the other runs: 7/16 (44%); all bugs of this configuration: 39%

Saved: /content/drive/MyDrive/thesis/results_L2/analysis/validation_cell37.md
