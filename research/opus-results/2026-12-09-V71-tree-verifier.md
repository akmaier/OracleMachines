# V71: tree counters in the standalone verifier, and emitting V68 / V70 certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V71.

* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py),
  now 416 lines and still standard library only. `capacity_hall` holes
  accept `"counter": "tree"`: an at-least totalizer over the hole's
  literals, built by the verifier with a balanced split in the given order.
  Its clauses are (¬r_{i+j+1} ∨ a_{i+1} ∨ b_{j+1}) plus the root unit. Any
  assignment with c+1 true literals extends to it, so a refutation proves
  at-most-c whatever the order. A `ref` must also match the counter type.
* **Emitter and tamper suite:** [`experiments/claude_v71_emit_tree.py`](../../experiments/claude_v71_emit_tree.py).
* **Output:** [`run.json`](../../experiments/results/claude-v71-tree-certificates/run.json).
  Certificate files are git-ignored.
* **Reviewer command (about 15 min):** `python3 -m experiments.claude_v71_emit_tree`.

## Results

| source | certificates | in-run check | standalone verified |
|---|---|---|---|
| V68 on V62's frozen panel | 56 | 56 | **56** |
| V70 on V69's and the fresh panel | 72 | 72 | **72** |
| **total** | **128 / 128** UNSAT decisions | 128 | **128** |

* There are **no disagreements** between the in-run checks and the
  standalone verifier.
* 94 of the certificates contain at least one tree-counter hole.
* Verification took 22.4 s in total, at most 3.1 s for one certificate.
* Every UNSAT decision was reproduced, with the per-hole CDCL cap at 30 s
  outside `trial()` as in V64.

## Tamper suite: 121 rejected, 7 accepted (and correctly so)

| mutation | copies | rejected |
|---|---|---|
| switch one proving hole's counter (sequential ↔ tree) | 31 | 31 |
| truncate one refutation | 30 | 30 |
| raise every counted capacity by 1 | 36 | 36 |
| swap the first two literals of one proving hole | 31 | **24** |

**The 7 accepted copies are valid certificates, not forgeries.**

* In the three I inspected, the swapped hole (8–16 literals) keeps the same
  literal set, no other hole references it, and its refutation (47–151
  lines) is still RUP-valid against the counter built in the swapped
  order.
* The claim "at most c of these literals are true" does not depend on
  order. A verifier-built counter in any order has the extension property,
  so accepting them is sound.
* **The mutation does not guarantee an invalid certificate.** It is a
  forgery only when the proof depends on the order, or when another hole
  references the swapped one through its canonical form. That held in 24
  of the 31 copies.
* Replacement for a future suite: swap a hole literal with a literal
  *outside* the hole. That changes the claim itself and must be rejected.

## Verifier coverage

| kind | runs covered |
|---|---|
| rup, xor, counting, hall, lit_counting | V48 (V51) |
| capacity_hall: subsets, per-hole proofs (sequential or tree counter), canonical references | V61, V66 (V64), V68, V70 (V71) |

Emission of V56's run (Hall certificates) is still pending until V56
finishes.
