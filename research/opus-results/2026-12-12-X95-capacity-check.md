# X95: X88's failed completions are degenerate structures, not a weak capacity probe

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X95 (SAT witness, after X88).

## Premise and check

* **The premise.** The X95 row (and X88's first doc) assumed that X88's UP capacity probe over-estimates capacity on adder, order and binary / product AMO holes. On that reading, the 39 W24 SAT sources ending in `complete failed` or `timeout` would be fixed by a searched capacity.
* **The check.** Before building that arm, the 39 failures were examined (`experiments/claude_x95_capacity_check.py`). For each source it records:
  * X60's `holes_of` structure;
  * X88's UP capacity;
  * the capacity by V89 CDCL on the hole's local clauses: the largest c ≤ 4 with the first c hole literals true and the rest false still satisfiable, or −1 when none is;
  * V89 on the whole formula.
* **Run.**
  * One process, no clock, load about 5.
  * It reached 19 of the 39 sources before its 15 min cap; the 19th, `adder_3_201_1`, took 703 s in the whole-formula CDCL.
  * The other 20 are the `_renamed` twins and the larger sizes of the same generators.
  * **Base:** `dbd4d78d`.
  * **Results file:** `check.txt` sha256 `ed69683b…fe44`.

## Result: the premise does not hold

| sources (19) | pigeon clauses | holes | share of clauses in the hole | UP capacity | CDCL capacity | whole formula |
|---|---|---|---|---|---|---|
| W21 q3 / q5 / q7 binary and product noise0 SAT (10) | 1 | 1 | 99.9–100 % | 1 | −1 | SAT (≤ 0.15 s) |
| W23 adder_3_39 / 99, order_3_39 / 99 (8) | 1 | 1 | 99.9–100 % | 1 | −1 | SAT (≤ 2.5 s) |
| W23 adder_3_201 (1) | 1 | 1 | 100 % | 1 | −1 | SAT (703 s) |

* **These are not pigeonhole instances.** They are single cardinality constraints with side conditions (W21's planted at-most-one over q groups; W23's at-most-k with one extra clause). X60's `holes_of` turns the single long clause into one "pigeon" and the rest of the formula into one "hole".
* **The UP probe says 1, which is formally right:** one literal of the long clause true, the rest false, gives no UP conflict. CDCL shows that no assignment of that form (first c literals true, c ≤ 4) is satisfiable. The model needs a specific literal of the long clause, not "any c of them".
* **A searched capacity would therefore turn `complete failed` into `no placement`,** gaining 0 models on these sources. The arm was not built.

## Correction to X88

* X88's doc said that adder, order and binary / product failures came from a UP probe over-estimating capacity. That is wrong for every failure examined: they are degenerate one-pigeon, one-hole structures.
* X88's doc and row are corrected to say so. X88's measured results (18 / 18 totalizers, 82 / 226 W24 SAT, 0 wrong) are unchanged.

## Consequence

* **The hole-guided model (X88) applies only where `holes_of` finds a genuine pigeon family** (several pigeons, several holes).
* A guard of at least 2 pigeons and 2 holes would decline these degenerate inputs at once instead of trying a completion. They fall through to pair-first or CDCL, which v3 / v5 already use for them.
* No SAT witness for W24 is gained here. The remaining X88-uncovered SAT sources (random3, planted3, v54, q* noise1) have no hole structure at all.

## Files

* Code: `experiments/claude_x95_capacity_check.py`
* Result: `experiments/results/x95-capacity-check/check.txt`
