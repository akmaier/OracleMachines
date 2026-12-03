# How many different responses can a recursive SAT block have?

For one independent edit to a fixed ternary SAT instance, nine bits suffice to describe the entire rest of the instance at the edited pair of variables. All 512 labeled nine-bit profiles are necessary in general. For our clean recursive expansion of an ordinary graph-coloring problem, exactly **three** kinds of profile occur across the family after one or more expansions. When an arbitrary external constraint is allowed on the two original terminals, the number of types under repeated copies of the same block stabilizes at **34** up to renaming and orientation. These are counts of the possible inputs to one decision rule. One fixed decision rule handles every type.

## The query and its sufficient information

Every query starts from the same base. Omit the original binary constraint on the named scope $e=(u,v)$. Let $D_e$ contain exactly those ordered color pairs on $u,v$ that extend to a solution of all remaining constraints. Replacing the omitted constraint by a set $F$ of forbidden pairs gives SAT exactly when $D_e$ contains a pair outside $F$. Thus lookup and one nine-bit intersection decide any of the 512 replacements. A single named pair addition or deletion is a special case. Stable coordinates and an expected constant-time dictionary give constant query cost after acquisition.

**Sharpness.** For any subset $S$ of the nine pairs, take three ternary variables $u,v,w$. Require $w=v$, allow exactly $S$ on $(u,w)$, and initially forbid every pair on $(u,v)$. All 512 base instances are UNSAT. Releasing just the pair $(a,b)$ on $(u,v)$ gives SAT exactly when $(a,b)$ belongs to $S$. Every two subsets are distinguishable by a common query. This gives a nine-bit worst-case lower bound for a self-contained answer profile on one named scope with no further source access. It does not impose nine separate bits per scope when many scopes share information. The regression checks all 512 replacements for each of the 512 profiles. [Tests](../solver/test_cnf_palette_single_edit.py)

## Three types for ordinary graph-coloring cores

Start with any simple ordinary graph $G$, represented with three colors and inequality on each edge. Replace every edge by our [verified two-terminal block](recursive-palette-blocks.md), and repeat to any positive depth. Independent renaming of local colors and vertices is allowed. At a final source edge let $M$ be its original forbidden matching of three pairs. A replacement has the following exact response.

| Condition on the base graph and the ancestor edge $e$ | Leaf profile | SAT condition for the replacement |
| --- | --- | --- |
| $G$ is 3-colorable | All nine pairs | The replacement permits at least one pair |
| $G$ is uncolorable and deleting $e$ makes it 3-colorable | The three pairs in $M$ | The replacement permits at least one of the originally forbidden pairs |
| $G$ is still uncolorable after deleting $e$ | Empty | Every replacement leaves the whole instance UNSAT |

Here “uncolorable” means uncolorable with three colors. The triangle, four-clique and five-clique respectively realize all three rows at every positive depth. Attaching a triangle at one vertex of a four-clique realizes the last two rows within one instance. The tight three-way classification describes the effect of replacing one source relation, including a replacement that forces one specific pair.

**Why it holds at every depth.** On an original core edge, permuting all three color names preserves every other edge. Consequently the outside permits either every equal pair or none, and either every unequal pair or none. All unequal pairs are feasible exactly when $G$ is colorable. If $G$ is uncolorable and $G-e$ is colorable, every coloring of $G-e$ equates the two endpoints, and each of the three equal colors is feasible.

For each of the nine edges of one clean block, omit that edge and enumerate the $3^6=729$ assignments. With the two terminals restricted to their three matching pairs, the feasible values on the omitted edge are exactly its own matching. With the terminals restricted to the six nonmatching pairs, **all nine** values on the omitted edge are feasible. Empty outside support remains empty. Transporting color names preserves both identities. These three transitions prove the table by induction and explain why the two colorable root cases merge after the first expansion. The specialized compiler verifies both identities on every previously unseen normalized block before using them. The generator and an independent truth-table check agree on all nine edges. [Compiler](../experiments/cnf_palette_single_edit.py) · [Finite audit](../experiments/measure_cnf_palette_single_edit.py)

## Arbitrary conditions on the outer terminals

Keep the clean matched block but allow any of the 512 contexts at the root. At each graft we may choose either terminal orientation and any compatible labeling of the standard copy. Identify the child's right palette with its left palette along its original matching. The remaining coordinate choices are a simultaneous permutation of the three colors and optional transposition. An orbit of masks under these choices is one type. With fixed named query coordinates different labeled members still give different answers.

For a designated child edge $j$, let $L_j(t)$ be the set of child pairs extending terminal pair $t$ after omitting that edge. Given outside context $S$, the child's context is the union of $L_j(t)$ over $t$ in $S$, expressed in the child's matching coordinates. Starting with every context, apply each of the nine child maps to every permitted naming and orientation. Other siblings implement their clean matching exactly. Thus each transition can be realized by grafting an actual copy, and every allowed graft is one of the enumerated transitions. An arbitrary initial context is realizable by the equality-copy construction above.

| Number of expansion layers | Reachable labeled masks | Types up to relabeling and orientation |
| ---: | ---: | ---: |
| 0 | 512 | 74 |
| 1 | 330 | 46 |
| 2 | 272 | 36 |
| 3 | 248 | 34 |
| Every larger depth | 248 | 34 |

The transition image of the depth-three set equals that same set exactly. Iterating the same transition therefore proves the last row for every depth. This statement concerns the set over all allowed initial contexts and grafts. An individual instance can use fewer types. The ledger contains each orbit representative at each depth and all outgoing transitions for the stable set. The test also independently constructs two-layer graphs with asymmetric external constraints. [Reproducible ledger](../experiments/results/cnf-palette-single-edit/verification.json)

## Computing the profiles without replaying every edit

The general compiler first recognizes the block hierarchy. Working back from each residual edge, it propagates a nine-by-nine relation recording which values at an omitted child scope can realize a given pair at that residual edge. When several factors constrain a common scope, the other factors' exclusions still apply. The actual residual-edge mask for an arbitrary single replacement can then be read in expected constant time. Combining the relation with the globally feasible values at the residual edge gives the decision profile $D_e$.

For a supplied hierarchy the propagation costs linear work and space in its size under the logical word model. The number of masks and local variables per occurrence is fixed. For uniform expansions of a core with minimum degree at least two, the neighborhood recognizer recovers the expansion layers in linear work in the expanded projected graph. The three-type proof for a designated expansion also applies to lower-degree cores. Acquiring the global context of the unexpanded core is separate. The general implementation enumerates up to $3^k$ assignments on its $k$ incident residual vertices. On a 20-cycle that implementation exhausted 2M operations during context compilation, even though its residual edge effects were available after 1,920 operations.

The three-type compiler verifies a common naming of colors around every cycle of the residual graph. For a colorable core with every edge expanded, one core solve proves that every leaf has full support. For an uncolorable core, this implementation runs at most one extra core solve per edge to decide which deletions restore colorability. For an unexpanded edge in a colorable core, an extra solve imposing equality detects whether its equal pairs are also feasible. On the direct 20-cycle this route compiled exact profiles using 21 core solves and 70,182 operations after recognition. General 3-colorability of the core remains NP-complete. A long outer cycle or many repeated copies alone supply no unrestricted SAT bound.

Precomputing answers to independent changes has a precedent in Darwiche's work on differentiating a compiled Bayesian-network polynomial. The calculation here uses Boolean feasibility and existential projection. The three-type transition and the 34-type closure above follow from this specific SAT block. [Darwiche's paper](https://arxiv.org/abs/1301.3847)

## What the shortcut costs

The matched projected competitor receives a verified base verdict and a checked model when SAT. It uses monotonicity and the saved model whenever either immediately settles the query. Otherwise it tentatively updates only the affected chain, decides the residual and restores the original revision. The following totals charge recognition, preprocessing and all listed decisions on the same distinct queries in the same seeded order. Each compiled profile costs 22 logical operations per named projected flip. Break-even is the first prefix of that workload at which cumulative work is lower or equal.

| Projected workload | Distinct queries | Guarded chain total | General profile total | Three-type total | Three-type break-even |
| --- | ---: | ---: | ---: | ---: | --- |
| Triangle, one layer | 243 | 47,349 | 89,262 | 79,063 | Beyond the tested workload |
| Triangle, three layers | 3,072 | 1,185,212 | 2,084,605 | 763,685 | Query 1,299 |
| Four-clique, three layers | 3,072 | 5,658,353 | 3,694,339 | 1,262,203 | Query 333 |
| Four-clique with attached triangle, two layers | 3,072 | 4,855,215 | 800,794 | 450,009 | Query 195 |

On the depth-three four-clique, 4,374 named source scopes share six immutable records containing their original matching and decision profile. The compiled decision index retains 35,036 logical words, including its scope lookup. Its setup cost is included above. All 13,122 single deletions restore SAT, and all 26,244 possible additions leave it UNSAT. On a 512-cycle expanded once, a single core solve and 1,294,228 operations including recognition covered all 2,359,296 scope/replacement combinations. That figure counts represented questions. The benchmark checked the resulting full profile on every scope.

A raw query starts from an indexed revision of a signed CNF. Literal binding accounts for multiple spellings of a projected exclusion and repeated copies of a clause. On a fresh 580,481-clause four-clique, raw recognition and three-type compilation cost 21,616,995 operations. The independent single-clause SAT repair then took 48 operations through decision and 2,387,584 through a lifted, clause-checked assignment. A duplicate or alias addition preserving UNSAT took 27 operations. The full positive response exceeded the original 2M work cap. A second independent shuffle paid 21,650,967 operations for its own setup. Positive full-model comparisons and cold solves are recorded alongside the decision prices. An independently supplied encoding still needs acquisition or a separately verified binding. No exported UNSAT proof is priced in this panel.

Run `python3 -m experiments.measure_cnf_palette_single_edit /tmp/single-edit.json` to reproduce the measurements.

## Next question

Two individually neutral edits can jointly remove a terminal assignment. A single-scope profile answers each edit relative to its own fixed base. Can two edits be answered by reusing their separate paths until their first common ancestor, and storing joint information only there? Compare edits in the same block, in separate branches and on separate residual edges. Measure acquisition and explicit witness work as well as how many distinct joint response types survive recursion. [Previously verified interaction and online memory bound](incremental-palette-blocks.md)
