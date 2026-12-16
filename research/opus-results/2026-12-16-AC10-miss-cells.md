# AC10: X253's 28 joint misses fall into 7 cells of v7k23's nine frozen gate predicates. Four of them also contain a solved sibling, so the gates do not separate misses from decisions there. The largest is the all-false cell: 9 misses (php_mix k = 3 n = 35, and four wphp encodings at n = 116) plus 2 solved siblings. 7 of 512 signatures occur; several of the rest are definitionally impossible

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC10.

## Method (`experiments/claude_ac10_miss_cells.py`, base `80245d1c`)

**Frozen gates:** the nine predicates v7k23 (X253's candidate) evaluates before choosing a route, each run alone on one parse (30 s cap, no clock otherwise). The signature bit order is as listed:

| # | gate | predicate |
|---|---|---|
| 1 | ordering | X222.fast_detect |
| 2 | drop_pred | X204.direct gives a model |
| 3 | adder | X198 recognition with X235's seed retries, only with unit clauses |
| 4 | family | X214.detect with v7k23's gate |
| 5 | hall | X212.gate |
| 6 | random | X125.random_cnf |
| 7 | threshold | X257: pure 3-CNF, clauses / variables ≥ 4.1 |
| 8 | sat_shape | Y2.sat_shape_v4 |
| 9 | transcript | X187.which_gate2 |

**Sources:**
* X253's 28 rows that neither v7k23 nor v7j decided (hashes checked against the frozen ledger);
* one solved sibling per represented family: the first row decided by both arms, or by v7k23 where v7j decides none of the family (ordering).

**Known status:** the ledger's truth label; for random rows, AC1's checked offline verdicts.

**Results files:** `run.jsonl` `05e040ac…`, `run.json` `51e0be5b…`.

## Result

**Status of the 28 misses:**

| family | status | count |
|---|---|---|
| random3 | UNSAT (AC1, checked proofs) | 12 |
| wphp | UNSAT | 6 |
| php_mix | UNSAT | 5 |
| ordering | UNSAT | 2 |
| ordering (drop_pred) | SAT | 2 |
| shaped Hall | SAT | 1 |

**The cell partition** (signature = gate bits in the order above):

| signature | gates that fire | misses | solved siblings | members |
|---|---|---|---|---|
| 000000000 | **none (all-false)** | **9** | 2 | php_mix 3_35_0 … 3_35_4; wphp totalizer_3_116, commander_2_116, bubble_2_116, adder_3_116; siblings shaped Hall unsat_400_0.5_0, php_mix 2_9_0 |
| 000001100 | random, threshold | 11 | 1 | random3 200_* (11); sibling random3 200_0 |
| 000001000 | random | 1 | 0 | random3 164_15 (ratio 4.0, below the threshold) |
| 000010000 | hall | 1 | 0 | shaped Hall sat_345_2_2 |
| 000100000 | family | 2 | 1 | wphp sinz_3_116, order_3_116; sibling wphp sinz_3_20 |
| 010000010 | drop_pred, sat_shape | 2 | 0 | ordering 155_drop_pred, 160_drop_pred |
| 100000000 | ordering | 2 | 1 | ordering 160_transformed, 160_renamed; sibling ordering 52_transformed |

* **Collisions** (a miss cell that also holds a solved sibling): 4 of 7. These are all-false, random+threshold, family and ordering. In these cells the gates route misses and decisions alike; what separates them is size and the route's cost:
  * orderings at n = 160 vs 52;
  * wphp at n = 116 vs 20;
  * random at n = 200, within the same cell.
* **Cells with misses only:** 3. These are random below the threshold, hall, and drop_pred + sat_shape.
* **The all-false cell** holds the 5 php_mix and 4 of the 6 wphp misses. No gate fires on them:
  * the family gate only accepts order / sinz hole sizes in v7k23;
  * X251's table (v7k23t) would move the php_mix rows to the family cell, where they are decided (X251: 220 / 220).

**Measured vs possible:** 7 of the 2⁹ = 512 signatures occur on these 35 sources. Empty does not mean impossible, but some combinations are impossible by the gates' own definitions:

| implication | reason |
|---|---|
| threshold ⇒ every clause has width 3 | its definition |
| threshold excludes adder | adder needs unit clauses |
| threshold excludes ordering, drop_pred and family | those need binary plus long clauses, or pigeon clauses longer than 3 |
| random excludes ordering / drop_pred / adder | X125.random_cnf requires a single clause width |
| drop_pred excludes ordering | fast_detect needs all predecessor clauses |

Every other empty signature is only unmeasured on this panel.

## Reading

* **The misses are not one cell.** Seven gate cells cover them, and in four the same cell also contains a decided source. There the misses are cost frontiers within a route, already measured:

  | cell | frontier |
  |---|---|
  | orderings | reading the input, X242 |
  | random | proof and check length, AC1 |
  | wphp family | pre-route time, X256 |
  | php_mix | class-proof cost, removed by X251's table |

* **Uncovered by any current gate:** wphp totalizer / commander / bubble / adder at n = 116, which fall in the all-false cell even under X251's table (built for k = 3, n ≤ 41 only).

## Files

* Code: `experiments/claude_ac10_miss_cells.py`
* Results: `experiments/results/ac10-miss-cells/run.jsonl`, `run.json`
