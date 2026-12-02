# Two column choices per intact sharing component

The 2-SAT projection decides all twelve previously open tight-capacity inputs under the existing two-million-operation and 200,000-word caps. Six yield SAT placements and six yield UNSAT proofs. It also decides all twelve fresh cases in which different components compete for a physical column. This is a result on designed, shuffled 70-row CNFs. [Query ledger](../experiments/results/cnf-component-choices/build.json) · [Source replay](../experiments/results/cnf-component-choices/replay.json).

## When the reduction is exact

Two rows are adjacent if some column permits them to share. When the number of connected components, including isolated rows, equals the number of columns, every component must occupy one distinct column. A nontrivial component can use a column only when every pair of its members is allowed there. The earlier solver computes these domains, tries a matching, and removes choices ruled out by a forced endpoint. The binary rule runs if the matching still lacks a valid placement. [Derivation of the component bound](sharing-rank.md).

Give each nontrivial component one variable. True selects its first eligible column, false its second. A one-column component contributes a positive unit. For every two groups that could take the same physical column, forbid that joint choice. For every signed source exclusion with two eligible group endpoints, forbid those two choices as well. Each prohibition is a unit or binary clause. The existing implication-graph solver returns a model or two checked directed paths between a literal and its negation. [Projection](../experiments/cnf_component_choices.py) · [Shared solver and path check](../experiments/cnf_linked_columns.py).

Every source placement satisfies the projected clauses. Conversely, when every cross-column exclusion concerns nontrivial components, each model assigns whole groups to distinct columns and the isolated rows can fill the spare columns in any order. Under these hypotheses the projection decides the verified rectangle in polynomial time. With links to an isolated row, the solver uses its chosen group assignment to remove forbidden columns from that row, matches the isolated rows, and checks every cross-column exclusion. A failed extension leaves other assignments possible. A component with three eligible columns goes to the existing fallback with all three choices available.

## What changed on shuffled formulas

| Panel | Earlier decisions | Current SAT | Current UNSAT | Open |
| --- | ---: | ---: | ---: | ---: |
| Previous 96 component cases | 72 | 42 | 42 | 12 |
| Fresh shared-column chains | 0 | 8 | 4 | 0 |
| Fresh three-column controls | 2 | 2 | 0 | 10 |
| Fresh linked isolated-row controls | 0 | 0 | 0 | 8 |

Each of the twelve recovered cases projects to four or five variables, including fixed groups, and five to seven clauses. Recovery costs 976–2,684 additional logical operations over the earlier attempts that stopped. The most expensive recovered query uses 1,977,803 operations. Across the 32 fresh cases the maxima are 1,985,414 operations and 190,665 words. The 132 older weighted and anchored inputs and 168 triangle-free controls retain their verdicts and query work. [Measurements](../experiments/results/cnf-component-choices/build.json).

The new shared-column chain exposes a different inference. Its three relevant groups have column domains {0, 1}, {1, 2} and {2, 3}. Signed links force the first group to column 1. Competition for columns then forces the next two groups to 2 and 3. Adding a link between the forced endpoints in columns 1 and 3 changes SAT to UNSAT. In the small control, exactly one of the eight group assignments survives before the edit and none afterward. A different edit retains the placement. All twelve large versions have two physical-column conflicts in their projections.

The twelve earlier open cases that remain have slack in the component bound, so a group can split. The new open controls have tight capacity. In the three-column family only the third choice can work on a SAT base. In the isolated-row family every valid placement must assign the isolated row to column 0 and the four-row group to column 1. One extra clause forbids this combination. Among the eighteen new open cases, independent enumeration finds ten SAT and eight UNSAT.

## Reproduction

Two independent runs produced byte-identical result directories. Cold replay verified all 230 decisions across the previous 228 cases and the new 32, using at most 1,728,693 operations and 135,201 words. Repeating the preceding component experiment with its original policy also reproduced its query ledger, coordinate payloads and replay results byte for byte.

Run `python3 -m experiments.measure_cnf_component_choices /tmp/component-choice-run` with a new destination. Discovery receives the source clauses and the existing 5,284-word catalog. Replay checks the recovered signed rows and columns against the generating partitions, verifies SAT placements against all source clauses, and reruns the checker on the recorded matrix. It independently enumerates group placements and the isolated rows touched by cross-column links on all 32 fresh cases and the 18 archived two-domain cases. The eight small controls additionally enumerate one literal per demand. The archived experiments remain available at their recorded revisions. [Protocol](../experiments/results/cnf-component-choices/protocol.json) · [Checkpoint](../experiments/results/cnf-component-choices/checkpoint.json) · [Tests](../solver/test_cnf_component_choices.py).
