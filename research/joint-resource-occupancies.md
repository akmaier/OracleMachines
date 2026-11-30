# How two exceptional resources share demands

The five open inputs on the earlier mixed panel now have checked answers. Every
one needs two resources whose exclusions can differ arbitrarily from a complete
column. On 12 further two-resource inputs, the new procedure decides all six
SAT and six UNSAT cases. The previous procedure decided two. Across all 246
inherited inputs, source-only coverage rises from 231 to 236. On the original
171 it remains 162, with all 171 decided by the historical portfolio.
[Previous checkpoint](exceptional-resource.md) · [Source policy and checker](../experiments/cnf_joint_occupancy.py).

## Recognition from clauses

Run the existing signed rectangle and matching rules first. For the extension,
recognize equally wide demand clauses on disjoint signed choices, with every
other normalized clause forbidding a pair of choices from different demands.
Peel spanning components of the exclusion graph that meet each demand once
and lack at most one exclusion. One remaining choice per demand goes to the
previous single-resource rule.

When two choices per demand remain, a connected exclusion component must
stay in one column. Its variables must belong to different demands. The
components holding the two choices of any demand must receive opposite
colors. Bipartite coloring of these constraints recovers a valid matrix
even if both columns decompose into many components. Either color orientation
within an independent block gives a valid interpretation. A repeated demand
within a component, an odd cycle of opposition constraints, or more than
two remaining choices per demand makes this rule decline. The ordinary
bounded search receives the remaining budget.

## Which combinations require a matching calculation?

For each exceptional column list its inclusion-maximal compatible demand
sets. Let `A` and `B` be one set from each list. Assign `A` to the first
column and `B ∖ A` to the second. This uses their union exactly once,
including any demand able to use both. Let `R` be the uncovered demands,
`r` the number of ordinary columns and `G[R]` the graph of ordinary
permitted pairs among those demands. This choice works precisely when

```text
|R| − maximum_matching_size(G[R]) ≤ r.
```

Every model can select one true literal per row and extend its two exceptional
occupancies to maximal compatible sets. Enlarging their union can only remove
ordinary obligations. Conversely, a matching lets two demands use each
matched ordinary column and places the remaining demands singly. Each
ordinary column supports at most one pair, so distinct matched pairs can
always use distinct columns.

Different unions can leave the same edges with different numbers of isolated
demands. For that edge set, keep the union with the fewest uncovered demands.
It requires the fewest double uses, and its matched pairs still refer to
original rows. This is why all 586 occupancy pairs on the six earlier
two-resource examples reduce to six matching calls, one per formula.

For UNSAT, the certificate contains the signed matrix, both occupancy lists,
and matching barriers. The checker reconstructs all edges from the clauses.
Each listed set must be compatible and every singleton covered. For each
listed set `K` and each absent demand `v`, a listed set must contain
`(K ∖ N(v)) ∪ {v}`, where `N(v)` are its forbidden neighbors. To see why this
covers every compatible set, remove one member `v` and apply induction.
The smaller set fits in a listed `K`, and none of its members is a neighbor
of `v`. Either `K` already contains `v`, or the extension check supplies
the containing set. The verifier visits every pair in the two covers. It
reuses matching upper bounds for identical edge sets and checks each pair's
own deficit. A SAT result carries a full assignment checked on the raw input.

## Measurements

Each procedure has two million logical work units and 200,000 logical storage
words per input, including verification. Generated inputs have shuffled clauses,
signed variables, and no row or column labels. Build work below includes
verification and unsuccessful attempts. Cold work covers saved decisions.

| Panel | Earlier → current decisions | Earlier → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Fixed 171 | 162 → 162 | 47,580,172 → 47,583,343 | 1,844,470 | 51,120 / 20,897 |
| Earlier paired 18 | 18 → 18 | 489,607 → 489,607 | 184,571 | 35,592 / 30,993 |
| Earlier signed 24 | 24 → 24 | 1,348,511 → 1,348,511 | 409,010 | 40,916 / 33,974 |
| Earlier mixed 24 | 19 → 24 | 11,474,510 → 1,894,083 | 417,979 | 41,078 / 34,018 |
| Earlier CLIQUE thresholds 9 | 8 → 8 | 3,992,733 → 3,992,733 | 1,513,195 | 169,452 / 141,985 |
| New two-resource 12 | 2 → 12 | 21,734,542 → 1,223,720 | 272,426 | 46,988 / 38,907 |
| New disconnected pairs 6 | 6 → 6 | 399,557 → 98,198 | 9,030 | 14,464 / 1,104 |
| New three-resource 6 | 1 → 1 | 10,549,374 → 10,550,145 | 2,331 | 94,776 / 960 |

The 12 new two-resource cases took 951,294 discovery units and 272,426
verification units. Their 1,416 occupancy pairs give 18 distinct ordinary
residuals summed over the panel. With early exit on a checked model,
discovery calls matching 15 times. One SAT/UNSAT pair differs only in
whether an ordinary shared pair uses the centers of two stars. A separate
test requires a nonempty matching barrier after both exceptional columns
have been assigned.

Cold replay accepted all 255 decisions across 270 inputs with matrix
discovery, occupancy generation, matching search and fallback search disabled.
It loaded 230 parent payloads and 25 new ones. The new evidence file is
66,896 bytes. Building the checkpoint including baseline runs and ablations
took 9.33 seconds, with peak process RSS of 46,678,016 bytes. Cold replay took
0.223 seconds and peaked at 50,233,344 bytes. These timings describe the
recorded run. Exhaustive checks compare all 1,024 five-demand exclusion
graphs with independent subset enumeration and 16,384 signed CNFs with raw
truth tables. [Build](../experiments/results/cnf-joint-occupancy/build.json) ·
[Cold replay](../experiments/results/cnf-joint-occupancy/replay.json) ·
[Exhaustive and adversarial tests](../solver/test_cnf_joint_occupancy.py).

## Where the method stops

A single column with `q` disjoint forbidden pairs has `2^q` maximal compatible
occupancies. When the union of the two exclusion graphs is bipartite,
assigning one color to each column immediately satisfies all demands.
On the aligned-pair controls with 10 and 12 pairs, turning off this shortcut
exhausts the two-million-unit budget. With it, the complete checked decisions
take 25,830 and 37,928 units. Arbitrary exclusions already encode CLIQUE in
one column, so acquiring the lists and checking their product can be expensive.

The remaining 15 open inputs include the nine fixed source-only misses, the
six-pentagon storage stop, and five of the six new three-resource controls.
On three competing stars, all double uses require the same center. On three
disjoint-pair controls, three resources can each serve a distinct pair. The
next experiment can recover the resource associated with each allowed pair
and count how many disjoint pairs can actually be used together. This tests
the unresolved interactions without generating three full occupancy lists.
