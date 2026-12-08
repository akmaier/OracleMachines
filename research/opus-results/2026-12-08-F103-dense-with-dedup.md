# F103: F98's step on the dense third family

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F102.

* **Base revision:** `b7145dc0`.
* **Replay command (~10 min):** `python3 -m experiments.claude_f103_dense_with_dedup`
* **Code:** [`experiments/claude_f103_dense_with_dedup.py`](../../experiments/claude_f103_dense_with_dedup.py).
* **Output:** [`run.json`](../../experiments/results/claude-f103-dense-with-dedup/run.json).
* **Load.** About 6, with F99's freeze and F94 running.

## Results (verdicts checked by `trial()`)

**F102's 30 UNSAT inputs through F98's route (cap 1,024, 10 s):**

* **Decided: 26 / 30**, the same 26 as F102.
* **Max CPU: 5.92 s, against 8.46 s in F102.** The slowest three:

| input | F102 (F93's route) | F103 (F98's route) |
|---|---:|---:|
| f3d_g8_33 (936 kernels) | 8.46 s | **5.92 s** |
| f3d_g8_31 | 5.42 s | 3.98 s |
| f3d_g8_29 | 4.54 s | 3.53 s |

**The 4 over-cap inputs with cap 4,096 at 60 s: all refuted.**

| input | covers left (F104) | CPU |
|---|---:|---:|
| f3d_g8_7 | 1,728 | 8.52 s |
| f3d_g8_23 | 1,841 | 10.85 s |
| f3d_g8_25 | 2,560 | 13.87 s |
| f3d_g8_13 | 3,456 | 16.39 s |

## Reading

* **Deduplicated assembly gives about 1.4× on this family as well.** The
  worst decided case now has a 4.1 s margin.
* **All 30 dense-family UNSAT inputs are refuted within 16.4 s.**
  * f3d_g8_7 (8.5 s) would fit the 10 s budget with cap 2,048, but with
    only 1.5 s to spare.
  * The other three need 11–16 s, at about 4.8–6 ms per surviving
    cover.
* **The split's cost is now close to linear in the surviving covers**:
  about 5 ms each with F98. A budget of 10 s therefore supports roughly
  1,500 covers after reduction, minus the dispatcher front.
