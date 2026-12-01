# Covering placements through permitted contact pairs

The solver now decides all three archived inputs on three linked
13-cycles using only their signed clauses. It constructs a model for
the threshold formula, proves that 45 demands have only 44 places in
the shortage, and constructs a model after one exclusion is removed.
It discovers six alternatives in each case. On the shortage, mapping the
certificate rows back to the signed generator yields the three original
five-contact groups and the three linking pairs. The previous checkpoint
needed the generating groups to exhibit those six alternatives.
[Archived comparisons](../experiments/results/cnf-contact-neighborhoods/build.json).

## Why a pair can cover many placements

Within one private column, a row is a vertex of the exclusion graph.
An independent set is a placement. Work on one connected component
of this graph at a time. Its contacts are the vertices of exclusion
degree greater than two. Let $D$ be its remaining vertices. In the
permission graph on the contacts, two distinct vertices are adjacent
when they may share the column. Occupied contacts necessarily form
a clique in that graph.

For any permitted pair $a,b$, collect its endpoints and **all their
common permitted partners**. Every placement occupying that pair uses
only contacts from this set. If adding $D$ gives maximum exclusion
degree at most two, one path-and-cycle packing bounds and attains the
maximum over this entire set. The packing may use any subset of the
retained contacts. It can therefore cover other pairs as well.

Three operations keep the cover small or extend it to more inputs.

- **Split common partners.** The partners occupied alongside a pair
  form a clique and must lie in one connected component of the
  permission graph on those partners. Try each component together
  with the pair and $D$. A pair with no common partner needs only
  the two endpoints and $D$.
- **Remove settled edges.** Once domains cover all remaining cliques
  through a pair, remove its permission edge from the search. Any
  uncovered clique uses only remaining edges. A pair whose common
  neighborhood was too large may now fit. A pass that settles no
  edge ends this attempt and leaves the input to the existing
  portfolio. On the joined-partner 13-cycle shortage five pairs
  survive the first pass, and the second pass completes the cover.
- **Merge overlapping domains.** Discard a contained domain. Try
  combining others when the union together with $D$ still has maximum
  exclusion degree two. Prefer the feasible union with the greatest
  overlap among the domains already retained. This preserves coverage,
  and any placement gained in the union is still valid in the source.
  On the archived shortage, 15 distinct pair neighborhoods reduce to
  six packings.

Include a singleton for each contact with no permitted partner. Every
placement with zero or one occupied contact is then covered as well.
Take the largest packing per exclusion component and add the component
optima within the column. Since there are no cross-component exclusions,
a maximizing placement is obtained by taking the union. Universal rows
can always sit alone. The solver uses disjoint sharing supports to
construct models across columns.

For $h$ contacts and $m$ permitted pairs, each progressing round removes
at least one of the $m$ edges. Each edge settles once and contributes at
most $\max(1,h-2)$ domains, one per component of its common partners
when a split is needed. Including isolated contacts gives at most
$h+m\max(1,h-2)$ domains before merging. Each common-neighborhood walk
and degree test is polynomial. The successful rule defines a polynomial
recognition and packing procedure on the bound private-column layout.
Other CNFs, and covers that stall, still require other methods.
[Discovery and independent checker](../experiments/cnf_contact_neighborhoods.py).

## Checking the original formula

A shortage certificate stores the signed demand matrix, the rows in
each exclusion component and its contact domains. The checker reconstructs
the exclusions from the original clauses. It verifies the component
partition and checks the induced degree and capacity of every submitted
domain. To establish completeness it removes a verified permission edge
immediately. It can verify a whole common neighborhood at once or
intersect the possible enclosing domains along each connected set of
common partners. Each round preserves the invariant that every
uncovered clique uses only unremoved edges.

Checking that each pair appears somewhere would be insufficient. Three
two-vertex domains may contain all three edges of a permitted triangle
while missing the placement that uses all three contacts. The tests
include this counterexample, lost domains, a stale shortage proof after
the one-clause repair, and a cross-component exclusion introduced after
discovery. They also check all 1,024 labeled five-vertex graphs for
placement coverage and compare discovered bounds with exact occupancy
on larger seeded graphs. [Regression tests](../solver/test_cnf_contact_neighborhoods.py).

## Costs and remaining gaps

| Archived three-cycle case | Unmerged packings | Merged packings | Discovery work | Source check | Peak words |
| --- | ---: | ---: | ---: | ---: | ---: |
| At threshold | 15 | 6 | 758,102 | 253,881 | 39,888 |
| One column short | 15 | 6 | 550,176 | 433,464 | 27,789 |
| One exclusion removed | 13 | 6 | 732,581 | 244,602 | 38,533 |

On the 1,065-input inherited panel, checked coverage rises from 1,047
to 1,050. Total work on the 1,047 previously decided inputs falls by
4,848,779 logical operations, with a median change of zero. Individual
changes range from 693,569 fewer operations to 33,660 more. Across all
155 cases using contact neighborhoods, merging reduces the number of
path packings from 2,508 to 965. It saves 728,314 operations in total,
although 11 cases spend more on merging than they save in packing and
checking. Both comparisons use the same discovery-plus-verification limits
of 2,000,000 logical operations and 200,000 storage words per source.

| Fresh signed controls | Previous portfolio | Current portfolio |
| --- | ---: | ---: |
| Two permissions share an endpoint across groups | 6/9 | 9/9 |
| One exclusion deletion completes a triangle across three groups | 6/9 | 9/9 |
| Two contacts per group can form a six-contact clique | 3/9 | 9/9 |
| Two contacts share partners in two separate groups | 3/9 | 9/9 |
| A permitted pair joins those two partner groups | 3/9 | 9/9 |
| Four groups linked in a cycle by permitted pairs | 3/9 | 9/9 |
| Four independent exclusion components with seven mutually excluding contacts each | 0/9 | 9/9 |
| The same components joined by three exclusions | 0/9 | 0/9 |
| **Total** | **24/72** | **63/72** |

Each family has three sizes, each with a threshold, a shortage and
a single-exclusion edit. Some edits leave the shortage intact. An
independent include/exclude calculation on the raw signed clauses
checks all 72 labels. Cold replay checks **1,113 of 1,137 inputs**
(641 models and 472 refutations). Of the prior 1,047 payloads, 996 are
reused exactly. The new checkpoint stores 117 payloads in 2,390,830
bytes. Two runs produced identical controls, proofs and logical
measurements. [Benchmark](../experiments/measure_cnf_contact_neighborhoods.py) ·
[Checkpoint](../experiments/results/cnf-contact-neighborhoods/checkpoint.json) ·
[Cold replay and controls](../experiments/results/cnf-contact-neighborhoods/replay.json).

## The remaining interface between exclusion components

There are 24 open inputs. Fifteen predate these neighborhood controls.
The other nine are the linked exclusion components in the last row of
the table. The three cross exclusions form a path on four connector
vertices. Ignoring the links gives an incorrect capacity on the
11-vertex-per-component shortage. Each component seats two rows with
its connector absent and three with it present. Independent maxima
sum to 12, but at most two of the four connectors can be present at once.
The special column therefore seats ten rows and the entire formula
has 49 places for 50 demands. A single deletion raises the first
component's connector-absent capacity to three, the special-column
capacity to 11, and the total to 50.

Using the generating row groups, the diagnostic verifies the cross
exclusions on the signed source, reuses local maxima for identical
ordered exclusion graphs, and propagates two connector states down
the chain. The shortage has only one distinct local graph and needs
12 distinct local include/exclude states. The independent whole-column
calculation agrees on all nine linked cases. These supplied-group results
are excluded from the discovery totals. The next step is to identify
the connecting exclusions from the source graph and compose independently
checked conditional packings across them.
