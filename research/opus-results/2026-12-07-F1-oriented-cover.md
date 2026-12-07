# F1 — Choosing the cover by oriented admissibility

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after R4.

* **Base revision:** `fdd6b0cf`.
* **Command (97 CPU s, mostly the exhaustive comparator and greedy):**
  `python3 -m experiments.claude_f1_oriented_cover`
* **Code:** [`experiments/claude_f1_oriented_cover.py`](../../experiments/claude_f1_oriented_cover.py).
  The module is separate, so the router files frozen for U1 are untouched.
* **Output:** [`experiments/results/claude-f1-oriented-cover/run.jsonl`](../../experiments/results/claude-f1-oriented-cover/run.jsonl).

## Rule (no SAT call on the choice)

The rule applies to one private group under A2's pinned premise. Each retained
type has a fixed orientation, read from the recovered classes and the anchor.
For each orientation o ∈ {+, −}:

* A required table that keeps an outside port, or an eligible type outside the
  disagreement graph G, imposes nothing.
* A table whose eligible o-types inside G are exactly {t} **forces t to be
  kept**. The forced keeps must be independent in G, and their neighbours are
  deleted.
* A table with no eligible o-type rules out o.
* Tables with two or more eligible o-types inside G are branched over. This is
  the only exponential part, and it is counted.
* The rest of the cover is a minimum vertex cover of the remaining graph,
  found by König, or by brute force on at most 16 vertices otherwise.
* The rule picks the smaller cover over both orientations.

The chosen cover is forced through the certified repair path. Z3 decides the
strong and weak kernels as a check, and a strong model is **lifted through the
router's `lift()`** and checked on every source clause.

## Results

The panel is R4's coupled guards (k = 1, 2, 3, plain and swap) and A4's five
families. Both use SAT and UNSAT seeds, canonical and signed 612383, for 44
inputs.

| panel | inputs | oriented cover decides | lifted model holds | greedy + reverse-delete | oriented cover is minimum |
|---|---:|---|---:|---|---:|
| coupled guards SAT | 12 | **12 SAT** | 12/12 | 4 SAT, **8 undecided** | 12/12 |
| coupled guards UNSAT | 12 | 12 UNSAT | — | 12 UNSAT | 12/12 |
| A4 families SAT | 10 | **10 SAT** | 10/10 | 10 SAT | 6/10 |
| A4 families UNSAT | 10 | 10 UNSAT | — | 10 UNSAT | 6/10 |

* **All 22 SAT sources are decided with checked original models**, and every
  UNSAT source is refuted. No verdict is wrong.
* **The four non-minimum picks are A4's guarded stars** (k = 2 and k = 7). For
  those, the rule chooses the all-leaves cover of size k over the size-1 centre
  cover. A1 and A4 showed this is the only deciding choice there.
* **Selection cost is small.** At most 2 choices are examined per input, and
  selection takes at most 0.079 CPU s, including structure recovery. Every
  table on this panel either forces a keep or is satisfied outside G. Only
  `plain_C6` triggers a branch, with 2 choices.
* **Orientation depends on presentation:** the signed renaming flips which
  sign is "+". The rule is invariant because it tries both orientations.

## Scope and what remains

* The rule needs **one repaired group** and the **pinned premise**.
  * With several groups, the orientations interact through required tables
    that span groups, and the choice becomes a CNF over group orientations.
  * Tables with three or more eligible in-G types per orientation make the
    branching exponential. R4's hardness sketch is "independent set hitting
    every set". This panel never needed that.
* The comparison with the D2 opt-in route through the full dispatcher is left
  to U1, whose run was frozen before this rule existed. Folding F1 into the
  dispatcher is a change of the frozen order and needs a new U1 freeze.
