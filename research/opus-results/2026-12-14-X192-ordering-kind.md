# X192: an 'ordering' certificate kind (verifier v8) replaces the O(n²)-line RUP proof whose check cost 8–27 s; the ordering route now certifies n = 100 within 10 s (was n = 60), 14 / 16 vs 5 / 16, and v8 rejects 76 / 76 tampers

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X192.

## Where the time goes (renamed V43 orderings, base `e9c2f0bf`)

| n | clauses | parse | detect | proof emission | **v6 RUP check** |
|---|---|---|---|---|---|
| 40 | 60,880 | 0.08 s | 0.00 s | 0.00 s | **1.48 s** |
| 60 | 208,920 | 0.29 s | 0.02 s | 0.01 s | **8.33 s** |
| 80 | 499,360 | 0.70 s | 0.05 s | 0.02 s | **27.09 s** |

The proof is short (781 / 1,771 / 3,161 lines). Each lemma B_{m−1}(i) has width m − 2, and its RUP check propagates over the n³ transitivity clauses.

## Change

**`verifier/verify_certificate_v8.py`:** format oracle-cert-8, kind `ordering`. Everything else is delegated to v7 (v1–v7 unchanged).

* The certificate is n and the matrix lit[j][i] of literals playing x(j, i), "j precedes i" (diagonal 0).
* The verifier checks that the normalized source contains the image of:
  * every antisymmetry clause (−x(i, j) ∨ −x(j, i));
  * every transitivity clause (−x(i, j) ∨ −x(j, k) ∨ x(i, k)) over pairwise distinct i, j, k;
  * every predecessor clause ⋁_{j≠i} x(j, i).

  That is n(n−1)(n−2) + n(n−1)/2 + n set lookups, with no proof lines.
* **Soundness.** The substitution x(j, i) := lit[j][i] maps each of these clauses onto a source clause, so a model of the source would be a model of them. They are unsatisfiable for every n ≥ 2 by V95's resolution derivation (B_m(i) → B_{m−1}(i) from B_m(m−1), transitivity and antisymmetry, down to B_1(0) = ()), restated in v8's docstring. Totality is not needed. Distinct literals are not needed either: the substitution argument does not use them.

**v7k6o8** (`experiments/claude_x192_ordering_kind.py`) = X185's v7k6o with the ordering route emitting this certificate. Detection (V95) and the fallback to v7k6 are the same.

**Results files:** `accept.jsonl` (`e5c46b1f…`), `tamper.jsonl` (`d50fafd6…`), `clock.jsonl` (`8365d199…`), `run.json` (`4d9d3cb0…`).

## Result

### Acceptance

V43 orderings at n = 10, 20, …, 100 and 120, each plain, V88-renamed and X75-transformed (33 sources): all detected and all accepted by v8.

| n | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|
| v8 verify CPU (incl. parse) | 0.27 s | 1.12 s | 2.86 s | 6.13 s | 11.40 s |

### Tampers (all rejected: 76 / 76)

Per certificate at n = 10, 20, 40 in three forms (9 each):

* one antisymmetry, one transitivity, or one predecessor clause removed from the source, certificate unchanged;
* two off-diagonal entries swapped;
* one entry negated;
* a diagonal entry set;
* n − 1 or n + 1 (matrix resized);
* a forged certificate on X185's SAT controls (one predecessor clause dropped), n = 10, 20, 30, 40 (4).

### Clock (v7k6o8 vs v7k6o, one cold process each, 10 s CPU, every certificate re-verified by v8 in a separate process: 0 failures)

| n | renamed: v7k6o8 / v7k6o | transformed: v7k6o8 / v7k6o |
|---|---|---|
| 40 | 0.78 / 2.04 s | 0.77 / 2.19 s |
| 50 | 1.15 / 4.54 s | 1.27 / 5.07 s |
| 60 | **1.80** / 9.16 s | **1.88** / timeout |
| 70 | **2.66** / timeout | **2.90** / timeout |
| 80 | **3.86** / timeout | **4.10** / timeout |
| 90 | **5.48** / timeout | **5.93** / timeout |
| 100 | **7.36** / timeout | **8.09** / timeout |
| 120 | timeout / timeout | timeout / timeout |

**14 / 16 vs 5 / 16.** The largest n certified within 10 s is **100**, up from 60. At n = 60 the margin to the clock goes from 0.8 s (or none) to 8.1 s. n = 120 needs 11.4 s in v8 alone, mostly parsing 1.4 M clauses in pure Python.

## Reading

* **The O(n³) RUP check was the bottleneck, not the proof.** A certificate that cites the principle's axioms instead of deriving its lemmas is checked by lookups and moves the frontier from n = 60 to n = 100.
* **What remains is parsing:** at n = 100 the formula has 980,200 clauses, and reading and normalizing them twice (route and verifier) is most of the 7–8 s.
* **Proposed for review:** v8's ordering kind, and v7k6o8's route in place of X185's in the baseline candidate. X188's residual ordering_60_plain would be certified (1.8 s here at n = 60).
* **The kind is a structured certificate** like v7's transcript_modq and v4's pigeon kinds. Its trust rests on the stated derivation for all n, not on a per-instance proof.

## Files

* Verifier: `verifier/verify_certificate_v8.py`
* Code: `experiments/claude_x192_ordering_kind.py`
* Results: `experiments/results/x192-ordering-kind/` (`accept.jsonl`, `tamper.jsonl`, `clock.jsonl`, `run.json`)
