# AD2: X253's two drop_pred ordering SAT misses (n = 155 / 160) are recovered in 2.7 / 2.9 s of route CPU at load ≈ 19, against the union's 10 s timeout. X204's direct model needs only the binary and the predecessor clauses, so two regular-expression passes over the bytes replace the full parse. Both models satisfy every clause of the original bytes. The restored-predecessor decoy is declined. The full-reader replay check costs 9.6–9.9 s on its own

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD2.

## Method (`experiments/claude_ad2_dropped_pred_model.py`, base `6746cf89`)

**What X204.direct uses.** It builds the model of an ordering principle with one predecessor clause dropped from two kinds of clause: the longest clauses (the n − 1 predecessor clauses) and the binary clauses (antisymmetry). The roughly n³ ternary transitivity clauses, nearly all of the 74–82 MB, are never used. AC5 showed the union spends 6.5–7.3 s parsing exactly those before the route starts.

**The route ('selective'):**

| stage | what it does |
|---|---|
| read | the bytes, once |
| structure | `re.findall` for binary lines `^-?\d+ -?\d+ 0$`, and for lines of ≥ 300 bytes (the predecessor clauses); everything else is skipped |
| model | X204.direct, unchanged, on long + binary clauses |
| check (separate) | verify_model's reader on the full bytes, then every clause evaluated under the model |

**Controls:**
* the n = 52 ordering (UNSAT);
* a **decoy**: the n = 155 drop_pred source with the dropped predecessor clause restored. That is the full ordering principle, UNSAT, and the route must decline or its model must fail.

**Results file:** `run.json` `05304e1a…`. Host load 18–19 throughout (AD9).

## Result

| input | MB | read | structure | model | **route CPU** | binary / long lines | model | check: parse + evaluate |
|---|---|---|---|---|---|---|---|---|
| ordering__155_drop_pred (SAT) | 73.9 | 0.02 s | 2.56 s | 0.11 s | **2.69 s** | 23,870 / 154 | found, **satisfies all clauses** | 6.34 + 3.30 s |
| ordering__160_drop_pred (SAT) | 81.7 | 0.05 s | 2.74 s | 0.13 s | **2.92 s** | 25,440 / 159 | found, **satisfies all clauses** | 6.39 + 3.51 s |
| ordering__52_renamed (UNSAT) | 2.3 | 0.00 s | 0.08 s | 0.00 s | 0.08 s | 2,652 / 0 | declined (no long lines ≥ 300 B) | 0.14 s |
| decoy_155_restored (UNSAT) | 73.9 | 0.02 s | 2.62 s | 0.02 s | 2.67 s | 23,870 / 155 | **declined** (155 predecessor clauses: no dropped element) | 5.37 s |

**Against the union's path on the same inputs** (AC5, same host load): timeout at 10 s, with 5.9–6.3 s of first parse, and detection firing at 9.3–9.5 s in the shared-parse variant.

## Reading

* **Both SAT misses are recovered** with a model that satisfies every clause of the original bytes, at ≈ 3.5× below the clock. The saving comes entirely from not materialising the transitivity clauses: structure extraction scans the bytes at C speed (≈ 35 ns / byte) instead of building ~4 M Python clause lists (AD7's floor).
* **Soundness does not rest on the selective read.** The model is checked against every clause, and the decoy (full ordering principle) is declined by X204's own rule.
* **Limits:**
  * The ≥ 300-byte line threshold makes the route apply only when the predecessor clauses are long (n − 1 ≥ ~60 literals at these ID widths). Smaller orderings fall back to the union's existing routes, which already decide them.
  * The full replay check (9.6–9.9 s here) is the verifier's cost, not the route's. A model check that streams the bytes instead of materialising all clauses would make it comparable to the route.
* **Integration.** Adding this as a pre-route in front of the ordering gate would turn X253's two drop_pred misses into decisions. A matched panel run on a quiet host is needed to confirm no W6 losses.

## Files

* Code: `experiments/claude_ad2_dropped_pred_model.py`
* Results: `experiments/results/ad2-dropped-pred-model/run.json`
