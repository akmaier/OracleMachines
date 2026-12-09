# W45: held-out test of sequential candidate budgeting

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W45.

* **Freeze:** commit `c35b4d50`, made before any run.
  [`manifest.json`](../../experiments/results/w45-sequential-heldout/manifest.json)
  holds 180 inputs and the route-file hashes.
* **Code:** [`experiments/claude_w45_sequential_heldout.py`](../../experiments/claude_w45_sequential_heldout.py).
* **Output:** [`run.json`](../../experiments/results/w45-sequential-heldout/run.json).
* **Replay:** `python3 -m experiments.claude_w45_sequential_heldout`.

## Setup

**Inputs, never used before:** encoded Count_q with

* n = 151, 251, 301 and q = 3, 5, 7;
* at-most-one encodings Sinz, ladder, commander, binary and product;
* UNSAT plus SAT siblings, each with a renamed copy.

That is 180 inputs.

**Process note.** The first freeze attempt failed, because at this size
some elements lay in no block. V109's generator then emits an empty clause
and W21's encoder takes log2(0). Instances are now regenerated until every
element is covered. This is recorded in the module.

**Arms.** All use W8b's route with W39's blind step and the closure
pre-pass, with 10 CPU s each.

| arm | candidate budgeting | step slice |
|---|---|---|
| equal | equal shares | 4 s |
| sequential | each candidate gets all remaining time | 4 s |
| sequential6 | sequential | 6 s |

## Results (0 wrong, 0 SAT certified)

| | equal | **sequential** | **sequential6** |
|---|---|---|---|
| UNSAT decided (of 90) | 36 | **52** | **62** |
| UNSAT CPU | 191 s | 215 s | 282 s |
| SAT CPU (all declined) | 222 s | 255 s | 336 s |

### UNSAT by q and n (10 each)

| q \ n | 151 | 251 | 301 |
|---|---|---|---|
| 3 | 10 / 10 / 10 | 10 / 10 / 10 | 10 / 10 / 10 |
| 5 | 6 / **10** / 10 | 0 / **6** / **8** | 0 / 0 / **4** |
| 7 | 0 / **6** / **10** | 0 / 0 / 0 | 0 / 0 / 0 |

Each cell gives equal / sequential / sequential6.

### UNSAT by encoding (18 each), sequential

Sinz 8, ladder 8, commander 12, binary 12, product 12.

## Findings

* **W39's result holds on held-out sizes.** Sequential budgeting decides
  52 against 36, +16, and loses nothing at any (q, n).
* **The remaining limit is elimination time.** A 6 s step slice adds 10
  more, 62 / 90, at about 30 % more CPU.
  * q = 7 at n ≥ 251 stays 0 in every arm.
  * q = 5 at n = 301 needs the larger slice.
  * The likely cost driver is elimination mod q over thousands of groups.
    That was not profiled.
* **Recommendation:** sequential budgeting in the next freeze. Raise the
  step's slice to 6 s only if the route's total budget allows it. In V85,
  the slices before the final CDCL step already add up to 8.5 s.
