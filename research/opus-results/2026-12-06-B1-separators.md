# B1 — Small interfaces in the 61 non-selector misses: a counted zero

Written by Opus (Claude Opus 5.5), 2026-12-06. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~1 min):** `python3 -m experiments.claude_b1_separators`
* **Code:** [`experiments/claude_b1_separators.py`](../../experiments/claude_b1_separators.py).
* **Inputs:**
  * the 57 historical sources left undecided by the union: `HISTORICAL_ROWS`
    archive rows with `union = None`, 43 SAT and 14 UNSAT, with archive
    sha256 `12881ee6…dc325` verified;
  * the 4 random 100-variable 3-CNF controls (`scaling_source(100, id)` for
    ids 0, 1, 38, 109).

  Archive id 978 is processed first. All work is on the raw CNF after
  physical normalization.

## Method

* **Primal graph.** Variables are adjacent when they share a clause. A
  variable set separates the clause–variable incidence graph, apart from
  clauses whose variables all lie in the set, exactly when it separates the
  primal graph.
* **Per input:**
  * articulation points;
  * **every** two-variable separator, by deleting each of the
    $\binom{n}{2}$ pairs and counting components, classified as *trivial*
    (one side is a single variable) or *balanced* (all sides have at least
    2 variables);
  * vertex connectivity $\kappa$ and minimum degree $\delta$.
* **Cost.** Recognition CPU, including the unsuccessful exhaustive pair
  search, is charged against the 10 s budget.
* **Comparator.** `bridge_portfolio` from
  [`cnf_block_forest_join`](../../experiments/cnf_block_forest_join.py), with
  bridges and two-port cores, under the same budget.

## Result: zero qualify

| quantity | value |
|---|---|
| inputs | 61 (57 historical: 43 SAT and 14 UNSAT; 4 random: 2 SAT and 2 UNSAT) |
| with an articulation point | **0** |
| with any two-variable separator, trivial or balanced | **0** |
| with a balanced two-variable separator | **0** |
| primal vertex connectivity $\kappa$ (count) | 4 (2), 5 (1), 6 (5), 7 (2), 8 (5), 9 (10), 10 (12), 11 (14), 12 (7), 13 (3) |
| $\kappa = \delta$ (connectivity equals minimum degree) | **61 / 61** |
| recognition CPU per input (max) | 0.62 s, all within budget |
| block-forest join | **declined 61 / 61**, no decisions |

* **Archive 978** (SAT): 32 variables, 136 clauses, $\kappa=\delta=10$,
  sha256 prefix `c3c88bc405483b82`; no separator of size at most 2.
* **No boundary table is produced**, because there is no candidate. The
  boundary-table code (an exact per-assignment SAT table for each side,
  checked against Z3 on the whole formula) is in the script and runs on the
  first hit if the input set changes.

## Interpretation and handoff to B2

* **Maximally connected.** Every one of the 61 primal graphs has
  $\kappa=\delta$, the maximum possible. The cheapest vertex cut is always as
  large as the smallest variable neighbourhood, at least 4 here, and up to 13.
  A two-variable interface, or even a single variable bridging two
  components, does not exist in this panel.
* **The excluding condition for B2** is $\kappa\ge4$, measured; in fact
  $\kappa=\delta\ge4$. B2's positive controls must therefore be built with
  $\kappa\le2$ at the same sizes, 32–100 variables. That is easy to do, for
  example two random 3-CNF halves sharing two variables. It confirms that the
  archive is excluded by connectivity, not by the message machinery.
* **Untested.** A size-2 separator in the *incidence* graph that keeps some
  clauses shared is equivalent here, as stated above. Separators of size 3
  are not covered by B1's scope, and with $\kappa\ge4$ there are none.

## Limits

* Only vertex separators of the primal graph up to size 2 (exhaustively),
  plus the exact connectivity value. Whether the minimum cuts of size
  $\kappa$ are all trivial, meaning neighbourhoods of minimum-degree
  variables, was not checked.
* `bridge_messages` was not run separately. It operates on the template-bank
  matrix representation, not on raw CNF graphs, and needs bridges, of which
  there are none here.
