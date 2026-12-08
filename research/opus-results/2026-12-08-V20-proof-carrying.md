# V20: proof-carrying split for every F114 split refutation

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V20.

* **Base revision:** `a00eacca`.
* **Replay command (~40 min):** `python3 -m experiments.claude_v20_proof_carrying`.
  It rebuilds the per-source files in `sources/` (115 MB, not committed).
* **Code:** [`experiments/claude_v20_proof_carrying.py`](../../experiments/claude_v20_proof_carrying.py).
* **Output:** [`run.json`](../../experiments/results/claude-v20-proof-carrying/run.json),
  [`attempts.jsonl`](../../experiments/results/claude-v20-proof-carrying/attempts.jsonl).

## Setup

* **Sources (221 unique by hash):**
  * every F114 input decided UNSAT by `f16_split`: 218 unique sources;
  * F113's three sources that F114 does not decide: f2_g8_19, f2_g8_20,
    f3d_g8_13. F113's other three are among the 218.
* **Per source:** V18's arm in a fresh process under V2's cold
  `RLIMIT_CPU` = 10 s, counted from process start. The stages are:
  * imports, load, F114 route;
  * orientation lists;
  * proof build (V18's fast engine, with a cover split for leaves UP does
    not refute);
  * watched-literal check.
* **Second arm.** Sources the route does not decide get a proof-only arm,
  without the route.

## Results

| family | sources | certified within 10 s (route + proof + check) |
|---|---:|---:|
| two_group_unsat | 32 | 32 |
| many_groups (g = 2–5) | 47 | 47 |
| six_groups / clean / hit | 13 / 22 / 6 | 13 / 22 / 6 |
| seven / eight / nine / ten groups | 11 / 12 / 10 / 18 | 11 / 12 / 10 / 18 |
| family 2, g = 6 / 7 / 8 | 7 / 4 / 1 | 7 / 4 / 1 |
| family 3, g = 6 / 8 | 2 / 4 | 2 / 4 |
| family 3 dense, g = 6 / 8 | 15 / 14 | 15 / 14 |
| **F114 split refutations** | **218** | **218** |
| F113's three unknowns, route + proof | 3 | 0. The route runs 9.3 s, then the budget fires. |
| F113's three unknowns, **proof only** | 3 | **3** (2.7–2.9 s, 4,080–4,225 lines) |

**Over the 218 certified sources:**
* total CPU 0.73 / 1.86 / 8.43 s (min / median / max);
* proof lines 43 / 896 / 15,754;
* 56 sources needed a cover split for at least one leaf.

**No leaf failed to close** on any source.

## Reading

* **Every split refutation of the seventeenth freeze now carries an
  original-clause RUP proof.** Each is produced and checked within the cold
  10 s deadline, with the route charged and no trusted router code in the
  check. V9's deadline gap (1 of 290 measured) is closed for the 218 split
  decisions.
* **The three F113 sources are certified once the slow split is skipped.**
  V21 does exactly that: it puts the orientation step before the split.
* **Still offline-only:** the other UNSAT steps (R1, the cycle router,
  c3 / r6, joint states). These are V22's task.
