# X67: the combined one-clock policy on untouched W94, X26 and W114 panels

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X67 (test on untouched original inputs, after X59 / X62).

## Design

* **Panels.** Prepared panels none of this week's routes was tuned on, with bytes unchanged:
  * **W94:** 128 UNSAT encoded / presented weak-PHP sources (W66 / W68 encodings, adders, W76 mixed).
  * **X26:** 78 held-out SAT encodings (truth not recorded; every model is checked).
  * **W114:** 30 UNSAT modulo-totalizer tree sources.
* **Arms,** paired and interleaved, 3 jobs, cold RLIMIT_CPU = 10 s:
  * X59's frozen worker (manifest hashes checked);
  * X1 w6order.
* **Command:** `python3 -m experiments.claude_x67_combined_untouched W94DIR X26DIR W114DIR`

## Result

| panel | X1 w6order | **X59 policy** | only X59 / only X1 | sign test | X59's routes |
|---|---|---|---|---|---|
| W94 (128 UNSAT) | 67 | **123** | **56 / 0** | p ≈ 3·10⁻¹⁷ | construct 60, **shape 58**, v67 5 |
| X26 (78 SAT) | 71 | **77** | **6 / 0** | p = 0.03 | pair-first 36, v67 34, CDCL 7 |
| W114 (30 UNSAT) | 8 | **24** | **16 / 0** | p ≈ 3·10⁻⁵ | **shape 24** |
| **total (236)** | 146 | **224** | **78 / 0** | | |

* **0 wrong, 0 errors and no loss** on any panel.
* **W94: +56.** That is construct 32 and shape 24, over W66 / W68 encodings X41's family list does not know: binary, product, bimander, binary-XOR, bimander3/4 and product2.
  * The shape route certifies them **without a generator**, and the family construct covers the rest.
  * Open: 3 `w76_mixed` (holes with different encodings, which is X60's shape-classes case and not in X59's policy) and 2 `adder_k3`.
* **X26: +6, by pair-first:** 4 `mto_p2`, 1 sorting network, 1 selection network.
  * The one open source is `amo_binary_xor`.
* **W114: +16, all by shape.** X41 has no modulo-totalizer family, and X48's generator-free route covers 24 / 30.
  * The 6 open are mto k = 3 sources whose shape proof does not fit the 3 s slice.

## Consequence

* **On 236 untouched sources the frozen policy certifies 224 against X1's 146 (78 : 0), with 0 wrong.**
* **The generator-free shape route does most of the transfer** (82 of 224 here), because these panels use encodings outside the construct's family list.
* **Two obvious next steps:**
  * X60's shape classes for `w76_mixed`;
  * X54's tree counter and trimming for the W114 mto k = 3 shapes (X66).

## Files

* Code: `experiments/claude_x67_combined_untouched.py`
* Results: `experiments/results/x67-combined-untouched/run.jsonl`, `run.json`
