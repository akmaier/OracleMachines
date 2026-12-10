# W83: why renamed mixed-encoding PHP stalls in oriented capacity

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W83.

* **Code:** [`experiments/claude_w83_oriented_diagnosis.py`](../../experiments/claude_w83_oriented_diagnosis.py).
  It uses W34's frozen functions read-only, with the hashes checked.
* **Command:** `python3 -m experiments.claude_w83_oriented_diagnosis`
* **Output:** [`run.json`](../../experiments/results/w83-oriented-diagnosis/run.json)
* **Inputs:** W76's mixed-encoding weak PHP at n = 8–64, the original plus
  4 signed renamings each: 20 inputs.

## What W34's oriented-capacity step does with these inputs

| | originals (4) | renamings (16) |
|---|---|---|
| V94 calls the input canonical | 0 | 0 |
| W52's rule flips variables | 4 (18–918 variables) | 16 (14–833 variables) |
| all n + 1 pigeon clauses positive after flipping | **0** | **0** |
| V74 finds the n holes | **0** | **0** (0–4 found) |
| capacity on the flipped copy decides, at a 1.5 / 4 / 8 s slice | 0 / 0 / 0 | 0 / 0 / 0 |

0 wrong.

### The slice is not the cause; the orientation is

* **W52's combined rule flips variables even on the originals,** whose
  pigeons are already all-positive. After flipping, no pigeon clause is
  all-positive, so V74 finds no pigeons and no holes.
  * For originals the damage is harmless: W34 runs the plain capacity
    step first, and it decides them (W79).
  * For renamings, orientation is the only path, and it does not restore
    the pigeon polarity.
* **More time does not help.** No slice up to 8 s decides any input.
* **V74's dry pass on the flipped renamings is very slow.** At n = 64,
  `find_pass` takes 300–400 s; at n = 32, 14–15 s. On the originals it
  takes 49 s and 3.7 s. Within W34 the slice cuts this off.
* **Caveat:** the "pigeons positive" column counts the first n + 1 clauses
  of the flipped copy. That is exact for the originals. For the renamings
  it is exact only if V88 keeps the clause order. The holes count (0–4 of
  n) does not depend on that.

## Reading

* W52's rule chooses polarities from clause-length statistics (W25 / W52).
  On a CNF where seven different at-most-one encodings sit side by side,
  those statistics point the wrong way, so V94's canonicity test and W52's
  flips disagree with the pigeon structure.
* **A remedy to measure:** orient so that a maximal family of
  variable-disjoint long clauses becomes all-positive. Those are the
  candidate pigeon clauses. Fall back to W52's rule otherwise. This is W84.
