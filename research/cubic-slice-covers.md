# One quadratic-slice rule for all cubics through seven essential bits

Let $M(F)$ be the largest absolute sign correlation of a Boolean function $F$ with any polynomial of degree at most two, using the unnormalized sum over its entire cube. For every cubic $F$ with at most seven essential cubic directions, and every independent Boolean function $H$, we obtain

$$M(F(x)+H(y))=M(F)M(H).$$

Every maximizing quadratic has zero cross term between the two input blocks. Thus a single rule composes all best quadratic explanations of these SAT correction factors across any number of independent blocks. This is a result about approximation inside the project's four-symbol relation compiler. The original signed clauses, recognition cost and unresolved inputs still matter for SAT. [Checked results](../experiments/results/cnf-palette-cubic-slice-covers/build.json)

## Why changing the cut works

The previous gap was the seven-bit polynomial with monomial masks $(7,25,97,42)$. A mask specifies the product of the bits in its support. Fixing the first two bits makes the remaining five-bit slices quadratic, but leaves 256 of 16,384 quadratic twist classes unresolved. Trying every eligible cut with two selector bits still leaves eight. Choosing a cut with three selector bits for those cases settles all eight. The same procedure covers all eleven nonzero cubic types through seven essential bits.

Fix a candidate's quadratic part $P$ on the first block. Choose a data subspace $U$ of dimension $d$ on which the cubic restricts to degree at most two. This degree bound holds on every translate of $U$, since translating a cubic adds a quadratic. If the restriction of $F+P$ on coset $t+U$ has polar rank $2a_t$, the joint correlation is at most

$$M(H)S_U(P),\qquad S_U(P)=\sum_{t}2^{d-a_t}.$$

Indeed, in paired coordinates each quadratic pair sums to twice a quadratic sign on the partner. Sum over the remaining radical coordinates by the triangle inequality. If $S_U(P)<M(F)$ the candidate cannot attain the product. If $S_U(P)=M(F)$, check that the radicals of all coset polars together span $U$. Equality forces the cross map to vanish on each radical vector. Two assignments differing by that vector would otherwise yield maximizing partner quadratics differing by a nonconstant affine function. Once the cross map vanishes on $U$, each coset sum factors into a local and a partner sum. Equality forces all local sums to attain their positive magnitude bounds. Comparing the partner optima across cosets then kills the cross map on the quotient as well. The affine-difference lemma used in both steps follows by improving one proposed optimum on the hyperplane where the two signs differ. [Lemma and paired-coordinate computation](cubic-hinges.md)

The cut can depend on $P$. Translating the input of $F$ permutes the cosets and changes affine terms, preserving the bound and the spanning check. Removing these translations leaves $2^{21-7}=16,384$ classes on each essential seven-bit representative. For every class the checker requires a successful cut. It then tests all affine slopes on potentially tight classes to extract every nearest error. A second verifier uses point values on actual cosets, computes all character correlations and independently chooses a translation transversal. It also checks a supplied attaining quadratic on every point. The zero cubic part and unused coordinates follow from summing an independent quadratic block, whose affine twists attain full correlation only at a constant residual. Free quadratic backgrounds can be restored after verification. [Certificate](../experiments/results/cnf-palette-cubic-slice-covers/cuts.json) · [Checker](../experiments/cnf_palette_cubic_slice_cover.py) · [Independent verifier](../experiments/audit_cnf_cubic_slice_covers.py)

## Counting the types

The six essential seven-bit representatives come from the classification of alternating trilinear forms. We independently check their completeness over the binary field. Their histograms of contraction kernel sizes differ, so their linear orbits are disjoint. To lower-bound each orbit size, bound its stabilizer from above. After fixing a prefix of basis vectors, color each vector by invariant data, including its values with pairs in the fixed prefix. Refine the partition by counting the colors of $w$ and $v+w$ together with whether the contraction $T(v,w,-)$ vanishes. The orbit of the next chosen basis vector lies within its color class. Multiplying the successive class sizes bounds the pointwise stabilizer chain, whose last group is trivial. Dividing the general linear group order by this product lower-bounds the orbit size. [Cohen and Helminck, Table 1](https://pure.tue.nl/ws/files/2187049/588258.pdf#page=5)

| Seven-bit type | Named cubic top parts | $M(F)$ | Nearest quadratics | Stored cuts |
|---|---:|---:|---:|---:|
| $f_5$ | 2,222,357,760 | 64 | 128 | 1 |
| $f_6$ | 238,109,760 | 56 | 1,024 | 7 |
| $f_7$ | 17,778,862,080 | 56 | 768 | 1 |
| $f_8$ | 1,763,776 | 72 | 128 | 4 |
| $f_9$ | 13,545,799,680 | 56 | 128 | 2 |
| $f_{11}$ | 444,471,552 | 48 | 11,264 | 18 |

Each lower-rank cubic has a unique essential covector space. Embedding the six-bit census in dimension seven gives 128,373,760 more top parts, including zero. Adding these to the six orbit lower bounds gives exactly $2^{35}=34,359,738,368$, the number of choices of coefficients on the 35 cubic monomials. Consequently every orbit bound is exact and the census is complete. [Underlying six-bit census](cubic-hinges.md#every-cubic-with-at-most-six-essential-bits-splits-from-any-partner)

## When a fixed list needs exponentially many entries

Consider the eight attaining quadratic twist classes of $f_6$, in the certificate's translation coordinates. For $m$ independent copies, restrict the certificate language to prelisted physical data spaces $U_1\times\cdots\times U_m$, with the slice-rank sum above. The smallest list covering all $8^m$ tuples of attaining local twists has **exactly $2^m$ entries**.

On one block the floors on $S_U$ in dimensions zero to three are respectively 128, 128, 64 and 64, all exceeding the optimum 56. No six- or seven-dimensional data space is quadratic. Of 2,667 five-dimensional spaces, seven are quadratic and none reaches the needed bound on any attaining twist. Of 11,811 four-dimensional spaces, 771 are quadratic. Of these, 448 certify the numerical bound for four attaining twists and 323 for zero. The directions $(1,10,28,64)$ also pass the strict kernel test for codes 0–3. The directions $(33,2,12,64)$ pass it for codes 4–7.

On a Cartesian product with block-local twists, the ranks add on every product coset and the rank sums multiply. Each local bound is at least 56 on an attaining twist. To reach $56^m$ every block must reach 56, so a fixed product cut can cover at most $4^m$ tuples. The two displayed local cuts cover disjoint halves and generate all $2^m$ products, proving sharpness. One rule chooses a local cut from the twist in each block. This lower bound concerns the number of entries in a static list for those tuples. Adaptive algorithms, mixed data subspaces and other certificate languages are outside it.

## Acquisition and reuse

The full certificate for all eleven nonzero types occupies 4,309 bytes. Discovery used 25,871,736 metered operations across donors plus 126,835,716 for fresh local optimum searches. Checking and extracting on $f_6$ used 606,188 operations and 95,171 peak logical words, compared with about 21 million operations for its fresh search. All saved seed sets equal the independently enumerated local optima. These are one-time costs at fixed local width. [Discovery ledger](../experiments/results/cnf-palette-cubic-slice-covers/discovery.json)

The compiler splits independent blocks using the tensor center, indexes donors by their contraction signatures, then verifies an explicit isomorphism before lifting a solution into physical coordinates. It can recover different seven-bit donors in the same input. On a densely mixed 14-bit truth table it recovered $f_6+f_9$, distance 6,624 and 131,072 nearest quadratics. Six sampled lifts were independently checked on all 16,384 original points. Acquisition cost 208,034 operations, recognition 890,426, and the most expensive sampled lift 105,916.

With the checked donor catalog available, recognition took 5,030,758 operations on three densely mixed blocks and 23,415,680 on four. The four-block case exceeded the 24-million recognition budget without the index. Acquisition, recognition, lifting and output checks are measured separately. Five shuffled blocks fit, while five densely mixed blocks exceeded the recognition cap. A perturbed pair was declined. For a raw 49,280-clause signed instance, both the cubic and explicit routes needed 500,005 words during acquisition against the 500,000 cap. This input remains unresolved. [Measurements, limits and negative controls](../experiments/results/cnf-palette-cubic-slice-covers/build.json)

## Remaining eight-bit gap

Every eight-bit cubic has best quadratic correlation at least 80, and this is sharp. Equivalently, the maximum distance to a nearest quadratic is 88, a known relative covering radius. Our replay derives it from the seven-bit spectra and supplies witnesses. Write the two slices as $f$ and $f+D$ with $D$ quadratic. For a quadratic part $p$, let $A(p)$ be the best absolute affine correlation of $f+p$. The affine slopes and signs can be chosen independently on the two slices, giving the eight-bit optimum $\max_p(A(p)+A(p+D))$.

On seven bits every such affine peak is at least 16. Parseval gives a peak at least $\sqrt{128}$ and all the Walsh values are multiples of eight. For the latter, expand the weight of an XOR of monomials by inclusion–exclusion. Each single monomial has weight divisible by four, each intersection of two covers at most six variables and has even weight, and higher intersections carry a multiple of four. Thus a seven-bit class with optimum at least 64 gives an eight-bit bound of 80 immediately. Exhausting the shifts $D$ modulo translation for the five remaining seven-bit classes gives minima of 80 for $f_6,f_7,f_9$, and 88 for $f_{11}$ and the six-bit 56-seed class with a spectator. Each saved witness was also checked by slicing on another physical bit. [Earlier covering-radius result and references](https://arxiv.org/abs/2606.28473)

For two eight-bit blocks the independent score is therefore at least 6,400. A cross map of rank $h$ has sign matrix with spectral norm $2^{8-h/2}$, since it is a repeated order-$2^h$ Walsh matrix up to permutations. Both sign vectors have norm 16. Thus the joint score is at most $2^{16-h/2}$, strictly below 6,400 for $h=7,8$. The previous fiber argument excludes ranks one and two. The next search can concentrate on **ranks three through six**, starting with the correlation-80 witnesses from two different seven-bit slices. A verified joint candidate exceeding the two local optima's product would settle the advantage question positively. Ties with nonzero coupling would separately refute strict separation. [Low-rank proof](cubic-direct-sums.md#an-independent-check-by-cross-term-rank)

## Reproduce

Run the following from the repository root. The first command rediscovers the cuts. The second checks the saved certificate, compares all nearest seeds, reconstructs the census and fixed-cut obstruction, verifies the eight-bit floor and runs the mixed-source benchmarks.

    python3 -m experiments.find_cnf_cubic_slice_covers /tmp/cuts.json --costs /tmp/discovery.json
    python3 -m experiments.measure_cnf_palette_cubic_slice_covers /tmp/build.json
    python3 -m unittest solver.test_cnf_palette_cubic_slice_covers

The three JSON outputs can be compared byte for byte with the [saved files](../experiments/results/cnf-palette-cubic-slice-covers).
