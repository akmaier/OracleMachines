# How many prototypes generate the nearest quadratic explanations?

**One prototype per cubic suffices through six essential variables. At seven, one specific cubic needs exactly two.** Here a prototype is a nearest quadratic's error set. It may be moved by an invertible affine map that preserves the cubic's degree-three part, allowing a quadratic correction. This is a question about reproducing *all* nearest explanations of a recognized SAT pattern. Both prototypes use the same generator and the same SAT evaluator.

We reran the orbit census of all 1,048,576 six-variable cubic top parts. It gives six types up to invertible linear change and addition of a quadratic. We found a single orbit of optimal error sets for every type, including the zero cubic. This also covers any number of physical variables when at most six parity coordinates carry the cubic part. On one rank-seven cubic, 88 translation classes split into 48 and 40 even under the full affine symmetry group. The resulting two prototypes generate 6,144 and 5,120 distinct nearest quadratic backgrounds. [Machine-readable certificates, transformations and costs](../experiments/results/cnf-palette-cubic-symmetry/build.json) · [Earlier six-input census](hidden-cubic-scopes.md)

## Why the number of prototypes is exact

Write the recovered correction as $F(x)=Q(x)+G(Lx)$ over the binary field, where $G$ is homogeneous cubic on $r$ essential bits, $L$ is onto, and $Q$ is quadratic including possible affine terms. On the core, any optimal error indicator is $e=G+S$ for a quadratic $S$. Pushing its support forward by $x\mapsto Ax+b$ preserves weight. If it maps $e$ to another error $G+S'$, the cubic parts of $G\circ A^{-1}$ and $G$ coincide. Conversely, if those parts coincide, pushing forward *any* optimal error for $G$ yields another optimal error. Translation adds only lower-degree terms. We check the degree of the induced correction on the complete core cube by Boolean Möbius inversion.

Every translation orbit has one representative whose quadratic coefficients vanish on the derivative pivots. To normalize a moved error we read its pair coefficients at points of weight at most two and invert the contraction map on those pivots. The degree-three part has zero value at these points. At essential rank $r$ the contraction map on shifts is injective, so each representative accounts for exactly $2^r$ distinct minimizers. [Translation section and physical lifting proof](hidden-cubic-coordinates.md)

For two representatives, use the signed Fourier coefficients of their support indicators,
$W_e(v)=\sum_{x\in\mathrm{supp}(e)}(-1)^{v\cdot x}$. A pushforward $e'$ by $(A,b)$ satisfies
$W_{e'}(v)=(-1)^{v\cdot b}W_e(A^T v)$. The search extends a basis of the target dual space one vector at a time. It tries every independent source vector of the right magnitude and every compatible shift sign. At each step it checks the coefficients on the entire enlarged span. A complete basis and consistent signs give the physical map and offset. Fourier inversion proves equality of the indicators, which we also check pointwise on the bitsets. Conversely any actual equivalence survives all the tests. Each discovered linear generator is applied to every representative, and its images are normalized again. Reachability proves the upper bound. Distinct Fourier invariants or exhaustive failure to find an affine map between two orbits prove the lower bound. [Search and orbit generator](../experiments/cnf_palette_cubic_symmetry.py)

For the seven-bit polynomial with monomial masks $(21,37,41,38,26,67)$ both prototypes have 40 error points. The largest number of these points in an affine hyperplane is $(40+\max_{v\ne0}|W_e(v)|)/2$. It equals **28** for the orbit with 48 translation representatives and **24** for the orbit with 40. An affine bijection maps hyperplanes to hyperplanes, so no sequence of allowed moves crosses this split. Eight stored linear generators and arbitrary translations reproduce both entire orbits. Removing the last monomial gives a six-bit core with 56 translation representatives. Six generators from one prototype suffice there.

This separation persists at every physical dimension $k\ge7$ after adding dummy coordinates, mixing variables invertibly and adding any quadratic. All nearest errors pull back through $L$. Inactive coordinates multiply the weights and maximum hyperplane counts by $2^{k-r}$, since Fourier coefficients outside the dual image of $L$ vanish. The quotient symmetries lift to automorphisms after choosing a complement to the kernel. Thus the same two roots are necessary and sufficient on that growing family. For the disjoint-triples family, one root suffices at every rank $3m$ and has $8^m$ translations. The follow-up direct-sum theorem gives an unbounded sequence as essential rank grows. [All-size certificate](cubic-direct-sums.md) [Completeness under lifting](hidden-cubic-coordinates.md#reproducing-nearest-quadratic-explanations) · [Disjoint-triples theorem](hidden-cubic-scopes.md#how-many-explanations-can-one-construction-generate)

## What it costs to use the result

Counting one stored prototype does not pay for finding its symmetries. On the donor cores, the following are measured logical operations and words. Each storage figure includes the same physical law. The orbit cover stores roots, generators and sizes. It can stream a complete orbit. The flat index composes the path to each seed into a single affine transformation for direct access.

| Essential core | Translation seeds | Roots | Cold nearest search | Additional orbit discovery | Translation / cover / flat words |
|---|---:|---:|---:|---:|---:|
| Two disjoint triples | 1 | 1 | 328,186 | 4 | 38 / 40 / 38 |
| Six bits, seven seeds | 7 | 1 | 328,351 | 58,144 | 58 / 50 / 46 |
| Six bits, 56 seeds | 56 | 1 | 329,495 | 212,522 | 209 / 58 / 99 |
| Seven bits, 88 seeds | 88 | 2 | 20,974,500 | 887,461 | 397 / 72 / 140 |

For the last two examples, a shortest stored generator path has depth zero through four. With the same core dimension, flattening every path costs 7,377 or 14,934 operations and gives depth at most one. For one shift at each of the 88 seeds, physical lifting used 1,212–1,576 operations with the translation table, 1,212–7,288 with generator paths and 2,594–2,958 with the flat index. The old table wins for isolated retrieval on this workload. At six bits a packed error support already fits in one 64-bit word. At seven it takes two and a full affine path still packs into one. The reported storage also charges each representation's index and record overhead.

### Transfer to an instance whose coordinates are withheld

The catalog stores eight representatives and scans them in a fixed order. The router sees the recovered target law and receives no family label or change of basis. For distinct tensors of equal rank, it tabulates the alternating third derivative $T(a,b,-)$ and the radical size of every contraction. It extends an independent basis map, requiring matching radical sizes on its span, matching null-pair incidences, and matching $T$ on basis triples. These conditions are necessary under equivalence. After the last step, multilinearity gives exact equality of the transformed tensors. The router verifies the induced quadratic correction, moves the two orbits' roots where applicable, and conjugates their generators by the recovered map. A transferred cover is complete because the affine equivalence and its inverse biject the two sets of nearest errors. [Transfer implementation](../experiments/cnf_palette_cubic_transport.py)

All **24** supplied truth tables recovered the expected donor with independent linear mixing and quadratic backgrounds. At the smallest tested dimension for each family, a separate algorithm in the *original* coordinates enumerated all **15,529** named nearest quadratics across eight instances. The transferred lists agreed exactly. At two further dimensions per family we checked the entire regenerated seed set against cold search and verified one physical lift per seed against every original table entry.

| Mixed target | Extract target law | Cold full seed set | Scan catalog and transfer | Materialize full seed set after transfer | Cold / warm search peak words |
|---|---:|---:|---:|---:|---:|
| Six bits, 56 seeds | 2,615 | 329,602 | 160,041 | 106,716 | 1,197 / 27,110 |
| Seven bits, 88 seeds | 5,534 | 20,978,546 | 416,439 | 559,572 | 1,739 / 87,826 |

The full catalog costs 44,106,619 operations across eight donor builds and retains 383 words. Comparing repeated matched targets at the costs above, building the entire catalog pays back on the **third** seven-bit target or the **702nd** six-bit target. These counts include the failed donor probes and materializing the same seed set. They assume that the given mix is repeated and donors can be reused. The supplied-table acquisition and any chosen physical lifts or original-clause checks are additional phases. Fresh search is cheaper on the pure quadratic, one-triple and five-bit hinge controls. The eight catalog entries are a measured choice of advice.

On two 12,400-clause shuffled SAT instances the ordinary cubic compiler recovered the law and the catalog matched it. For the 56-seed case, the compiler and 90 checked pin queries cost 22,509,696 operations. Finding an explanation cover then cost 162,986, compared with 329,642 for a fresh translation seed list. The requests for SAT decisions use the existing evaluator. Across four signed panels all 360 decisions agreed with Z3, and all 276 returned models satisfied the source clauses and pins. The quartic and corrupt-row examples fell back to the explicit factor route. The seven-input raw case (49,280 clauses) reached the existing 500,000-word source-retention cap before core extraction. The seven-bit comparison in the table starts from a supplied truth table.

A seven-bit cubic with masks $(7,25,97,42)$ exhausted all eight donors with no match. A known equivalent pair at rank nine required 1,148,468 words for the dense contraction search under the 500,000-word allowance. Its planted change $x_0\mapsto x_0+x_3$ provides an independent positive witness. The router reports the resource limit as unresolved. Every measured operation has the same 24-million-operation and 500,000-word allowances as before. [Measurements and negative controls](../experiments/results/cnf-palette-cubic-symmetry/build.json)

## Follow-up question

The [direct-sum study](cubic-direct-sums.md) answers the following question raised by this experiment.

Can direct sums of the seven-bit example force a growing number of inequivalent optimal errors under the full affine group? First test two copies, treating cross-block quadratic terms as candidates. Determine whether the minimum distance and the hyperplane invariant survive coupling before inferring any growth from independent prototype choices. A bounded block construction that generates many inequivalent errors would itself be evidence for a finite set of reusable instructions.

## Reproduction

From the repository root with Z3 available, run the focused tests and regenerate the JSON. The rank-three transporter test independently exhausts all invertible affine point maps. Donor construction, randomized fixtures and route selection are deterministic.

~~~sh
python3 -m unittest solver.test_cnf_palette_cubic_symmetry
python3 -m experiments.measure_cnf_palette_cubic_symmetry /tmp/cubic-symmetry.json
cmp /tmp/cubic-symmetry.json experiments/results/cnf-palette-cubic-symmetry/build.json
~~~
