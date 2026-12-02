# Counting row components before expanding SAT sharing choices

All twelve archived 70-row stops now verify within the original limits. Counting row components proves six formulas UNSAT before building the 129-vertex graph. Matching intact components yields a checked model for each of the other six. On 96 newly shuffled formulas, coverage rises from 12 to 72, with 36 verified SAT and 36 verified UNSAT. [Query ledger](../experiments/results/cnf-sharing-rank/build.json) · [Independent replay](../experiments/results/cnf-sharing-rank/replay.json).

## What the row count proves

In the recovered matrix, each row is a demand with its own signed variables. A solution can choose exactly one literal in each row. Join two rows if at least one column permits them to share. Repeating the same permission across many columns adds just one edge to this row graph. Let $h$ be the number of rows, $w$ the number of columns and $C$ the number of connected components, including isolated rows.

Rows in different components cannot occupy the same column. Consequently every placement occupies at least $C$ columns. Equivalently, the maximum saving relative to separate placement is at most $h-C$. If this bound is below the required saving $h-w$, the formula is UNSAT. The solver takes the union of the verified column permissions and counts components before constructing any compatibility vertices. [Implementation](../experiments/cnf_sharing_rank.py).

When $C=w$, every component must occupy exactly one column. The domain of a component consists of columns that permit **all** its row pairs. The solver matches nontrivial components to distinct columns and assigns isolated rows to the spare columns. An empty domain or a failed matching proves UNSAT. For this class of matrices without cross-column exclusions, the matching test decides satisfiability in polynomial time. With cross-column exclusions, the solver checks the complete placement against each one. If the first placement violates a link, a component with only one available column makes every one of its rows a forced endpoint. The solver removes any column that would conflict with such an endpoint from the other component’s domain, or forbids that choice for an isolated row. It rematches after one pass. A remaining conflict goes to exact sharing search when the vertex budget permits it.

When $C<w$, some components can split. The existing anchored clique search handles this case on columns with at least one permitted pair. It omits inactive columns from the sharing graph and restores them when placing singleton rows. Every signed exclusion still participates in checking the final placement. [Anchored sharing and limits](anchored-sharing.md).

## One-clause tests

The new panel uses 70 rows, widths 63 and 64, three signed labelings per width, and fully shuffled clauses and literals. Each edited formula inserts a single binary exclusion into its shuffled base. Additional independent pairs give each width its required saving. In the small controls we count every placement choosing one literal per demand.

| Control | Effect of the edit |
| --- | --- |
| Last permitted pair | One pair joins two otherwise isolated rows. Restoring its exclusion drops the rank by one and changes SAT to UNSAT. |
| Bridge between two triples | The bridge makes one six-row component. No column admits all six. Removing the bridge creates two components, and their combined rank is already too small. Both formulas are UNSAT. |
| Column shortage | Two disjoint pairs compete for one column. Removing one pair’s alternative column leaves the rank unchanged and makes a distinct-column matching impossible. |
| Slack, sparse and repeated | A row can pair with any of three leaves. An additional leaf pair permits two simultaneous shares. Both edits have the same component rank. The sparse versions fit exact search. |
| Linked components | A signed link from a component forced to one column rules out a choice for another. Adding a critical link removes its last available column. A neutral link of the same size preserves a model. |
| Two components with two choices each | Three signed exclusions leave one of four joint choices. A fourth can eliminate it. Neither component has a one-column domain at the start. |

The two linked small controls distinguish an invalid first placement from an unsatisfiable formula. With a forced endpoint the retry finds a SAT placement or proves an empty domain. With two live choices on both sides, the small graph search checks the remaining combinations. [Source recipes and replay](../experiments/measure_cnf_sharing_rank.py) · [Regression tests](../solver/test_cnf_sharing_rank.py).

## Coverage and cost

| Panel | SAT | UNSAT | Open |
| --- | ---: | ---: | ---: |
| Previously measured weighted and anchored inputs | 72 | 60 | 0 |
| New last-pair, bridge and column-shortage inputs | 12 | 24 | 0 |
| New sparse and repeated slack inputs | 6 | 6 | 12 |
| New linked inputs with one forced component | 12 | 6 | 0 |
| New linked inputs with two live choices on both sides | 6 | 0 | 12 |
| Earlier triangle-free controls | 56 | 112 | 0 |

All six original 129-vertex cases have maximum saving three and require six or seven. The successful component proof costs 5,770–5,818 fewer logical operations per query than the earlier attempt that stopped at the vertex limit. The earlier 128-vertex one-clause edits also fall to the count. The six archived singleton stops use 1,639–1,810 fewer operations through matching and direct link verification. Among the 18 newly linked inputs with a forced component, the first matching violates a link on 14. Removing choices forbidden by the forced endpoint resolves all 14, giving eight SAT and six UNSAT.

The largest query on the new panel uses 1,975,775 operations, and peak storage reaches 189,587 words. All 168 earlier triangle-free controls still verify with the same signed partitions. On those controls the component scan adds 5,100–6,004 operations per query, or 0.28% in aggregate. The most expensive control uses 1,996,381 of the two million operations. The 200,000-word limit includes the original 5,284-word catalog. [New costs](../experiments/results/cnf-sharing-rank/build.json) · [Previous costs](../experiments/results/cnf-anchored-sharing/build.json).

## Remaining boundaries and verification

Twelve repeated-column inputs have more than 128 permitted pairs and room to split a component. Their row rank stays constant when a single exclusion changes the answer. The sparse counterparts fit the exact clique search. Another twelve stops have tight rank and two choices on both sides of signed exclusions. Each component has more than one eligible column, so the one-pass forced-endpoint rule cannot resolve a conflicting first matching. Six of these inputs are satisfiable and six are unsatisfiable. A binary choice per component would allow the forbidden combinations to be checked directly.

Replay reconstructs the sources, computes components from the raw exclusions using a separate set-based graph traversal, and checks every returned signed partition. For each of the 96 new inputs it also compares the bound to independent column-by-column enumeration. SAT placements are checked on all raw clauses, including generator witnesses for open SAT cases. The earlier 132 inputs retain a hash-bound independent reference. The raw-source checker uses at most 1,727,169 operations and 135,201 words across the 204 decided inputs in these two panels. The 14 small formulas undergo full one-choice-per-row enumeration. The replay reads saved matrices by hash, reusing existing coordinate payloads where possible. [Source and checker](../experiments/measure_cnf_sharing_rank.py) · [Evidence](../experiments/results/cnf-sharing-rank/replay.json).

Run `python3 -m experiments.measure_cnf_sharing_rank /tmp/sharing-rank-run` with a new destination. Two complete runs produced byte-identical results. [Protocol](../experiments/results/cnf-sharing-rank/protocol.json) · [Checkpoint](../experiments/results/cnf-sharing-rank/checkpoint.json).
