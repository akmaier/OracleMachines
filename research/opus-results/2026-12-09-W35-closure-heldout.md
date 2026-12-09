# W35: held-out test of the closure pre-pass

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W35.

* **Freeze:** commit `3ea9463b`, made before any run.
  [`manifest.json`](../../experiments/results/w35-closure-heldout/manifest.json)
  holds 192 inputs and the route-file hashes, including W8b's, W16's and
  W19's.
* **Code:** [`experiments/claude_w35_closure_heldout.py`](../../experiments/claude_w35_closure_heldout.py).
* **Output:** [`run.json`](../../experiments/results/w35-closure-heldout/run.json).
* **Replay:** `python3 -m experiments.claude_w35_closure_heldout`.

## Setup

**Arms:** W8b's route unchanged, against W8b's route with the blind
eo_modq step using W16's closure pre-pass (W19's "closure" arm). Each gets
10 CPU s.

**Inputs:**

* **W21's 72:** binary, product and bimander at-most-one encodings,
  q = 3, 5, 7.
* **120 fresh inputs:** encoded Count_q, q = 3, 5, 7, with
  * n = 101, 201;
  * Sinz, ladder, commander, binary and product at-most-one encodings;
  * UNSAT and SAT siblings, renamed copies.

## Results (0 wrong, 0 SAT certified)

| set | n | W8b | **closure** | CPU W8b → closure |
|---|---|---|---|---|
| W21 UNSAT | 36 | 36 | **36** | 9.0 → 8.0 s |
| W21 SAT | 36 | 0 | 0 | 17.1 → 12.2 s |
| fresh UNSAT | 60 | 32 | **32** | 98.4 → 81.9 s |
| fresh SAT | 60 | 0 | 0 | 107.2 → 90.7 s |

**Identical decisions on every input:** 0 gained, 0 lost. CPU falls by
11–29 % per set.

## The fresh misses are a size frontier shared by both arms

| n | decided | missed |
|---|---|---|
| 101 | **26 / 30** | 4 |
| 201 | 6 / 30 | **24** |

* By family, q = 7 Sinz and ladder are 0 / 4 in both arms. That is W8b's
  known residual, now also at larger n.
* **Correction (after W39's first measurement).** An earlier version of this
  note called the misses quick declines (0.6–0.9 s), not timeouts. That was
  read off the five smallest CPU values only.
  * Of the 28 fresh UNSAT misses under closure, only **6 end within 0.9 s**.
  * **22 take 2.2–4.1 s**, consistent with the blind step's equal per-candidate
    slices expiring. The step's 4 s is shared among up to 4 candidate moduli.
  * On `q7_sinz_101_0`, the elimination with the true q alone succeeds in
    0.9 s and passes the in-run check. The blind step, called with its
    default 2 s budget split four ways, declines. W39 follows this up.

## Conclusion

The closure pre-pass transfers to held-out encodings and sizes with no
change in decisions and a 10–30 % CPU saving. Together with W19's control
results, that supports it for the next freeze.

The n = 201 misses are a budget gap in the blind step's candidate
slicing (W39), not a defect of closure.
