# One shared selector covers infinitely many indecomposable cubics

For every $h\ge1$, let one bit $t$ switch on $h$ independent pair products,
$$F_h(t,u,v)=t\,Q(u,v),\qquad Q(u,v)=\bigoplus_{i=1}^{h}u_iv_i.$$
One rule recovers this form under invertible linear mixing, unused coordinates and an added quadratic. It generates every nearest quadratic by index. For **any** Boolean function on a second, independent block, every nearest quadratic for the joint function splits into local optima once the common quadratic background is removed. Thus a counterexample to multiplicativity must have different structure on **both** sides. These statements concern quadratic explanations of the Boolean correction in the project's four-symbol SAT factors. [Earlier separation certificate for a different cubic](cubic-direct-sums.md)

The same investigation settles **all cubics with at most six essential inputs**, including the ones without a shared selector. Any quadratic cross term with an independent Boolean partner strictly worsens their best fit. The proof covers all 1,048,576 labeled cubic top parts on six bits. [Six-class partition](#every-cubic-with-at-most-six-essential-bits-splits-from-any-partner)

There is a lower bound for a natural competing scheme. A library of fixed cubics may add a quadratic, rename or invertibly mix coordinates, introduce unused coordinates and recursively XOR blocks on independent coordinates. To cover the hinges through $k$ bits it needs at least $\lfloor(k-1)/2\rfloor$ distinct donors for $k\ge3$. Allowing the products to **share the selector** covers the whole family with one rule. On a densely mixed 65-bit polynomial, a 480-word descriptor specified all $2^{65}$ nearest quadratics. Recognition and an independently checked named lift both fit the existing budget. [Implementation](../experiments/cnf_palette_cubic_hinge.py) · [Measurements](../experiments/results/cnf-palette-cubic-hinge/build.json)

## Why coupling always costs correlation

For a Boolean function $H$ write $M(H)=\max_{\deg q\le2}|\sum_y(-1)^{H(y)+q(y)}|$. A free constant orients an optimum positively. This maximum is positive because the affine signs span the functions on the cube. Suppose that $x$ ranges over the $n=k-1$ non-selector bits, including unused bits. The polar bilinear form of $Q$ has rank $2h$.

First consider a single quadratic slice on $x$ of polar rank $2a$, allowing any joint quadratic cross term with $y$. In independent paired coordinates the slice consists of $a$ products and an affine part. The linear coefficients on each pair can depend affinely on $y$. Summing one pair uses
$$\sum_{u,v}(-1)^{uv+A(y)u+B(y)v}=2(-1)^{A(y)B(y)}.$$
The resulting correction on $y$ still has degree at most two. Fix the $n-2a$ unpaired bits, apply this identity to all pairs, then use the definition of $M(H)$ and sum over the fixed bits. The absolute joint sum is at most $2^{n-a}M(H)$. The quadratic normal form and its Walsh magnitudes are classical. [Carlet, Theorem 5](https://www.math.univ-paris13.fr/~carlet/chap-fcts-Bool-corr.pdf#page=71) · [Carlet, Proposition 55](https://www.math.univ-paris13.fr/~carlet/book-fcts-Bool-vect-crypt-codes.pdf#page=194)

In a joint approximation to $F_h+H$, fixing $t=0,1$ gives $x$-quadratics with polar matrices $P$ and $P+\operatorname{pol}(Q)$. Write their ranks as $2a,2b$. Rank subadditivity gives $a+b\ge h$. The preceding bound on the two slices sums to at most
$$2^n(2^{-a}+2^{-b})M(H)\ \le\ 2^n(1+2^{-a-b})M(H)\ \le\ 2^n(1+2^{-h})M(H).$$
The first inequality follows by expanding $(1-2^{-a})(1-2^{-b})\ge0$. Both inequalities are equalities only when one slice has rank zero and the other has rank $2h$. The zero local quadratic attains the stated local correlation for the displayed $F_h$. Combining it with a positive optimum for $H$ attains the product.

Equality also forces every cross coefficient to vanish. On the rank-zero slice, fix each $x$ and sum on $y$. To attain the bound, every such sum must have magnitude $M(H)$ and the same oriented sign. A nonzero $x$-to-$y$ cross term would produce two optimal quadratics on $y$ differing by a nonconstant affine function. This is impossible. Indeed, orient the two optima positively and call their affine difference $l$. The signed error of the first optimum has sum zero on $l=1$. Some affine character on that nonempty hyperplane has a positive correlation with the signed error there, after choosing its sign. Write the character as $(-1)^m$ with $m$ affine. Adding $lm$ to the first optimum keeps the sum on $l=0$ and increases it on $l=1$. This contradicts optimality. Once the $x$-to-$y$ coefficients vanish, both slice sums factor. A remaining $t$-to-$y$ cross term would now give the same forbidden affine difference between the two slice optima on $y$. [Previous affine-difference argument](hidden-cubic-scopes.md#which-types-share-a-scheme)

## All named explanations of a hinge

For $k$ independent physical bits, the best positive correlation is $2^{k-1}+2^{k-1-h}$, so the distance is $2^{k-2}-2^{k-2-h}$. Write $R$ for the physical quadratic removed in recovering $F_h$. Choose a side $b$ and translations $d_i,e_i$ of the paired bits. Set
$$\ell=\bigoplus_i(d_i v_i+e_i u_i+d_i e_i),\qquad q=R+bQ+(t+b)\ell.$$
The error is $(t+b)\sum_i(u_i+d_i)(v_i+e_i)$, with sums in the polynomial taken modulo two. On the rank-zero slice the approximation must be exact for positive optimal correlation. On the other slice, summing each pair gives one positive affine optimum per choice of the $2h$ slopes, with its constant fixed. A slope on an unused coordinate would give zero correlation. This exhausts the two possible rank-zero slices and gives exactly $2^{2h+1}$ named quadratics. Translating $t,u,v$ reaches all the errors from one prototype. On a product of independent hinges of different sizes, the positive correlations and the named counts multiply by the strict separation just proved.

For fixed coordinates, one evaluation uses $h$ pair products, $h-1$ binary XORs and one final selector gate. Grouping the pairs gives one bit per edge at balanced depth $2+\lceil\log_2 h\rceil$ or chain depth $h+1$. A cut with $t,u$ on its left and $v$ on its right has exactly $2^h$ different residual functions. They are all the parities $(tu)\cdot v$, separated by unit-vector suffixes. The verifier reproduced the counts through $h=8$. One shared rule, the number of named answers, and the states of an ordered evaluator have different growth rates.

## Every cubic with at most six essential bits splits from any partner

The six-bit cube has $2^{20}=1,048,576$ named cubic top parts. We reran the exhaustive orbit traversal under invertible binary coordinate changes, checked each representative, and obtained the following partition. Lower-degree terms may be added freely. A cubic of essential rank at most six on a larger cube reduces to one of these forms with extra unused coordinates and a quadratic background. [Census algorithm](../experiments/cnf_palette_cubic_types.py) · [Earlier equivalence checks](cubic-symmetry-orbits.md) · [Rerun and proof checks](../experiments/results/cnf-palette-cubic-hinge/build.json)

| Canonical monomial masks | Named cubic parts | $M$ on six bits | Proof of strict separation |
|---|---:|---:|---|
| None | 1 | 64 | Rank-zero slice |
| 7 | 1,395 | 48 | One selector, one pair |
| 19, 13 | 54,684 | 40 | One selector, two pairs |
| 49, 14 | 357,120 | 36 | Two independent triple products, apply the one-selector result twice |
| 35, 21, 14 | 468,720 | 32 | Integer Walsh certificate |
| 21, 37, 41, 38, 26 | 166,656 | 28 | Four quadratic slices |

**Integer certificate.** For the representative $(35,21,14)$, every quadratic twist has a sign Walsh transform expressible as a positive rational mixture of quadratic signs with mass at most 32. The mixture contains a constant sign and six affine signs with independent slopes. Substituting any cross map into these signs bounds the joint correlation by $32M(H)$. Equality with nonzero coupling would give the partner two optimal quadratics differing by a nonconstant affine function. Input translations, affine twists and verified linear symmetries transfer the identities across the complete set of 512 quadratic classes, as in the earlier seven-bit proof. Sixteen representatives suffice. A second checker directly confirmed 1,024 integer identities and independently reconstructed the orbits using 2,048 support permutations. The bound is attained. The saved 30,358-byte certificate cost 1,130,298 logical operations to load, verify and extract the nearest seeds. Offline discovery used 16 linear programs, exact rational reconstruction, and a dictionary with 3,000 sampled quadratics plus the affine slopes. Two runs produced the same bytes. One measured discovery took 4.36 seconds and peaked at 227,328,000 resident bytes. [Certificate](../experiments/results/cnf-palette-cubic-hinge/six-bit-walsh.json) · [Exact checker](../experiments/cnf_palette_cubic_phase_certificate.py) · [Independent pointwise verifier](../experiments/audit_cnf_cubic_sum_certificate.py) · [Transfer argument](cubic-direct-sums.md#why-an-edge-between-blocks-strictly-worsens-the-optimum)

**Four quadratic slices.** In the last row, the first two bits $t$ select a quadratic $Q_t$ on the other four. Each nonzero $Q_t$ pairs two bits on the left with two on the right through an invertible binary matrix. Its untwisted sign sum is 4. Thus the original cubic has correlation $16+3\cdot4=28$ with zero. Every joint quadratic twist induces the same polar matrix $P$ on the four data bits on every selector slice. The single-slice argument above bounds that slice by $2^{4-\operatorname{rank}(P+\operatorname{pol}(Q_t))/2}M(H)$. For all 64 choices of $P$, direct arithmetic gave total coefficients of 20 (20 choices) or 28 (44 choices).

The strictness check matters because the bound can be tight with **no** rank-zero slice. On any tight slice, translating the four data bits by a vector in its polar kernel changes the local quadratic by a constant and the phase on the partner by an affine function. Equivalently, in the paired-coordinate sum above, two assignments of the unpaired bits give partner phases whose difference has linear part equal to the cross map on that kernel vector. Equality requires the cross map to vanish on the kernel by the affine-difference lemma. For all 44 tight twists, the four kernels together span the entire four-bit data space. Hence all data-to-partner cross terms vanish. Each of the four slice sums must now reach its nonzero magnitude bound, forcing any selector-to-partner cross term to vanish by the same lemma. The checker enumerates the polar kernels from the four-bit truth functions and computes their combined span. [Four-slice check](../experiments/measure_cnf_palette_cubic_hinge.py)

We also withheld the class and coordinate maps on one eight-bit truth table per orbit. A 180-word catalog routed all six and verified each transport by checking that the remaining physical-core difference was quadratic. Catalog preparation from the six known representatives cost 2,853 operations, in addition to the census and proofs. For the three rank-six cases, routing and checking cost 55,560 to 149,275 operations per table after the common input acquisition. Fresh nearest search consumed 328,746 to 330,724 operations and also produced its seed set. Fresh search used fewer operations than the catalog on all three smaller-rank cases. These are warm routing costs for assigning a proved class. [Per-table inputs and costs](../experiments/results/cnf-palette-cubic-hinge/build.json)

Induction extends this classification to any number of independent blocks of these types. Every maximizing quadratic splits across the cuts, and positive local optima may be chosen independently. The stored census identifies the six types only through essential dimension six. A strict coupling advantage for two cubic corrections, if one exists, requires at least seven essential bits on **each** side. This threshold concerns an advantage from quadratic cross terms. It differs from the earlier seven-bit threshold for multiple affine prototypes of nearest errors.

## Why independent bounded blocks cannot cover these types

Let $T=t\wedge\Omega$ be the alternating third derivative, where $\Omega=\sum_i u_i\wedge v_i$ and we use the letters for coordinate covectors. Its essential dimension is $2h+1$. Contracting with a direction that changes $t$ leaves the nonzero $\Omega$ on $t=0$. A direction supported on the paired bits contracts $T$ to $t\wedge\iota_d\Omega$, which is zero only for $d=0$ on the paired bits. The extra coordinates account for the entire contraction kernel.

We have $t\wedge T=0$. On a direct sum $T_U+T_V$ of two nonzero cubic tensors on complementary spaces, no nonzero covector annihilates the sum by wedge multiplication. For a candidate $a_U+a_V$, its component of bidegree $(3,1)$ is $T_U\wedge a_V$, forcing $a_V=0$. Bidegree $(1,3)$ forces $a_U=0$. A component on extra coordinates also gives a nonzero product with the tensor. This invariant survives invertible coordinate changes and adding lower-degree terms. Every independent decomposition of a hinge therefore contains just one nonzero cubic summand. That donor must have the hinge's essential dimension. The distinct ranks $3,5,7,\ldots$ give the library lower bound. Independently solving the center equations on the essential forms gave only the scalar maps at ranks 3, 5, 7, 9 and 17. [Earlier center implementation](../experiments/cnf_palette_cubic_sums.py)

## Recovering the selector with the coordinates withheld

From the named algebraic normal form, index each pair $i,j$ by the bit vector of coefficients $T_{ijz}$. Choose any nonzero cubic coefficient $T_{ijk}=1$. The equations $a\wedge T=0$ imply for every $z$
$$a_z=a_iT_{jkz}+a_jT_{ikz}+a_kT_{ijz}.$$
This leaves just seven nonzero candidates for $a$, regardless of physical width. For each candidate take a pivot $p$ with $a_p=1$ and contract $T$ at $p$ to obtain $\Omega'$. Check every packed pair column of $T=a\wedge\Omega'$. Conversely, if $a\wedge T=0$, contraction of that equality at $p$ gives exactly this factorization. There is one selector for $h\ge2$. For any coordinate outside $t$, its coefficient in a possible selector is detected by wedging with a different complete pair. At $h=1$ the seven nonzero forms in the triple's span all work. Exhausting the 1,023 nonzero five-bit cubic parts independently verified these two possibilities.

Symmetric elimination on $\Omega'$ extracts independent pairs. Removing a pivot edge between $i,j$ subtracts the product of its two neighbor parities and removes both coordinates. Boolean squares contribute a linear residue, which is restored in $R$ along with overlaps from multiplying by the selector. The saved rule generates one requested quadratic directly on the original physical coordinates. With $L=\lceil(k+1)/64\rceil$ word limbs, reading $m$ terms, trying seven candidates and eliminating pivots takes $O((m+k^2)L)$ logical limb operations with the indexed pair columns, under the usual unit-cost hash lookup model. One lift also fits $O(k^2 L)$. Enumerating all answers incurs the size of the requested output. A complete truth table first incurs its $2^k$-entry acquisition cost.

| Physical input | Pairs | Recognize from polynomial | Descriptor words | Check one physical lift by coefficient expansion | Generic nearest search under the same cap |
|---|---:|---:|---:|---:|---|
| 7 bits, dense mixing | 3 | 1,929 | 57 | 1,178 | 20,976,251 operations |
| 12 bits, dense mixing | 4 | 10,125 | 73 | 6,283 | Work cap |
| 25 bits, dense mixing | 12 | 65,815 | 147 | 37,393 | Storage cap |
| 41 bits, dense mixing | 20 | 269,920 | 227 | 147,411 | Storage cap |
| 65 bits, shuffled | 32 | 86,144 | 480 | 28,215 | Storage cap |
| 65 bits, dense mixing | 32 | 1,284,295 | 480 | 690,250 | Storage cap |

Both routes start from the same polynomial and return the optimum distance, count and a description of the nearest family. For the 7- and 12-bit rows, the common truth-table conversion cost 1,792 and 45,828 further operations respectively. On the dense 65-bit polynomial, the most expensive sampled lift cost 17,945 operations. Direct verification at every point of weight through three exceeded the 24-million-operation allowance on both 65-bit inputs. Multiplying out the translated factors, proving their coordinates independent, and comparing all physical coefficients succeeded within the same allowance. The dense verifier peaked at 232,519 of the 500,000 available logical words. The online algorithm receives the polynomial or table alone. Four mixed cubic controls without a selector declined, including the seven-bit donor with the earlier separation certificate. [Complete costs, failed routes and input seeds](../experiments/results/cnf-palette-cubic-hinge/build.json)

On 3,168 shuffled signed clauses, the ordinary cubic compiler recovered the five-bit hinge. Its 90 pin queries agreed with Z3, and all 60 returned models satisfied the source clauses. After compilation it took 1,870 operations to recognize the hinge, 235 to produce a named explanation and 2,714 to verify its error against the compiled factor. The existing cubic route spent 5,206,797 operations on compilation and the checked query workload, versus 14,018,839 for explicit factors. Explanation work is additional. The larger cases in the table start from the supplied Boolean correction. [Signed experiment and checks](../experiments/measure_cnf_palette_cubic_hinge.py)

## Independent exhaustion of a mixed pair

Pair a three-bit product $xyz$ with a densely mixed five-bit hinge having two pairs. On three bits, adding any local quadratic to $xyz$ gives an affine function plus the indicator of a single point. Indeed translating the point in the product changes its three quadratic coefficients independently. Summing over the first block and absorbing an affine sign into the partner reduces every joint candidate to a weighted sum on five bits with weights $8\mathbf1_S-2$. Here $S$ is an affine fiber of the cross map. At rank $j$ every nonempty codimension-$j$ flat is realized. The empty fiber is also possible when $j<3$. This parameterization exhausts all 36 nonconstant coefficients of an eight-bit quadratic, up to equivalent scores.

| Rank of the cross terms | Nonempty flats on five bits | Best absolute correlation | Minimum errors out of 256 |
|---:|---:|---:|---:|
| 0 | 1 | 120 | 68 |
| 1 | 62 | 104 | 76 |
| 2 | 620 | 72 | 92 |
| 3 | 1,240 | 64 | 96 |

For each fiber the independent audit tested all 32,768 local quadratics up to constant sign. It then reconstructed a maximizing joint polynomial and checked its signed sum over all 256 original points at each rank. The 63,111,168 fiber–quadratic comparisons are offline proof checks. General cubic pairs with no known separation proof on either side remain open in this investigation. [Witnesses and exact maxima](../experiments/results/cnf-palette-cubic-hinge/build.json)

## Reproduction

```sh
python3 -m unittest solver.test_cnf_palette_cubic_hinge
python3 -m experiments.measure_cnf_palette_cubic_hinge /tmp/cubic-hinges.json
cmp /tmp/cubic-hinges.json experiments/results/cnf-palette-cubic-hinge/build.json
OPENBLAS_NUM_THREADS=1 python3 -m experiments.find_cnf_cubic_phase_certificate /tmp/six-bit-walsh.json --family "seven seeds" --dictionary-size 3000
cmp /tmp/six-bit-walsh.json experiments/results/cnf-palette-cubic-hinge/six-bit-walsh.json
```
