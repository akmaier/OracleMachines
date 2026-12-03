# Six local tables recover arbitrarily many layers of matched edges

The previous solver exhausted its 500,000-word limit on a 28-vertex encoding of the four-clique. Given exactly the same projected graph and private color names, the new solver found six four-vertex interiors, recovered the four-vertex clique, and proved UNSAT in **7,906 logical operations with 2,245 peak words**. The recognizer received no terminal names, block boundaries, or generating graph. The old run reproduced its archived budget stop exactly. [Original construction](palette-matching-deletions.md) · [Per-case ledgers](../experiments/results/cnf-palette-blocks/verification.json)

## Recovering a block

Index each degree-three vertex by its sorted triple of neighbors. Suppose three vertices share the same triple and at least one of their common neighbors, $z$, has degree three. Its entire neighborhood consists of these three vertices. The four vertices therefore have just two external terminals, $x,y$. Several valid choices of $z$ are possible at a leaf or in an isolated $K_{3,3}$. We accept disjoint interiors, prohibit using an accepted terminal as a private vertex, and allow distinct blocks to share terminals.

Read all nine binary conflict relations of the block. For each of the nine terminal assignments, try each of the three colors of $z$. With $x,y,z$ fixed, the three remaining vertices are independent. If all have a legal color, save a witness consisting of $z$ and the three choices. A missing table entry forbids that terminal pair. Conjoin these new exclusions with any existing terminal edge and all other blocks on the same pair. The resulting graph preserves exactly the assignments on its surviving vertices that extend to the original graph. On SAT, apply the saved witnesses in reverse layer order and check the resulting model. On an arbitrary recognized block, this uses at most 27 center trials and 81 three-color mask intersections. The underlying operation is existential elimination. [Implementation](../experiments/cnf_palette_blocks.py) · [Dechter on elimination in constraint networks](https://doi.org/10.1016/S0004-3702(99)00059-4)

We compared building every table directly with a cache keyed by the actual local constraints. To compare renamed copies, use a common neighbor with three perfect incident matchings to name the three spokes, then a spoke with three perfect matchings to name the other two vertices. These five tree matchings become identities. Re-express the other edges in those coordinates, sort the spokes by their three edge masks, and retain the inverse maps for witnesses. If such a tree is unavailable, the actual locally indexed masks still give a safe key. Equal keys agree on every forbidden pair in the transported coordinates. A cache miss triggers exact compilation. Both methods run the same solver on the residual graph.

## An all-depth family

Start with any simple graph of minimum degree at least two with one forbidden ternary perfect matching on each edge. Replace each edge by the previously verified inequality block, transporting its second terminal along the edge matching. A single substitution of every edge changes $(n,m)$ to $(n+4m,9m)$ and preserves exactly the assignments on the original vertices. Repeat uniformly to any finite depth $d$.

Each old vertex now has degree at least six. In each new block the private center is the unique degree-three vertex among the three common neighbors. The three spokes of one block are grouped together. Its private center distinguishes their neighborhood from that of every other block. Thus one recognition pass removes the entire latest expansion, even after arbitrary permutations of vertex IDs and independent renaming of every local palette. Induction recovers all $d$ layers. A base graph which itself contains a further valid block may be reduced further.

After the five tree matchings are aligned, the private name permutations cancel. The normalized masks depend only on terminal orientation, which spoke provided the reference, and the ordering of the pivot's three colors. Exhausting both terminal orders, all six spoke orders and all six pivot name orders gives **six distinct keys** for the intact construction. The solver generates at most six tables in total across all clean expansion layers. Its cache begins empty. It saves the local maps and a reference to the appropriate witness table at each occurrence.

The expanded graph has $9^d m$ edges and $n+m(9^d-1)/2$ vertices. Each pass scans its graph and uses a bounded amount of work per discovered block. The layer sizes decrease geometrically back to the base graph. Discovery, compilation, contraction, and lifting therefore take linear total work in the expanded **projected** graph under the logical word model with expected constant-time dictionary access. Linear storage suffices, including witness records. Add the cost of solving the base graph and any further reductions, checking a positive witness, and recovering the projected graph when the input is raw CNF. A base cycle is handled by the existing peeling rule. General base graphs already include NP-complete 3-colorability.

## What one edit changes

In one clean inequality block, all 27 possible deletions of a forbidden pair admit exactly one formerly forbidden equal terminal pair. For equal terminal colors $t$, each of the three spokes $j$ is the unique blocker at center value $t+j$ modulo three. On that spoke the three neighbors forbid three distinct colors. Deleting a particular matching pair frees its color for exactly one $t$, because the neighbor's chosen color is a bijective function of $t$. All previously allowed terminal pairs still extend. Of the 54 possible additions, 24 each exclude one previously allowed terminal pair and 30 preserve the relation. These counts come from independent enumeration of all 729 local assignments for every edit.

Consequently, a single deletion anywhere in a clean depth-$d$ expansion changes one pair along exactly one chain of $d$ enclosing blocks, up to transported names. All other blocks keep their clean relations. Each affected relation still contains a nonempty set of forbidden pairs, preserving the topology needed by the next pass. At most $6+d$ tables are built for the expansion layers. There is also a depth-independent ceiling of $6+108$ for a single deletion because the complete finite audit of one-deletion local keys gives 108 possibilities. The corresponding audit gives 216 keys for single additions. These are counts of this implementation's encodings. In the benchmark the solver rebuilds from its input after each edit.

Even when the terminal relation survives, an old witness may fail. Fourteen of the 30 relation-preserving additions invalidate at least one witness saved by the direct compiler in the original coordinates. For example, adding the pair forbidding values 1 and 0 on vertices 0 and 3 invalidates the old witness $(1,0,0,0,0,0)$. Its terminal pair $(1,0)$ still extends. A future incremental implementation must update or revalidate its witness data.

## Measured costs

The first row replays the archived graph. Other rows use fresh independent local names and shuffled vertex IDs. All projected positive totals include checking every restored choice and edge.

| Projected input | Vertices | Previous solver work | Direct tables | Reused tables |
| --- | ---: | ---: | ---: | ---: |
| Archived encoded four-clique, UNSAT | 28 | storage cap | 7,955 | 7,906 |
| Fresh encoded four-clique, UNSAT | 28 | storage cap | 7,964 | 8,369 |
| Encoded four-clique minus one edge, SAT | 24 | 288,608 | 6,206 | 7,304 |
| Encoded 512-cycle, SAT | 2,560 | storage cap | 637,284 | 554,720 |
| Three expansion layers on the four-clique, UNSAT | 2,188 | storage cap | 541,381 | 453,166 |
| Three expansion layers on the four-cycle, SAT | 1,460 | storage cap | 405,149 | 346,896 |

In the depth-three clique, the passes recovered 486, 54 and six blocks. All six distinct tables were built in the first pass. The single-pair repair of the same graph was SAT and built nine tables for the 546 blocks. It used 521,125 operations in total, including 21,036 for lifting through the blocks and 45,935 for the final graph witness check. Coloring the original four-clique after releasing one equal pair is possible by giving those endpoints the permitted shared color and the other two vertices the remaining colors.

On the boundary controls, two blocks with the same terminals and a direct edge jointly gave UNSAT. Deleting one pair from that direct edge gave SAT. The isolated $K_{3,3}$ exposed two overlapping candidate orientations and the solver used one. Added neighbors that broke the required isolation caused the recognizer to decline. The fallback solver still returned SAT, with 108 operations of extra discovery work.

The separate raw-CNF panel has two signed shuffles each for an encoded triangle and four-clique, each intact, with one forbidden pair removed, and with one relation-preserving pair added. Each edit changes exactly one source clause. Against 2M work and 200k words all twelve remained open, six in coordinate recovery and six in relation extraction. At 24M work and 500k words the previous solver decided six and the block methods decided **all twelve** (eight SAT and four UNSAT). On the first four-clique shuffle the intact source had 580,481 clauses and took 18,566,164 operations with reuse. The one-clause SAT repair took 20,949,878, including source-model lifting and checking. [Reproduction program](../experiments/measure_cnf_palette_blocks.py) · [Exact table and overlap regressions](../solver/test_cnf_palette_blocks.py)

Run `python3 -m experiments.measure_cnf_palette_blocks /tmp/palette-blocks.json` to reproduce the measurements.

## Next experiment

Use the recognized hierarchy as a dependency index for a stream of named edits. Compare full rebuilding with recompiling just the affected block and its ancestors. Separate a change to the terminal relation from a change only to the lifting witness. Charge initial discovery, binding an incoming edit to the stored input, residual solving, model reconstruction, and independent verification. Fresh shuffled raw input still needs a verified correspondence before it can use an old index.
