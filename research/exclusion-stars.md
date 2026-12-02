# Recovering fully renamed SAT columns within the shuffled query budget

All 36 archived shuffled formulas with entirely fresh names now yield checked decisions within two million operations and 200,000 live words. There are 12 SAT models and 24 UNSAT decisions. The previous method produced usable coordinates on the same formulas but exceeded the work limit by 252,537–322,357 operations. [Previous measurements](fully-renamed-retrieval.md) · [Per-query results](../experiments/results/cnf-exclusion-stars/build.json).

## How one index supports two passes

On a shuffled input the solver reads each raw clause once. It collects the wide demands and keeps one packed list for each signed first endpoint of a binary exclusion. An entry contains the signed second endpoint. Every binary occurrence has exactly one entry, including repeats. The solver checks that demand variables are disjoint, binds each signed choice to its demand, and matches the observed dimensions against the stored catalog. The packed lists use native signed integers for second endpoints. An unrepresentable partner causes this route to decline. The query needs neither training names nor the generating permutation. [Solver](../experiments/cnf_exclusion_stars.py).

One demand supplies provisional column names. For each of its choices the solver inspects the outgoing list and the lists of up to four distinct partners. The working hypothesis is that neighbors of a choice usually belong to the same column. A choice with support for several columns keeps its strongest vote. Within each demand, the solver fills remaining positions using the unresolved choices' own lists. If the first demand has too few outgoing partners, the solver looks for a better pivot. These votes produce a permutation of the actual signed choices in each demand.

Verification uses the same lists. For all partners of a first endpoint, its row and proposed column are already known. A column-local lookup identifies the other row of a same-column exclusion. Both orientations clear the same byte for that unordered row pair. A repeated occurrence clears the same byte again. The verifier retains cross-column exclusions between distinct demands and checks exceptional endpoints and tautologies. The remaining set bytes give exactly the row pairs allowed to share each column. The existing sharing solver can repair row permutations, bound simultaneous pairs, and construct a placement. A repair also updates the returned matrix. The grouped-input route keeps its contiguous-block proposal and full-source checker. [Independent relation and repair tests](../solver/test_cnf_exclusion_stars.py).

The catalog stores one triangular row-pair address table for each distinct height. All twelve donors here share height 70, including the two different widths. Copying their dimensions and building that table costs 24,912 operations once. The previous acquisition of the checked templates cost 22,411,513 operations. Query storage includes the 5,284-word catalog. Packed lists use the repository's 25% capacity allowance plus a fixed header per distinct key. The reported bounds count logical operations and words. [Acquisition and storage ledger](../experiments/results/cnf-exclusion-stars/build.json).

## Verification and coverage

| Panel | Checked SAT | Checked UNSAT | Largest query in operations | Peak live words | Exact column partitions after checking |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived shuffles | 12 | 24 | 1,986,251 | 191,334 | 36/36 |
| Matched-count duplicates | 8 | 16 | 1,955,471 | 188,054 | 24/24 |
| Archived grouped presentations | 12 | 24 | 1,867,695 | 135,513 | 36/36 |
| Fresh signed names and clause/literal shuffles | 12 | 24 | 1,990,996 | 191,243 | 36/36 |
| Fresh shuffles with every edge into the first demand | 12 | 24 | 1,978,917 | 189,955 | 36/36 |

The fresh controls independently change every signed name, permute clauses, and reorder their literals. The incoming-edge controls take each fresh query and put the first demand's endpoint second in every incident exclusion. The logical clauses are identical in the two presentations. On all 36 incoming-edge controls the solver chose the second demand as its pivot. The 24 matched-count controls repeat an existing exclusion until both width-63 families have the same raw size. The five panels are related presentations of 36 base formulas.

A separate process rebuilds the exact CNFs, checks fresh signed permutations against their sources, and decodes each saved certificate from row and literal positions. The earlier verifier reads every raw clause, reconstructs the relations independently, and checks each answer. For SAT it validates both the solver's placement and the replayed placement directly on the target. Two small formulas with identical dimensions and degree profiles give opposite verdicts, matching exhaustive enumeration of all 1,024 one-choice-per-demand placements. [Saved permutations](../experiments/results/cnf-exclusion-stars/proofs.json) · [Replay and correspondence checks](../experiments/results/cnf-exclusion-stars/replay.json).

On the 36 archived shuffles the method saves 301,728–375,985 operations per query against the earlier method priced through completion, or 14.3% in aggregate. The four-partner rule finishes all 36. Using two finishes 35, with one storage stop, and using eight finishes 27, with nine work stops. These alternatives were measured on the archived panel. Four partners were then held fixed on the fresh panels.

The replay also compares the signed variables in each row and column with the withheld generator. It permits a permutation of entire rows and one common permutation of columns. All 159,600 signed cells on the archived shuffles agree after checking. The provisional columns already agree on 34 of the 36. A checked row permutation fixes each of the other two. One matched-count case and three fresh shuffles likewise need a row repair to recover the generating partition. The input to the solver contains the new signed literals. Only the replay sees the generating correspondence.

The sharing bound in this route handles triangle-free within-column permissions. A permitted triple can release two columns. Extending the bound to competing pairs and triples is a separate coverage question. [Current gap analysis](structural-reuse-priorities.md).

Run `python3 -m experiments.measure_cnf_exclusion_stars /tmp/exclusion-stars-run` with a new destination to reproduce the experiment. Two complete runs produced byte-identical artifacts. [Protocol](../experiments/results/cnf-exclusion-stars/protocol.json) · [Checkpoint](../experiments/results/cnf-exclusion-stars/checkpoint.json).
