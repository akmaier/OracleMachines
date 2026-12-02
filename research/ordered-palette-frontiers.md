# When can ordering save a finite SAT scheme?

One rule recovers a three-state frontier on every comb in the private three-choice rectangle construction, starting with shuffled signed clauses. For square grids, even the best fixed vertex order has a cut with exponentially many different sets of legal completions. Both statements concern the same projected three-coloring relation. A grid also has a two-color witness. The lower bound therefore distinguishes the cost of representing every conditional answer from the cost of finding one satisfying assignment.

## Recovering the scheme from clauses

Each vertex corresponds to a mandatory pair of demand rows with three private columns. A source model can select exactly one true cell in each row by switching off surplus choices, since this preserves every binary exclusion. A separate three-leaf star can contribute one more pair. The row surplus equals the number of vertex pairs plus one, so every vertex pair and one star edge must be used. The existing construction specifies how a placement and a coloring lift in both directions. [Construction and equivalence](finite-sat-schemes.md#a-size-independent-rule-and-a-boundary-at-three-choices)

The new route starts with the raw CNF. It indexes the disjoint signed demand rows and counts binary exclusions between each pair of rows. A pivot with exactly one exclusion per column to every other row can label the columns by its neighbors. The implementation screens by counts, verifies the resulting bijection in every demand, then checks the within-column permissions and cross-column links against the source. In the constructed family every untouched row is a valid pivot. Every row that could share a column has fewer than the required number of exclusions to its partner or to a star neighbor. Links between different vertex pairs never repair that deficit. Consequently the screen finds a true pivot for every variable renaming, sign change, clause order and literal order of this family. On a more general source an ambiguous pivot can return open.

The solver accepts three distinct private columns per disjoint pair, one star, the stated surplus and links exclusively between candidate cells of different pairs. Each link forbids its two physical choices. A negative decision exhausts the exact projected relation. For a positive decision the solver reconstructs all choices, assigns the remaining rows to distinct spare columns, and checks every original clause. A singleton-link control returns open. These hypotheses also allow partial forbidden relations and independent permutations of the labels in each domain. [Solver](../experiments/cnf_palette_frontier.py)

## Choosing an order without grid coordinates

In each connected component, find a farthest vertex from an arbitrary seed by breadth-first search, then visit the distance layers from that vertex. Visit lower-degree vertices first within a layer and break further ties by recovered row index. After each choice, retain the assignment only on processed vertices that still have unprocessed neighbors. Prefixes with the same assignment have identical feasible continuations. A predecessor per reached tuple supports witness reconstruction.

On a comb with a private leaf at each spine vertex, every farthest vertex lies at a terminal leaf for spine length at least two. The sweep walks down the spine, processing a newly available leaf before the next spine vertex in the same layer. At most one processed vertex remains exposed after each step. On an ordinary rectangular strip of width $a$ and length $l\ge a$, every farthest vertex is a corner. A distance layer is a diagonal with at most $a$ vertices. During a sweep only the current and preceding layer can still constrain the suffix. Thus the frontier size is at most $2a$, independently of length and tie order.

With $n$ vertices and maximum frontier size $b$, at most $3^b$ assignments survive in any layer and at most $3n\,3^b$ choices are tried. Tuple construction and constraint checks cost $O(b+1)$ per trial in the logical hash-table model. The two working layers take $O((b+1)3^b)$ words and retaining predecessors takes $O(n3^b)$ more. Source recognition, exact projection, ordering and lifting all take polynomial time in the explicit rectangle input. This gives a uniform polynomial algorithm for each fixed strip width, with no advice or supplied coordinates. The measured storage includes recognition and backtracking data. Counts of active states alone omit both.

## A lower bound that holds for every fixed order

For each $s\ge2$, take the ordinary $s\times s$ grid with three named colors. Fix **any** order of its $s^2$ vertices. At a cut, an exact residual is the set of labeled suffix colorings that extend a particular prefix coloring. Any layered scheme using a separate state for each distinct nonempty residual must at some cut have at least $2^{\lfloor s/2\rfloor}$ states.

1. Cut the order when the first row becomes completely processed. If another row is untouched, every column has a vertical edge crossing the cut. Otherwise the other $s-1$ rows are all partial and each has a horizontal crossing edge.
2. Take one such edge per line and keep the larger of the even- or odd-numbered line sets. This yields at least $\lfloor s/2\rfloor$ crossing edges. The retained lines are separated by at least two, so the grid induced by the chosen endpoints consists solely of these edges.
3. Start with the checkerboard coloring using colors 1 and 2. On the prefix, recolor any subset of the chosen processed endpoints to color 3. Every prefix extends by leaving the suffix at its checkerboard colors. To read any one subset bit, recolor just the corresponding suffix endpoint to 3. This suffix extends the prefix exactly when that bit was clear. All subsets therefore have distinct nonempty residuals.

The sweep upper bound gives at most $3^{2s}$ states for one order. Together the bounds put the **best possible peak over all fixed vertex orders at $2^{\Theta(s)}$**, or $2^{\Theta(\sqrt n)}$ for $n=s^2$ vertices. This covers orders of whole projected vertex choices. Factored constraints, decision-only witnesses, adaptive decompositions, and orders on individual Boolean encoding variables are outside the statement. Width lower bounds for other ordered compilation languages have established precedents. Amarilli, Monet and Senellart prove related results for bounded-degree monotone Boolean formulas. The argument here works directly on named ternary coloring choices. [ICDT paper](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ICDT.2018.6)

## Checks and costs

Independent full-coloring enumeration gives the exact numbers below. For every vertex subset we grouped its prefixes by their full sets of suffixes and counted distinct nonempty sets. Dynamic programming over subsets minimized the largest count along any order. Direct permutation enumeration independently checked both smaller grids. The crossing-edge construction was also verified on 17 orders per square size up to $64\times64$, with every distinguishing suffix tested for small matchings. [Exact widths and witness checks](../experiments/results/cnf-palette-frontier/grid-residuals.json)

| Grid | Proper labeled colorings | Vertex orders covered | Minimum possible peak of distinct nonempty residuals |
|---|---:|---:|---:|
| 2 × 2 | 18 | 24 | 6 |
| 2 × 3 | 54 | 720 | 9 |
| 3 × 3 | 246 | 362,880 | 18 |
| 3 × 4 | 1,122 | 479,001,600 | 18 |

Starting from shuffled rectangles, the solver decided **all 64 labeled four-vertex graphs** within the original budget, including the unsatisfiable complete graph. The previous projection from supplied coordinates decided only the edgeless three-choice case. A separate 34-case panel uses two shuffles per graph or edit, paths, combs, strips and pairs of formulas separated by one binary exclusion. That exclusion takes away the last common color for the endpoints of the missing edge of $K_4$ and changes SAT to UNSAT. The solver receives no generator coordinates. An audit aligns the recovered rows and columns against the planted signed literals and compares every projected conflict.

| Policy on the same 34 cases | Work / storage caps | SAT | UNSAT | Open |
|---|---|---:|---:|---:|
| Distance-layer order, merged states | 2M operations / 200k words | 16 | 4 | 14 |
| Distance-layer order, merged states | 24M / 500k | 30 | 4 | 0 |
| Raw row order, merged states | 24M / 500k | 24 | 4 | 6 |
| Distance-layer order, unmerged states | 24M / 500k | 18 | 4 | 12 |

These comparisons use the same recognition, transitions and lifting. The unmerged baseline retains each reachable prefix separately through a layer. It measures the effect of merging in this recurrence. A first-witness depth-first search can do less work on satisfiable inputs. All fourteen stops at the original caps exhausted work during coordinate recovery. These cases are a separate panel from the 440-formula partition.

On a 24-vertex comb encoded by 371,344 clauses, both shuffles peaked at three states, required 210 trial choices, and retained 70 predecessor records. Ordering cost 1,256 operations and the recurrence cost 2,909 including witness tracing. End-to-end work was 13.46M operations with a peak of 196,756 logical words. At the same vertex count the 2 × 12, 3 × 8 and 4 × 6 strips peaked at 18, 54 and 162 active states. [Per-source results, costs and open outcomes](../experiments/results/cnf-palette-frontier/shuffled.json)

Reproduce the two ledgers with `python3 -m experiments.measure_cnf_palette_frontier /tmp/shuffled.json` and `python3 -m experiments.measure_cnf_grid_residuals /tmp/grid-residuals.json`.

## Next test

Try a decision scheme that learns consistent color names across the private domains. Each ordinary coloring edge forbids a perfect matching of two three-choice domains. Transport the labels along a spanning tree and verify each remaining edge. If the transports agree and the graph is bipartite, two colors give a global witness to lift and check. Compare growing squares against the same frontier procedure. Include a permuted edge around a cycle, a partial exclusion, and non-bipartite SAT and UNSAT controls. A failed transport should keep the existing relation solver available. Charge recognition separately, since dense CNF input already dominates the smaller frontier experiments.
