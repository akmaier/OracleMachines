# Recovering signed columns when exclusions cross between them

A 64-row ring has 58 candidate columns and 117,097 signed clauses. The previous solver spent 733,865 logical operations finding coordinates. The new proposal spends **421,049**. Independent checking takes another 1,556,730, bringing the contradiction under the original two-million-operation limit. The checker derives the sharing constraints again from the entire signed input. [Measured decisions](../experiments/results/cnf-column-ballots/build.json) · [Previous checkpoint](resource-backdoors.md).

## How a second sample corrects a false join

A clause-count screen selects large, nearly full rectangles with extra exclusions. The long demand clauses identify the literals that belong to each row. Most binary exclusions join two different rows in one column. A few exclusions connect different columns and can introduce a wrong label early in discovery.

The first sample visits equally spaced source positions and joins components only when their row sets are disjoint. A component containing more than half the rows proposes one column. For a candidate with $h$ rows, discovery checks the first $h$ raw clauses. If they are all binary and touch fewer than half the rows, it moves the first $2h$ sample positions to the end of the forest traversal. This gives interior exclusions a chance to establish the columns before a concentrated group of links is processed.

A second sample visits a different offset at the same stride. Each labeled neighbor supplies a vote for its provisional column. The algorithm retains alternative labels only for cells with disagreeing evidence. Within each demand row, it reserves undisputed positions, places the most strongly supported remaining choices first, and fills a sole remaining vacancy. An equal vote count favors the provisional label. On the archived ring contradiction the two samples visit 15,613 positions. The forest rejects 61 overlapping joins and the second sample corrects four assigned cells. Collecting the demand rows has a separate scan cost included in the discovery total. The proposed matrix is the entire certificate. [Discovery implementation](../experiments/cnf_column_ballots.py) · [Full-source verifier](../experiments/cnf_resource_backdoors.py).

## What clause order buys

The experiment moves each cross-column exclusion to a randomly chosen member of each private pair. The sharing conflict still holds when both pairs share. The reference enumerator reconstructs those conflicts from the resulting clauses and checks singleton placements. Each ordered comparison uses the same signed clause set, and each repair removes one exclusion. The controls include two development seeds per shape and an additional held-out 64-row seed per family. [Protocol](../experiments/results/cnf-column-ballots/protocol.json) · [Independent references and cold replays](../experiments/results/cnf-column-ballots/replay.json).

When same-column exclusions are contiguous and the demands come last, discovery can follow one column at a time. It proposes a column from distinct signed cells in different rows, searches near the nominal end of the block for its last pair, and starts the next column there. On a 66-row ring this reads 3,900 pairs to identify columns. Discovery takes 111,324 operations. Checking takes 1,847,058 for a total of **1,958,382**. Moving the links to the front of the same clause set raises discovery to 461,495 and the run reaches the budget while checking.

## Coverage under the fixed budget

| Signed inputs | Previous portfolio | With column recovery |
| --- | ---: | ---: |
| 1,753 archived inputs | 1,728 | 1,736 |
| 88 new order and endpoint controls | 22 | 72 |
| All 1,841 inputs | 1,750 | **1,808** |

The budget is two million logical operations and 200,000 storage words per input. The new controls contribute 36 checked models and 36 refutations. All 24 fresh 60-row cases, all 40 fresh 64-row cases, and eight of the 24 fresh 66-row cases verify. The eight successful 66-row cases have contiguous column blocks. The corresponding 16 shuffled or links-first cases exhaust the work budget. Seventeen archived cases also remain open at baseline. All 33 verify when the work and storage limits are doubled. These counts describe the constructed benchmark, including multiple orders of the same formula.

For the next experiment, compare the cost of checking each binary exclusion on the 66-row inputs with coordinates supplied. The grouped ring spends 1,847,058 operations on that step, leaving 152,942 for discovery. A change that lowers this common cost could help every ordering. The structural coverage question is whether owners with different palette sizes can share an exact reduction within one connected component. [Build ledger](../experiments/results/cnf-column-ballots/build.json) · [Checkpoint](../experiments/results/cnf-column-ballots/checkpoint.json).

Reproduce the checkpoint in an empty destination with `python3 -m experiments.measure_cnf_column_ballots /tmp/column-ballots-run`. Build and replay run in separate processes. Replay disables coordinate discovery, reconstructs the original sources, and compares each retained verdict and cold work count to its build record. For the controlled linked cases it also compares recovered columns up to permutation, compares the optimum with independent enumeration, and evaluates each lifted SAT assignment against the original clauses. [Measurement code](../experiments/measure_cnf_column_ballots.py) · [Regression tests](../solver/test_cnf_column_ballots.py).
