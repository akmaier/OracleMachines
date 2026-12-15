# X219: planted 3-CNF stays inside the clock up to n = 1000 (20 / 20 certified by v7k13h at 5.0–5.2 s); probSAT finds every model in ≤ 0.03 s, but the policy reaches it only after v67's 4.5 s slice runs out, and raw CDCL fails from n = 600

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X219.

## Setup (`experiments/claude_x219_planted_large.py`, base `f29f68d0`)

**Instances:** X120.planted at n = 400, 600, 800, 1000, 5 seeds each (`x219:<n>:<i>`).

**Methods:**

* v7k13h (X212's worker): one cold process each, 10 s CPU, models replayed by X207's v8 replay (0 failures);
* outside the policy, raw V89 CDCL and X160's adaptive probSAT, 60 s cap each, every model checked (0 bad models).

**Results files:** `run.jsonl` (`775e4531…`), `run.json` (`b913101b…`).

## Result

| n | v7k13h (route, CPU) | raw CDCL (60 s) | adaptive probSAT (60 s) |
|---|---|---|---|
| 400 | 5 / 5 probsat, 5.04–5.05 s | 4 / 5 (0.12–11.0 s) | 5 / 5, 0.01 s |
| 600 | 5 / 5 probsat, 5.09–5.15 s | 1 / 5 (51.5 s) | 5 / 5, 0.01 s |
| 800 | 5 / 5 probsat, 5.13–5.14 s | 0 / 5 | 5 / 5, 0.01–0.02 s |
| 1000 | 5 / 5 probsat, 5.18–5.21 s | 0 / 5 | 5 / 5, 0.02–0.03 s |

**Stage sequence** (planted_1000_4; the others are the same):

1. every gate declines in ≤ 0.02 s: hall, drop_pred, ordering, sat_shape, transcript;
2. p0 passes, prefilter declines;
3. w8 declines after 0.16 s;
4. **v67 runs out of its 4.51 s slice;**
5. probsat certifies in 0.04 s.

## Reading

* **The family does not leave the clock up to n = 1000.** Local search finds the planted model almost instantly, and the policy's CPU (5.0–5.2 s) is nearly all v67's slice spent before probSAT.
* **CDCL is not the method here:** it fails at n ≥ 800 and mostly at 600.
* **A cheap random-CNF gate already exists** (X125.random_cnf, which puts probSAT after v67 in X1's plan). A short probSAT attempt (say 0.2 s) before v67 on gate-passing sources would certify these at < 0.5 s and move all random-like SAT far from the clock. It is not proposed without its own W6 run, since v67 certifies most of W6.

## Files

* Code: `experiments/claude_x219_planted_large.py`
* Results: `experiments/results/x219-planted-large/run.jsonl`, `run.json`
