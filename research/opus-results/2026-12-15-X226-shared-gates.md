# X226: on W6 the gate stack costs 0.01 s per source (median) and over 1 s on only 25 large formulas (max 2.14 s); 97 % of the family gate's cost is X60.holes_of on sources where it does not fire; the one exact saving available (second ordering detection: fast_detect == V95.detect on all 3,500) is 0.03 s and does not move the clock-edge sources

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X226.

## Profile (`experiments/claude_x226_shared_gates.py profile`, base `cb527717`)

Every gate that v7k16's chain still runs was timed **alone on one parse** for all 3,500 W6 sources:

* fast_detect, and X201's V95.detect;
* X204's direct drop_pred model;
* X214's family gate, in its 1 s slice;
* X212's hall gate;
* Y2.sat_shape_v4;
* X187's transcript gate (which_gate2).

Each gate ran in a 4 s slice, in 3 processes. **Results files:** `profile.jsonl` `4b36e8f8…`, `profile.json` `b3039e20…`.

| gate | fires | CPU total | median | max | over 0.5 s |
|---|---|---|---|---|---|
| fast_detect | 15 | 32.4 s | 0.001 | 0.30 | 0 |
| V95.detect | 15 | 27.7 s | 0.001 | 0.26 | 0 |
| drop_pred direct | 6 | 30.2 s | 0.001 | 0.31 | 0 |
| **family** | 36 | **135.1 s** | 0.003 | **1.08** | **18** |
| hall | 24 | 47.0 s | 0.001 | 0.31 | 0 |
| sat_shape | 324 | 5.1 s | 0.000 | 0.05 | 0 |
| transcript | 271 | 163.6 s | 0.003 | 0.41 | 0 |

Across all gates, no slice ran out and no gate raised an error.

* **The chain's gate sum per source** (everything except fast_detect, which v7k16 runs first):
  * median 0.01 s;
  * over 1 s on 25 sources, over 2 s on 1;
  * max 2.14 s (wphp_adder_4_64, 340 k clauses).
* **The 25 are all large formulas:** wphp at n = 64 and wphp_4_5 / sat_4_5, orderings at n = 60, complete_q5_11, wphp_subset_5_4, complete_q4_renamed_12.
  * The list includes the clock-edge sources of X214 / X227: wphp_sinz_5_64, wphp_commander_3_64, wphp_sat_4_5, complete_q4_renamed_12.
* **fast_detect and V95.detect return equal values on all 3,500 sources.** v7k16 runs both: fast_detect first, then V95.detect again inside X201's step.
* **The family gate:** 131.3 of its 135.1 s are spent on sources where it does not fire. On the six sources split by component:

  | component | CPU |
  |---|---|
  | W84.pigeon_family | 0.01–0.12 s |
  | X56.p0 | ≤ 0.03 s |
  | **X60.holes_of** | **0.12–0.89 s** |

  The decline comes after holes_of, from:
  * one hole (orderings, f2 graphs);
  * a family of size 1 (complete_q5);
  * X213.possible failing (adder, commander, bubble, totalizer holes).

## v7k17 (the exact saving) vs v7k16

**v7k17** = v7k16 with X201's V95.detect answered from v7k16's own fast_detect result. This is equal by the profile and by X222's construction, so decisions and certificates are unchanged.

**Run:** paired on the 25 largest gate-sum sources plus X227's clock-edge sources (28 sources), 3 alternating runs each, X207's v8 replay. **Results files:** `pair.jsonl` `5a5ab3fd…`, `pair.json` `007f4af1…`.

| | v7k17 | v7k16 |
|---|---|---|
| certified (of 84 runs) | 50 | 51 |
| CPU on the 50 runs both certify | 311.2 s | 317.6 s |
| median saving per run | 0.031 s | |
| replay failures | 0 | 0 |

**The one difference** is wphp_sinz_5_64 in run 2: v7k17 timed out, while v7k16 certified at 9.09 s. Across the three runs this source certifies at 7.3–9.1 s, so run-to-run spread (about 1.8 s) is about 60 times the saving. It is clock-edge noise, not an effect of the memo.

Every other source certified in all 3 runs in both arms, or failed in all 3 in both arms. The 12 that fail in all runs time out in both arms: wphp adder / commander / bubble at n = 64, complete_q5, wphp_4_5 and others.

## Reading

* **The gate stack is not where v7k16's clock goes.** Gates cost 0.01 s per source on almost all of W6, and 1–2 s only on the 25 largest formulas.
* **On the clock-edge sources, run-to-run spread is larger than the gates' cost.** wphp_sinz_5_64 ranges over 7.3–9.1 s; complete_q4_12 switches between v67 at 8.0 s and CDCL at 9.2–9.5 s.
* **A shared feature pass would save at most the duplicated parts:**
  * pigeon_family and p0 are already cheap;
  * the second ordering detection is worth 0.03 s;
  * holes_of is not computed by any other gate.
* **The only sizeable item is X60.holes_of on non-firing sources** (up to 0.9 s). Two ways to save it:
  * an exact pre-check that predicts a decline from cheaper data, e.g. a single hole, or no hole size matching a pre-route encoding;
  * running the family gate after the cheaper routes that already decline these sources.

  Either needs a W6 check of decision equality. No measured certification depends on it here.
* **v7k17 is not adopted as a separate step.** Its saving is exact but negligible. It can be folded into the next consolidation, with no verdict change expected.
* **A 0.5 s total gate budget (X221's alternative) is ruled out:** it would cut off the family gate where it fires on large formulas (wphp_sinz_5_64 at 0.77 s, wphp_order_3_64 at 0.71 s), and those sources are certified only through it.

## Files

* Code: `experiments/claude_x226_shared_gates.py`
* Results: `experiments/results/x226-shared-gates/` (`profile.jsonl`, `profile.json`, `pair.jsonl`, `pair.json`)
