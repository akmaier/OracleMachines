# X208: class proofs transported from the family certificate certify renamed wphp and mixed PHP sources no earlier arm reached (v7jF vs v7jm: +8 −2 over 121; renamed order_2_96 at 5.2 s, php_mix k = 3, n = 26 / 28), but the adder family's canonical ordering eats the pre-route's slice on plain adder wphp (the 2 losses), and the decline path costs up to the 3 s cap on 7 W6 sources

Written by Opus (Claude Opus 5.5) on 2026-12-14 / 15 for todo.md task X208.

## Method (`experiments/claude_x208_family_proof.py`, base `a9423270`)

**family_class(h, k):** for each encoding with an explicit hole proof (order: X31, sinz: W42, adder: W112, through X46.certificate):

1. take the family's hole 0 (lits, local, counter, proof) for k and m = len(h.lits) (cached; ≤ 0.64 s to generate at n = 96);
2. if its clause count matches, order both holes canonically and map the family hole onto h by X206's transport (pigeon position + clause matching + exact multiset check);
3. transport the proof lines through the map, shifting counter variables to h's top variable (verifier v4 rebuilds the counter from lits, c and top);
4. permute the class members' literal orders the same way, so that v4's signed references hold.

Otherwise the class falls back to X73's CDCL proof. **construct_f** = X73.construct with family_class tried per class first.

**v7jF** = X210's v7jm (X191 memoizations + per-class hole transport) with X73.construct = construct_f, plus a **family_shape pre-route**:

* a cheap pre-check: every hole has the size of some family hole;
* then a capacity_hall certificate from transported proofs only (no CDCL), in a 6 s slice, checked by v4;
* on failure, v7j's worker continues.

**In-process checks (renamed n = 96):**

| encoding | ordering | construct_f | verified by v4 |
|---|---|---|---|
| order | 2.3 s | 0.75 s | yes |
| sinz | 0.7 s | 0.15 s | yes |
| adder | 11.2 s | 16.2 s (the family hole has 4,369 clauses) | yes |

(A first in-process check reused one file's holes for the next files and was rerun.)

## Result (v7jF vs v7jm, 10 s CPU, X207's v8 replay: 0 failures, 0 wrong)

**Results files:** `run.jsonl` (`57a3ab3a…`), `gate.jsonl` (`a304583a…`), `run.json` (`025557de…`).

| set | n | v7jF | v7jm |
|---|---|---|---|
| X199 wphp (plain and transformed, n = 48 / 64 / 96) | 72 | 65 | 66 |
| X191 fresh wphp | 24 | 4 | 3 |
| X210 php_mix k = 3, n = 24–32 | 25 | **15** | 9 |
| **total** | 121 | **84** | 78 |

**v7jF-only (8):**

| source | v7jF |
|---|---|
| X199 order_2_96_transformed | family_shape, 5.24 s (v7jm: tree+canon and construct declined, timeout) |
| X191 fresh_wphp_sinz_4_64 | certified |
| php_mix_3_26_1 / 2 / 3 / 4, php_mix_3_28_0 / 1 | the transported class proofs make shape_first+canon finish (php_mix_3_28_0: 9.11 s) |

**v7jm-only (2):** X199 adder_2_64_plain and adder_2_96_plain. v7jm certifies them by tree_binary (3.9 / 9.4 s). In v7jF the family_shape pre-route spends its whole 6 s slice on the adder family's canonical ordering and declines, leaving too little for tree_binary.

15 of v7jF's certifications are by family_shape.

v7jm certified only 9 of the 25 php_mix here against 14 in X210's run (load and clock edge: these finish at 9–10 s).

## The pre-route's decline path on W6 (pigeon family, holes, size pre-check; 3 s slice per source)

* It fires (passes the pre-check) on 49 W6 sources: php_sequential and wphp_sinz / order / adder families.
* Median 0.002 s; 17 sources above 1 s; 148 s in total.
* **7 sources reach the 3 s cap:** noisy_400_4_1, shuffled_a50_r1_0 and five a60 / a120 / a240 sources. There W84.pigeon_family / X60.holes_of is expensive.
* A first run without the slice did not finish its W6 scan in 57 CPU-minutes.

## Reading

* **Transported family proofs work and are exact** (v4-verified). They close renamed order / sinz wphp at n = 96 and push mixed PHP k = 3 n = 26 / 28 under the clock.
* **Not adoptable as is,** for two reasons:
  * the adder family hole is too costly to order canonically inside a 6 s pre-route; it should be excluded from the pre-route and kept only in construct_f's fallback, or its canonical form precomputed;
  * the pre-route's pigeon / hole detection needs a cost bound for non-pigeon formulas: 7 W6 sources hit 3 s.
* **Follow-up (new row):** v7jF2 with order / sinz only in the pre-route and a 0.5 s budget on its detection, paired on these 121 sources and measured on all of W6.

## Files

* Code: `experiments/claude_x208_family_proof.py`
* Results: `experiments/results/x208-family-proof/run.jsonl`, `gate.jsonl`, `run.json`
