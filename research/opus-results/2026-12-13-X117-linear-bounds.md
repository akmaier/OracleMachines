# X117: lexicographic bound clauses replace X112's quadratic range lemmas: 15 / 15 verified up to n = 128, bound lines 1.6–6.8× fewer

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X117 (growing-family bound, after X112).

## Change (`experiments/claude_x117_linear_bounds.py`, derived from X112; X112 unchanged)

* **X112's step 0** emitted (acc_i ≠ v) for every v in (i + 1, 2^(w_i)). That is up to about i lemmas per prefix, Θ(m²) in total.
* **X117 emits the bound acc_i ≤ B_i = i + 1 in lexicographic clause form:** for every bit j with B_j = 0,

  (¬a_j ∨ ⋁_{k > j, B_k = 1} ¬a_k).

  acc_i > B_i holds iff some a_j = 1 with B_j = 0 while every higher bit with B_k = 1 is set. A higher a_k = 1 with B_k = 0 is covered by k's own clause. That makes at most w_i = bit_length(i + 1) clauses per prefix.
* **Emission.** Each clause is emitted by W92's Emitter as a tree over the previous prefix's bits and x_i, and checked by RUP while emitted. The previous prefix's bound clauses are already available when it is emitted.
* **Then, as in X112:** the dropped-carry units, W117's zero units and the sequential-counter value lemmas. Certificates are oracle-cert-4 with the sequential counter, checked by `verify_certificate_v4`.
* **Inputs:** X112's trimmed chains (k = 1, 2, 3; n = 8, 16, 32, 64) plus n = 128.
* **Run:**
  * **command:** `python3 -m experiments.claude_x117_linear_bounds`;
  * **base:** `b45ffb08`;
  * load about 20.
* **Results file:** `run.json` sha256 `76fd3834…7e96`.

## Result: 15 / 15 certificates verified (all of X112's 12 plus n = 128)

| k | n | m | bound lines (X117 / X112) | total lines (X117 / X112) | v4 verify CPU (X117) |
|---|---|---|---|---|---|
| 1 | 16 | 17 | 64 / 124 | 285 / 345 | 0.05 s |
| 1 | 64 | 65 | 642 / 2,022 | 1,749 / 3,129 | 1.1 s |
| 1 | 128 | 129 | 1,859 / — | 4,313 / — | 6.1 s |
| 2 | 32 | 65 | 642 / 2,022 | 2,188 / 3,568 | 0.56 s |
| 2 | 64 | 129 | 1,859 / 8,135 | 5,200 / 11,476 | 3.1 s |
| 2 | 128 | 257 | 5,124 / — | 12,308 / — | 16.1 s |
| 3 | 32 | 97 | 1,364 / 6,268 | 4,934 / 9,838 | 0.95 s |
| 3 | 64 | 193 | 3,781 / 25,773 | 11,322 / 33,314 | 5.5 s |
| 3 | 128 | 385 | 10,054 / — | 25,918 / — | 26.1 s |

**Growth per doubling of m** (local exponent of lines vs m):

| | k = 1 | k = 2 | k = 3 |
|---|---|---|---|
| X117 bound lines | 1.91 → 1.78 → 1.66 → 1.55 | 1.78 → 1.66 → 1.55 → 1.47 | 1.69 → 1.57 → 1.48 → 1.42 |
| X112 range lines | 2.18 → 2.11 → 2.06 | 2.11 → 2.06 → 2.03 | 2.19 → 2.10 → 2.06 |
| X117 total lines | 1.40 → 1.32 | 1.30 → 1.25 | 1.24 → 1.20 |

* **The bound step is no longer quadratic.** X112's local exponent stays at about 2. X117's falls steadily, from 1.9 to 1.4–1.55, as expected for O(m · polylog m). Each clause's emission tree branches over the w_i + 1 = O(log m) bits of the previous prefix and x_i, which is the source of the log factor. The data do not separate log m from log² m.
* **The bound step now costs about the same as the zero units.** At m = 193 it is 3,781 lines against 1,818. The totals are 1.2–3× below X112: 33,314 → 11,322 at k = 3, n = 64.
* **v4 verification at k = 3, n = 64** takes 5.5 s, against X112's 7.9 s on the same instance.
* **n = 128 (m up to 385)** now certifies in 25,918 lines.

## Consequence

* **Trimmed adder chains have a near-linear certificate.** Its size is O(m · polylog m) in the measured range, with a falling local exponent, and the verifier is unchanged (v4).
* **The remaining super-linear parts:**
  * the log factor from branching on the prefix bits;
  * the zero units, which are linear per live bit, over O(m log m) live bits.

## Files

* Code: `experiments/claude_x117_linear_bounds.py`
* Results: `experiments/results/x117-linear-bounds/run.json`
