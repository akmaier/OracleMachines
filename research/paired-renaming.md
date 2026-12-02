# Two renamed variables per row in shuffled SAT inputs

The earlier transfer experiment finished 9 of 36 shuffled two-replacement queries. The other 27 reached the work limit. A search specialized to two vacant columns per demand recovers all 140 renamed variables on **every one of the 36 inputs** and verifies all 24 UNSAT decisions and 12 SAT models within the same limits. The hardest query has 2,588 logical operations to spare. [Earlier benchmark](renamed-coordinates.md) · [Per-query work and storage](../experiments/results/cnf-paired-renaming/build.json).

## What the two vacancies tell us

Surviving signed names identify a stored demand and their column positions. The search validates those names and accumulates occupied positions in a single 64-bit mask during the same pass. It requires two distinct fresh variables, two vacant positions, a unique donor row, and disjoint variables across demands. These checks also detect a duplicated surviving cell. Widths above 64 and demands outside this shape cause the specialized search to decline.

There are only two ways to fill the vacancies. A binary exclusion between a fresh variable and a surviving variable in one of the vacant columns votes for one of those two ways. Evidence from either fresh variable contributes to the same vote total. A lead of three retires that row from further voting. Rows still below that margin at the end of the sample take the majority, with demand order breaking a tie. Every measured row received a nonzero margin. Exclusions between columns can cast misleading votes, so a separate step binds **all original exclusions** and checks the proposed matrix. The archive stores four words of edits per row plus a six-word header. [Implementation](../experiments/cnf_paired_renaming.py).

## Checking the correspondence separately from the answer

The solver receives the original twelve-template bank and a raw target CNF. The generating correspondence is withheld. A separate process decodes the saved patch, compares each signed cell against the generating bijection applied to the selected template, then checks the result with the frozen full-source verifier. It also checks each SAT placement against both the target clauses and the original clauses after reversing the renaming.

| Shuffled panel | Queries verified | Correct signed replacements | Maximum query work | Peak live words |
| --- | ---: | ---: | ---: | ---: |
| Archived two-marker replacements | 36/36 | 5,040/5,040 | 1,997,412 | 194,677 |
| New random pair in every row, fresh clause and literal order | 36/36 | 5,040/5,040 | 1,997,621 | 194,677 |
| Per-query budget | | | 2,000,000 | 200,000 |

The second panel re-encodes the same 36 formulas. It changes which cells disappear, assigns fresh names and signs, and reshuffles both the source records and the literals within each record. Each panel spans six label maps shared by related controls. On both panels the independent verifier uses at most 1,741,884 operations and 194,719 words, including the bank, stored patch and decoded matrix. The archived and reshuffled panels together use twelve distinct patches. [Independent verdicts and cell-by-cell comparisons](../experiments/results/cnf-paired-renaming/replay.json) · [Saved patches](../experiments/results/cnf-paired-renaming/patches.json).

On the archived panel, work across all 36 successful queries fell from 72,319,914 to 71,143,586 operations, a 1.63% reduction. The earlier total uses its successful relaxed run for each of the 27 stops and omits the failed first attempts. Both routes use the same 64,220-word bank. Its one-time acquisition of 22,411,513 operations is common to the comparison. The modest reduction closes the entire gap because the earlier stops lay close to the work limit. This experiment measures two replacements per row with surviving signed names. The four-replacement follow-up now resolves all 36 shuffled controls. Fully fresh labels remain an open target. [Four-cell results](four-renamed-cells.md).

Reproduce both panels and the independent replay from the repository root with `python3 -m experiments.measure_cnf_paired_renaming /tmp/paired-renaming-run`, using a new destination directory. Two complete runs produced byte-identical result files. [Protocol](../experiments/results/cnf-paired-renaming/protocol.json) · [Checkpoint](../experiments/results/cnf-paired-renaming/checkpoint.json) · [Regression tests](../solver/test_cnf_paired_renaming.py).
