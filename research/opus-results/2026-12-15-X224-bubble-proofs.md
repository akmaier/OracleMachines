# X224: stored bubble proofs inside the shape route change nothing (44 vs 44: the uncertified bubble sources time out in tree / construct before the shape route), but a bubble-only pre-route certifies 8 / 12 bubble UNSAT sources (v7jF2: 6), +2 −0, at 1.7–6.5 s instead of 2.5–9.7 s; k = 4 / 5 bubble stays out of reach

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X224.

## Table (`experiments/claude_x224_bubble_proofs.py`, base `ec91fbf5`)

Bubble entries at n = 40, 52, 56, 72, 84, 88 for k = 2, 3, 4, added to X216's (n = 48 / 64 / 96), built the same way: the plain hole from the encoding function, a tree-counter CDCL refutation, X54 trim.

* 18 / 18 RUP-checked, 555 s CPU in total (k = 4, n = 72–88: 96–133 s each);
* about 64 MB, not committed; per-entry sizes and SHA-256 in `build.json`.

## Arms

* **v7jB:** X213's v7jF2 (order / sinz family pre-route, X208's construct_f) with construct_f's family proofs extended to bubble from the table. The stored proof is used only where v7j's own route order reaches the shape route, i.e. after tree / construct.
* **v7jBp:** v7jB with bubble also in the pre-route's encodings (order / sinz / bubble).

Both are paired against v7jF2, 10 s CPU, with X207's v8 replay (0 failures, 0 wrong).

**Results files:** `run.jsonl` (`27db02d9…`), `run.json` (`cd1fab71…`), `pre.jsonl` (`fd3b3365…`), `pre.json` (`7497949b…`).

## Result

### v7jB (inside the shape route) on X216's 66 commander / bubble / totalizer sources

**44 vs 44, +0 −0.** Where the shape route is reached, the stored proof replaces the CDCL class proof and saves 0.6–1.2 s:

* bubble_2_48 transformed 4.75 vs 5.37 s;
* bubble_2_64 transformed 8.16 vs 9.32 s;
* X202 bubble_2_56 6.79 vs 7.63 s.

The uncertified bubble sources (n = 72 / 96) time out in tree / construct before the shape route runs.

### v7jBp (bubble also in the pre-route) on the 12 bubble UNSAT sources

| source | v7jBp (family_shape) | v7jF2 |
|---|---|---|
| X199 bubble_2_48 plain / transformed | 1.67 / 1.81 s | 2.54 / 4.90 s |
| X199 bubble_2_64 plain / transformed | 2.62 / 3.04 s | 4.15 / 7.97 s |
| X199 bubble_2_96 plain | 5.24 s | 9.71 s |
| **X199 bubble_2_96 transformed** | **6.52 s** | timeout |
| X202 bubble_2_56 | 2.52 s | 6.24 s |
| **X202 bubble_2_72** | **3.78 s** | timeout |
| X191 fresh bubble_5_64 / 5_96, X211 bubble_4_40 / 4_88 | timeout | timeout |
| **total** | **8 / 12** | 6 / 12 |

## Reading

* **Stored proofs help only before the slow routes,** and bubble is the one encoding where that is a pure gain:
  * a bubble-only pre-route certifies every k = 2 bubble source up to n = 96, renamed or not, in ≤ 6.5 s;
  * the commander / totalizer losses of X216 came from putting those encodings in the pre-route too.
* **Not covered:**
  * k = 4 sources (X211's) are not certified: the pre-route's ordering and transport at k = 4 take too long;
  * k = 5 (X191's fresh) is not in the table.
* **Not measured here:** the bubble-only pre-route's cost on non-bubble sources whose hole sizes happen to match a bubble entry. That needs the W6 gate check X214 did for order / sinz before adoption.

## Files

* Code: `experiments/claude_x224_bubble_proofs.py`
* Results: `experiments/results/x224-bubble-proofs/build.json`, `run.jsonl`, `run.json`, `pre.jsonl`, `pre.json` (entries not committed)
