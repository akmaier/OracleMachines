# A matching criterion for any number of star resources

The five previously open three-resource controls now have checked answers.
On their six-input panel, total work including verification fell from
10,550,145 to 366,066 logical operations. The same procedure decides all
12 new controls with six, nine or eleven affected resources. All previously
certified inputs retain their verdicts.
[Previous two-resource checkpoint](joint-resource-occupancies.md) ·
[Recognizer and verifier](../experiments/cnf_star_resources.py).

## When the resource labels can be dropped

Consider a signed rectangle of disjoint demand clauses. A row chooses a
resource, and binary clauses forbid pairs of choices in the same column.
Suppose all permitted pairs on each resource contain a common demand
called its center. Centers may repeat across columns, one pair may have
several supporting columns, and a column may have no permitted pair.
Let G contain an edge for every pair allowed on at least one resource.
With d demands and r resources, the exact criterion is

```text
d − maximum_matching_size(G) ≤ r.
```

To prove necessity, choose one true literal per demand from any model.
Three demands cannot occupy a star resource because their three pairs
would have no common center. Each double use therefore contributes a
disjoint pair, and at least d − r double uses are needed. Conversely,
choose a supporting column for each edge in a matching. If two matched
edges had the same supporting column, both would contain its center,
contradicting disjointness. Place the pairs on their chosen columns
and assign the remaining demands singly to unused resources.

This gives polynomial recognition and decision on this family. It
strictly extends the earlier restriction of one missing exclusion per
column. It also overlaps the one- and two-resource occupancy rules, and
removes their occupancy enumeration on star-shaped inputs.

## Recovering the columns from unlabelled clauses

The procedure normalizes the clauses and checks for equally wide demand
rows with disjoint variables covering the input vocabulary. Every remaining
clause must represent an exclusion between choices in different rows.
With at least three demands, all leaves of a star column form an exclusion
clique. The column is connected unless its center has lost every exclusion.
In that case a component of size d − 1 identifies the missing row. Pair
the component with an isolated choice in that row. If several isolated
choices qualify, any pairing works because these choices have no exclusions.

In a reconstructed column, compare the total number of missing edges with
the largest missing degree of any vertex. Equality certifies that every
missing edge meets this vertex. Discovery then scans its missing neighbors
to obtain the allowed pairs. A cheap initial screen can decline when more
than r choices have fewer than d − 2 binary occurrences. Only the centers
can have that few exclusions. The existing source policy takes over when
recognition declines, using the same remaining budget.

A positive result stores a raw-source model. For a deficit, the checker
reconstructs the pairs from the signed matrix by testing the binary clauses
directly, intersects their endpoint sets within each column and checks an
odd-component matching bound on the union graph. It can also verify a
certified core on a source with extra clauses. Cold checking calls neither
column discovery nor augmenting-path search.

## Results and unresolved inputs

Each case has a shared budget of two million logical operations and
200,000 logical storage words. Fresh controls use shuffled signed names,
literals and clauses. Build work includes discovery, checking and stopped
attempts. Cold work covers the retained decisions.

| Panel | Earlier → current decisions | Earlier → current build work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Original fixed 171 | 162 → 162 | 47,583,343 → 47,803,193 | 1,844,470 | 51,120 / 20,897 |
| Earlier three-resource 6 | 1 → 6 | 10,550,145 → 366,066 | 119,376 | 40,844 / 33,915 |
| New stars 12 | 3 → 12 | 19,116,588 → 1,375,200 | 407,442 | 98,268 / 81,650 |
| New disjoint alternatives 6 | 0 → 0 | 10,997,195 → 11,368,832 | — | 198,744 / — |
| New triple-occupancy controls 6 | 0 → 0 | 11,967,357 → 11,980,505 | — | 142,327 / — |

The earlier three-resource cases took 246,690 discovery units, with one
matching call per formula. The 12 new star cases took 967,758 discovery
units. They include disconnected columns with identical or distinct
centers, and a cycle of possible assignments where restricting r resources
to r − 1 usable leaves changes the answer. Their 477 union edges in total required 12
matching calls. Other inherited panels retain 18/18 paired, 24/24 signed,
24/24 mixed, 12/12 joint, 6/6 disconnected-pair and 8/9 CLIQUE decisions.
The fixed historical portfolio still covers 171/171 with prior evidence.

Across 294 inputs, 272 checked decisions replayed in a separate process.
The checkpoint inherited 244 payloads and stored 28 new ones in 89,294 bytes.
The recorded build, including fresh baselines, took 8.61 seconds and peaked
at 53,280,768 bytes of process RSS. Cold replay took 0.257 seconds and
peaked at 51,347,456 bytes. Exhaustive tests compare 12,167 signed CNFs
against raw truth tables and all 256 subsets of a padded two-by-two-by-two
matching instance against independent permutation enumeration.
[Per-input build records](../experiments/results/cnf-star-resources/build.json) ·
[Cold checks](../experiments/results/cnf-star-resources/replay.json) ·
[Tests](../solver/test_cnf_star_resources.py).

## Why disjoint alternatives change the problem

In a four-demand block, let the first column permit AB and CD, and the
second permit AC. The union has a perfect matching, AB together with CD,
but both pairs need the first column. Adding CD to the second column makes
the block feasible. All six new disjoint-alternative controls contain three
such blocks or their repaired versions. Three controls are SAT and three
are UNSAT. The source procedure leaves all six open. Four reach the work
limit and two the storage limit.

More generally, take a three-dimensional matching instance with three
parts X, Y, Z of size q. Make demands for X and Y, one resource per z,
and allow the pair x,y on z exactly when the triple x,y,z is present.
The permitted pairs on each resource are bipartite, so it can serve at
most two demands. Serving all 2q demands on q resources requires a
perfect three-dimensional matching. Each such matching also gives a
source model. The CNF has quadratic variable count and cubic clause count.
This proves NP-completeness for the broader family, even with the
resource matrix supplied. Padding with forced triples gives width at
least three. [Karp, *Reducibility among Combinatorial Problems*, problem 17](https://www2.seas.gwu.edu/~simhaweb/champalg/tsp/papers/KarpOriginal.pdf).

The next test is to retain the resource on each candidate pair, partition
candidates into components linked by a common demand or resource, and add
the maximum number of disjoint double uses in each component. This targets
the six four-demand-block controls. The six triple-occupancy controls need
a resource that can save two slots in one use. The other ten open inputs
are the nine fixed source-only misses and the six-pentagon storage stop.
