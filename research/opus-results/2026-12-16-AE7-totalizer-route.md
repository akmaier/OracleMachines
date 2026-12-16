# AE7: X253's wphp__totalizer_3_116 (X75-transformed, a union miss) is certified by AD3's tree proof inside a capacity route. The route takes 7.05 s at load ≈ 21: parse 0.43, holes 1.30, tree recovery 3.60, proof + references 1.72. v4 verifies the certificate on the original bytes in 2.93 s. Route plus in-process verification is 9.98 s: within the 10 s clock at this load, with no margin

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE7.

## Route (`experiments/claude_ae7_totalizer_route.py`, base `18d2751ed`)

**Input.** The source is X75-transformed: every variable permuted, every variable's sign flipped at random, clauses shuffled.

| stage | what it does |
|---|---|
| parse | verify_model.read_dimacs |
| holes | X60.holes_of: 349 pigeons, 116 holes of 349 literals and 2,430 local clauses each |
| trees | the totalizer tree recovered from each hole's signed local clauses (below) |
| proof | AD3's structural proof for hole 0 on its recovered tree and literal order; the other 115 holes are signed references to it |
| check | verifier v4 on the bytes (pigeons, references, the carrier's RUP check against v4's own 'tree' counter, global count) |

**Tree recovery** (each step uses unit-like clause patterns only):
* A register literal x of a subtree occurs in exactly one binary clause (¬x ∨ h) in which h is its parent's first register. Two current roots with the same h are siblings.
* The parent's registers r_t come from the binary clauses (¬a_t ∨ h) / (¬b_t ∨ h), and beyond both children's sizes from the ternary clauses (¬a_i ∨ ¬b_j ∨ h).
* Children are ordered smaller-first (the encoding's xs[:len // 2]), and every node's split is checked to be balanced.
* The in-order leaves give the hole's literal order, under which v4's tree_at_least has the same split.

**References under v4's canon_signed.** v4 numbers auxiliaries by first occurrence and keeps each clause's literal order, so the shuffled source order differs per hole. Each hole's local clauses, and the literals inside each clause, are therefore listed in recovered-tree order. The first two attempts listed (a) the source order and (b) sorted clauses only; v4 rejected both with "bad reference". The fallback of one proof per hole also verified, but took 13–14 s of v4 checking.

**Results file:** `run.json` `e984b7ed…`.

## Result

| stage | CPU (load ≈ 21) |
|---|---|
| parse | 0.43 s |
| holes (X60) | 1.30 s |
| trees (116 / 116 recovered, all balanced) | 3.60 s |
| proof (2,715 lines) + tree-ordered references | 1.72 s |
| **route** | **7.05 s** |
| v4 verification (carrier proof + 115 signed references) | 2.93 s → **ok** |
| route + in-process verification | 9.98 s |

## Reading

* **The miss is certified.** With AD3 / AE1, all of a totalizer wphp's holes need one 2,715-line structural proof plus references. It takes no CDCL class compilation and no stored table.
* **The cost is recognition, not the proof:** tree recovery (3.6 s) and hole recovery (1.3 s) at this load. A quiet host (AD9) and a tree recovery that recovers one hole and matches the others by signature would leave a comfortable margin. Here it fits just inside the clock.
* **Not yet a union route.** Integrating it in front of the family pre-route, with a W6 no-loss check, belongs to a quiet-host panel, as AE6 does for AD2.

## Files

* Code: `experiments/claude_ae7_totalizer_route.py`
* Results: `experiments/results/ae7-totalizer-route/run.json`
