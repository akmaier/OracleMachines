# Y9: ambiguous rows: 4 equally cheap local matches per row; interface propagation picks the extending one in O(r), naive matching needs up to 2·4^r checks

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task Y9 (December 12 review, after X4).

## Construction (`experiments/claude_y9_ambiguous_rows.py`)

* **Template rows.** There are r rows. Row j has role variables a_j, b_j and the row clauses (a_j ∨ b_j), (¬a_j ∨ ¬b_j).
  * Under the presentation's sign flips, this xor gadget has **4 local matches** to the template: swap a and b, and negate both.
  * All 4 have identical local clause images, so a row is **locally indistinguishable**.
  * Every one of the 54 presentations below has exactly 4 candidate matches per row (`local_matches_per_row` = [4]).
* **Interfaces shared between rows:**

| variant | interface | consequence |
|---|---|---|
| `asym` | (a₀), (¬a_j ∨ a_{j+1}) | only one match per row extends; SAT, model a_j = 1 |
| `asym_un` | `asym` + (¬a_{r−1}) | UNSAT |
| `sym` | (a₀ ∨ b₀), (¬a_j ∨ a_{j+1} ∨ b_{j+1}), (¬b_j ∨ a_{j+1} ∨ b_{j+1}) | symmetric; every match extends (the control) |

* **Presentation (maps withheld).** Per row a hidden swap a_j ↔ b_j, then a random relabelling of all variables, random signs and a clause shuffle. Seeds are `y9:variant:r:s`, with r = 4–24 and three seeds each: 54 presentations.
* **The matchers.** Both recognise rows locally (variable pairs carrying two complementary binary clauses) and order them along the interface path, trying both directions. Each outputs a role map and **transports the template witness through it.** The transported witness is checked against every clause of the presentation: an original-clause model for SAT, or the unit-chain RUP refutation for UNSAT via `verify_certificate.check_rup`.
  * **naive** tries every combination of local matches until the transported witness checks; worst case 2·4^r checks, stopped at 10 s.
  * **propagate** fixes row 0 by the interface unit (when there is one), then each next row by the interface clause it shares with the fixed previous row. It backtracks over a row's candidates when the next row has none.
    * A first version without backtracking failed on 4 / 18 symmetric chains: there, a negate-both match of row 0 does not occur in the interface clauses.
* **Comparator:** V89 CDCL on the presentation.
* **Command:** `python3 -m experiments.claude_y9_ambiguous_rows`
* **Base:** `15f67e5c`.
* **Cost:** about 2.5 min.
* **Results file:** `run.json` sha256 `0545c473…66c`.

## Result

| variant | r | naive (checks / result) | propagate (decisions / checks / CPU) | CDCL |
|---|---|---|---|---|
| asym | 4 | 6–81 / certified | 4–11 / 1–2 / ≤ 0.2 ms | SAT, < 0.1 ms |
| asym | 8 | 6–21,574 / certified (≤ 0.2 s) | 8–19 / 1–2 / ≤ 0.3 ms | SAT |
| asym | 12–24 | 0.34–0.83 M / **timeout at 10 s** (all 12) | 12–43 / 1–2 / ≤ 1.0 ms | SAT, ≤ 0.3 ms |
| asym_un | 4–24 | 1 / certified (all 18) | r / 1 / ≤ 0.8 ms | UNSAT |
| sym | 4–24 | 1 / certified (all 18) | r–25 / 1 / ≤ 0.5 ms | SAT |

* **A locally indistinguishable pair (in fact 4 matches) that only one choice extends.** In `asym` the interface clause (¬a_j ∨ a_{j+1}) accepts exactly one of row j + 1's four matches, given row j's.
  * A transported model under any other choice falsifies an interface clause in the presentation. That is why the naive search needs up to 2·4^r checks: the path has 2 directions, and up to 4^r match combinations.
* **The cost bound for the ambiguity parameter a** (local matches per row, a = 4 here):

| matcher | checks | decisions |
|---|---|---|
| naive validation of whole maps | up to 2 · a^r | — |
| interface propagation | at most 2 (one per direction) | at most 2 · a · r (with backtracking, only when the starting row is not fixed by a unit) |

  * Measured: propagate needs ≤ 43 decisions at r = 20 and ≤ 2 checks everywhere.
* **When ambiguity is harmless:**
  * in the symmetric control, any match extends (naive certifies with 1 check);
  * for the UNSAT chain, any map works, because the presentation is refuted by unit propagation alone, so every transported RUP proof checks. This matches X4: any automorphic correspondence gives a valid refutation.
* **Whole-source gain under 10 s.**
  * Against naive matching: propagation certifies all 54 presentations in ≤ 1 ms, while naive matching times out on all 12 `asym` presentations with r ≥ 12.
  * **Against CDCL there is no gain on these synthetic chains:** CDCL decides each in ≤ 0.3 ms. The gain is in validating a correspondence (transporting a witness through a map), not in deciding the formula.

## Consequence

* **Correspondence search must validate at shared interfaces, not row by row.** With a local matches per row, choosing locally and validating at the end is exponential in the number of rows (a^r). Propagating along the interface is linear, given a start that the interface fixes or a bounded backtrack.
* **For refutation-only transport, the ambiguity in these chains is harmless** (as in X4). For model transport it is decisive.
* **Open: a source where the interface does not fix each next row in one step.** For example, two-row lookahead interfaces, which push propagation toward a^w for interface width w. The bound then depends on w, not r.

## Files

* Code: `experiments/claude_y9_ambiguous_rows.py`
* Result: `experiments/results/y9-ambiguous-rows/run.json`
