# Cross-model analysis (Cell 34)
Hard bugs: 51. Configurations found: Gemini SA (3 runs), Gemini team (3 runs), Gemini team run 1 (1 run), gpt-oss SA (1 run), gpt-oss team (1 run), mixed team (1 run), critic replay (gpt-oss critic) (1 run)
Matching rules as in Cells 15/23 (file basename + bare method name; a bug counts when ANY faulty method is found; lists cut at 5). Multi-run configurations: mean over runs; paired tests use the majority outcome.

## A. Main table (51 hard bugs; mean over runs)
| configuration | runs | Top-1 | Top-3 | Top-5 | MRR | file recall | mean list length |
|---|---|---|---|---|---|---|---|
| Gemini SA | 3 | 52.9% | 60.8% | 60.8% | 0.565 | 39.0/51 | 1.75 |
| Gemini team / coop | 3 | 56.9% | 62.1% | 62.1% | 0.594 | 41.0/51 | 1.50 |
| Gemini team / debate | 3 | 55.6% | 64.1% | 64.1% | 0.593 | 41.0/51 | 2.25 |
| Gemini team run 1 / coop | 1 | 56.9% | 58.8% | 58.8% | 0.578 | 42.0/51 | 1.59 |
| Gemini team run 1 / debate | 1 | 56.9% | 60.8% | 60.8% | 0.585 | 42.0/51 | 2.25 |
| gpt-oss SA | 1 | 37.3% | 51.0% | 56.9% | 0.445 | 34.0/51 | 3.86 |
| gpt-oss team / coop | 1 | 33.3% | 51.0% | 52.9% | 0.410 | 36.0/51 | 4.16 |
| gpt-oss team / debate | 1 | 31.4% | 47.1% | 47.1% | 0.386 | 36.0/51 | 3.71 |
| mixed team / coop | 1 | 45.1% | 58.8% | 62.7% | 0.525 | 41.0/51 | 4.12 |
| mixed team / debate | 1 | 47.1% | 64.7% | 68.6% | 0.559 | 41.0/51 | 3.47 |
| critic replay (gpt-oss critic) / debate | 1 | 54.9% | 62.7% | 62.7% | 0.588 | 42.0/51 | 2.04 |
(Top-5 differs from Top-3 only when correct methods appear at ranks 4-5, which needs longer lists.)

## B. Paired comparisons (unit = bug; majority outcome over runs; exact McNemar; A-only / B-only)
| A vs B | Top-1 A/B | p | Top-5 A/B | p | MRR A-B | 95% CI Top-1 diff (pts) |
|---|---|---|---|---|---|---|
| gpt-oss team / coop vs gpt-oss SA | 3/5 | 0.727 | 5/7 | 0.774 | -0.035 | [-13.7, +5.9] |
| gpt-oss team / debate vs gpt-oss SA | 4/7 | 0.549 | 3/8 | 0.227 | -0.059 | [-17.6, +5.9] |
| mixed team / coop vs gpt-oss team / coop | 10/4 | 0.180 | 7/2 | 0.180 | +0.115 | [-2.0, +25.5] |
| mixed team / debate vs gpt-oss team / debate | 11/3 | 0.057 | 12/1 | 0.003 | +0.173 | [+2.0, +29.4] |
| mixed team / debate vs gpt-oss SA | 10/5 | 0.302 | 11/5 | 0.210 | +0.114 | [-3.9, +23.5] |
| mixed team / debate vs Gemini SA | 6/8 | 0.791 | 8/4 | 0.388 | -0.007 | [-19.6, +7.8] |
| mixed team / debate vs Gemini team / debate | 3/9 | 0.146 | 5/4 | 1.000 | -0.034 | [-20.3, +2.6] |
| gpt-oss SA vs Gemini SA | 6/13 | 0.167 | 8/10 | 0.815 | -0.120 | [-31.4, +0.0] |
| gpt-oss team / debate vs Gemini team / debate | 2/16 | 0.001 | 4/14 | 0.031 | -0.207 | [-37.9, -11.1] |
| critic replay (gpt-oss critic) / debate vs Gemini team run 1 / debate | 0/1 | 1.000 | 2/1 | 1.000 | +0.003 | [-5.9, +0.0] |
(Single-run configurations: one run each, so these tests are indicative only.)

### Per-bug ranks (runs separated by /; - = not in top 5)
| bug | Gemini SA | Gemini team / debate | gpt-oss SA | gpt-oss team / coop | gpt-oss team / debate | mixed team / coop | mixed team / debate |
|---|---|---|---|---|---|---|---|
| Chart-15 | 2/-/2 | -/2/- | 4 | 1 | 2 | 1 | 1 |
| Chart-26 | -/1/- | -/-/- | - | - | - | - | - |
| Cli-2 | 2/-/3 | 3/-/3 | 2 | 2 | 2 | 2 | 2 |
| Cli-9 | 1/1/1 | 1/2/1 | - | - | - | 1 | 1 |
| Cli-13 | 1/-/- | -/3/2 | 3 | - | - | 3 | 3 |
| Cli-14 | -/-/- | 1/1/1 | 4 | 1 | 1 | 1 | 1 |
| Cli-15 | 1/1/1 | 1/1/1 | - | - | - | 1 | 1 |
| Cli-16 | -/-/- | -/-/- | - | - | - | - | - |
| Cli-27 | 1/-/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Closure-1 | -/-/- | -/-/- | - | - | - | - | - |
| Closure-4 | 1/1/1 | 1/1/1 | - | - | - | 1 | 3 |
| Closure-5 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Closure-7 | 1/1/1 | 1/1/- | 1 | 1 | 1 | 1 | 1 |
| Closure-9 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Closure-10 | -/-/- | 1/1/1 | 1 | - | 1 | 1 | 1 |
| Closure-12 | -/1/1 | 1/1/1 | - | - | - | - | - |
| Closure-13 | -/-/- | -/-/- | - | - | - | - | - |
| Closure-18 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 2 | 1 |
| Closure-23 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Closure-24 | 1/1/1 | 1/1/1 | 3 | 3 | 1 | 2 | 2 |
| Closure-26 | 3/2/2 | -/2/2 | 1 | 2 | 1 | 1 | 3 |
| Closure-31 | 1/1/1 | 1/1/1 | - | - | - | 1 | 1 |
| Closure-33 | -/-/- | -/-/- | - | - | - | - | - |
| Closure-35 | -/-/- | -/-/- | - | - | - | - | - |
| Closure-36 | -/-/- | -/-/- | - | - | - | - | - |
| Closure-38 | 1/-/1 | 1/1/- | - | - | - | 1 | 1 |
| Closure-39 | 1/-/1 | -/-/1 | 2 | - | - | - | - |
| Compress-1 | 1/1/1 | 1/1/1 | 1 | 1 | - | - | - |
| Compress-3 | 1/-/- | -/-/1 | 2 | 3 | 1 | 1 | 1 |
| Compress-4 | 2/2/- | -/2/- | 1 | - | - | - | 1 |
| Compress-25 | 2/1/2 | 1/3/1 | 1 | - | - | - | 2 |
| Csv-15 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Gson-2 | 1/1/1 | 1/1/1 | - | 2 | 3 | 1 | 1 |
| Gson-3 | 1/1/1 | 1/1/1 | 1 | 1 | 2 | 1 | 1 |
| Gson-18 | -/1/- | 1/-/3 | - | - | - | - | - |
| JacksonCore-1 | -/-/3 | -/-/- | 5 | - | 3 | - | - |
| JacksonCore-7 | -/-/1 | 1/1/- | - | 3 | 1 | 1 | 1 |
| JacksonCore-10 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| JacksonCore-11 | 1/1/1 | 2/1/1 | - | - | - | - | 2 |
| Jsoup-2 | 1/1/1 | 1/1/1 | 1 | 1 | 1 | 1 | 1 |
| Jsoup-4 | -/-/- | -/-/- | - | 2 | 2 | 2 | 2 |
| Jsoup-12 | 1/1/1 | 1/1/1 | - | 4 | - | 4 | 2 |
| Jsoup-15 | 1/1/1 | -/1/1 | - | - | - | - | - |
| Jsoup-23 | 1/1/1 | 1/1/1 | 1 | 1 | 2 | 2 | 1 |
| Lang-8 | 1/1/1 | 1/1/1 | 2 | 1 | 2 | 1 | 1 |
| Lang-9 | -/-/- | -/-/- | - | - | - | - | 4 |
| Lang-10 | -/-/- | -/-/- | - | 3 | - | - | - |
| Math-20 | 1/1/1 | 1/1/1 | 1 | 1 | - | 1 | 1 |
| Time-3 | -/-/- | -/2/- | 1 | 3 | - | 5 | - |
| Time-22 | -/-/- | 1/1/- | 1 | 1 | 1 | 2 | 4 |
| Time-27 | -/1/- | -/-/- | 3 | - | - | - | - |

## C. Funnel: where are bugs lost? (number of bugs of 51; mean over runs)
| stage | Gemini team | gpt-oss team | mixed team | Gemini SA | gpt-oss SA |
|---|---|---|---|---|---|
| faulty file read | 41.0 | 36.0 | 41.0 | 39.0 | 34.0 |
| correct method named by any agent | 36.7 | 31.0 | 36.0 |  |  |
| in hypotheses (top 5) | 33.0 | 27.0 | 30.0 |  |  |
| MA-coop top 5 (SA: top 5) | 31.7 | 27.0 | 32.0 | 31.0 | 29.0 |
| MA-debate top 5 | 32.7 | 24.0 | 35.0 |  |  |
| MA-debate top 1 (SA: top 1) | 28.3 | 16.0 | 24.0 | 27.0 | 19.0 |
Note: "named by any agent" can exceed "faulty file read" (methods named from the stack trace; the method-body tool looks up named methods in the whole project).
Agent that FIRST named a correct method (bugs, mean over runs): Gemini team: inspector_code 20.7, trace_interpreter 13.0, critic 2.7, hypothesis 0.3; gpt-oss team: inspector_code 22.0, trace_interpreter 6.0, critic 3.0; mixed team: inspector_code 22.0, trace_interpreter 10.0, critic 4.0

## D. Debate and Critic (all debate rounds)
| configuration | rankings changed | Top-1 gains / losses (coop -> debate) | Critic alternatives (new) | correct | correct taken by Verifier | wrong taken by Verifier | objections to a correct top-1: kept | objections to a wrong top-1: dropped |
|---|---|---|---|---|---|---|---|---|
| Gemini team (3 runs) | 77/153 | 1 / 3 | 323 | 12/323 (4%) | 7/12 (58%) | 132/311 (42%) | 74/79 (94%) | 27/73 (37%) |
| gpt-oss team (1 run) | 43/51 | 5 / 6 | 222 | 8/222 (4%) | 4/8 (50%) | 95/214 (44%) | 22/30 (73%) | 42/60 (70%) |
| mixed team (1 run) | 46/51 | 3 / 2 | 89 | 8/89 (9%) | 7/8 (88%) | 49/81 (60%) | 11/17 (65%) | 26/32 (81%) |
| critic replay (gpt-oss critic) (1 run) | 17/51 | 0 / 1 | 196 | 7/196 (4%) | 4/7 (57%) | 30/189 (16%) | 35/36 (97%) | 6/29 (21%) |
(Critic replay: Gemini team run 1 state, gpt-oss Critic, Gemini Verifier. Mixed team: Gemini Critic, gpt-oss Verifier.)

## E. Robustness of the calls (usage logs; includes calls of bugs that failed and were re-run)
| configuration | calls | calls that needed a retry (API error or answer without JSON) | stored answers not parseable as JSON |
|---|---|---|---|
| Gemini SA | 306 | 12 | - |
| Gemini team | 1225 | 37 | 0 |
| gpt-oss SA | 103 | 0 | - |
| gpt-oss team | 472 | 2 | 0 |
| mixed team | 460 | 16 | 0 |
| critic replay (gpt-oss critic) | 136 | 12 | 0 |
(Gemini calls have no attempt counter in their usage log, so their retries show as 0.)

## F. Cost at list prices (USD 1.50 / 9.00 per 1M tokens for Gemini, 0.09 / 0.36 for gpt-oss; EUR = 0.95 USD)
| configuration | EUR per run | EUR per bug | by model | by stage (share) | tokens in / out+thinking per bug |
|---|---|---|---|---|---|
| Gemini SA | 5.15 | 0.101 | gemini 5.15 | step 2 75%, step 1 25% | 24,823 / 7,666 |
| Gemini team | 17.23 | 0.338 | gemini 17.23 | debate 33%, code reading 29%, file choice 15%, verification 12%, hypotheses 10% | 52,287 / 30,804 |
| gpt-oss SA | 0.14 | 0.003 | gpt-oss 0.14 | step 2 79%, step 1 21% | 22,527 / 2,206 |
| gpt-oss team | 0.49 | 0.010 | gpt-oss 0.49 | debate 36%, code reading 31%, file choice 14%, verification 10%, hypotheses 9% | 57,345 / 13,942 |
| mixed team | 9.11 | 0.179 | gemini 8.76, gpt-oss 0.34 | debate 75%, file choice 23%, code reading 2%, verification 1%, hypotheses 1% | 59,645 / 26,000 |
| critic replay (gpt-oss critic) | 4.49 | 0.088 | gpt-oss 0.05, gemini 4.45 | debate 100% | 8,513 / 11,155 |

## G. No-code control: bugs found with and without a visible clue (all bugs answered by both models)
267 bugs answered by both models.
| group | bugs | gemini-3.5-flash Top-5 | gpt-oss-120b Top-5 |
|---|---|---|---|
| clue visible | 155 | 146 (94%) | 139 (90%) |
| no clue | 112 | 70 (62%) | 26 (23%) |
Found by Gemini but NOT by gpt-oss: 10 with a clue, 46 without a clue. Found by gpt-oss but not Gemini: 5.

Saved: /content/drive/MyDrive/thesis/results_L2/analysis/cross_model_cell34.md
