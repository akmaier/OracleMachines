# W10: held-out test of canonical orientation on renamed weak PHP

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W10.

* **Freeze:** commit `e2465620`, made before any run.
  [`manifest.json`](../../experiments/results/w10-orientation-heldout/manifest.json)
  holds 216 inputs and the route-file hashes.
* **Code:** [`experiments/claude_w10_orientation_heldout.py`](../../experiments/claude_w10_orientation_heldout.py).
* **Output:** [`run.json`](../../experiments/results/w10-orientation-heldout/run.json).
* **Replay:** `python3 -m experiments.claude_w10_orientation_heldout`.

## Setup

**Inputs.** Weak PHP at sizes never used before:

* encodings Sinz, totalizer, bubble and commander;
* k = 2, 3, 4 and n = 12, 24, 48;
* UNSAT and SAT;
* three presentations: original, signed-renamed, and renamed then
  shuffled.

**Arms**, 10 CPU s each:

* **V67:** its dispatch;
* **capacity:** V81's step alone, with no orientation;
* **guarded:** a 2 s V67 slice first, then V94 part 2's canonical test.
  Canonical inputs continue in V67; non-canonical inputs go to V77's
  oriented route.

## Results (0 wrong)

| truth, presentation | n | V67 | capacity alone | **guarded** |
|---|---|---|---|---|
| UNSAT, original | 36 | 24 | **36** | 21 |
| UNSAT, **renamed** | 36 | **0** | **0** | **14** |
| UNSAT, renamed + shuffled | 36 | 0 | 0 | **6** |
| SAT, original | 36 | 23 | — | 19 |
| SAT, renamed | 36 | 18 | — | 19 |
| SAT, renamed + shuffled | 36 | 17 | — | 18 |
| **total** | 216 | 82 | | **97** |

Renamed UNSAT under the guarded arm, by encoding: Sinz 4, totalizer 5,
bubble 5, commander **0**.

## Findings

**Orientation transfers to held-out sizes.**

* W5's family is renamed weak PHP UNSAT, which V67 and capacity alone
  decide 0 of 36 times.
* The guarded route decides 14 of 36, all on Sinz, totalizer and bubble.
* Shuffling after renaming halves that, to 6 of 36. That is W12's
  clause-order effect on hole classes, on top of orientation.

**Commander is not recovered: 0 of 18 renamed.** This matches W15, where the
pigeon-candidate rule misreads commander's implication clauses.

**The guard did not prevent all losses on originals.**

* UNSAT 24 → 21 and SAT 23 → 19.
* 7 of the 9 losses against V67 are commander, all on the oriented
  path. They were judged non-canonical, which W15 explains, and the oriented
  route did not finish. V67 decides them in 3.5–7.7 s.
* The other 2 are Sinz SAT originals on the canonical path. V67 needs
  9.4–9.5 s for them, and the guard's 2 s slice overhead pushes them past
  10 s.

**Capacity alone decides 36 of 36 UNSAT originals, against V67's 24.** This
confirms V93: in the dispatch, V67's capacity step should be V81's routine.
V85 uses it.

## Consequence

* The guarded orientation is a net gain on presentation-changed inputs:
  **97 against 82 of 216**.
* It still needs W15's fix to the candidate rule, both for commander and
  for the losses on originals.
* Together with W13's order-invariant hole classes, it is the most direct
  way to make capacity reasoning independent of presentation.
