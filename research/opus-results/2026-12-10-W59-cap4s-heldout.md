# W59: held-out test of cap4s

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W59.

* **Code:** [`experiments/claude_w59_cap4s_heldout.py`](../../experiments/claude_w59_cap4s_heldout.py)
* **Manifest:** [`manifest.json`](../../experiments/results/w59-cap4s-heldout/manifest.json),
  frozen and committed before any run in `32efb8a7`.
* **Command:** `python3 -m experiments.claude_w59_cap4s_heldout`
* **Output:** [`run.json`](../../experiments/results/w59-cap4s-heldout/run.json)

## Inputs

None of these inputs had been used before.

* **Real UNSAT Count_q:** q = 3, 5, 7 and n = 101, 202.
  * Sinz, ladder and commander at-most-one come from V109's generator
    (seed 20261259).
  * Binary and product at-most-one come from W21's (seed 20261260).
* **Decoys:** each real instance appears plain and with 1–7 satisfiable
  Count_3 decoys from W51's generator.
  * Decoy size n' is a random multiple of 3 in [30, 600], seed 20261261.
  * Decoy clauses are placed before or after the real ones at random.
* **SAT siblings:** n − n mod q, with the same decoy draw.
* Each input appears as original and renamed: 240 inputs.
* **Arms:** W8b's route with a 4 s blind step slice, 10 CPU s, `trial()`.
  * `sequential` is W39's step.
  * `component` is W53's step, uncapped.
  * `cap4s` is W54's step.

## Results

| set | n | sequential | component | **cap4s** | CPU seq / comp / cap4s | > 5 s seq / comp / cap4s |
|---|---|---|---|---|---|---|
| UNSAT plain | 60 | 50 | 50 | **50** | 89.9 / 90.4 / 89.7 s | 0 / 0 / 0 |
| UNSAT with decoys | 60 | 18 | 28 | **28** | 250 / 228 / 225 s | 23 / 21 / 20 |
| SAT plain | 60 | 0 | 0 | 0 | 119 / 118 / 119 s | 1 / 0 / 0 |
| SAT with decoys | 60 | 0 | 0 | 0 | 276 / 273 / 271 s | 25 / 23 / 20 |

0 wrong. Every decision came from the blind modular step.

### The structured gain holds out

* **With decoys, cap4s decides 28 of 60 UNSAT inputs against sequential's
  18.** It matches the uncapped step exactly, at slightly less CPU.
* **cap4s never lost to the uncapped step.** In 52 decoy inputs the real
  component ranks among the 4 smallest; in the other 8 it does not, and
  all three arms decide 0 of those 8.
* **Sequential decides 4 inputs the component arms miss:** `q3_ladder`
  with n = 202 and `q3_binary` with n = 101, original and renamed.
  * In both, the real modulus 3 equals the decoys' modulus.
  * Both are at the 4 s slice in the component arms.
* **The component arms gain 14 over sequential:**
  * q5 and q7 product and commander;
  * q5 binary;
  * q5 sinz with n = 101;
  * q7 ladder with n = 101.
* **Plain inputs:** all three arms decide 50 of 60. The 10 misses are
  exactly the q = 7, n = 202 inputs, in every encoding. They stop at the
  4 s slice (4.1 s) in every arm. This is a budget limit, independent of
  the cap.

### Why 32 decoy inputs remain open

The remaining decoy losses are budget losses.

* Before reaching the real component, the step eliminates every smaller
  candidate component. Those have between 98 and 2,273 groups in total
  ahead of the real one in the open rows.
* Within the 4 s slice, that is too much for n = 202 and for several
  n = 101 rows.
* The real component's rank and the size ahead of it are recorded per row
  in `run.json`.

## Reading

* **Held-out evidence supports cap4s as W54's recommendation.** It has the
  same decisions as uncapped elimination, with fewer slow inputs: 20 rather
  than 21 UNSAT and 20 rather than 23 SAT over 5 s.
* Random decoys did not produce W60's failure shape, at least 4 smaller
  refutable-looking components ahead of the real one, in any row where the
  uncapped arm would have succeeded.
* **The next limit is the per-step slice, not the cap.** A candidate
  ordering that tries the real modulus's component first would address it.
  So would a budget that grows with the group count. Neither is tested.
