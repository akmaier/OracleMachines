# X236: X230's Hall CSP as v7k16's hall SAT route. v7k17h2 (CSP 4 s, then X212's full 5 s probSAT slot) certifies 131 / 144 panel shaped-Hall sources vs v7k16's 110 (19 stable gains, 0 losses), and on W6's 24 gate sources 69 / 72 runs vs 51 (6 sources 3 / 3 vs 0 / 3), 0 wrong, 0 replay failures. The first variant, which cut probSAT to the rest of 5 s, lost 2

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X236.

## Arms (`experiments/claude_x236_hall_csp_route.py`, base `e8e69003`)

Where X212's tight hall gate fires (the gate is unchanged), both arms run X230's CSP first, on the recognized matching, with a 4 s slice seeded by the source hash. A model is checked by verify_model; the route is `hall_csp`. Otherwise X212's adaptive probSAT runs:

| arm | probSAT after the CSP |
|---|---|
| **v7k17h** | the rest of X212's 5 s hall slot, at least 1 s |
| **v7k17h2** (`worker_full`) | X212's full 5 s |

**Why v7k17h2 is safe:** in v7k16, where the gate fires, sources certify only through hall_probsat (95 / 95 certified runs here), so the clock after a failed hall slot is otherwise unused.

**Comparator:** v7k16. 10 s CPU, X207's v8 replay.

**Inputs:**
* **W6:** the 24 sources where X212's gate fires (X226's profile), 3 alternating runs each. Elsewhere the arms run identical code, because the gate is unchanged.
* **Panels:** the six panels' 144 shaped_hall sources, UNSAT and SAT (X195, X202, X211, X215, X225, X228; bytes hash-checked). One paired run, plus two more for every changed verdict.

**Results files:**
* v7k17h: `v7k17h.jsonl` `03b8a862…`, `v7k17h.json` `1339acd1…`
* v7k17h2: `full/run.jsonl` `e910ba00…`, `full/run.json` `9b992282…`

## Result

| | v7k17h | v7k16 | v7k17h2 | v7k16 (paired with v7k17h2) |
|---|---|---|---|---|
| W6 gate sources, certified runs / 72 | 69 | 51 | **69** | 51 |
| panels, certified / 144 | 129 | 112 | **131** | 110 |
| panel gains / losses (first run) | 21 / 2 | | **21 / 0** | |
| panel stable gains / losses (both replays) | 19 / 2 | | **19 / 0** | |
| wrong / replay failures / above 9.5 s | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

**W6:** the 6 sources that change all go from 0 / 3 to 3 / 3 in both arms: sat_200_2_1, sat_400_0.5_0 / 0.5_1, sat_400_1_0 / 1_1 and sat_400_2_0. The other 18 W6 gate sources certify in all runs in both arms, or fail in all.

**Panels:** v7k17h2 ≥ v7k16 on every panel:

| panel | v7k17h2 | v7k16 |
|---|---|---|
| X195 | 21 | 17 |
| X202 | 21 | 19 |
| X211 | 22 | 16 |
| X215 | 24 | 21 |
| X225 | 23 | 19 |
| X228 | 20 | 18 |

The gains are rate-2 sources at every a = 225–350, plus two rate-0.5 sources at a = 300 / 350.

**v7k17h's two losses** were X215 sat_225_2_1 / 2_5. In v7k16, probSAT certifies them after 3.6–4 s of its own; in v7k17h it got only 1 s after the CSP's 4 s. v7k17h2 certifies them through hall_probsat at about 7.7 s.

**Routes in v7k17h2:** hall_csp 126 certified runs, hall_probsat 2.

## Reading

* **v7k17h2 is a clean gain where the hall gate fires:**
  * 19 stable panel gains and 6 W6 sources, with no loss;
  * the CSP takes 0.1–4.5 s and replaces probSAT almost everywhere;
  * probSAT stays as the fallback for the few CSP-hard, probSAT-easy inputs.
* **Not covered by this run:**
  * The 2 / 36 sources that resist the CSP even with 60 s (X230) remain uncertified.
  * a = 325 inputs that the CSP solves only after 10–25 s remain uncertified.
  * The gain was measured on sources the earlier candidates were tuned around, not on fresh inputs. Adopting it into the next consolidated candidate (v7k17 = v7k16 + this route + X226's exact V95 memo) should be followed by an eighth frozen panel.

## Files

* Code: `experiments/claude_x236_hall_csp_route.py`, `experiments/claude_x236_hall_csp_route_full.py` (v7k17h2 entry point)
* Results: `experiments/results/x236-hall-csp-route/` (`v7k17h.jsonl`, `v7k17h.json`, `full/run.jsonl`, `full/run.json`)
