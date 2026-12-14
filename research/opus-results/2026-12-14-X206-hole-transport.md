# X206: ordering only the first hole canonically and transporting that order to the others certifies 5 more renamed wphp UNSAT sources (69 vs 64 of 96, +5 −0, 0 wrong), up to transformed n = 96, but leaves 17 of the 30 transformed n ≥ 64 UNSAT sources open: the first hole's canonical order and the class proof still cost too much

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X206.

## What blocks the construct route

X46.recover identifies the family by comparing the multiset of sorted absolute variable lists of the input's clauses with the regenerated original's. It recovers sign flips and clause shuffles, but **no variable permutation**: under X75's transform its keys never match, and it declines at recognition.

A permutation-invariant construct route needs the variable map. The canonical-ordering machinery the tree and shape routes use provides it, so this row speeds that up instead.

## Where the transformed routes spend their time (base `5de57ae2`)

| source (X75-transformed) | holes × local clauses | ordering every hole (X87) | class proof (X73.construct 'tree') | classes |
|---|---|---|---|---|
| sinz_2_96 | 96 × 958 | 4.72 s | 4.68 s | 1 |
| commander_2_96 | 96 × 1,106 | 9.28 s | 1.85 s | 1 |

All holes form **one** class, so ordering all of them is redundant. Most of X87's cost is the first hole (commander: 3.6 s, adder: 5.9 s); its `known` set makes later holes cheaper, but not free.

A variant without canonical ordering (hole 0 taken as given, others transported) made the class proof stall for over 10 minutes on sinz_2_96. The representative's canonical order matters for finding the tree-counter proof.

## Change (`experiments/claude_x206_hole_transport.py`)

**fast_order(holes, fam):** X87.order_hole on the first hole only. For every other hole an isomorphism to it is built:

* **pigeon literals:** a literal takes the position of the first hole's literal of the same pigeon (the pigeon clause holding it). Pigeon identity survives any renaming.
* **auxiliaries:** a worklist matches the first hole's clauses with one unmapped literal against the other hole's clauses of the same length containing the mapped literals. Ambiguous clauses are retried only after a round with progress.
* **check:** the mapped clause list must equal the other hole's clause multiset. Otherwise that hole falls back to X87.

The transported holes have the first hole's canon_signed form by construction, so v4's class references apply. The certificate is still checked by verifier v4. On all six transformed n = 96 encodings, all 95 other holes were transported (0 fallbacks). sinz ordering went from 4.72 to 0.52 s.

**v7jt** = v7jf (v7j + X191's memoizations) with X87.order_hole calls on the current hole list served from fast_order.

## Result (v7jt vs v7jf; X199's 72 sources and X191's 24 fresh ones, hashes checked; 10 s CPU; 0 wrong, 0 replay failures)

**Results files:** `run.jsonl` (`e6e855cc…`), `run.json` (`523f8d0d…`).

| cell | n | v7jt | v7jf |
|---|---|---|---|
| plain, n = 48 / 64 / 96, UNSAT and SAT | 36 | 36 | 36 |
| transformed / 48 / UNSAT | 6 | **6** | 5 |
| transformed / 48 / SAT | 6 | 6 | 6 |
| transformed / 64 / UNSAT | 12 | **5** | 3 |
| transformed / 64 / SAT | 12 | 9 | 9 |
| transformed / 96 / UNSAT | 12 | **2** | 0 |
| transformed / 96 / SAT | 12 | 5 | 5 |
| **total** | 96 | **69** | 64 |

**v7jt-only (5, no losses):** sinz_2_96, totalizer_2_96, order_2_64, bubble_2_64 and adder_2_48, all X199-transformed.

## Reading

* **Transport is exact and cheap** (95 / 95 holes, no fallbacks), and it closes part of the renaming gap: +5 −0, including the first transformed n = 96 certificates.
* **The rest of the cost is the first hole's canonical order** (3.6–5.9 s on commander / adder at n = 96) **and the class proof** (1.8–10 s). Removing those needs a cheaper canonical order for one hole, or a class proof that does not depend on it (e.g. the family's explicit hole proof, transported once by the same isomorphism).
* **Proposed for review:** fast_order in the tree / shape routes. It is exact: the certificate is v4-checked and plain sources are unchanged (36 / 36).

## Files

* Code: `experiments/claude_x206_hole_transport.py`
* Results: `experiments/results/x206-hole-transport/run.jsonl`, `run.json`
