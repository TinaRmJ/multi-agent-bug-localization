# Trust, critic and hybrid analyses (Cell 23, run 2026-12-03)

## A. Agreement between independent runs as a confidence signal (top-1 answers)
Single agent, 3 runs: 3/3 agree 33 bugs -> 22 correct (67%); 2/3 15 -> 4 (27%); 1/3 3 -> 1 (33%)
Team (MA-debate), 3 runs: 3/3 30 -> 21 (70%); 2/3 15 -> 9 (60%); 1/3 6 -> 1 (17%)
Single agent + team, 6 runs: 6/6 23 -> 17 (74%); 5/6 9 -> 7 (78%); 4/6 3 -> 1 (33%); 3/6 13 -> 1 (8%); 2/6 2 -> 1 (50%); 1/6 1 -> 0 (0%)

## B. Was the Critic heard? (all debate rounds of the 3 team runs)
- New alternatives proposed by the Critic: 323; correct: 12 (4%)
- Correct alternatives taken into the revised ranking: 7/12 (58%); made rank 1: 0
- Wrong alternatives taken into the revised ranking: 132/311 (42%); made rank 1: 11
- Critic objected to the current top-1: CORRECT top-1: 79 objections -> kept 74, dropped 5; WRONG top-1: 73 objections -> kept 46, dropped 27

## C. Hybrid: team list (MA-debate) filled up to 5 with Ochiai's top methods (27 bugs, mean over 3 runs)
| list | Top-1 | Top-5 |
|---|---|---|
| sbfl | 29.6% | 40.7% |
| team | 49.4% | 54.3% |
| hybrid | 49.4% | 69.1% |
(Top-1 of the hybrid = team top-1; the gain can only come from the free places 2-5.)
