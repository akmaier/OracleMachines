# W81: the new proof families through W34's frozen route

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W81.

* **Code:** [`experiments/claude_w79_full_route_families.py`](../../experiments/claude_w79_full_route_families.py)
  (argument `w81`).
* **Output:** [`run.json`](../../experiments/results/w81-full-route-families/run.json)

## Setup

* **Families** (339 inputs, all UNSAT):
  * W66's four at-most-one encodings;
  * W68's nine, including the adder and binary through XOR;
  * W69's seven at-most-k encodings at k = 2 and 3;
  * W72's sorting and selection networks.
* **Sizes:** n = 8–64 (k = 3: n ≤ 32).
* **Presentations:** original, clause shuffle and one signed renaming.
* **Arms:** W34's frozen route (hashes checked) and CDCL, 10 CPU s each.

## Results

**W34 decides 243 of 339. CDCL decides 0.** 0 wrong, 0 timer races. The
median CPU over decided inputs is 3.4 s.

| family group | original | shuffled | renamed | main W34 step |
|---|---|---|---|---|
| W66 binary / product / bimander | 4 / 4 each | 4 / 4 each | 4 / 4 each | capacity; oriented_capacity on renamings |
| W66 Sinz | 4 / 4 | 4 / 4 | **1 / 4** | lit_counting only on renamings |
| W68 totalizer / commander / bubble / bimander3 / bimander4 / product2 | 4 / 4 each | 4 / 4 each | 4 / 4 each | as above |
| W68 order | 3 / 4 | 3 / 4 | 1 / 4 | |
| W68 adder | 3 / 4 | 3 / 4 | **0 / 4** | |
| W68 binary_xor | 3 / 4 | 3 / 4 | 2 / 4 | oriented_capacity |
| W69 sinz / totalizer / bubble / commander (k = 2, 3) | 5–6 / 7 | 5–6 / 7 | 3–5 / 7 | capacity / oriented_capacity |
| W69 order / adder | 4 / 7 | 4 / 7 | **0 / 7** | |
| W69 subset | 1 / 7 | 1 / 7 | 1 / 7 | |
| W72 sorting / selection | 4 / 6 each | 4 / 6 each | 4 / 6 each | capacity / oriented_capacity |

## Readings

* **The route covers most of the new classes on originals and shuffles.**
  The large-n instances fail on the budget, not structurally.
* **CDCL decides none of the 339 instances,** from the smallest size up.
* **Some renamings fail in the orientation path.**
  * The order and adder encodings (W68 / W69) fail on every renaming.
  * So does W66 / W68 Sinz at n ≥ 16.
  * W52's orientation probably misreads these encodings, as W83 found for
    mixed PHP. This is unverified for these families.
* **W69's subset encoding is decided only at the smallest n.** Its holes
  have C(m, k + 1) clauses each: 22 million clauses at k = 2, n = 64.
* **Each failure has an explicit, verified certificate** (W66, W78, W82,
  W87, W89, W92, W93), apart from the networks' large sizes.
