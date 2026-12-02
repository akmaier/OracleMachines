# Matching disjoint rows when a sharing component can split

The solver now decides all twelve shuffled slack formulas that exceeded the 128-vertex fallback. In each of six pairs of formulas, adding one exclusion changes the answer from SAT to UNSAT. The earlier component count gives the same bound on both sides of each edit. The union of permitted row pairs distinguishes them. [Query ledger](../experiments/results/cnf-slack-matching/build.json) · [Source checks](../experiments/results/cnf-slack-matching/replay.json).

## What the row matching certifies

On a verified signed rectangle, choose one satisfied demand literal in each of the $h$ rows. In a column with no permitted triangle, at most two rows can choose that column. Every occupied column then contains either one row or one pair. If there are $w$ columns, a placement needs at least $h-w$ disjoint row pairs, and possibly more if it leaves a column empty.

Collect the physical columns supporting each distinct row pair. To check for a triangle, for every permitted pair $a<b$ in one column, intersect the sets of smaller neighbors of $a$ and $b$ in that column. A nonempty intersection supplies a third row. A triangle spread across different columns is harmless to the bound.

Use the existing general-graph matching routine on the union of the row pairs. A negative certificate supplies a set of rows to remove. Each odd connected component left by that removal needs either an unmatched row or an incident matching edge to a distinct removed row. Counting those components again gives a checkable upper bound. If the bound is below $h-w$, even ignoring the column restrictions leaves too few disjoint pairs. [Matching and odd-component check](../experiments/cnf_rectangle_matching.py).

For a positive result, match the selected pairs to *distinct* columns that actually support them, assign the remaining rows to spare columns, and check every signed exclusion. Failure at this stage leaves the formula open. Another selection of row pairs or another column assignment can still yield a model. Small satisfiable regressions exercise both possibilities. [Reduction and certificate checker](../experiments/cnf_sharing_rank.py) · [Regression tests](../solver/test_cnf_slack_matching.py).

Signed links can even force a model to use more than the minimum number of pairs. Take five rows and four columns. Permit only rows 0 and 1 to share column 0, and only rows 2 and 3 to share column 1. Forbid each cell of column 3 from coexisting with any other row in columns 0–2. Column 3 cannot hold two rows and choosing it would exclude all four other rows. Enumerating all 1,024 assignments leaves exactly one placement with column choices `(0,0,1,1,2)`. It uses two pairs even though the row surplus is one.

## Coverage and cost

The twelve archived cases have 70 rows and either 63 or 64 columns. Their 133–135 permitted pair occurrences give just 7–9 distinct edges. In each satisfiable instance, two leaves of a repeated star can pair outside the star's columns, freeing its center to pair with a different leaf. Adding the missing exclusion removes that one edge. The odd-component bound then allows at most six pairs where seven are needed, or five where six are needed. Discovery, placement or refutation used at most 1,988,671 metered operations and 189,560 words over these twelve formulas. The limits are two million operations and 200,000 words including the 5,284-word catalog.

On the first 70-by-64 base and critical pair, setting the work limit to the measured cost reproduced SAT at 1,984,567 operations and UNSAT at 1,988,671. Reducing either limit by one operation returned open with no certificate.

| Fully shuffled 70-row cases | SAT | UNSAT | Open |
|---|---:|---:|---:|
| Archived repeated star and one extra pair | 6 | 6 | 0 |
| Fresh cases with two hubs and one leaf-to-leaf pair | 8 | 4 | 0 |
| Fresh pairs competing for the same column | 8 | 0 | 4 |
| Fresh pairs with a signed exclusion | 8 | 0 | 4 |
| Fresh cases with a triangle or one edge removed | 0 | 4 | 8 |

The preceding policy left all 60 cases open. The new policy decides 44, including 32 of 48 fresh cases. Over the fresh panel it uses at most 1,990,200 operations and 189,648 words. The two-hub cases have 175–177 pair occurrences but only 11–13 distinct row pairs. All eight fresh formulas retaining a triangle have a satisfying placement, and all eight cases stopped by a column collision or signed link are independently unsatisfiable. These are three distinct limits on what the row matching certifies.

The full comparison now covers 404 formulas, with 220 SAT, 156 UNSAT and 28 open. Twelve of the open cases are the earlier tight-capacity controls with three wide groups. Verdicts, metered work and peak storage agree with the prior run on the other 344 archived formulas and all 168 separate triangle-free controls. [Per-query results](../experiments/results/cnf-slack-matching/build.json) · [Earlier panel](paired-component-columns.md).

## Verification

Two full runs produced byte-identical results and checkpoints. All 376 decisions passed cold replay, with maxima of 1,743,773 operations and 136,689 words. Each of the twelve eight-row controls was independently checked across all 390,625 possible placements.

Run `python3 -m experiments.measure_cnf_slack_matching /tmp/slack-matching-run` with a fresh destination. The benchmark supplies shuffled clauses to discovery. Replay reconstructs the signed partitions and verifies SAT placements against the source. On the twelve targets and all fresh large controls, a separate enumerator packs permitted row subsets column by column and checks the signed links between those subsets. Its maximum saving bounds what can be achieved before placing the singletons. Generator placements independently witness every fresh SAT case, including cases the solver leaves open. The small controls enumerate one literal per row. [Protocol](../experiments/results/cnf-slack-matching/protocol.json) · [Checkpoint](../experiments/results/cnf-slack-matching/checkpoint.json).
