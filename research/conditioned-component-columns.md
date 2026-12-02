# Fixing one exceptional column choice

All 18 previously open tight-capacity controls now have verified answers under the existing limits of two million logical operations and 200,000 words. Six of the ten three-column cases are SAT. Four of the eight cases with links to an isolated row are SAT. The other eight inputs are UNSAT. This brings the previous 32-case panel to 20 SAT and 12 UNSAT. [Query ledger](../experiments/results/cnf-conditioned-columns/build.json) · [Independent replay](../experiments/results/cnf-conditioned-columns/replay.json).

## What one fixed choice buys

At tight capacity, every connected component of the row-sharing graph must fit into its own column. Consider a verified rectangle in which every nontrivial component has one or two eligible columns, apart from a single possible exception. The exception can be a component with a larger domain. It can also be the only isolated row involved in cross-column exclusions if all the nontrivial components have binary domains. In the first case every isolated row must be free of cross-column exclusions. [Component bound](sharing-rank.md) · [Binary projection](component-column-choices.md).

For each eligible column of the exceptional component or row, fix that choice. No other group can occupy its column. A signed exclusion from a selected cell of the exception forbids its other endpoint. Both effects give units on the binary variables. The fixed binary clauses encode the remaining groups' eligible columns, collisions, and signed exclusions. A model places the binary groups, and the untouched isolated rows fill the spare columns bijectively. The solver checks the final placement against every signed link. Conversely, every valid placement selects a tested column for the exception and satisfies that branch's units and binary clauses. Exhausting the columns with checked contradictions proves UNSAT.

The solver builds the shared clauses and indexes the conditional restrictions once. It rejects opposite units directly. When a branch needs the 2-SAT solver and both implication paths prove a contradiction, the set of forbidden binary literals identifies that failed residual exactly. A later column with the same set can reuse the result. Physical-column conflicts are included in the set. This gives at most one 2-SAT call per candidate column for the conditioned projection and permits fewer calls when columns repeat. For a dense set of cross-column links (at least as many distinct links as columns), the measured policy tries conditioning before speculative matching. [Source](../experiments/cnf_component_choices.py) · [Dispatch and verification](../experiments/cnf_sharing_rank.py).

## Coverage and cost

| Shuffled 70-row cases | Earlier decisions | SAT | UNSAT | Open |
| --- | ---: | ---: | ---: | ---: |
| Previous 32-case panel | 14 | 20 | 12 | 0 |
| Fresh group with 22 candidate columns | 0 | 8 | 4 | 0 |
| Fresh isolated row with 63 or 64 candidate columns | 6 | 8 | 4 | 0 |
| Fresh pairs of three-column groups | 0 | 0 | 0 | 12 |
| Fresh pairs of linked isolated rows | 0 | 0 | 0 | 12 |

Across the 24 fresh one-exception cases the solver tested 626 candidate columns. Direct unit conflicts eliminated 48. Another 538 reused a checked contradiction, leaving 40 calls to the binary solver. On one 63-column UNSAT input, five branches failed on units and 57 reused the contradiction from a single binary solve. The query finished in 1,997,049 operations. Without reuse the same input reached the budget on its eighth binary solve.

Disabling only the cache left five of these 24 inputs undecided. On the 19 decided by both policies, caching saved a total of 167,643 logical operations. On the eighteen earlier stops, direct unit conflicts did most of the work and the cache added 70 operations in aggregate. Moving the dense-link projection after matching left three fresh cases open even with caching enabled. The most expensive new decision used 1,998,805 operations. All 228 older component cases and 168 triangle-free controls retained their verdicts and logical query work. [Per-query comparisons](../experiments/results/cnf-conditioned-columns/build.json).

## What remains

The 24 fresh two-exception controls have 16 SAT and eight UNSAT reference answers. A single added exclusion changes each base from SAT to UNSAT. In the two-isolated-row family the base forces one row to column 0. Because that column is occupied, the other row must take column 2. The critical edit excludes that combination. Among the 24 bounded attempts, eighteen stop at the 128-vertex fallback limit and six reach the work limit. Twelve earlier cases with slack in the component bound also remain open.

Grouping candidate columns by what they forbid for the remaining binary groups suggests a cheaper next test. On the isolated-row controls there are 3,969 physical column pairs at width 63 and 4,096 at width 64. Each exceptional row produces at most seven distinct sets of restrictions, so there are at most 49 pairs of sets. On the two-wide-group controls all nine physical pairs have identical effects on the other groups. To use these counts for a decision, the solver still needs to find two distinct physical columns that respect every exclusion between the exceptional rows. These counts come from the independent replay. [Reference profiles](../experiments/results/cnf-conditioned-columns/replay.json).

## Verification

Two independent benchmark runs produced byte-identical result directories. Cold replay verified all 272 returned decisions among the 308 component inputs, using at most 1,734,414 operations and 135,705 words per check. Repeating the preceding binary-only policy reproduced its archived query ledger, coordinate payloads and replay records byte for byte.

Run `python3 -m experiments.measure_cnf_conditioned_columns /tmp/conditioned-columns-run` with a new destination. The query receives the raw clauses and the same 5,284-word catalog. Replay verifies the signed partitions, checks SAT placements on every original clause, and repeats classification on the stored matrix in a fresh process. For the previous 32 cases and all 48 new shuffled inputs it also independently enumerates group placements and linked isolated rows. Twelve small controls additionally enumerate one choice per source demand. [Protocol](../experiments/results/cnf-conditioned-columns/protocol.json) · [Checkpoint](../experiments/results/cnf-conditioned-columns/checkpoint.json) · [Tests](../solver/test_cnf_conditioned_columns.py).
