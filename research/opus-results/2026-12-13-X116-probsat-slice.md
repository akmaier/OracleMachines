# X116: an ungated 2 s probSAT slice before CDCL gains 9 SAT sources but loses 28 UNSAT ones; not adopted

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X116 (SAT witness, after X109 / X120).

## Policy and protocol (`experiments/claude_x116_policy_v7h.py`, derived from X124's v7g; v7g unchanged)

* **v7h = v7g with X1's w6order plan changed.**
  * v7g's plan: w8 (1.5 s) → v67 (4.5 s) → CDCL.
  * v7h's plan: w8 (1.5 s) → v67 (4.5 s) → **probSAT (2 s, X109's frozen parameters)** → CDCL.
  * probSAT runs only after both structural routes fail. Its model is checked by `verify_model` like every X1 model, and on UNSAT it costs its full 2 s slice.
* **Freezing.** The manifest (`experiments/results/x116-policy-v7h/manifest.json`) was frozen and committed in `8a3c2cb9` before the run. The run checks both manifests.
* **Panel (W6, truth withheld from the workers):**
  * **late (302):** the sources on which v7 (X105) ended in X1's CDCL or timed out, i.e. the sources whose path can reach the new slice;
  * **control (30):** a seeded sample of sources v7 certified by w8 / v67.
* **Run:** paired cold against v7g, RLIMIT_CPU = 10 s, alternating order, 3 jobs, load about 20.
* **Results files:**
  * `run.jsonl` sha256 `056f3cf1…1f0e`;
  * `run.json` sha256 `0c46318d…63e2`.

## Result: 0 wrong, 0 rejected, 0 errors, but a net loss

| subset | n | v7h | v7g | v7h only | v7g only |
|---|---|---|---|---|---|
| late SAT | 229 | **205** | 197 | 9 | 1 |
| late UNSAT | 73 | 24 | **52** | 0 | 28 |
| controls (w8 / v67) | 30 | 30 | 30 | 0 | 0 |
| **all** | **332** | 259 | **279** | 9 | 29 |

The sign test is p = 0.002 against v7h.

* **SAT gains (9).** `random_200_1`, `random_250_0`, `rand5_50`, `sat_100_2_0`, `sat_200_4_0` / `_1`, `sat_400_0.25_1` and `sat_400_4_0` / `_1`. probSAT answers 68 SAT sources in all, 59 of which CDCL also answers at about the same CPU (median difference −0.05 s).
* **SAT loss (1).** `exact4_sat_84`: CDCL needs the 2 s probSAT took.
* **UNSAT losses (28).** All are v7g certifications by CDCL at 7.9–9.6 s on the g8 / g9 / g10 families: f2_g8, f3_g8, f3d_g8, g9 and g10.
  * w8 and v67 use their 6 s, then probSAT takes 2 s and fails.
  * Only about 2 s are then left for CDCL, which these sources need more of.
* **Cost on shared certifications.** v7h is slower by +2.0 s median on the 153 SAT sources that CDCL answers after probSAT fails, and +2.0 s on the 24 shared UNSAT. Total: +324 s over 250 shared.
* **Controls.** All 30 are identical (w8 / v67 certify before the slice). One probSAT answer appears where v67 sliced out in that run.

## Consequence

* **Not adopted.** A fixed 2 s slice before CDCL, without a gate, trades 9 SAT gains for 28 UNSAT losses near the clock.
* **The gains are real, so the slice needs a predictor.** It should run only where SAT and an unstructured random / planted instance are likely. A measurable variant, added as X125:
  * gate the slice on a cheap random-CNF signature (uniform clause width, no XOR / cardinality structure, clause-to-variable ratio near the threshold);
  * or give probSAT the slice after CDCL's first 1 s, as v7c did for CDCL.
* **probSAT vs CDCL on what both answer.** On the 59 SAT sources both answer, their speeds are similar (X109 found the same). Local search is only worth its slice where CDCL fails, which is mostly the random / planted families.

## Files

* Code: `experiments/claude_x116_policy_v7h.py`
* Manifest: `experiments/results/x116-policy-v7h/manifest.json`
* Results: `experiments/results/x116-policy-v7h/run.jsonl`, `run.json`
