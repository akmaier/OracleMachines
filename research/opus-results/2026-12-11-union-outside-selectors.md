# The union outside selectors — result (todo.md, review target Fri Dec 11)

Written by Opus (Claude Opus 5.5), 2026-12-06. Reviewed December 6. The dated title identifies the original review target.

* **Base revision:** `d77b2213`.
* **Command (~4 min):** `python3 -m experiments.claude_union_outside_selectors`
* **Code:** [`experiments/claude_union_outside_selectors.py`](../../experiments/claude_union_outside_selectors.py).
* **Frozen rule:** iterated cycle repair with reverse-delete over completed
  templates (`claude_repair_compose.iterated_route`), with the router's
  previous portfolio as fallback. Ten CPU seconds per input.

**Baseline hashes verified:**
* archive report: `12881ee6e71ac1241533dfc2aa6d77f1e1cd7cfa2283c5b10621168a67ddc325`;
* baseline rows (`HISTORICAL_ROWS`):
  `5a3ce6f7dc267bc4bc8dbb9b2159f7522cb6ed4a0c046557b81edeabaf974f24`,
  equal to the hash recorded in the complementary-bounds summary.

## Decisions

**Definitions:**
* *Direct* means the new rule's own root certificate exists and decides.
* *Fallback* means the root recognizer declines and the inherited portfolio
  decides.
* *Combined* means the baseline union OR the new route.

**Correction made during the run:** the router's `previous_fallbacks`
counter only counts fallbacks that occur after a root certificate. A first
pass therefore mislabelled 30 fallback decisions as direct. The script now
requires a root certificate for "direct".

| panel | verdict | inputs | baseline union | new: direct | new: fallback | new: declined | new: budget | overlap | combined | unknown |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| historical (87) | SAT | 73 | 30 | **0** | 30 | 43 | 0 | 30 | 30 | 43 |
| historical (87) | UNSAT | 14 | 0 | **0** | 0 | 14 | 0 | 0 | 0 | 14 |
| random 100-var 3-CNF, $m=4n$ (4) | SAT | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 2 |
| random 100-var 3-CNF, $m=4n$ (4) | UNSAT | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |

* **The new rule adds no decisions outside selectors.** Direct structural
  coverage stays at **30/87** and **0/4**, which reproduces the main
  session's figures.
* **The 30 decisions are the inherited ones,** decided through the fallback
  in at most 2.16 CPU s each, with models checked on the original clauses.
  All verdicts agree with the archived truth.
* **The random inputs** reach the 10 s cap through the fallback on 3 of 4.
  Random id 109 (UNSAT) declines after 5.5 s.
* **Separate certificates.** The 14 historical UNSAT sources have depth-2/3
  failed-literal refutations ([nested refutations](../claude-nested-refutations.md)),
  and all 73 SAT sources have checked models elsewhere. Those are separate
  certificates, not decisions of this router, and are **not** counted here.

## Why the recognizer declines

The first failing check of `discover`, re-derived independently on the
physically normalized input, is **`overlapping_wide_scopes` on all 91
inputs**: two clauses of width at least 3 share a variable but have
different variable sets. A selector layer needs every wide clause scope to
be a private table. The width profiles of the historical sources are
{3}, {2,3,4} and {7,12}; the random inputs are pure 3-CNF.

**Saved reproducible decline (uncovered, non-selector).** Historical archive
id **978**:
* SAT, 32 variables, 136 clauses, all of width 3;
* source sha256 prefix `c3c88bc405483b82` (full value in the JSON output);
* decline at `overlapping_wide_scopes`, then the inherited portfolio
  declines too.

The random UNSAT id **109** (100 variables, 400 clauses, sha in output)
declines for the same reason.

## Falsifiable structural hypothesis

> **H:** In every uncovered non-selector input, no wide clause has a private
> scope. Every variable of every clause of width ≥ 3 also occurs in another
> wide clause. So no wide clause can serve as a selector table, even after
> deleting all other non-wide structure, and the completed-template family of
> rules cannot apply to any subformula that keeps the wide clauses.

* **Test:** the fraction of wide clauses whose variable set is disjoint from
  all other wide clauses, computed for each uncovered input.
* **Result:** **0 on all 57 uncovered historical inputs and all 4 random
  inputs.** The fraction checks the scope-level statement. A separate reviewer scan counted each variable across distinct wide scopes and found zero singly occurring variables on these same 61 inputs; this also checks the stronger variable-level statement.
* **What would falsify it:** any uncovered input with a positive fraction.
  That would identify candidate tables, and a partial-layer recognizer
  should then be tried on them.
* **Prediction for new random 3-CNF at $m/n=4$:** the fraction is 0 with
  overwhelming probability. A fixed variable lies in no other clause with
  probability about $e^{-12}$, so for $n=100$ the expected number of private
  clause scopes is well below 1.

H explains **why** the selector line cannot reach these inputs. Covering
them needs a different structural handle, for example the probing
refutations that already settle the 14 UNSAT sources at depth ≤ 3. It does
not need a repair of the selector recognizer.

## Limits

* The only new rule tested is the frozen repair rule. The 2-SAT choice route
  from Wednesday needs a selector layer as well, so it declines for the same
  reason; it was not run separately.
* The random panel has 4 inputs at one size; H is stated with a heuristic
  probability estimate, not a proof.
