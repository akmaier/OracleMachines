# X57: pair-first as a SAT route under one clock

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X57 (SAT witness, after X47 / X49 / X53 / X56).

## Policy (frozen at `880411ce`, `experiments/results/x57-pair-first-route/manifest.json`)

* **Clock:** one cold process, RLIMIT_CPU = 10 s.
* **Steps:**
  1. **sat-shape.** One pass over clause lengths. The longest length L that occurs at least L + 1 times must have count c with L | c and 1 ≤ c/L ≤ 8, i.e. a tight PHP sibling with m = k·n.
  2. **pair-first.** If the source is sat-shaped: X53's oracle matching, seed mode `pair` (5.5 s slice) then `any` (1.0 s slice). The model is checked by `verify_model.py` on the bytes.
  3. **Otherwise** X56's worker runs unchanged (P0 → X47 pre-filter / construct → X1 w6order) on the same clock.
* **Slices.** Set before freezing from unsliced pair-first times on five W6 SAT siblings (1.4–5.6 s); a first 2.0 s slice was too short.
* **Panel.** The 82 W6 sources X47 did not certify, plus every sat-shaped SAT source: 270 in all.
* **Paired design.** Paired with X56, interleaved, 2 repeats.
* **Command:** `python3 -m experiments.claude_x57_pair_first_route run W6DIR`

## Result

| | X56 | **X57** |
|---|---|---|
| certified runs (of 540) | 379 | **394** |
| sources certified at least once | 190 | **197** |
| sources where the arm certifies more often | 0 | **8** |
| wrong | 0 | 0 |

* **8 : 0 for X57.** The exact sign test gives p = 0.008.
  * The 8 gains are 6 `wphp_adder_sat_*`, 1 `wphp_bubble_sat_*` and 1 `wphp_order_sat_*`.
  * These are tight SAT siblings whose model X56 finds by no route within 10 s.
* **No losses.** Spending up to 6.5 s on pair-first did not cost any source that X56 certifies.
  * Most sat-shaped SAT sources are solved by pair-first itself: 204 runs by `pair` and 16 by `any`.
  * The rest fall back to v67 / CDCL as before.
* The pair-first certificates take at most 6.0 s in total.
* **Still open in both arms:** 73 of the 270, mostly UNSAT or non-PHP SAT sources that the policy did not target.

## Consequence

* **Pair-first is a measured, safe SAT route under one clock.** With X56 (and through it X47's construct), the one-clock policy now has explicit routes for both sides of weak PHP:
  * family construct and shape certificates for UNSAT;
  * oracle matching with pair / whole-set seeds for SAT siblings.
* A full-panel paired run of the combined policy (X57 on all 3,500) would give the next total.

## Files

* Code: `experiments/claude_x57_pair_first_route.py`
* Manifest: `experiments/results/x57-pair-first-route/manifest.json`
* Results: `experiments/results/x57-pair-first-route/run.jsonl`, `run.json`
