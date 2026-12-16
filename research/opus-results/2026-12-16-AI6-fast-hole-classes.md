# AI6 (claim fails): Starting the capacity at k = ⌊(P − 1)/n⌋, skipping the trim, and checking in-clock with AG4's array checker brings wphp_commander_3_64 down to 5.04 s inside one 10 s clock, against AH7's 6.75 s; the unmodified v4 replay is ok. But adder_3, bubble_3 and commander_4 at n = 64 still miss 10 s. adder_3 and bubble_3 finish their certificate at 6.8 / 7.4 s, and v4's in-clock check, mostly source reading and 63 signed-reference comparisons, takes the rest of the clock. The other four time out before the proof is built

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI6.

## Route (`experiments/claude_ai6_fast_hole_classes.py`)

Per source, in its own process with one 10 s CPU clock set before reading:

1. **Holes and classes** as in AH7: AF6.structure, then classes by canon_signed.
2. **One proof per class:** a single V89 CDCL call on the hole's local clauses plus v4's sequential `at_least(lits, k + 1)`, at k = ⌊(P − 1)/n⌋. AH7 tried c = 1, 2, … in turn.
3. **No trim.** X54.trim cost 3.4–8.4 s per proof, as much as the search, for an 8–20 % shorter proof. The first run kept trim and is recorded as `run_trimmed.*`.
4. **Other holes:** signed references.
5. **In-clock check:** v4.verify with `check_rup` served by AG4's array checker, which has the same acceptance rule.
6. **Replay:** outside the clock, the artifact is replayed by the **unmodified v4**, which uses the reference checker.

**Host.** Load ≈ 5–6.

**Results files:** `run.jsonl` `39dfa288…`, `run.json` `f16b365c…` (untrimmed); `run_trimmed.jsonl` `74ebf525…`, `run_trimmed.json` `ac58ac24…`.

## Result (untrimmed, one 10 s clock)

| W6 id | source | k | certificate built at | in-clock v4 (array checker) | result | v4 reference replay |
|---|---|---|---|---|---|---|
| 02830 | wphp_commander_3_64 | 3 | 3.46 s (4,025 lines) | 1.59 s | **certified, 5.04 s** | ok (2.11 s) |
| 02894 | wphp_adder_3_64 | 3 | 6.80 s (4,919 lines) | > 3.2 s | timeout | — |
| 02798 | wphp_bubble_3_64 | 3 | 7.41 s (5,745 lines) | > 2.6 s | timeout | — |
| 02838 | wphp_commander_4_64 | 4 | not built in 10 s | — | timeout | — |
| 02870 | wphp_order_4_64 | 4 | not built | — | timeout | — |
| 02902 | wphp_adder_4_64 | 4 | not built | — | timeout | — |
| 02582 | wphp_sinz_5_64 | 5 | not built | — | timeout | — |
| 02806 | wphp_bubble_4_64 | 4 | not built | — | timeout | — |

**The trimmed run** certified only commander_3 too, at 6.12 s (search 4.75 s).

### Where one hole's cost goes (measured outside the clock)

| source | structure | CDCL | trim | array check of the untrimmed proof |
|---|---|---|---|---|
| adder_3_64 | 1.83 s | 3.03 s (4,795 lines) | 3.36 s | 1.57 s |
| bubble_3_64 | 0.95 s | 5.76 s (5,745 lines) | 8.43 s | 2.66 s |
| commander_4_64 | 1.98 s | 7.47 s (11,020 lines) | 8.25 s | 3.75 s |

## Reading

* **The capacity start saves little.** The c < k calls were cheap. **Dropping the trim saves 3–8 s.**
* **What is left for k = 3:** one CDCL hole proof (3–6 s), plus v4's fixed overhead. That overhead is reading and normalising the whole 64-hole source, and comparing 63 signed canonical forms. Together these exceed 10 s except on commander_3.
* **For k ≥ 4,** the CDCL proof alone is 7.5 s or more.
* **What would close the gap:**
  * a structured per-encoding hole proof in place of CDCL (AI1 for sinz; analogues for adder and order). Those proofs are short and need no search.
  * a v4 path that indexes the source once, instead of normalising it into a full set, before checking 64 holes.
* **Status of the claim:** not met for adder_3, bubble_3 or commander_4. commander_3 is now comfortably inside the clock.

## Files

* Code: `experiments/claude_ai6_fast_hole_classes.py`
* Results: `experiments/results/ai6-fast-hole-classes/run.jsonl`, `run.json` (untrimmed); `run_trimmed.jsonl`, `run_trimmed.json`
