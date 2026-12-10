# W68: held-out test and boundary of the UP-exclusive theorem

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W68.

* **Code:** [`experiments/claude_w68_up_amo_heldout.py`](../../experiments/claude_w68_up_amo_heldout.py)
* **Command:** `python3 -m experiments.claude_w68_up_amo_heldout`
* **Output:** [`run.json`](../../experiments/results/w68-up-amo-heldout/run.json)

## Setup

Weak PHP(n + 1, n), n = 8–128, with each at-most-one encoding below on
every hole. W66's 2m + 1-line certificate is checked by the standalone
verifier.

* **Held out** (none used in W66):
  * V72's order (ladder);
  * V62's totalizer, and V72's commander and bubble, all at k = 1;
  * bimander with groups of 3 and of 4;
  * a two-level product, whose rows and columns are themselves
    product-encoded.
* **Boundary:** correct at-most-one encodings expected **not** to be
  UP-exclusive.
  * V72's adder at k = 1.
  * Binary through an XOR layer: each bit is the parity of two fresh
    variables, so x_p fixes no single variable.

## Results

| encoding | UP-exclusive (mechanical) | certificates verified | capacity route | CDCL |
|---|---|---|---|---|
| order | yes | 5 / 5 | all, ≤ 1.5 s | 0 / 5 |
| totalizer | yes | 5 / 5 | all, ≤ 0.74 s | 0 / 5 |
| commander | yes | 5 / 5 | all, ≤ 0.61 s | 0 / 5 |
| bubble | yes | 5 / 5 | all, ≤ 1.8 s | 0 / 5 |
| bimander3 | yes | 5 / 5 | all, ≤ 1.2 s | 0 / 5 |
| bimander4 | yes | 5 / 5 | all, ≤ 1.3 s | 0 / 5 |
| product2 | yes | 5 / 5 | all, ≤ 0.53 s | 0 / 5 |
| **adder** (boundary) | **no** | **0 / 5, rejected** | n ≤ 64 (3.2 s at 64); timeout at 128 | 0 / 5 |
| **binary_xor** (boundary) | **no** | **0 / 5, rejected** | n ≤ 64 (1.7 s at 64); timeout at 128 | 0 / 5 |

0 wrong.

* **The theorem holds out.** All 7 held-out encodings are UP-exclusive,
  and all 35 certificates verify, with exactly 2m + 1 lines.
* **The boundary is sharp.** Neither boundary encoding is UP-exclusive,
  and the verifier rejects their 2m-line proofs at the first line that
  uses the property: B(1) = (¬t[1][1]), e.g. "lemma not RUP: [−106]".
* **The capacity route still decides the boundary encodings up to n = 64**
  by its own proof search: V81's greedy capacity with V68's fallback.
  Its cost grows faster:
  * adder: 0.04 s at n = 8, 3.2 s at n = 64, a timeout at n = 128;
  * binary_xor: 0.01 s, 1.7 s, then a timeout.
* **CDCL decides none of the 45 instances.**

## Reading

* UP-exclusivity is the property that gives linear certificates **without
  search**.
* Encodings outside it still have short refutations for moderate n, but
  only through search, and that search grows superlinearly here.
* Whether a polynomial explicit certificate exists for the adder or
  XOR-layer encodings is open.
