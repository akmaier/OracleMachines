# X54: shorter single-hole proofs for X48 (tree counter plus core trimming)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X54 (growing-family bound, after X48 / X52).

## Arms (all generator-free; `experiments/claude_x54_trimmed_hole_proof.py`)

* **sequential:** X48 as is (V89 CDCL on hole 0 with the verifier's sequential at-least-(k + 1) counter).
* **tree:** the same problem with the verifier's **tree** counter (`counter: 'tree'` on every hole).
* **trim:** the shorter of the two, **core-trimmed**.
  * A forward pass records, for each line, the clauses that unit propagation used to refute its negation. This uses reason tracking on a watched-literal engine.
  * A backward pass keeps only the lines reachable from the empty clause.
  * Every kept line remains RUP, because its recorded antecedents are kept and the line order is unchanged.
* **Not used:** W92's UP-guided emitter needs the adder tree's registers, and W78's generic proof is longer than CDCL for m > 40 (X52). Neither is a generator-free arm.
* **Checking and cases.** Every certificate is checked by `verify_certificate_v4.py`. Cases are X48's: six families, k = 2–4, n = 16 and 64, plus k = 2, n = 256 (42 in all).

## Result: 42 / 42 verified in every arm

| family, k, n (selection) | sequential lines / verify | tree | **trim** (base) | explicit (X52 / X43) |
|---|---|---|---|---|
| totalizer 4, 64 | 8,831 / 8.8 s | 2,273 / 2.5 s | **1,811 / 1.8 s** (tree) | W93 tree counter |
| Sinz 4, 64 | 11,416 / 18.7 s | 7,693 / 4.5 s | **6,598 / 3.4 s** (tree) | 1,282 (X43) |
| order 4, 64 | 10,304 / 21.9 s | 8,509 / 6.9 s | **7,541 / 5.6 s** (tree) | 1,286 (X43) |
| adder 4, 64 | 16,541 / 39.5 s | 5,097 / 9.7 s | **4,522 / 8.4 s** (tree) | 12,821 (W112) |
| bubble 4, 64 | 20,198 / 135 s | 12,654 / 37.7 s | **10,575 / 27.7 s** (tree) | — |
| commander 4, 64 | 11,020 / 11.9 s | 9,286 / 7.5 s | **8,065 / 6.2 s** (tree) | — |
| totalizer 2, 256 | 4,685 / 14.2 s | 2,238 / 8.3 s | **1,728 / 6.7 s** (tree) | — |
| order 2, 256 | 2,700 / 14.2 s | 4,144 / 15.3 s | **2,331 / 13.6 s** (seq) | — |

* **Median length ratio trim / sequential: 0.59.**
  * The tree counter does most of the work: it is up to 4× shorter on the totalizer, matching that encoding's own tree, and 3.2× shorter on the adder at k = 4.
  * Trimming then removes a further 7–25%.
  * The sequential counter is still shorter for order and bubble at k = 2, n = 64–256, and there trim builds on it.
* **For adder 4_64 the generator-free proof (4,522 lines) is now shorter than W112's explicit construction** (12,821 lines).
  * For Sinz and order it remains 5–6× longer than X43's constructions.
* **Verify within 10 s: 38 / 42** for trim, against 31 / 42 for sequential. The 4 still above 10 s are bubble 4_64 (27.7 s), order 2_256 (13.6 s), bubble 2_256 (18.9 s) and adder 2_256 (26.8 s). Most of that time is reading the 0.7–2.7 M-clause source.
* **Trim cost.** Trimming costs about one extra verification pass: 0.01–37 s, at most 6.7 s outside bubble 4_64 and bubble 2_256.

## Consequence

* **X48's growing-family bound is unchanged** (one hole proof per instance), but its constant improves about 1.7× at the median.
* Choosing the tree counter per instance matters more than trimming. For tree-shaped encodings (totalizer, adder), a generator-free CDCL proof is as short as or shorter than the explicit construction.
* **X55's 15 + 9 shape certificates above 10 s** should mostly move under 10 s with this (to be measured in X59's policy).

## Files

* Code: `experiments/claude_x54_trimmed_hole_proof.py`
* Result: `experiments/results/x54-trimmed-hole-proof/run.json`
