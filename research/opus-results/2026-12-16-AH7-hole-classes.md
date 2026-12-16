# AH7 (6 of 8 certified, 1 within 10 s): Each of AG9's eight encoded n = 64 sources has a single hole isomorphism class: all 64 holes have equal v4 canon_signed keys under pigeon-ordered literals and source-ordered local clauses. So one CDCL capacity proof plus 63 signed references certifies six of them on the original bytes, where AG9's per-hole route timed out at 120 s on all eight. wphp_commander_3_64 fits the 10 s claim: 4.89 s search plus 1.87 s v4 replay. The other five take 10.6–29.5 s of search and 5.0–14.5 s of replay. wphp_sinz_5_64 and wphp_bubble_4_64 still time out at 60 s

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH7.

## Route (`experiments/claude_ah7_hole_classes.py`)

Per source, in its own process with a 60 s CPU cap:

1. **Structure.** AF6.structure gives the pigeons and holes.
2. **Ordering.** Each hole's literals are ordered by pigeon order; local clauses and their literals keep source order.
3. **Classes.** Holes are grouped by v4's `canon_signed` key.
4. **Per class.** The first hole carries AE5's `hole_capacity` proof (CDCL plus trim against v4's sequential counter). Every other hole in the class is `{lits, c, local, ref, signed: true}`, which v4 checks by canonical signed-isomorphism comparison.
5. **Certificate.** All pigeons, all holes, Σc < #pigeons. It is an oracle-cert-4 `capacity_hall` certificate verified by **verifier v4 on the original bytes**.

**Host.** Load ≈ 5–6.

**Results files:** `run.jsonl` `67413b76…`, `run.json` `86a291f9…`.

## Result

| W6 id | source | pigeons / holes | hole classes | result | proof lines | search CPU | v4 replay | total | AG9 (one proof per hole) |
|---|---|---|---|---|---|---|---|---|---|
| 02830 | wphp_commander_3_64 | 193 / 64 | **1** | **certified** | 3,420 | 4.89 s | 1.87 s | **6.75 s** | timeout 120 s |
| 02894 | wphp_adder_3_64 | 193 / 64 | 1 | certified | 4,203 | 10.61 s | 4.98 s | 15.6 s | timeout |
| 02798 | wphp_bubble_3_64 | 193 / 64 | 1 | certified | 4,598 | 16.03 s | 7.01 s | 23.0 s | timeout |
| 02838 | wphp_commander_4_64 | 257 / 64 | 1 | certified | 8,996 | 18.51 s | 6.89 s | 25.4 s | timeout |
| 02870 | wphp_order_4_64 | 257 / 64 | 1 | certified | 8,364 | 26.97 s | 11.21 s | 38.2 s | timeout |
| 02902 | wphp_adder_4_64 | 257 / 64 | 1 | certified | 11,654 | 29.47 s | 14.55 s | 44.0 s | timeout |
| 02582 | wphp_sinz_5_64 | 321 / 64 | 1 | timeout (60 s) | — | — | — | — | timeout |
| 02806 | wphp_bubble_4_64 | 257 / 64 | 1 | timeout (60 s) | — | — | — | — | timeout |

* **Hole classes:** a single class in all 8 sources. Under source order, each W6 generator emits its holes identically up to signed renaming.
* **Bubble:** the bubble encoding certifies too (s = 3). The CDCL proof is checked directly against v4's sequential counter, so AF9's RUP-map obstruction does not apply.

## Reading

* **The per-hole factor was the whole cost.** With one proof per class, six of eight move from "no certificate in 120 s" to certified, and commander-3 meets the 10 s target.
* **Where the remaining cost sits.**
  * Search is dominated by `hole_capacity`. It tries c = 1, 2, … with a CDCL call each until UNSAT, and the c < k calls are satisfiable and wasted. Starting at c = ⌊(P − 1)/n⌋, the capacity the pigeon count implies, would skip them.
  * Replay is dominated by v4's RUP check of the one proof (3.4–11.7 k lines).
  * AG4's array checker (1.85×) and the direct capacity start would plausibly bring the k = 3 sources (adder, bubble) under 10 s. Not run here.
* **Two sources still time out.** sinz_5_64 (k = 5) and bubble_4_64 (k = 4) need a single hole proof that takes more than 60 s with CDCL. A structured proof against an aligned counter would be needed, as in AD3 / AE2.

## Files

* Code: `experiments/claude_ah7_hole_classes.py`
* Results: `experiments/results/ah7-hole-classes/run.jsonl`, `run.json`
