# Replication on 100 new hard bugs (Cell 35): gpt-oss-120b single agent x3 vs team x3
Hard bugs: 100. Configurations found: gpt-oss SA (3 runs), gpt-oss team (3 runs)
Matching rules as in Cells 15/23 (file basename + bare method name; a bug counts when ANY faulty method is found; lists cut at 5). Multi-run configurations: mean over runs; paired tests use the majority outcome.

## A. Main table (100 bugs of the pre-registered sample; mean over runs)
| configuration | runs | Top-1 | Top-3 | Top-5 | MRR | file recall | mean list length |
|---|---|---|---|---|---|---|---|
| gpt-oss SA | 3 | 39.0% | 53.0% | 59.3% | 0.468 | 67.0/100 | 4.20 |
| gpt-oss team / coop | 3 | 43.0% | 59.3% | 64.0% | 0.515 | 72.7/100 | 4.29 |
| gpt-oss team / debate | 3 | 43.0% | 60.0% | 63.0% | 0.513 | 72.7/100 | 3.94 |
(Top-5 differs from Top-3 only when correct methods appear at ranks 4-5, which needs longer lists.)

## B. Paired comparisons (unit = bug; majority outcome over runs; exact McNemar; A-only / B-only)
| A vs B | Top-1 A/B | p | Top-5 A/B | p | MRR A-B | 95% CI Top-1 diff (pts) |
|---|---|---|---|---|---|---|
| gpt-oss team / coop vs gpt-oss SA | 6/3 | 0.508 | 6/3 | 0.508 | +0.047 | [-1.0, +9.0] |
| gpt-oss team / debate vs gpt-oss SA | 11/6 | 0.332 | 5/5 | 1.000 | +0.045 | [-2.0, +10.3] |
| gpt-oss team / debate vs gpt-oss team / coop | 6/4 | 0.754 | 1/4 | 0.375 | -0.001 | [-5.3, +5.0] |

### Per-bug ranks (runs separated by /; - = not in top 5)
| bug | gpt-oss SA | gpt-oss team / coop | gpt-oss team / debate |
|---|---|---|---|
| Cli-34 | -/-/- | -/-/- | -/-/- |
| Closure-41 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-45 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-56 | 1/2/1 | 1/1/1 | 1/1/1 |
| Closure-57 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-60 | -/-/- | -/-/- | -/-/- |
| Closure-61 | 1/-/- | 1/1/1 | 1/1/1 |
| Closure-72 | -/4/- | -/2/4 | -/-/3 |
| Closure-77 | -/-/- | 1/-/- | 1/-/- |
| Closure-80 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-84 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-86 | 1/1/1 | 1/1/1 | 1/2/1 |
| Closure-88 | -/-/- | -/-/- | -/-/- |
| Closure-89 | -/5/- | 2/2/- | -/2/3 |
| Closure-95 | -/5/- | 2/2/3 | 5/4/4 |
| Closure-96 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-100 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-102 | -/-/- | -/-/- | -/-/- |
| Closure-105 | 1/1/1 | 1/1/1 | 1/1/1 |
| Closure-106 | -/-/- | -/-/- | -/-/- |
| Closure-112 | -/-/- | -/-/- | -/-/- |
| Closure-115 | -/-/- | -/-/3 | -/-/- |
| Closure-117 | -/-/- | -/-/- | -/-/- |
| Closure-118 | -/1/- | -/3/- | -/-/1 |
| Closure-128 | -/-/- | -/-/- | -/-/- |
| Closure-129 | -/-/- | -/-/- | -/-/- |
| Closure-135 | 3/-/3 | -/-/4 | -/-/- |
| Closure-137 | 1/1/1 | 2/1/1 | 3/1/1 |
| Closure-138 | -/1/1 | 1/1/2 | 1/1/1 |
| Closure-144 | -/-/- | 2/-/- | 2/-/- |
| Closure-149 | 1/1/1 | 1/1/1 | 1/2/1 |
| Closure-155 | 2/4/1 | 2/2/- | 4/-/- |
| Closure-156 | 1/1/4 | 1/1/1 | 3/1/1 |
| Closure-161 | 1/1/1 | 1/1/1 | 1/1/2 |
| Closure-163 | 1/1/1 | 1/1/1 | 1/2/1 |
| Collections-7 | 2/1/2 | 2/4/2 | 2/4/2 |
| Collections-26 | 1/1/1 | 1/1/1 | 1/1/1 |
| Compress-34 | -/-/- | -/-/- | -/-/- |
| JacksonDatabind-4 | -/-/- | -/-/- | -/-/- |
| JacksonDatabind-7 | 1/-/1 | 1/1/1 | 2/2/2 |
| JacksonDatabind-8 | 1/3/3 | 4/2/3 | 1/2/2 |
| JacksonDatabind-12 | 1/1/1 | 1/1/1 | 1/1/1 |
| JacksonDatabind-15 | 1/3/1 | 1/1/1 | 1/1/1 |
| JacksonDatabind-25 | 5/-/- | -/-/- | -/-/- |
| JacksonDatabind-27 | 3/4/- | 1/1/4 | 1/1/1 |
| JacksonDatabind-28 | 1/1/2 | 1/1/1 | 3/1/1 |
| JacksonDatabind-30 | 1/-/- | -/-/- | -/-/- |
| JacksonDatabind-36 | 2/-/5 | 3/2/4 | -/3/4 |
| JacksonDatabind-37 | -/-/- | -/-/- | -/-/- |
| JacksonDatabind-47 | -/-/- | 1/-/- | 1/-/- |
| JacksonDatabind-49 | -/-/1 | -/-/- | -/-/2 |
| JacksonDatabind-55 | 2/2/2 | 2/3/2 | 2/3/2 |
| JacksonDatabind-57 | -/2/1 | 2/1/3 | 3/1/1 |
| JacksonDatabind-60 | 1/-/- | 2/1/1 | 1/1/1 |
| JacksonDatabind-70 | 1/1/1 | 1/1/1 | 1/1/1 |
| JacksonDatabind-71 | 2/1/1 | 1/1/1 | 2/2/- |
| JacksonDatabind-72 | -/-/- | -/-/- | -/-/- |
| JacksonDatabind-81 | -/-/- | -/-/- | -/-/- |
| JacksonDatabind-91 | 1/1/3 | 1/2/1 | 1/1/- |
| JacksonDatabind-100 | 1/2/2 | 2/2/2 | 3/1/1 |
| JacksonDatabind-101 | 2/1/2 | 2/1/1 | 2/1/1 |
| JacksonDatabind-102 | 4/-/- | -/-/- | -/-/- |
| JacksonDatabind-107 | -/3/2 | -/-/2 | -/-/1 |
| JacksonDatabind-112 | -/-/- | -/-/1 | -/-/1 |
| JacksonXml-1 | 1/1/1 | 1/1/1 | 1/1/1 |
| JacksonXml-2 | -/-/- | 1/-/- | 1/-/- |
| JacksonXml-5 | -/-/- | -/-/1 | 1/1/1 |
| Jsoup-43 | 3/4/2 | 2/1/2 | 2/2/2 |
| Jsoup-49 | 2/2/2 | 3/4/1 | 1/1/1 |
| Jsoup-51 | 2/-/1 | -/-/- | -/-/- |
| Jsoup-52 | 1/1/1 | 1/1/1 | 1/2/2 |
| Jsoup-65 | 1/2/1 | 3/2/3 | 1/1/- |
| Jsoup-74 | 4/4/- | 1/1/- | 1/3/1 |
| JxPath-3 | -/-/- | -/-/- | -/-/- |
| JxPath-9 | 1/2/1 | 1/1/1 | 1/1/1 |
| JxPath-11 | -/-/- | -/-/- | -/-/- |
| JxPath-15 | 2/1/1 | 2/2/2 | 2/2/2 |
| JxPath-18 | 1/1/1 | 1/1/1 | 1/1/1 |
| JxPath-22 | 2/1/1 | 1/1/1 | 2/3/1 |
| Lang-52 | 1/1/1 | 1/1/1 | 1/1/1 |
| Math-30 | 1/2/1 | 1/1/1 | 1/1/1 |
| Math-39 | 1/-/2 | 1/2/2 | 1/1/- |
| Math-42 | 3/1/- | 3/4/3 | 2/2/3 |
| Math-50 | 1/2/1 | 1/1/1 | 1/1/1 |
| Math-64 | 1/-/1 | 2/4/- | 3/2/1 |
| Math-71 | 1/4/- | 3/4/- | 4/2/- |
| Math-74 | -/-/- | -/-/- | -/-/- |
| Math-79 | 5/-/- | -/-/- | -/1/- |
| Math-83 | 3/5/5 | 5/4/- | -/4/- |
| Math-87 | -/-/- | 3/-/3 | -/-/4 |
| Math-95 | 1/1/1 | 1/1/1 | 1/1/1 |
| Math-96 | -/1/5 | 1/1/1 | 2/1/1 |
| Math-106 | 1/1/1 | 1/1/1 | 1/1/1 |
| Mockito-9 | 2/1/2 | 2/-/1 | 2/2/3 |
| Mockito-13 | -/-/- | -/1/- | -/1/- |
| Mockito-15 | -/-/- | -/-/- | -/-/- |
| Mockito-20 | -/-/5 | 1/-/- | 1/-/- |
| Mockito-28 | 5/1/- | 4/4/1 | 3/3/1 |
| Mockito-31 | 1/1/1 | 1/1/1 | 1/1/1 |
| Mockito-32 | -/2/- | -/-/- | -/1/- |

## C. Funnel: where are bugs lost? (number of bugs of 100; mean over runs)
| stage | gpt-oss team | gpt-oss SA |
|---|---|---|
| faulty file read | 72.7 | 67.0 |
| correct method named by any agent | 69.7 |  |
| in hypotheses (top 5) | 64.0 |  |
| MA-coop top 5 (SA: top 5) | 64.0 | 59.3 |
| MA-debate top 5 | 63.0 |  |
| MA-debate top 1 (SA: top 1) | 43.0 | 39.0 |
Note: "named by any agent" can exceed "faulty file read" (methods named from the stack trace; the method-body tool looks up named methods in the whole project).
Agent that FIRST named a correct method (bugs, mean over runs): gpt-oss team: inspector_code 49.0, trace_interpreter 16.7, critic 3.3, verifier 0.3, hypothesis 0.3

## D. Debate and Critic (all debate rounds)
| configuration | rankings changed | Top-1 gains / losses (coop -> debate) | Critic alternatives (new) | correct | correct taken by Verifier | wrong taken by Verifier | objections to a correct top-1: kept | objections to a wrong top-1: dropped |
|---|---|---|---|---|---|---|---|---|
| gpt-oss team (3 runs) | 235/300 | 21 / 21 | 1323 | 38/1323 (3%) | 22/38 (58%) | 404/1285 (31%) | 150/206 (73%) | 203/319 (64%) |

## E. Robustness of the calls (usage logs; includes calls of bugs that failed and were re-run)
| configuration | calls | calls that needed a retry (API error or answer without JSON) | stored answers not parseable as JSON |
|---|---|---|---|
| gpt-oss SA | 608 | 5 | - |
| gpt-oss team | 2596 | 40 | 0 |

## F. Cost at list prices (USD 1.50 / 9.00 per 1M tokens for Gemini, 0.09 / 0.36 for gpt-oss; EUR = 0.95 USD)
| configuration | EUR per run | EUR per bug | by model | by stage (share) | tokens in / out+thinking per bug |
|---|---|---|---|---|---|
| gpt-oss SA | 0.25 | 0.003 | gpt-oss 0.25 | step 2 70%, step 1 30% | 21,210 / 2,067 |
| gpt-oss team | 0.91 | 0.009 | gpt-oss 0.91 | debate 37%, code reading 26%, file choice 17%, verification 10%, hypotheses 10% | 53,526 / 13,252 |

## H. Per project (mean Top-1 over runs) and project clustering
| project | bugs | gpt-oss SA | gpt-oss team / coop | gpt-oss team / debate |
|---|---|---|---|---|
| Closure | 34 | 47.1% | 49.0% | 46.1% |
| JacksonDatabind | 26 | 29.5% | 37.2% | 37.2% |
| Math | 13 | 41.0% | 41.0% | 46.2% |
| Mockito | 7 | 23.8% | 33.3% | 33.3% |
| Jsoup | 6 | 33.3% | 38.9% | 44.4% |
| JxPath | 6 | 50.0% | 50.0% | 38.9% |
| JacksonXml | 3 | 33.3% | 55.6% | 77.8% |
| Collections | 2 | 66.7% | 50.0% | 50.0% |
| Cli | 1 | 0.0% | 0.0% | 0.0% |
| Compress | 1 | 0.0% | 0.0% | 0.0% |
| Lang | 1 | 100.0% | 100.0% | 100.0% |
- gpt-oss team / coop - gpt-oss SA: all bugs +4.0 pts; macro over the 6 projects with >= 5 bugs +4.1 pts; leave-one-project-out +2.7 to +5.1 pts (without Closure +5.1, without JacksonDatabind +2.7); project-cluster bootstrap 95% CI [+0.9, +7.5] pts
- gpt-oss team / debate - gpt-oss SA: all bugs +4.0 pts; macro over the 6 projects with >= 5 bugs +3.6 pts; leave-one-project-out +2.7 to +6.6 pts (without Closure +6.6, without JacksonDatabind +2.7); project-cluster bootstrap 95% CI [-0.7, +10.7] pts

Consistency over runs (Top-5 found in all / none / some runs):
- gpt-oss SA: always 45, never 27, unstable 28
- gpt-oss team / coop: always 54, never 25, unstable 21
- gpt-oss team / debate: always 53, never 24, unstable 23

Saved: /content/drive/MyDrive/thesis/results_L2/analysis/replication_cell35.md
