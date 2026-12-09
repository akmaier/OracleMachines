# W60: negative control for cap4s

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W60.

* **Code:** [`experiments/claude_w60_cap4s_control.py`](../../experiments/claude_w60_cap4s_control.py)
  (base `32efb8a7`).
* **Command:** `python3 -m experiments.claude_w60_cap4s_control`
* **Output:** [`run.json`](../../experiments/results/w60-cap4s-control/run.json)

## Premise under test

W54 recommended cap4s. It eliminates per component, smallest first, and
gives up after 4 components that have a candidate modulus. **The premise is
that the refuting component is among those 4.**

## Construction

* A real UNSAT Count_q from V109's generator: Sinz at-most-one, q = 5 with
  n = 51 and q = 7 with n = 50, seed 2060.
* Plus s satisfiable Count_3 decoys from W51's generator, small enough
  (n' = 15–45) to sort before the real component, with s = 3–7.
* Plus 0 or 2 large decoys (n' = 300) that sort after it.
* The real component's rank among candidate components is computed and
  recorded. It is s + 1 in all 40 inputs, so ranks 4–8 occur.
* Rank 4 is the positive check.
* Each input appears as original and renamed: 40 inputs in all.
* Arms: W8b's route with a 4 s blind step, 10 CPU s, `trial()`.
  * `component` is W53, uncapped.
  * `cap4s` is W54's step.

## Results

| real rank | n | component: decided / by modq | cap4s: decided / by modq | CPU component / cap4s |
|---|---|---|---|---|
| 4 | 8 | 8 / 8 | 8 / 8 | 7.9 / 7.8 s |
| 5 | 8 | 8 / 8 | 4 / **0** | 11.8 / 17.3 s |
| 6 | 8 | 8 / 8 | 4 / **0** | 12.7 / 16.8 s |
| 7 | 8 | 8 / 8 | 4 / **0** | 13.2 / 15.6 s |
| 8 | 8 | 8 / 8 | 4 / **0** | 15.2 / 14.1 s |

* 0 wrong.
* **cap4s's blind step behaves exactly as predicted on 40 of 40 inputs.**
  It decides at rank 4 and declines at every rank from 5 to 8. Uncapped W53
  decides all 40.
* **The premise fails as constructed.** When at least 4 smaller components
  with a candidate modulus come first, cap4s's modular step cannot reach
  the refuting component.
  * Each decline costs 0.4–4.5 s of CPU before the route gives up.
  * Uncapped W53 needs 0.3–3.9 s to decide the same inputs.

### Rows that cap4s still decides

The 16 q = 7 inputs at rank ≥ 5 are decided by **W8b's later `eo_xor_rup`
step**, in 0.8–4.0 s. That step refutes the input on its own: checked on
`q7_s3_l0`. It has nothing to do with the cap: the real q = 7 instance
here also has a refutation that step finds. The q = 5 inputs at rank ≥ 5
are not decided by any step under cap4s.

## Reading

* **cap4s's limit is real but needs a specific shape.** It takes at least 4
  components with a candidate modulus that are smaller than the refuting
  one and cannot be refuted.
* None of W53's 676 inputs had that shape. That is why W54 saw no loss.
* W59, the held-out test, samples 1–7 decoys of random size. It shows how
  often the shape occurs when it is not constructed on purpose.
* **Possible repairs, none tested:**
  * order components by candidate strength instead of size;
  * after the cap, spend the remaining slice on the largest component;
  * raise the cap to 8. W54 did not measure a cap of 8.
