# When three SAT demands can share a column

The pair-and-triple verifier decided 48 of 54 fully shuffled 70-row formulas. The preceding pair verifier decided six on the same inputs and budget. Both approaches use the same signed exclusion index and the same 5,284-word catalog. Of the 42 additional decisions, 24 have a checked satisfying assignment and 18 have an independently checked upper bound on sharing. All 168 earlier triangle-free controls still verify. [Build ledger](../experiments/results/cnf-weighted-sharing/build.json) · [Independent replay](../experiments/results/cnf-weighted-sharing/replay.json).

## Turning column savings into a clique problem

Each demand uses its own signed variables. After choosing one true literal per demand, turning off other choices preserves the binary exclusions. For a placement of $h$ demands in at most $w$ columns, a column occupied by $s$ rows saves $s-1$ columns relative to giving each row its own column. A satisfying placement therefore needs total savings of at least $h-w$.

The verifier enumerates every permitted pair and every permitted triple in each recovered column. It keeps the pairs contained in triples. Two choices conflict when they use the same row, use the same column, or together violate a signed exclusion. To reuse the existing maximum-clique search, the verifier represents a pair by one vertex and a triple by two adjacent vertices with identical neighbors outside the triple. A maximum clique containing either copy contains both, since adding the other would increase its size. Clique size therefore gives the exact maximum saving among the compatible choices.

Any placement yields such a packing if every column accommodates at most three rows. Below the required saving, that bound proves UNSAT. At or above it, the verifier must still place singleton rows and satisfy every cross-column restriction. A failed singleton extension leaves the case open. A permitted four-row clique or more than 128 expanded vertices also leaves it open. The graph conversion is polynomial for this bounded occupancy. The exact clique search can take exponential time. [Implementation](../experiments/cnf_weighted_sharing.py) · [Boundary and exhaustive tests](../solver/test_cnf_weighted_sharing.py).

## The effect of one exclusion

| Small input | Base placements | Placements after one added exclusion |
| --- | ---: | ---: |
| Six rows, four columns, one permitted triple | 6 | 0 when an exclusion breaks the triple |
| Seven rows, four columns, two triples sharing a row across columns | 4 | 0 when an exclusion breaks the only pair disjoint from the other triple |
| Eight rows, four columns, two disjoint triples | 2 | 0 for a link between the two triples, 2 for an equally sized neutral edit |
| Seven rows, four columns, one permitted four-row group | 6 (solver open) | 0 after one exclusion leaves two competing triples in the same column |

These counts enumerate every one-choice-per-row assignment. In the seven-row overlap case the two complete triples cannot coexist. A triple in one column and a two-row subset of the other triangle attain the required saving of three. Enumerating only maximal groups would discard the needed pair. [Source generator and enumerators](../experiments/measure_cnf_weighted_sharing.py).

## Shuffled 70-row test

The large cases embed the four motifs at widths 63 and 64, padding the required saving with disjoint permitted pairs. Three seeds per width and motif generate fresh signed names disjoint from the training names. Clauses and literal positions are shuffled. Each edit inserts one binary clause into the same shuffled base. The 54 inputs are related presentations of designed cases.

| Motif | Queries | Verified SAT | Verified UNSAT | Open |
| --- | ---: | ---: | ---: | ---: |
| Single triple | 12 | 6 | 6 | 0 |
| Overlapping triples across columns | 12 | 6 | 6 | 0 |
| Cross-column critical and neutral edits | 18 | 12 | 6 | 0 |
| Four-row group and its one-clause edit | 12 | 0 | 6 | 6 |

The most expensive new decision used 1,958,492 logical operations. Peak storage on the new panel was 189,008 words. After binding the source, the 48 successful queries spent 9,610–11,447 operations on sharing and placement. Across all 168 archived controls the extension added 316–462 operations per query, about 0.02% in aggregate. The caps remain two million operations and 200,000 live words. The measurements cover recognition, exact binding, search and placement. Independent replay is priced separately. Its raw-source checker used at most 1,723,339 operations and 134,705 words on the new certificates. [Query costs](../experiments/results/cnf-weighted-sharing/build.json) · [Previous control costs](../experiments/results/cnf-exclusion-stars/build.json).

A separate process regenerates the signed sources and decodes each saved matrix from positions in the raw demands. It checks every returned row and column against the generator up to row and global column permutation. A second source reader rebuilds permissions, reruns the bound, and checks both SAT placements against every clause. A separate enumerator tries row subsets column by column and independently reproduces all 48 exact sharing maxima. For the six open four-row inputs, the generator supplies a placement that satisfies every raw clause. Those witnesses identify the next coverage gap. [Archived matrices](../experiments/results/cnf-weighted-sharing/proofs.json) · [Cold checks and reference witnesses](../experiments/results/cnf-weighted-sharing/replay.json).

Run `python3 -m experiments.measure_cnf_weighted_sharing /tmp/weighted-sharing-run` with a new destination. Two complete runs produced byte-identical artifacts. [Protocol](../experiments/results/cnf-weighted-sharing/protocol.json) · [Checkpoint](../experiments/results/cnf-weighted-sharing/checkpoint.json).
