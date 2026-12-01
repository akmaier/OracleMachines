# Certifying private-column occupancy from forbidden pairs

Both open 11-pair private-column cases now have checked answers. The
satisfying placement took 196,986 logical operations and peaked at 13,168
storage words. In the one-column deficit, 28 demands must fit into 27
mutually exclusive groups of literals. Checking the original clauses
establishes that bound. Discovery and checking took 166,077 operations
and 10,123 words. Both previous attempts reached the 200,000-word limit
while enumerating compatible occupancies. The private column alone admits
177,147 subsets.
[Per-case results](../experiments/results/cnf-private-columns/build.json).

## The local optimum

A row is in a column's sharing support when the column permits it to
share with some other row. Here each such row is in the support of only
one column. Within a support of size $n$, form the graph $H$ whose edges
are forbidden pairs. A simultaneous occupancy is exactly an independent
set of $H$.

When the exclusions are $m$ disjoint pairs, taking one row from each pair
and every isolated row packs $n-m$ rows. The pairs and the unmatched
singletons also partition the support into $n-m$ groups with capacity one
apiece. This gives both sides of the optimum without listing compatible
subsets.

Overlapping exclusions require a different count. If a row conflicts with
two others, those other two can still occupy the column together. When
$H$ is bipartite, a maximum matching of size $m$ gives $m$ disjoint
forbidden pairs. The remaining unmatched rows complete the same upper
bound of $n-m$. Alternating paths give a vertex cover of size $m$.
Its complement is an independent set of that size $n-m$, attaining the
bound. The implementation uses the existing matching and vertex-cover
routines, with a direct calculation for disjoint pairs. An odd cycle sends
the case back to the earlier solver.
[Solver](../experiments/cnf_private_columns.py).

If a column's private support can seat $a_j$ rows, it saves $a_j-1$
columns compared with placing those rows singly. The different supports
are disjoint, so their placements coexist. After taking them, each other
row can sit alone in an unused column. A rectangle with $d$ rows and
$w$ columns is satisfiable exactly when $w+\sum_j(a_j-1)\ge d$, with
the sum over nonempty supports.

For UNSAT, put all rows outside each private support into its first
exclusion group. They conflict with every row in that column. A column
without a sharing support contributes one group. Across the rectangle
these groups partition the signed demand literals, and each can serve
at most one demand. A strict deficit uses the existing capacity proof
format. Its verifier checks the demands and the needed binary exclusions
directly, without recovering the graph or running matching. For SAT, the
verifier checks a full assignment against the original clauses.

## Coverage and cost

Each case has two million operations and 200,000 storage words for discovery
and checking combined. Work totals include stopped attempts. The ten private
cases are a subset of the inherited panel.

| Cases | Prior decisions | Current decisions | Prior work | Current work |
| --- | ---: | ---: | ---: | ---: |
| Inherited panel | 737/753 | 739/753 | 305,205,273 | 303,404,649 |
| Inherited private columns | 8/10 | 10/10 | 2,625,758 | 828,320 |
| New disjoint pairs and one-clause repairs | 6/12 | 12/12 | 4,291,754 | 2,173,203 |
| New two-edge paths and four-cycles | 4/16 | 14/16 | 10,558,129 | 9,769,369 |
| New controls with one five-cycle | 2/8 | 2/8 | 2,957,502 | 2,975,832 |

Across 38 completed comparisons, directly handling disjoint pairs reduced
matching searches from 397 to 217 and saved 29,533 operations. The
15-fork deficit contains 52 demands and has a 51-group proof. Removing
a single exclusion from the disjoint-pair deficit gives a model at every
tested size. The original proof fails when replayed on the repaired source.

All 737 earlier decisions survived. The checkpoint references 731 parent
payloads and stores 36 new payloads in 504,622 bytes. Two runs reproduced the compressed sources,
proof bytes and logical ledgers. Cold replay checks
427 SAT models and 340 UNSAT proofs across 789 inputs. Independent
subset enumeration within the small exclusion components checked every
new control label, including the eight open controls. Exhaustive tests
compared the local rule with brute force on every labeled five-row
graph. It recognized all 376 bipartite graphs, and the constructed
occupancy and its bound agreed with the independent optimum in each.
[Controls](../experiments/measure_cnf_private_columns.py) ·
[Tests](../solver/test_cnf_private_columns.py) ·
[Protocol](../experiments/results/cnf-private-columns/protocol.json) ·
[Cold replay](../experiments/results/cnf-private-columns/replay.json).

## Remaining gap

Fourteen inherited and eight new cases remain open. Six of the new ones
mix disjoint forbidden pairs with a single five-cycle. The matching
partition gives a bound of three on the five-cycle, whereas only two
vertices can be occupied. The next experiment can keep the pair results
and certify the cycle separately. Each cycle edge can have at most one
occupied endpoint. Summing these inequalities bounds occupancy by half
the cycle length rounded down, and alternating vertices attain the bound.
A verifier for that bound must check the cyclic exclusions in the source.
A partition of the five rows into pairwise-excluding groups needs at least
three groups, so the existing capacity certificate cannot express the
two-row bound on this cycle. Test both the deficit and the SAT repair obtained by deleting a cycle
edge. Two further open controls have fifteen even cycles and exceed the
work budget during model construction or proof checking.
