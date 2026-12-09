# W30: presentation fixes combined on the held-out weak-PHP panel

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W30.

* **Code:** [`experiments/claude_w30_combined_fixes.py`](../../experiments/claude_w30_combined_fixes.py).
* **Output:** [`run.json`](../../experiments/results/w30-combined-fixes/run.json).
* **Replay:** `python3 -m experiments.claude_w30_combined_fixes`.

## Setup

**Inputs:** W10's 216 frozen held-out inputs. These are weak PHP under Sinz,
totalizer, bubble and commander, k = 2–4, n = 12 / 24 / 48, UNSAT and SAT,
in three presentations: original, renamed, and renamed then shuffled. They
contain most of W24's open held-out sources.

**Arms**, 10 CPU s each:

| arm | what it does |
|---|---|
| v67 | V67's dispatch |
| orient | W10's guarded orientation with W25's **length-3** candidate rule |
| classes | V67 with W26's guarded W13 refinement active in every capacity attempt |
| both | orient + classes |

## Results (0 wrong)

| truth, presentation | n | V67 | orient | classes | **both** |
|---|---|---|---|---|---|
| UNSAT, original | 36 | 25 | 24 | 25 | 24 |
| **UNSAT, renamed** | 36 | 0 | 21 | 0 | **21** |
| **UNSAT, renamed + shuffled** | 36 | 0 | 8 | 0 | **12** |
| SAT, original | 36 | 23 | 21 | 23 | 22 |
| SAT, renamed | 36 | 18 | 19 | 17 | 19 |
| SAT, renamed + shuffled | 36 | 18 | 19 | 18 | 19 |
| **total** | 216 | 84 | 112 | 83 | **117** |

Against V67: gains orient 33, classes 0, both **37**; losses 5, 1 and 4.

**Renamed UNSAT under both:** Sinz 4, totalizer 5, bubble 5, commander **7**.
W10's guarded orientation with the old rule got commander 0.

## Which fix accounts for which gain

**Orientation, with the length-3 rule, carries the renamed inputs.**

* Renamed UNSAT goes 0 → 21. W10's original rule managed 14.
* Commander is now recovered: 0 → 7. This is W25's fix of the
  single-occurrence rule.

**Order-invariant classes matter only after orientation, on shuffled
copies.** Renamed + shuffled UNSAT goes 8 → 12. All 4 extra are bubble
(1 → 5), consistent with W12 / W13.

**Classes alone change nothing here.**

* Renamed inputs need orientation first.
* On originals, V67's capacity step (V68's search) already decides what
  these sizes allow.

**Remaining losses: 4 inputs under both, against V67.**

* 1 totalizer UNSAT original;
* 1 SAT original;
* 2 commander SAT inputs, renamed and renamed + shuffled.

The likely cause is the guard's 2 s V67 slice pushing near-limit inputs
over, as in W10. That was not verified per input.

## Consequence

The combination raises W10's panel from 84 to 117 of 216. It is in W34's
freeze, with W52's combined rule in place of length 3.
