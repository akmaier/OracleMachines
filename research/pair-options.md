# Sharing a row across several candidate pairs

On the shuffled 66-row staggered ring, the formula needs seven pairs of rows to share columns. One of its binary exclusions connects two cells that each belong to two possible pairs. Enforcing the exclusion across all four combinations leaves at most six compatible pairs and proves UNSAT. Deleting a neutral exclusion leaves the maximum at six. Deleting the four-combination exclusion raises it to seven, and the checker constructs a model that satisfies every signed clause. All three decisions fit the two-million-operation limit. [Case ledger](../experiments/results/cnf-pair-options/build.json) · [Independent references](../experiments/results/cnf-pair-options/replay.json).

## From signed permissions to compatible options

The source checker verifies disjoint signed demands and binary exclusions. From a satisfying assignment we can keep one selected literal per demand, since dropping extra selections preserves every exclusion. A column's permission graph has one vertex per row and an edge when the rows may share that column. Three rows placed together would form a triangle. When every column is triangle-free, an occupied column therefore holds either a singleton or one permitted pair. Each option records a column and the two rows that could share it. Two options conflict if they use the same row, use the same column, or place signed endpoints forbidden together by an original exclusion. The checker indexes **all** options containing each cell. It projects a signed exclusion across the Cartesian product of its two endpoint lists. [Implementation](../experiments/cnf_pair_options.py).

A clique in the compatibility graph selects disjoint pairs, saving one column per selected option. Every satisfying placement gives such a clique. If its maximum size is below the difference between height and width, the formula is unsatisfiable. Otherwise the checker tries to place the remaining rows in distinct free columns. A successful extension gives a SAT model. A failed extension invokes the earlier general packing procedure, which can consider different groups and placements. The maximum-clique search uses greedy coloring to bound each branch and can take exponential work. The new route accepts up to 128 options. Larger instances and columns admitting triangles use the previous methods. [Tests against exhaustive placements and subsets](../solver/test_cnf_pair_options.py).

A second small-domain check enumerates every triangle-free permission graph on four labeled rows, independently in each of three columns. With eight fixed cross-column exclusions, all 68,921 resulting matrices agree with exhaustive row placements. Of these, 68,569 have a checked model and 352 are unsatisfiable. [Exhaustive four-row check](../solver/test_cnf_pair_options_exhaustive.py).

The fresh controls change two independent aspects of the private-palette construction. In the first family, two options for one column each consume a row needed by another pair. Deleting one exclusion gives the column a new pair that leaves those rows free. In the second, each end of a critical signed exclusion is shared by two options. The independent reference enumerates subsets using raw clause membership and repeats the search after relaxing row exclusivity or assigning each signed cell to only one option.

| Shuffled staggered ring at 66 rows | Exact maximum | Relaxed maximum | Required | Result |
| --- | ---: | ---: | ---: | --- |
| Competing rows, original | 6 | 7 when rows can be reused | 7 | UNSAT |
| Several options per link endpoint, original | 6 | 8 with only the first option indexed | 7 | UNSAT |
| Same link family, neutral deletion | 6 | 8 with only the first option indexed | 7 | UNSAT |
| Same link family, critical deletion | 7 | 8 with only the first option indexed | 7 | SAT |

For the original link case, building the 28-option graph costs 10,609 operations and searching it costs 1,415. Including discovery and full-source checking, the result costs 1,891,752. The repaired model costs 1,897,423. [Replay measurements](../experiments/results/cnf-pair-options/replay.json).

## Discovery from an individual raw input

When the two samples leave several cells in a demand unplaced, the proposer adds zero-support choices for its remaining columns. Observed votes take precedence. The resulting signed matrix goes through the full checker, which can repair row permutations using the bound exclusions. On the two archived two/four-choice rings, the 64-row neutral edit uses 484,027 discovery operations, down from 1,103,820. The 66-row contradiction uses 521,146, down from 1,206,682. Both now verify under the original limits.

| Constructed inputs | Prior portfolio | Pair options and partial ballots |
| --- | ---: | ---: |
| 2,093 archived | 2,055 | 2,057 |
| 216 fresh controls | 7 | 180 |
| All 2,309 | 2,062 | **2,237** |

All 175 additional decisions use the original two-million-operation and 200,000-word caps. The fresh results comprise 120 refutations and 60 models. The 72 open cases are shuffled 70-row inputs. Each verifies independently at double the limits. Counts include clause-order variants. [Build ledger](../experiments/results/cnf-pair-options/build.json).

## Reusing coordinates from another formula

A second experiment trains on twelve 70-row private-palette contradictions with distinct signed coordinate sets. Each training formula contains an additional binary exclusion between singleton rows. Ordinary discovery and checking must succeed before its matrix enters the bank. For each demand, the bank indexes its width and its two smallest distinct signed literals. A later formula retrieves candidates using one of its own wide clauses. A marker match just proposes a matrix. The checker reads the new source, rebinds its permissions and links, computes a new verdict, and lifts each model against that source. The bank retains coordinates only. [Template acquisition and lookup](../experiments/cnf_coordinate_bank.py).

The query set contains every 70-row case from the three latest control panels. Every query has a different signed clause set from each training formula. Queries reuse the training variable names and demand scopes. A control drawn with a new variable labeling produces a cache miss. This isolates reuse across changed binary constraints and clause orders. A further experiment would recover a correspondence when the signed scope changes and charge the cost of finding it.

All **144 held-out inputs** verify with the bank under the original per-input limits, including all 72 shuffled inputs that exceed the standalone cap. They represent 72 distinct signed clause sets in two orders, with 96 UNSAT and 48 SAT outcomes. The bank takes 64,220 logical words. Peak query storage, including all twelve matrices and their index, is 189,793 words. A query costs between 1,706,345 and 1,746,003 operations.

| Work to answer the 144 queries | Logical operations |
| --- | ---: |
| Acquire and index twelve templates | 22,411,513 |
| Retrieve and fully check all queries | 248,053,830 |
| Acquisition plus queries | **270,465,343** |
| Solve independently, using relaxed caps on standalone stops | 296,339,016 |

Including acquisition, the bank saves 25,873,673 operations (8.7%) over this workload. The independent total uses the successful relaxed run for each cold stop. It excludes the cost of a failed first attempt. The unrelated-label probe takes 320 operations to return open. [Transfer ledger](../experiments/results/cnf-pair-options/transfer.json) · [Retained matrices](../experiments/results/cnf-pair-options/templates.json).

Reproduce in an empty destination with `python3 -m experiments.measure_cnf_pair_options /tmp/pair-options-run`. The process-cold checks reconstruct each retained result from its original source. A separate replay reads the saved matrices and checks acquisition formulas and held-out queries with discovery disabled. [Protocol](../experiments/results/cnf-pair-options/protocol.json) · [Checkpoint](../experiments/results/cnf-pair-options/checkpoint.json).
