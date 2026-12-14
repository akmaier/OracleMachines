# X210: mixed-encoding PHP k = 3 is bounded by the class proofs, not the ordering; per-class hole transport saves 0.4–0.8 s and certifies 3 more n = 26 sources (14 vs 11 of 25, +3 −0), but n = 26 / 28 stay at 7.6–9.9 s and n ≥ 30 stays uncertified by every arm

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X210.

## Profile (php_mix k = 3, n = 26, X211's sources; base `c96eb323`)

| step | CPU |
|---|---|
| holes_of | 0.06 s |
| artificial_split | 0.17 s |
| canonical ordering, every hole (X87) | 1.86–1.89 s |
| canonical ordering, per class + transport | 1.37–1.46 s |
| X122 pigeon walk per class | 0.12 s |
| **class proofs (X73.construct 'tree', 6 classes)** | **5.34–5.91 s** |

The 26 holes form **6 classes** (one per encoding used). The class proofs, one CDCL proof per class, dominate. A first profile without the policy's per-class pigeon walk (X122) took 37–38 s for the class proofs; the walk is essential.

## Change (`experiments/claude_x210_multi_transport.py`)

**fast_order_multi:** each hole is transported (X206.transport: pigeon identity + clause matching + exact multiset check) from the first representative it maps onto. If none fits, it is ordered canonically by X87 and becomes a new representative, so each class is ordered canonically once.

**v7jm** = v7jf (v7j + X191's memoizations) with X87.order_hole served from fast_order_multi.

## Result (fresh php_mix k = 3, n = 24–32, 5 seeds each, X75-transformed; 10 s CPU; v8 replay: 0 failures, 0 wrong)

**Results files:** `run.jsonl` (`682c0f3a…`), `run.json` (`9e53551d…`).

| n | ordering, X87 all → per class (mean) | canonical orderings | v7jm | v7jt (X206) | v7jf |
|---|---|---|---|---|---|
| 24 | 1.51 → 1.09 s | 5–6 | 5 (5.3–7.5 s) | 5 (5.6–7.9 s) | 5 (5.7–7.8 s) |
| 26 | 1.91 → 1.45 s | 6 | **4** (9.3–9.9 s) | 1 (9.8 s) | 1 (9.8 s) |
| 28 | 2.25 → 1.61 s | 5–6 | 5 (7.6–9.1 s) | 5 (8.2–9.6 s) | 5 (8.3–9.5 s) |
| 30 | 2.64 → 1.91 s | 6 | 0 | 0 | 0 |
| 32 | 3.13 → 2.30 s | 6 | 0 | 0 | 0 |
| **total** | | | **14** | 11 | 11 |

**v7jm-only vs v7jf:** php_mix_3_26_0, _1, _3. **v7jf-only:** none.

At n = 26 the random encoding mixes happen to produce more costly class proofs than at n = 28, so n = 26 sits at the clock edge and n = 28 below it.

## Reading

* **Per-class transport is exact and saves 0.4–0.8 s,** which moves three n = 26 sources across the clock (+3 −0). They finish at 9.3–9.9 s, still at the edge.
* **The limit is the class proofs:** about 1 s of CDCL per encoding class at n = 26, i.e. 5–6 s for the 5–6 classes that a random mix of six encodings produces. n ≥ 30 is beyond 10 s for every arm.
* **The lever is the class proof itself:** each class is a single-encoding hole, whose explicit family certificate exists (X31 / W42 / W112). That is X208's idea, generalized to one transported family proof per class instead of a CDCL proof.

## Files

* Code: `experiments/claude_x210_multi_transport.py`
* Results: `experiments/results/x210-multi-transport/run.jsonl`, `run.json`
