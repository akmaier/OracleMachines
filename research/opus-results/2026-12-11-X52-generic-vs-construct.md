# X52: generic proofs versus explicit constructions at the k = 3, n = 32 boundary

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X52 (growing-family bound, after W69 / W78 / X48).

## Design

* **Encodings:** W69's six (V62 subset / Sinz / totalizer, V72 bubble / commander / order).
* **Sizes:** k = 3 at n = 16, 32, 64, and k = 4 at n = 16, 32.
* **Arms** (standalone verifier: v1, and v4 for the oracle-cert-4 shape certificates):
  * **w78:** W78's generic proof, built and verified only when its predicted length is ≤ 200,000 lines.
  * **explicit:** the encoding's own construction: W42 (Sinz), W93 (totalizer), W44 (bubble), W70 (commander), X31 (order). Subset uses `subsets` mode, with 0 proof lines.
  * **shape:** X48's generator-free single CDCL proof.
* **Subset skips.** Subset sources above 4 M clauses (n·C(m, k + 1)) are skipped, so subset runs only at k = 3, n = 16 (3.39 M clauses).
* **Command:** `python3 -m experiments.claude_x52_generic_vs_construct`

## Result: proof lines (build + verify CPU)

| encoding | k, n | W78 generic | **explicit** | shape (X48) |
|---|---|---|---|---|
| Sinz | 3, 16 / 32 / 64 | 17,345 (7.6 s) / 142,977 (159 s) / *1.16 M predicted* | **194 / 386 / 770** (≤ 0.9 s) | 1,185 / 2,239 / 4,863 (10.5 s) |
| Sinz | 4, 16 / 32 | *637 k / 10.7 M predicted* | **322 / 642** | 2,143 / 5,470 |
| totalizer | 3, 16 / 32 / 64 | 17,345 / 142,977 (165 s) / — | **144 / 288 / 576** | 995 / 1,972 / 3,849 |
| totalizer | 4, 16 / 32 | — | **208 / 416** | 2,116 / 4,003 |
| bubble | 3, 16 / 32 / 64 | 17,345 / 142,977 (168 s) / — | **336 / 672 / 1,344** | 1,013 / 1,968 / 5,745 (19.2 s) |
| bubble | 4, 16 / 32 | — | **696 / 1,400** | 2,098 / 9,704 (37.5 s) |
| commander | 3, 16 / 32 / 64 | 17,345 / 142,977 (152 s) / — | **309 / 616 / 1,229** | 1,128 / 2,580 / 4,025 |
| commander | 4, 16 / 32 | — | **849 / 1,697** | 2,716 / 4,510 |
| order | 3, 16 / 32 / 64 | 17,345 / 142,977 (206 s) / — | **197 / 389 / 773** | 745 / 2,171 / 3,947 |
| order | 4, 16 / 32 | — | **326 / 646** | 2,212 / 4,614 |
| subset | 3, 16 | 17,345 (226 s) | **0 lines** (`subsets`; 42.9 s, reading 3.39 M clauses) | — |

* **Every proof that was built verifies:** w78 11 / 11, explicit 26 / 26, shape 25 / 25. There are no rejections.
* **Fitted exponents of lines in n** (log-log between consecutive n):
  * **explicit: 0.98–1.01**, linear in n for every encoding and k. This matches the constructions' (k + 1)·m-type line counts.
  * **W78: 3.04** at k = 3, i.e. C(m − 1, 3). At k = 4 it predicts 0.64 M and 10.7 M lines, so it is not built.
  * **shape:** 0.6–2.2, uneven (CDCL-found). Usually close to 1; bubble rises to 1.55 at k = 3 and 2.21 at k = 4.
* **Within 10 s** (build + verify):
  * **explicit 25 / 26** (all but subset's 3.39 M-clause source);
  * **shape 22 / 25** (misses: bubble 3_64, bubble 4_32, Sinz 3_64 at 10.5 s);
  * **W78 4 / 11** (only the n = 16 cases, 6.9–10.3 s).

## Consequence

* **At the k = 3, n = 32 boundary, the generic route costs 150–200 s against 0.2–0.6 s for the explicit constructions.** That is a gap of three orders of magnitude, growing as n³ against n.
* W69's 309 k-line and W78's 143 k-line generic proofs are correct but impractical beyond n = 16.
* For encodings without a known construction, X48's shape proof is the practical generic fallback: linear-ish in n, and within 10 s up to about k = 3, n = 64 or k = 4, n = 32 for most encodings.

## Files

* Code: `experiments/claude_x52_generic_vs_construct.py`
* Result: `experiments/results/x52-generic-vs-construct/run.json`
