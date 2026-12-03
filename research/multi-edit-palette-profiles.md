# How much must one SAT rule remember about several edits?

On the recursive ternary block family with a bounded residual core, one fixed rule can answer every simultaneous replacement at any number of named leaf scopes. For $k$ names in arbitrary order, the worst-case size of an exact standalone decision summary is **$\Theta(k\log(k+1))$ bits**, independent of expansion depth. If the names are supplied in the leaf traversal order of the compressed expression, **$\Theta(k)$ bits** suffice and are sometimes necessary. A triangle core already attains both lower bounds. The growing information describes which edits interact and how. The evaluator stays fixed.

## The query and its cost model

Fix an expanded instance and $k\geq1$ distinct original binary scopes. Each variable takes one of three values. A query supplies one nine-bit forbidden mask per scope, in an agreed order, replacing all $k$ masks simultaneously. Return whether the resulting instance has an extension to a full assignment. Every query starts from the same snapshot. During a standalone query the algorithm has the summary and the input masks. Any correspondence between names and internal positions must be encoded or supplied explicitly. Names here are ordinals $1,\ldots,k$. Translating arbitrary source identifiers, reading and recognizing a new formula, and returning a checked witness carry additional costs.

The hierarchy replaces each matched edge by the same [six-vertex block](recursive-palette-blocks.md). Its private interior has no neighbors outside that block. Terminal and palette names may change. The upper bound allows any recovered hierarchy of these blocks with a constant bound on the number of residual vertices. The lower bound needs only uniform expansions of a triangle and compatible relabelings. For arbitrary exteriors the earlier sharp worst-case bound for the same standalone mask interface is [$9^k$ bits](joint-edit-palette-profiles.md).

## Upper bound by composing branches

Replace every unmarked subtree by its nine-bit mask on its terminals. If only one block input varies, retain the relation between the nine possible terminal pairs and the nine possible pairs at that input, imposing all the fixed constraints. A terminal pair is feasible exactly when its row intersects the set of permitted input pairs. Along a maximal path with only one varying input, existential composition multiplies these Boolean relations into one $9\times9$ relation, however long the path. At a block with several varying inputs, retain its fixed masks and the positions and orientations of the inputs. Given the child results, checking the six local vertices gives the exact output. When several producers constrain the same scope, take the union of their forbidden masks. A fixed sibling restriction on a single varying input can be folded into its path relation.

After suppressing unary paths, the forest has $k$ leaves and at most $k-1$ branching vertices, including conjunctions. With $b$ branching vertices there are at most $k+b$ paths that need a transfer, counting paths to active roots. The executable expression therefore uses at most $3k-2$ transfer or branching steps and $O(k)$ total child references. This also covers a conjunction with many children. At the roots, test the residual graph with the resulting masks. Its cost is bounded in this theorem because the core size is bounded. Induction from the leaves proves correctness for arbitrary replacements, including simultaneous relaxations and tightenings.

Every local symbol, orientation, mask and path relation is drawn from a fixed finite alphabet. Write the ordered forest in traversal order with opening and closing marks. This uses $O(k)$ bits for its shape and all local data. The leaf names can then be encoded as a permutation using $O(k\log(k+1))$ bits, or omitted when traversal order is supplied. The implemented register evaluator uses $O(k)$ word operations for a fixed core and $O(k)$ words for the standalone profile and scratch space. The linear-bit ordered encoding is a description bound. The implementation uses explicit register indices. Its compiler scans the stored hierarchy and pays for the source, transfer construction and residual compilation before any queries.

## Lower bound from a hidden partial matching

Number the two terminals of the block 0 and 1, the center 2, and the spokes 3, 4 and 5. Name two disjoint scopes $A=(2,3)$ and $B=(0,4)$. A true flag pins $A$ to $(1,1)$ or $B$ to $(0,2)$ respectively. A false flag retains the original relation. With terminals $(0,2)$ the following are exactly the extendible ordered port tuples, found by enumerating the $3^6$ local assignments.

| $A$ | $B$ |
| --- | --- |
| $(1,1)$ | $(0,1)$ |
| $(1,2)$ | $(0,1)$ |
| $(2,2)$ | $(0,1)$ |
| $(2,2)$ | $(0,2)$ |

Each pin alone extends at that boundary. Among all 18 local models over *all* boundaries, none realizes both pins. This is a blocking site. Simultaneously rotating the colors at vertices 2 and 3 by minus one modulo three preserves the original constraints on the two queried scopes and turns the last row into a model for both pins. This makes the site free. Both versions admit the same full six-vertex assignment $(0,2,1,1,1,2)$.

To place $m$ such sites in a single clean expansion, expand a triangle to the least depth $d\geq2$ with $3\cdot9^{d-2}\geq m$. Select the center-to-first-spoke edge of each of $m$ different penultimate blocks. These edges have disjoint endpoints, all private to their respective penultimate blocks. Take a model through that layer and rename the endpoint palettes independently so that each selected edge has the identity forbidden matching and its model colors are $(0,2)$. In the last layer extend each selected edge with the common local model. The resulting source has $O(m)$ vertices and scopes. At a free site apply the rotation above. Finally permute the *pairs* of vertex names at the $B$ ports between sites, consistently throughout the formula. Each named $B$ pair had identical witness values $(0,1)$, so the very same vertex-indexed witness satisfies every base instance. The masks on the named ports agree. All single-scope replacement responses also agree by the [colorable core case](single-edit-palette-profiles.md).

Let $I$ and $J$ be the true flag indices on the two shores. The edited instance is SAT exactly when no matched blocking pair lies in $I\times J$. A collision has no local extension at any boundary. Without a collision each chosen local variant admits the required pins at the original common boundary, and disjoint interiors allow all extensions simultaneously. Testing one $A$ and one $B$ flag identifies every edge in the hidden partial matching.

For rank $r$ the number of different labeled responses is $\binom mr^2r!$. Full rank gives $m!$ different responses for $k=2m$ names. A fixed-width exact summary needs at least $\lceil\log_2(m!)\rceil$ bits even if the common witness and named base masks are supplied. An extra unused port handles odd widths by restriction. These flag queries are a subset of arbitrary mask queries, so the lower bound applies to the wider interface. With fixed wiring, independently switching the $m$ sites between blocking and free gives $2^m$ distinguishable responses even in traversal order. This proves the matching linear lower bound. Independently renaming each shore leaves exactly $m+1$ types in this *flag subfamily*, one per rank. One matching test evaluates every rank at every size.

An explicit output list can be much larger than either summary. At the common boundary each of the $m$ blocking sites admits four different complete port tuples. Thus the joint relation has at least $4^m$ extendible points on the fixed-core family. This bound applies to listing those points individually. The partial matching expression and the general marked forest need no such list.

## Recognition and measured costs

The sufficient matching recognizer receives named ports and their pins. It recovers their blocks from the projected formula, checks the disjoint interiors, projects both single pins and the paired pins, and obtains a model of a strengthened source that certifies one compatible exterior for all sites. A declined recognition or budget stop yields no matching certificate. The general marked compiler also handles instances outside that promise. A third route keeps the source index and marks the union of the paths for a single request, then recomputes affected blocks bottom up. For $U$ distinct marked blocks its routing and local work is $O(k+U)$ before the residual decision or lifting. Each hypothetical request rolls back, including failed requests.

* At four pairs the recognizer recovered all **209** partial matching responses. Counts by rank were **1, 16, 72, 96, 24**. All 3,344 singleton-pair probes agreed, and a mixed request for each instance was solved independently on its projected graph. All full permutations through five pairs were recovered. At 27 pairs the ledger samples eight permutations. The all-size bound comes from the construction.
* At 27 pairs on 1,095 projected vertices the flag summary occupied 33 logical words. Acquiring it after the 295,872-operation recognition cost another 359,388 operations. Its 512 verdicts used 97,792 operations, versus 12,555,709 for guarded source-backed batch decisions. The flag summary supports the declared pins. The general compiler supports all nine-bit replacements.
* The arbitrary-mask panel compared 1,536 matched requests at depths one through three, both SAT and UNSAT base cores, with nearby and scattered leaves. In the depth-three four-clique panel, 24 requests on 243 nearby ports required 7,426 sequential block visits and 809 actual batched recompilations. For 243 scattered ports these counts were 10,978 and 5,216. At three scattered ports the compiled route cost more end to end than either source-backed route. The ledger includes baseline recognition, guards and setup in the end-to-end columns, and separately compares checked witnesses.
* On the 580,481-clause four-clique source, a warm eight-deletion repair took 8,484 operations for a batched verdict and 2,393,025 through a checked raw SAT assignment. The signed-clause compiled verdict used 1,801 after 145,083 extra setup operations. Cold checking took 20,949,921. The checked warm positive answer still exceeds the nominal two-million-operation cap. For eight redundant signed additions the sequential route won, at 449 operations versus 529 for the batch. The scaling ledger uses 24 million operations and 500,000 logical words.

An independent wall-time sample on a depth-three four-clique measured medians of **245 ms sequentially, 53 ms batched and 38 ms compiled** for 24 guarded requests on 243 nearby ports. With three scattered ports the medians were all 28–30 ms. Timings on this machine include projected recognition and the initial answer, then compilation when selected, and all 24 guarded requests. The five repetitions use randomly interleaved method order and exclude generation of the shared input.

The deterministic workload and the separate wall-time sample can be regenerated with these commands.

```sh
python3 -m unittest solver.test_cnf_palette_batch
python3 -m experiments.measure_cnf_palette_batch /tmp/palette-batch.json
cmp /tmp/palette-batch.json experiments/results/cnf-palette-batch/verification.json
python3 -m experiments.measure_cnf_palette_batch --timings /tmp/palette-batch-times.json
```

[Matching recognizer and compiled evaluator](../experiments/cnf_palette_batch.py) · [Construction and workload](../experiments/measure_cnf_palette_batch.py) · [Deterministic results](../experiments/results/cnf-palette-batch/verification.json) · [Observed timings](../experiments/results/cnf-palette-batch/timings.json).
