# AE10 (claim half true): AD8's miter proves AC4's table and adder layers equivalent for every s ≤ 12 with a checked RUP refutation (12 / 12), and distinguishes a deliberately wrong table layer at every s ≥ 2 with a checked pin (11 / 11). The "< 1 s per s" part holds only up to s = 8 (0.75 s including the check). The proofs have exactly 2^{s+1} lines, and solve + check grows to 13.8 s at s = 10 and 285 s at s = 12

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE10.

## Method (`experiments/claude_ae10_layer_miter.py`, base `547b41514`)

**Layers** (AC4.mixed with t = 1, no end clauses):

| layer | clauses |
|---|---|
| table | 2^{s+1}·s, one per (v, e, bit) of x_out = v + 1 + e |
| adder | ripple: XNOR / carry gates, fresh carries |

The two layers share the inputs x_0 (s bits) and c_1. Their outputs are renamed apart.

**Miter:**
* per output bit, d_b ↔ (o_T,b ⊕ o_A,b) (4 clauses);
* the clause (d_1 ∨ … ∨ d_s).

Both layers are functional (AC4), so the miter is UNSAT iff they compute the same function.

**Solving and checking:**
* V89 CDCL decides each miter;
* an UNSAT proof is checked by check_rup on the miter;
* a SAT model's (x_0, c) is a pin, re-checked against both increments.

**Control:** a wrong table layer with one transition v ↦ v + 3 + e for v = 2^s − 1, e = 0. At s = 1 it coincides with the correct one (3 ≡ 1 mod 2).

Run at host load ≈ 19. **Results file:** `run.json` `dadd8926…`.

## Result

| s | miter clauses | equivalent: proof lines | solve | check | total | wrong layer | pin |
|---|---|---|---|---|---|---|---|
| 1 | 13 | UNSAT ✓, 4 | 0.2 ms | 0.3 ms | 0.5 ms | UNSAT (identical at s = 1) | — |
| 2 | 36 | ✓ 8 | 0.6 ms | 0.7 ms | 1.3 ms | SAT ✓ | x = 3, c = 0 |
| 4 | 170 | ✓ 32 | 3.7 ms | 5.0 ms | 8.7 ms | SAT ✓ | x = 15 |
| 6 | 832 | ✓ 128 | 24 ms | 41 ms | 65 ms | SAT ✓ | x = 63 |
| 8 | 4,182 | ✓ 512 | 0.19 s | 0.56 s | **0.75 s** | SAT ✓ | x = 255 |
| 9 | 9,313 | ✓ 1,024 | 0.77 s | 2.40 s | 3.2 s | SAT ✓ | x = 511 |
| 10 | 20,588 | ✓ 2,048 | 3.39 s | 10.41 s | 13.8 s | SAT ✓ | x = 1,023 |
| 11 | 45,175 | ✓ 4,096 | 19.1 s | 45.0 s | 64.1 s | SAT ✓ | x = 2,047 |
| 12 | 98,434 | ✓ 8,192 | 96.5 s | 188.2 s | 284.7 s | SAT ✓ | x = 4,095 |

* **Equivalent, with checked refutations:** 12 / 12.
* **Wrong layer distinguished, with checked pins:** 11 / 11 (s ≥ 2). Every pin is the altered transition (x = 2^s − 1, c = 0).
* **Proofs have exactly 2^{s+1} lines:** one per table row pair. The table layer is itself 2^{s+1}·s clauses, so the proof is linear in the table's size.
* **Time grows faster than the input.** It rises about 4–5× per unit of s while the input doubles, as both CDCL and the RUP check propagate over growing clause lists.

## Reading

* **The miter is a complete, checkable interchangeability test for layers at every s tried.** That is a stronger statement than AC4's per-chain decisions: these layers can be swapped in any chain.
* **The cost claim fails above s = 8,** in this Python solver and checker. A uniform-cost certificate would avoid search: a structural proof that the ripple adder implements each table row, by propagation from (v, e). That is 2^{s+1} RUP lines, each costing O(s) propagation, so it is linear in the table's size. Here CDCL found the right lines but paid for search and for checking against the whole table.

## Files

* Code: `experiments/claude_ae10_layer_miter.py`
* Results: `experiments/results/ae10-layer-miter/run.json`
