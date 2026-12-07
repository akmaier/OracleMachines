# R2: making C1 and C3 safe on arbitrary normalized CNFs

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `699eadd1`.
* **Command (242 CPU s):** `python3 -m experiments.claude_r2_safe_entry`.
* **Code:** [`experiments/claude_r2_safe_entry.py`](../../experiments/claude_r2_safe_entry.py).
  It is additive: the C1 and C3 files and `claude_template_choice.recover`
  are untouched.
* **Output:** [`experiments/results/claude-r2-safe-entry/run.jsonl`](../../experiments/results/claude-r2-safe-entry/run.jsonl).
  It holds 31 control rows followed by the 4 panel summaries.
* **Validation:** Z3, used only to validate verdicts. Signed presentation 909.

## Defect and fix

Both routes enter through `recover()`, which assumes every width-3 clause is a
table of recoverable ports. `[(1, 2, 3)]` raises `KeyError(1)`. The new entry
point is `recognize(cnf, meter)`. It is an explicit structural check that
either returns `recover()`'s format or raises a **counted** `Decline(reason)`.
It never raises anything else. `c1_route` and `c3_route` rerun the C1 and C3
decision procedures on the recognized structure. They do one recognition only,
so the old second `recover()` inside `choice_constraint` is gone.

Every condition below is checked from raw clauses. The decline reason is in
parentheses.

* **Well formed:** clauses are nonempty, literals are nonzero integers, and no
  variable repeats inside a clause (`malformed`). This rejects tautologies and
  duplicates.
* **Widths:** only widths 2 and 3 occur (`unexpected_width`).
* **Roles:**
  * a port occurs in some width-3 clause, and a bit occurs only in binary
    clauses;
  * every binary clause is one port literal plus one bit literal
    (`unrelated_binary`);
  * every port has demand rows (`port_without_demand`);
  * every port uses one sign throughout, which is its on literal
    (`inconsistent_port_sign`).
* **Tables:** the width-3 clauses partition the ports into triples
  (`overlapping_tables`).
  * A table is required iff its all-on row is present.
  * Every row of a required table must admit each exactly-one-on assignment.
    Every row of an optional table must admit all-off (`unexpected_row`).
* **Groups:**
  * each group has exactly two bits (`not_two_bit`);
  * every port demands one literal of each bit (`partial_demand`);
  * no port demands both signs of a bit (`contradictory_demand`).

**Soundness does not depend on the recognizer.**

* SAT is an explicit model checked against every original clause.
* UNSAT is an implication contradiction. Each edge comes from an original
  all-on row plus the original demand rows of its ports. Any model turns on a
  port in each required table, and that port forces its full demand.
* Ignoring other clauses only weakens the derived constraints.
* An accepted missing-row control, a required table without its all-on row, is
  recognized as **optional**, which is semantically exact. It is still decided
  SAT and checked.

## Controls: every one declines without an exception

Each control ran canonical and signed 909, except the three malformed ones,
which were not renamed.

| control | z3 | new C1 / C3 | legacy C1 | legacy C3 | charged literal visits |
|---|---|---|---|---|---:|
| `[(1,2,3)]` (Codex) | SAT | declined: port_without_demand | **KeyError** | **KeyError** | 3 |
| empty clause | — | declined: malformed | declined | declined | 48 |
| zero literal | — | declined: malformed | **KeyError** | **KeyError** | 48 |
| tautology | — | declined: malformed | declined | SAT (checked) | 50 |
| unit clause / width-4 clause | SAT | declined: unexpected_width | declined | declined | 17–30 |
| partial demand (one demand row deleted) | SAT | declined: partial_demand | **KeyError** | **KeyError** | 79 |
| contradictory demand | SAT | declined: contradictory_demand | **KeyError** | **KeyError** | 89 |
| missing all-on row | SAT | **SAT**, lift checked (table becomes optional) | SAT | SAT | 163/166 |
| unexpected row (violated by one-on) | SAT | declined: unexpected_row | declined | declined / SAT | 96–102 |
| overlapping tables | SAT | declined: overlapping_tables | declined | SAT (checked) | 59 |
| unrelated binary (bit–bit) | SAT | declined: unrelated_binary | declined | declined | 60–62 |
| inconsistent port sign | SAT | declined: inconsistent_port_sign | declined | SAT (checked) | 60–62 |
| port without demand | SAT | declined: port_without_demand | **KeyError** | **KeyError** | 75 |
| three-bit group | SAT | declined: not_two_bit | **KeyError** | **KeyError** | 89 |
| random 3-CNF (20 vars SAT, 10 vars UNSAT) | SAT/UNSAT | declined: overlapping_tables | **KeyError** | **KeyError** | 177/231 |

* The legacy routes raised an exception on 9 of the 15 control categories.
  The new routes raise none.
* **Coverage cost of strictness:** on four off-family controls, legacy C3
  returned a correct checked SAT that the new routes now decline. These are the
  tautology, overlapping tables, inconsistent port sign and one signed
  unexpected-row presentation. Each such legacy answer was sound, because its
  lift was checked, but it came from structure outside the recognized class.

## Census replay (verdicts identical to the accepted C1/C3 results)

| panel | inputs | new C1 | new C3 | legacy agreement | wrong |
|---|---:|---|---|---|---:|
| C1 censuses (canonical + signed) | 23,802 | 20,404 SAT + 3,398 UNSAT | 20,404 SAT + 3,398 UNSAT | 200/200 sampled, both routes | 0 |
| C1 opposite controls | 10 | 2 SAT, 6 opposite_orientation, 2 three_group | 6 SAT, 2 UNSAT, 2 three_group | 10/10 | 0 |
| C3 named controls | 16 | 2 SAT, 12 opposite, 2 three_group | 6 SAT, 6 UNSAT, 2 complementary, 2 three_group | 16/16 | 0 |
| C3 exhaustive (canonical) | 10,260 | 3,153 SAT + 103 UNSAT, 7,004 opposite | **7,080 SAT + 357 UNSAT, 2,823 complementary** | 200/200 sampled | 0 |

All 23,802 census inputs pass recognition. The C3 numbers match the accepted
C3 result exactly. Every SAT answer is checked on all clauses, and every UNSAT
answer has its contradiction re-derived and agrees with Z3.

## Work charged: actual literal visits

* **Components of the new meter:** recognition (each clause literal once, plus
  binary rows and table rows on indexing), constraint building, 2-SAT clause
  literals, lift assignments, and the final clause-check literals. Implication
  edges checked are reported separately.
* **C1 censuses, 23,802 inputs:** 7,574,052 charged in total, at most 780 per
  input. Of that, recognition is 5,107,536, the clause check 1,675,008 and
  the lift 328,056.
* **Comparison on the same 200 sampled census inputs:**
  * the new C1 charges 29,378;
  * legacy C1 visits 88,759 literals, measured by a counting proxy that counts
    every literal yielded by iterating a clause and includes its second
    recovery;
  * legacy C3 visits 50,636 against the new C3's 30,868.
* **Remaining gap:** the legacy proxy misses indexed accesses (`c[0]`) and
  `len`, so it is a lower bound on the legacy work.

## Limits

* `recognize` covers exactly the generated selector representation: widths 2
  and 3, two-bit groups, full demands and disjoint tables. Anything else
  declines.
* Legacy comparison covered the first 200 inputs of each large panel and all
  inputs of the small ones.
* Recognition is linear in input size plus a union-find over bits. Its cost is
  included in the charged totals above.
