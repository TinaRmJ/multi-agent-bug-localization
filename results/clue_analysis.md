# Clue analysis for the no-code control (Cell 19, run 2026-11-25)
Bugs with a control answer: 268; found without code (Top-5): 217; Top-1: 181

A faulty method name is "visible" if it occurs in the test method name (>= 4 letters), is called in the test code, or is a frame of the stack trace.

## 1. No-code result by clue (all bugs)
| clue | bugs | found Top-1 | found Top-5 |
|---|---|---|---|
| method in test name | 51 | 46 (90%) | 49 (96%) |
| method in test code | 111 | 95 (86%) | 104 (94%) |
| method in stack trace | 77 | 68 (88%) | 75 (97%) |
| ANY clue | 156 | 131 (84%) | 147 (94%) |
| NO clue | 112 | 50 (45%) | 70 (62%) |
| all bugs | 268 | 181 (68%) | 217 (81%) |

## 2. Bugs found WITHOUT code (Top-5): how many had a clue?
- found without code: 217
- of these, a faulty method name was visible in the test or trace: 147 (68%)
    method in test name: 49
    method in test code: 104
    method in stack trace: 75
- found although NO clue was visible (stronger sign of memorization): 70 (32%); as share of all bugs: 26%

## 3. Per project (bugs / found Top-5 / found with a clue / found with no clue)
| project | bugs | found Top-5 | with clue | no clue |
|---|---|---|---|---|
| Chart | 24 | 22 | 20 | 2 |
| Cli | 29 | 22 | 8 | 14 |
| Closure | 38 | 20 | 5 | 15 |
| Compress | 30 | 26 | 19 | 7 |
| Csv | 15 | 14 | 8 | 6 |
| Gson | 16 | 13 | 11 | 2 |
| JacksonCore | 25 | 21 | 14 | 7 |
| Jsoup | 26 | 21 | 17 | 4 |
| Lang | 20 | 17 | 15 | 2 |
| Math | 20 | 19 | 15 | 4 |
| Time | 25 | 22 | 15 | 7 |

## 4. The 51 hard bugs: a clue was visible in 9 of 51 (test name 2, test code 7, stack trace 2)
Note: the clue check is a simple text match (a lower bound on visible hints: a test can also hint at the class or behaviour without naming the method).
