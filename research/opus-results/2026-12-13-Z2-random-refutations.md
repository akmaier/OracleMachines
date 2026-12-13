# Z2: random 3-CNF refutations grow exponentially; checking alone leaves the 10 s clock near n ≈ 182–200

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Z2 (growing-family bound, after X16 / Y4).

## Setup (`experiments/claude_z2_random_refutations.py`)

* **Inputs.** Fresh uniform random 3-CNF at clause ratio 4.26 (m = round(4.26 n), three distinct variables per clause, random signs, seeds `z2:n:s`).
  * Sizes n = 40, 60, …, 240, with 4 draws each: 44 formulas.
  * Both verdicts are recorded.
* **Solving.**
  * V89 CDCL runs in a child process with a 600 s wall cap.
  * A refutation is written as its RUP trace (oracle-cert-1 `rup`) and checked by `verifier/verify_certificate.py`, recording lines, literals, bytes and check CPU.
  * A model is checked by `verify_model.py`.
* **Fits.** log₂(lines) and log₂(check CPU) against n over the checked refutations (least squares). The size at which the fitted check CPU alone reaches the 10 s clock is reported.
* **The first run stopped at n = 160, where everything was easy.** Its fit predicted 10 s of check CPU near n ≈ 188, so the sizes were extended to n = 240 with the same seeds and rerun in full.
* **Load: about 18–21** (other users). Line, literal and byte counts do not depend on load; the CPU numbers do.
* **Cost:** about 45 min.
* **Results files:**
  * `run.jsonl` sha256 `8f95ee5d…f735f7`;
  * `run.json` sha256 `f6b54f2c…be7`.

## Result: 44 / 44 decided, 22 refutations and 22 models, all checked

| n | refutations / models | refutation lines (range) | literals | check CPU | V89 solve CPU |
|---|---|---|---|---|---|
| 40–120 | 11 / 9 | 55–1,298 | 224–11,887 | ≤ 0.30 s | ≤ 0.25 s |
| 140 | 1 / 3 | 4,016 | 46,841 | 1.6 s | 1.2 s |
| 160 | 2 / 2 | 3,812–4,348 | 44,709–53,964 | 1.4–1.7 s | 1.0–1.2 s |
| 180 | 2 / 2 | 4,048–7,744 | 51,026–99,930 | 1.7–**5.1 s** | 1.2–3.1 s |
| **200** | 3 / 1 | **22,657–41,021** | 329 k – 630 k | **37–127 s** | 21–69 s |
| 220 | 1 / 3 | 44,104 | 738 k | 145 s | 79 s |
| 240 | 2 / 2 | 62,825–64,178 | 1.10–1.12 M | 244 s | 132–147 s |

* **The fits over all 22 refutations:**
  * log₂(lines) = 0.0528 n + 3.72, so the **refutation length doubles about every 19 variables**;
  * log₂(check CPU) = 0.0813 n − 11.46, so **checking alone reaches 10 s at n ≈ 182**.
* **What the data show:**
  * At n = 180 every refutation is still checked in ≤ 5.1 s.
  * At n = 200 every refutation needs 37–127 s to check, and V89 needs 21–69 s just to find it.
  * The step from 180 to 200 is a factor of about 7–25 in check CPU, steeper than the fit's 3×. This sits within the variance of individual draws at this size.
* **Satisfiable draws stay cheap at first:** models are found in ≤ 3 s up to n = 200, then 59–129 s at n = 220–240. A model is linear in size, so its check is negligible.

## Reviewed interpretation, December 13

These timings measure V89's emitted RUP traces on the sampled formulas. At n = 200, checking those particular refutations took 37–127 CPU seconds. A fit to this small sample describes that implementation and draw set. It supplies neither a minimum proof length for a sampled formula nor a lower bound on every verifier supported here.

The v1 checker dispatches RUP, XOR, counting, Hall and modular certificates, among others. For example, its linear_modq branch verifies local consequences and cancellation modulo q. A resolution lower bound can constrain a route whose proofs have an appropriate translation to resolution. Applying one to other certificate kinds requires a separate simulation and its size bound. Applying a probabilistic asymptotic theorem to these finite draws also requires additional evidence. A faster refutation or a better recognition rule on these inputs remains possible. AA7 asks for the source-by-source check and a shorter-proof control. [Verifier](../../verifier/verify_certificate.py) · [Work queue](../../todo.md)

## Files

* Code: `experiments/claude_z2_random_refutations.py`
* Results: `experiments/results/z2-random-refutations/run.jsonl`, `run.json`
