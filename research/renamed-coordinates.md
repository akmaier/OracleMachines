# Reusing signed coordinates after variable renaming

The earlier bank could recognize another formula with the same signed demands. Changing one variable could invalidate its entire stored matrix. This experiment asks how much of a correspondence can be recovered from a target CNF under the original limits of 2,000,000 logical operations and 200,000 live logical words. [Earlier exact-label experiment](pair-options.md).

A follow-up recovered the signed correspondence on all 36 shuffled two-replacement cases within the original limits. The table below records the earlier baseline. [Paired vacancy results](paired-renaming.md).

## Learning and testing

The bank contains the same twelve checked matrices as before. They cost 22,411,513 operations to acquire and occupy 64,220 words including the index. The test starts from the 70-row competing-pair controls, with three private palettes, two topologies, two forms of competition, and neutral versus critical clause deletions. The 36 distinct formulas appear in two orders. Each has 63 or 64 cells per row.

We apply the same signed bijection to every occurrence of each selected variable, including its negation. Fresh IDs come from outside the active alphabet. Each replacement independently chooses a sign. The polarity control reverses every literal while retaining its absolute variable name. Different encodings of a formula have the same satisfiability and sharing optimum. The 648 queries measure sensitivity to names and clause order. The underlying set still has 36 formulas. [Generator and comparison](../experiments/measure_cnf_renamed_coordinates.py).

## Recovering and checking the correspondence

1. A demand first queries the two-signed-literal index. On a miss, the search samples four cells per stored row and looks for two absolute variable names that survive in the target demand. After three unmatched demands it declines. These thresholds can miss an available correspondence.
2. Surviving variable names propose columns. The target demand supplies their current signs. When a row has one vacant column, its remaining literal must occupy that column. With several vacancies, sampled binary exclusions vote for columns remembered from the other endpoint. The remaining cells receive a deterministic ordering. These votes can be wrong.
3. On grouped sources, a contiguous prefix of distinct demands can identify the candidate. The existing full verifier then reads every clause. On interleaved sources, the first scan validates demand records and indexes their positions. The second pass reads the binary runs between those positions and rebuilds the exact signed exclusions. The meter charges both the first dispatch and the second read. Row repair, sharing bounds and model construction use the resulting constraints. A bad proposal can cost work or yield a miss. Only a checked decision counts.
4. An archive entry stores the template index, baseline polarity and changed signed cells. If the list of edits is as large as the matrix, the writer retains a full matrix. Replay starts in a separate process, expands each entry and uses the frozen full-source checker with coordinate discovery disabled. For every SAT hit it checks a placement against the target clauses and the inverse-renamed placement against the original clauses. The replay also reverses every test bijection, including those for open cases. [Transport](../experiments/cnf_renamed_coordinates.py) · [Binary-run binding](../experiments/cnf_indexed_runs.py) · [Tests](../solver/test_cnf_renamed_coordinates.py).

## Results

Each row below covers the same 36 original signed clause sets in both orders. The standalone cold solver checks 36/72 in every row, all in grouped order. The exact-label bank checks 72/72 on unchanged inputs and 0/72 on each renaming control.

| Change to target | Grouped, out of 36 | Shuffled, out of 36 | Archive words per hit |
| --- | ---: | ---: | ---: |
| Unchanged | 36 | 36 | 6 |
| One variable in the first row | 36 | 36 | 8 |
| One lookup marker in every row | 36 | 36 | 146 |
| Both lookup markers in every row | 36 | 9 | 286 |
| Four random variables in every row | 36 | 3 | 566 |
| All variables of one row | 36 | 0 | 132–134 |
| A quarter of every row, rounded down | 16 | 0 | 2,106 |
| Reverse every literal's polarity | 36 | 36 | 6 |
| Fresh names for every variable | 0 | 0 | — |

The transport route verifies **424/648** within budget, comprising 287 UNSAT decisions and 137 SAT models. Of these, 156 were beyond the cold solver's work cap. Conversely, 56 queries solved cold at the original limits remain open to transport. These counts compare separately budgeted routes. On all 152 transport work stops, doubling the limits to 4,000,000 operations and 400,000 words gives the expected answer. The other 72 misses are fully fresh labelings, which return open after 14,661–45,898 operations. Peak storage on a successful query is 199,543 words. [Full per-query ledger](../experiments/results/cnf-renamed-coordinates/build.json).

Disabling exclusion votes isolates their contribution on 24 staggered ring controls with competing links. With votes the transport route verifies 15/24 under the caps. Without votes it verifies 0/24. This compares the same deterministic completion and subsequent checking with and without the sampled binary evidence.

The 424 hits share 59 distinct patches. Their payloads occupy **20,026 logical words**, versus 273,984 for one full matrix per distinct patch, a 92.7% reduction. Both figures exclude shared template storage, per-query references, source hashes and JSON overhead. The payloads are archived between queries. The online peak includes the resident bank, the working matrix and the patch being encoded. During replay, with bank, patch and expanded matrix resident, the frozen checker uses at most 1,825,521 operations and 199,967 words across accepted proofs. Replay work counts the full-source checker after decoding. [Archived patches](../experiments/results/cnf-renamed-coordinates/patches.json) · [Independent replay](../experiments/results/cnf-renamed-coordinates/replay.json).

An additional exhaustive check uses all 256 subsets of eight interacting binary exclusions on four signed demands, each with three cells. It compares 1,536 decisions across three renaming profiles and two clause orders with exhaustive one-cell-per-demand assignments. Both SAT and UNSAT occur. [Exhaustive small-domain test](../solver/test_cnf_renamed_coordinates_exhaustive.py).

## Acquisition and failed attempts

On the **424 hits**, query work totals 805,195,992 operations. Including all twelve acquisitions gives 827,607,505, **2.47% less** than the 848,601,825 operations to solve those same inputs independently. Only six of the twelve templates served these hits. The full acquisition charge is included.

On the **whole 648-query panel**, an unconditional attempt to transfer is more expensive. The 224 failed attempts consume 305,888,889 operations, and independent solves for those inputs require another 485,260,338. Adding those costs to acquisition and successful transfers gives **1,618,756,732**, compared with **1,333,862,163** for standalone solving throughout, a **21.36% increase**. These totals use each cold solve's successful run, using the doubled limits where needed. They omit the cost of a failed first cold attempt on both sides. The fallback figure sums separately measured phases and does not establish a shared storage peak for a combined solver. The next comparison should price early termination of ambiguous shuffled proposals. [Matched cold costs and relaxed runs](../experiments/results/cnf-renamed-coordinates/comparison.json).

Reproduce from the repository root with `python3 -m experiments.measure_cnf_renamed_coordinates /tmp/renamed-coordinates-run` using a destination path that does not yet exist. Two complete runs produced byte-identical result files. [Protocol](../experiments/results/cnf-renamed-coordinates/protocol.json) · [Checkpoint](../experiments/results/cnf-renamed-coordinates/checkpoint.json).
