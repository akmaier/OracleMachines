# X50: paired rerun of X44's cheap-decline losses

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X50 (after X44 / W74 / X33).

## Design

* **Sources.** The 23 that X44 lost although X1 w6order had certified them and X44's construct step had *declined*. That decline took under 0.1 s on 12 sources and 0.11–1.49 s on the other 11.
* **Arms.** The unchanged frozen workers: X1 w6order (`X1.one`) and X44 (`X44.one`). Each is cold with RLIMIT_CPU = 10 s.
* **Repeats.** 5 per arm, interleaved (the arm order alternates by repeat), 3 sources in parallel.
* **Command:** `python3 -m experiments.claude_x50_paired_rerun W6DIR`

## Result

| outcome over 5 + 5 runs | sources | X1 certified | X44 certified |
|---|---|---|---|
| **neither arm certifies** | **17** | 0 | 0 |
| both always | 1 (w8_sample, about 2.4 s) | 5 / 5 | 5 / 5 |
| both partly (edge, 9.8–9.95 s) | 2 | 4 / 5, 3 / 5 | 4 / 5, 3 / 5 |
| **X1 better** | **3** | 5 / 5, 5 / 5, 1 / 5 | 0 / 5 each |

* **Totals:** X1 23 / 115 runs, X44 12 / 115. Per source, X1 is better on 3, X44 on 0, and 20 are ties. The exact sign test gives p = 0.25.
* **The 17 never-certified sources.** X1's single original success on each was a favourable-load edge case; X1 runs at 9–10 s. Under this rerun's load (3 parallel jobs, 2 processes each), neither policy certifies them. They are **not policy losses**.
* **The 3 X1-better sources are genuine decline-cost losses.**
  * They are 02535, 02799 (late_cdcl) and 02776 (v67_sample).
  * X1 certifies them at 8.7–9.95 s. X44's construct step spends 0.25–0.74 s declining two of them (0.05 s on 02776), which pushes CDCL past the clock.
* **The 3 sources where both arms certify** were also lost in X44's full run only through load, not policy.

## Consequence for X44

* **Of X44's 67 losses, 44 are slice timeouts and 3 more are confirmed decline costs. That makes 47 attributable to the construct step.**
* The other 20 are load-band artefacts. Most of them (17) also fail for X1 under equal load.
* X44's paired net effect is therefore about 21 − 47 = **−26**, not −46.
* **The gains and losses come from different places.**
  * X44's 21 gains are all weak-PHP sources that X1 never certifies.
  * Its 47 policy losses come from recognition cost, and from the decline CPU on sources that X1 only just certifies, at 9.6–9.95 s.
  * X47's linear pre-filter (decline in milliseconds) plus a later, short construct slice addresses both.

## Files

* Code: `experiments/claude_x50_paired_rerun.py`
* Result: `experiments/results/x50-paired-rerun/run.json`
