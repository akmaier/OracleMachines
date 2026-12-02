# Recovering four-row and larger SAT sharing groups

All six previously open 70-row formulas now have a recovered, source-checked four-row placement within two million logical operations and 200,000 live words. Their six one-clause edits still verify UNSAT. This completes the 54-input weighted-sharing panel. On a new panel the solver decides 66 of 78 shuffled formulas, including cases with seven rows sharing one column. The twelve open cases split evenly between a graph-size limit and a failure to place the remaining singleton rows. [Per-query results](../experiments/results/cnf-anchored-sharing/build.json) · [Independent replay](../experiments/results/cnf-anchored-sharing/replay.json).

## One permitted pair per vertex

In these formulas each row is a demand with its own signed variables. Choosing one literal per demand suffices, and a binary exclusion forbids selecting its two corresponding choices together. A group of $s$ rows in one column saves $s-1$ columns relative to separate placement. Give the group an anchor, its least row in the recovered matrix. Represent it by the $s-1$ pairs joining that row to the other members. The solver builds one vertex for each permitted pair in each column, even when that pair belongs to many possible groups.

Within a column two vertices can coexist exactly when they have the same anchor and their other two rows may share. Across columns the two pairs must be row-disjoint and their selected cells must respect every signed exclusion. For each permitted triangle the solver adds one within-column compatibility edge, joining the two pairs with the least row in common. It projects each cross-column exclusion onto every vertex using either endpoint. [Graph construction](../experiments/cnf_anchored_sharing.py).

Every feasible collection of non-singleton groups yields a clique of size equal to its saving. Conversely, all vertices of a clique within a column agree on one anchor, and their other rows are mutually compatible. Merging them recovers one feasible group for that column. Thus a maximum clique gives the exact maximum saving before singleton placement. A bound below the demand surplus proves UNSAT. To conclude SAT, the solver extends the selected groups and returns a placement. A different ordering of the rows can change the anchors while preserving the optimum.

The graph has one vertex per permitted pair. For seven mutually compatible rows in one column it needs 21 vertices. Explicitly listing all non-singleton groups and giving each one a vertex per unit of saving would need 321. These are counts of vertices in the two representations. The 128-vertex limit and the existing exact maximum-clique search are unchanged. The graph conversion takes polynomial time in the size of the bound relations. Finding a maximum clique can still take exponential time.

## Shuffled and freshly named controls

The new inputs have 70 rows, widths 63 and 64, and three signed labelings per width and motif. Padding uses disjoint sharing pairs where needed. Each edit inserts one binary clause into the same shuffled base. The preceding solver left all 78 open.

| New motif | SAT | UNSAT | Open | What the control tests |
| --- | ---: | ---: | ---: | --- |
| Four-row groups with one shared row | 6 | 6 | 0 | All six models use four rows in one column and three in the other. |
| Four-row groups with two shared rows | 6 | 6 | 0 | Two cross exclusions keep the shared rows together. All six models use a four and a pair. |
| Two disjoint four-row groups | 12 | 6 | 0 | A critical cross exclusion flips the verdict. An equally sized neutral edit preserves SAT. |
| Seven rows in one column | 6 | 6 | 0 | Restoring one exclusion reduces the maximum saving by one. |
| Singleton with restricted spare columns | 6 | 0 | 6 | One further link stops singleton completion. Every stopped formula has a checked model. |
| Repeated permissions on four rows | 0 | 6 | 6 | Removing one permitted pair moves the graph from 129 to 128 vertices. Both versions have maximum saving three. |

The most expensive new decision used 1,983,456 operations. Peak storage over the new panel was 189,542 words, including the 5,284-word catalog. Across the 48 previously decided weighted-sharing inputs, the new representation saves 12–328 operations per query. All 168 earlier triangle-free controls retain their verified outcomes and signed coordinates, saving 52–172 operations each. These savings compare complete queries under the repository's logical cost model. [New ledger](../experiments/results/cnf-anchored-sharing/build.json) · [Earlier ledger](../experiments/results/cnf-weighted-sharing/build.json).

## Replay and remaining gaps

A separate process rebuilds the exact signed sources, decodes the saved matrices, and compares their row and column partitions with the withheld generator. It rereads every raw clause, recomputes the bound and checks both SAT placements against the source. On the 120 decided weighted and new inputs, the raw-source checker used at most 1,741,603 operations and 135,193 words. A separate enumerator tries valid subsets column by column and independently checks the optimum on all 132 weighted and new inputs, including the twelve stops. Enumeration of all one-choice-per-row placements on eleven small formulas also distinguishes the critical and neutral edits. Tests exhaust all 1,024 possible single-column permission graphs on five rows. [Saved coordinates](../experiments/results/cnf-anchored-sharing/proofs.json) · [Replay](../experiments/results/cnf-anchored-sharing/replay.json) · [Tests](../solver/test_cnf_anchored_sharing.py).

On the six 129-vertex stops, all sharing uses the same four rows across 24 columns. Those rows can save at most three columns, while the formulas require six or seven. A bound that counts distinct rows in connected components of the permission graph could certify the contradiction before building the compatibility graph. On the six singleton stops, every remaining column for one row touches an exclusion. The other endpoint in each of these exclusions is a choice already ruled out by the selected four-row group. Conditioning the singleton restrictions on that placement is a separate opportunity to recover the checked models.

Reproduce with `python3 -m experiments.measure_cnf_anchored_sharing /tmp/anchored-sharing-run` using a new destination. Two complete runs produced byte-identical result files. [Protocol](../experiments/results/cnf-anchored-sharing/protocol.json) · [Checkpoint](../experiments/results/cnf-anchored-sharing/checkpoint.json).
