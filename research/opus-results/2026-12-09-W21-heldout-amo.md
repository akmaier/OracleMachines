# W21: held-out at-most-one encodings for blind eo_modq

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W21.

* **Freeze:** commit `9c2264f7`, made before any run.
  [`manifest.json`](../../experiments/results/w21-heldout-amo/manifest.json)
  holds 72 inputs and W8b's route-file hashes, asserted at run time.
* **Code:** [`experiments/claude_w21_heldout_amo.py`](../../experiments/claude_w21_heldout_amo.py).
* **Output:** [`run.json`](../../experiments/results/w21-heldout-amo/run.json).
* **Replay:** `python3 -m experiments.claude_w21_heldout_amo`.

## Setup

**Encodings.** Three at-most-one encodings that none of V98, V109 or W8b
used. Each was verified exact by exhaustive check for group sizes 2–7.

* **binary:** log bits;
* **product:** a 2-D grid with row and column variables;
* **bimander:** pairs, plus a binary encoding over the pairs.

**Instances.** Count_q with 2n random q-blocks, built like V109's generator:

* q = 3, 5, 7, with n = 41, 61, 71 for UNSAT;
* SAT siblings at the largest multiple of q below n;
* noise 0 / 1;
* each with a renamed copy.

**Arms.** W8b's frozen route; the comparator is V109's step given q.

## Results (0 wrong, 0 SAT certified)

| encoding | q = 3 UNSAT | q = 5 UNSAT | q = 7 UNSAT | SAT |
|---|---|---|---|---|
| binary | 4 / 4 | 4 / 4 | 4 / 4 | 0 / 12 |
| product | 4 / 4 | 4 / 4 | 4 / 4 | 0 / 12 |
| bimander | 4 / 4 | 4 / 4 | 4 / 4 | 0 / 12 |
| **total** | | | **36 / 36** (given q: 36 / 36) | 0 / 36 |

The maximum CPU on any input is 2.3 s.

## Findings

* **W8b's blind route transfers to all three held-out encodings,** including
  q = 7, with no loss against the arm that is told q.
* All three encodings make every pair exclusion derivable by unit
  propagation. That is the property the RUP pre-pass needs.
* By contrast, W8b's residual q = 7 misses were the noise-free Sinz and
  ladder inputs. So q = 7 itself is not the obstacle, and those misses are
  encoding-specific.

These inputs carry no dummy-pair perturbation. W20's negative control
remains the known way to defeat the modulus rule.
