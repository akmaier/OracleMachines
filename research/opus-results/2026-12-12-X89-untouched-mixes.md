# X89: canonical hole order holds on 20 untouched encoding mixes

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X89 (test on untouched inputs, after X81 / X87).

## Inputs (`experiments/claude_x89_untouched_mixes.py`)

* **20 new bases** from X58's mixed weak-PHP generator, none used in developing X81 or X87:
  * alternations: sinz/bubble, commander/adder, order/totalizer;
  * the period-3 alternation sinz/commander/adder;
  * one adder hole among totalizers;
  * each at k = 2, 3 and n = 16, 32.
* **Not covered:** the pairwise, product, bimander, binary and mto encodings the todo row names are not in that generator (W69's `ENC` has subset, sinz, totalizer, bubble, commander, order and adder), so the new mixes are pairings and alternations not used before.
* **Transforms:** X75's transform with fresh seeds 81081–81090, 10 per base.
* **Arms, both frozen:**
  * X87's order on all 200 transforms;
  * X81's order on the 100 at n = 16 (at n = 32 X81 costs 50–70 s per transform, X87).
* **Construct and check:** X66's construct after the order. Every certificate is checked by `verify_certificate_v4.py`.
* **Command:** `python3 -m experiments.claude_x89_untouched_mixes`
* **Base:** `1fc207f5`.
* **Cost:** about 2 h, single process, load about 20.
* **Results files:**
  * `run.jsonl` sha256 `42259936…992b`;
  * `run.json` sha256 `c8e1e71a…f577`.

## Result: 300 / 300 verified, 0 rejected; class counts equal to the base on 200 / 200 (X87) and 100 / 100 (X81)

| base | classes | X87 build CPU median (n = 16 / 32) | X81 (n = 16) | lines X87 median (n = 16 / 32) |
|---|---|---|---|---|
| sinz/bubble k = 2 | 2 | 0.6 / 3.0 s | 0.9 s | 596 / 1,514 |
| commander/adder k = 2 | 2 | 0.9 / 6.8 s | 6.8 s | 396 / 805 |
| order/totalizer k = 2 | 2 | 0.6 / 3.6 s | 2.4 s | 491 / 1,172 |
| sinz/commander/adder k = 2 | 3 | 1.0 / 7.1 s | 5.8 s | 698 / 1,499 |
| one adder among totalizer k = 2 | 2 | 0.8 / 6.0 s | 5.4 s | 446 / 962 |
| sinz/bubble k = 3 | 2 | 8.3 / 63 s | 9.1 s | 3,419 / 8,041 |
| commander/adder k = 3 | 2 | 9.7 / 92 s | 29 s | 3,238 / 7,578 |
| order/totalizer k = 3 | 2 | 6.1 / 34 s | 18 s | 3,229 / 7,758 |
| sinz/commander/adder k = 3 | 3 | 12.6 / 118 s | 29 s | 5,060 / 11,628 |
| one adder among totalizer k = 3 | 2 | 9.6 / 102 s | 20 s | 3,787 / 9,598 |

* **Exact invariance carries over to untouched mixes.** Every transform keeps its base's 2 or 3 classes.
  * X87 and X81 agree on all 100 shared transforms.
  * No hole hit the leaf budget. The maximum was 78 leaves per hole (commander/adder and sinz/commander/adder, k = 3, n = 32).
* **Speed at n = 16:** X87 is 1.1–7.9× faster than X81 (the median over all transforms is 6.9 s for X87 vs 7.6 s for X81). The smallest gain is sinz/bubble k = 3, where the search needs only 2 leaves and the time is X66's construct.
* **k = 3 is expensive at n = 32 (34–118 s median), and most of it is probably not the ordering.**
  * sinz/bubble k = 3, n = 32 takes 47–92 s with only 2 leaves per hole.
  * X87's ordering of n = 64 Sinz-like holes cost 2–3 s.
  * So the k = 3 cost lies mainly in X66's construct (CDCL proofs and trimming of larger k = 3 gadgets). This was inferred, not timed separately here.
  * The lines grow with k: about 3.2–5.1 k at n = 16, k = 3, against 0.4–0.7 k at k = 2.

## Consequence

* **The polarity-aware canonical order (X81, and X87 at lower cost) is not tuned to X75's bases.** On 20 new mixes, 200 transforms at k = 2, 3, every shape class survives the renaming and shuffle, and every certificate is accepted.
* **Within one 10 s clock:** all k = 2 mixes at n ≤ 32 (≤ 7.1 s median) and k = 3 at n = 16 (6–13 s, at the edge). At k = 3, n = 32 the bottleneck moves from the ordering to the per-class proof build.

## Files

* Code: `experiments/claude_x89_untouched_mixes.py`
* Results: `experiments/results/x89-untouched-mixes/run.jsonl`, `run.json`
