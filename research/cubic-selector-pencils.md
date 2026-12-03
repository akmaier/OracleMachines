# Two hidden selectors settle every repetition of type 24

**Five copies of type 24 split, and the same proof works for any number of copies.** Even an arbitrary Boolean function on a second independent block cannot improve or tie the best local fits by adding a nonzero quadratic cross term. Removing one type-24 block therefore resolves 209 of the 224 previously open five-block multisets. **15 of 42,504 remain open.** These are quadratic explanations of the Boolean correction in the four-symbol SAT compiler. [Exact results and outstanding multisets](../experiments/results/cnf-palette-cubic-pencils/build.json)

A related family answers the question about growing strategy counts within a specified representation. On $5s$ bits, the family needs at least $s$ linear selectors to partition the input into quadratic slices. Yet one finite-field rule verifies an optimal quadratic in time polynomial in the coefficient input size when the field coordinates are supplied. It checked an instance with 81 selectors and $2^{81}$ possible labels without listing those labels. With two selectors, we can also recover the coordinates from scratch and generate **every** optimum.

## What the two selectors reveal

Write $M(F)=\max_{\deg q\le2}|\sum_x(-1)^{F(x)+q(x)}|$. A unique choice of constant makes a best fit's correlation positive. In the published type-24 numbering the cubic has monomials $123,145,257,258,268,348,467$. Fix bits 2 and 4, whose masks are 2 and 8. On each of the four resulting slices the remaining six bits have a quadratic function. The *polar matrix* records its pair coefficients in symmetric off-diagonal entries over $\mathbb F_2$. The difference of any two of the four matrices has rank six.

An independent scan of all 10,795 six-dimensional subspaces found exactly one with quadratic restrictions. A separate truth-table calculation considered all 32,768 possible quadratic twists on the six data bits. Exactly four attained the slice upper bound 88. Every other upper bound was at most 80. The new generator's 16,384 positive optimal fits matched the previous exhaustive search, as sets of errors on all 256 original points. [Audit and comparison implementation](../experiments/measure_cnf_palette_cubic_pencils.py)

## Why the rule works at every size

Let $U$ be the space of $2m$ data directions and let $s$ linear selectors label its cosets. Assume a cubic $F$ restricts to a quadratic on each coset, and the difference of the data polar matrices on any two labels has full rank $2m$. A candidate quadratic fit adds the *same* data polar on every slice. If the residual polar on label $t$ has rank $2a_t$, rank subadditivity gives $a_t+a_u\ge m$ for $t\ne u$.

Now allow a Boolean function $H$ on an independent block and any quadratic interaction between the two blocks. On one slice, sum over $a_t$ independent pairs of data bits after fixing the radical coordinates. Each pair uses $\sum_{u,v}(-1)^{uv+Au+Bv}=2(-1)^{AB}$. Since $A$ and $B$ are affine in the partner, eliminating a pair adds a quadratic to its phase. The absolute joint score on the slice is at most $2^{2m-a_t}M(H)$. [Pair elimination and affine-difference lemma](cubic-hinges.md#why-coupling-always-costs-correlation)

For $1\le s\le\lceil m/2\rceil$, the maximum possible sum of those multipliers is
\[
B=2^{2m}+(2^s-1)2^m .
\]
It requires exactly one rank-zero slice. To see strictness, take $a=\min_t a_t$. At $a=0$ every other rank is full. For $1\le a\le\lfloor m/2\rfloor$, the sum is at most $2^{2m-a}+(2^s-1)2^{m+a}$. Subtracting this from $B$ gives $(2^a-1)(2^{2m-a}-(2^s-1)2^m)>0$. For $a\ge\lceil m/2\rceil$ the sum is at most $2^{2m+s-\lceil m/2\rceil}\le 2^{2m}<B$.

Whenever the block itself attains $B$, equality jointly forces every interaction with $H$ to vanish. On the rank-zero slice fix each data point. The partner must attain its maximum at every point with aligned signs. A nonzero data-to-partner coefficient would give two partner optima differing by a nonconstant affine character. To recall the contradiction, orient both optima positively. On the hyperplane where their affine difference is one, the signed error sums to zero. Some signed affine character on that hyperplane has positive correlation with the error. A quadratic obtained by multiplying an affine function by the hyperplane indicator applies that character just there and strictly improves the optimum. After the data-to-partner coefficients vanish, each slice factors, and all slice sums must be nonzero at equality. A surviving selector-to-partner term again produces a forbidden pair of partner optima. Unused directions follow by taking a constant independent partner. Any supplied physical quadratic background can be restored after this argument.

For **two selectors and $m\ge3$**, every such pencil attains $B$. Choose the label on which to match the polar. Choose the two arbitrary selector-by-data slopes, then set the common data slope to match the selected slice. Its residual is constant. The other three slices are full-rank quadratics with nonzero signed sums of magnitude $2^m$. There is exactly one polynomial of degree at most two on two bits with the four signs needed to orient those sums positively. Conversely the rank bound and equality on the flat slice force exactly these choices. Thus there are $4\cdot 2^{4m}$ distinct positive optimal quadratics. This argument allows terms involving both selectors and a data bit.

For $p$ copies of type 24 the positive optimum is $88^p$ and the named count is $2^{14p}$. There is one local rule, $p$ local indices and $p-1$ multiplications of scores. A balanced composition has depth $\lceil\log_2 p\rceil$ and a chain has depth $p-1$ for $p\ge1$. Each local solve uses four labels at either depth. The integer score and a full joint index take a growing number of bits. Iterating strict separation gives the result even when the candidate quadratic contains arbitrary interactions between the copies.

## Recovery and costs with coordinates withheld

Let $T$ be the alternating third derivative of the cubic. For $v\in U$, $T(v,-,-)$ vanishes on $U\times U$, so its rank is at most four. For $v\notin U$, taking a third derivative in $v$ and two data directions gives the difference of the data polars on two distinct cosets. This restriction to $U\times U$ has rank at least six. To recover $U$, process coordinate directions in order. Add each of at most four representatives of the current selector quotient to the direction and test the contraction rank. A low-rank result gives a new independent data direction. If all tests miss, the direction gives a new quotient representative. Independence follows from the new coordinate. The recognizer then verifies $T|_{U^3}=0$ and all three nonzero polar differences explicitly. It declines inputs that fail these requirements. Exactly one of the twenty essential eight-bit representatives passes.

From the recovered basis the solver computes one base polar, the three polar differences and the affine parts on each slice. To return a physical quadratic it decodes its index, computes the four signed sums by pair elimination, and pulls the coefficients back through the recovered linear forms. For fixed selector count two all of these are polynomial-time operations on a cubic coefficient list. For an explicit truth table the ledger includes acquisition of every entry. The independent coefficient verifier substitutes two physical pivot variables in the original polynomial, checks cancellation of all data-only cubic coefficients, then computes each exact signed sum by orthogonalizing a basis. [Recognizer and fit generator](../experiments/cnf_palette_cubic_pencils.py)

| Withheld input | Work to acquire, recognize, generate and check one fit | Peak logical words | Shared-slice search under the same cap |
|---|---:|---:|---|
| 8-bit truth table, densely mixed type 24 | 35,440 | 2,545 | 21,568,460 operations, 93,429 words |
| 11-bit truth table, eight essential directions | 184,985 | 4,341 | 21,715,758 operations |
| 34-bit dense coefficient list | 1,405,421 | 26,335 | Storage cap |
| 66-bit dense coefficient list | 14,506,132 | 200,139 | Storage cap |
| 66-bit shuffled coefficient list | 1,232,337 | 65,157 | Storage cap |
| 82-bit dense coefficient list | Work cap during independent verification | 370,984 | Storage cap |

The single-block budgets were 24 million logical operations and 500,000 logical words. The 66-bit descriptor occupies 1,571 words and indexes $2^{130}$ nearest quadratics. The ledger counts logical operations from the supplied coefficient list or truth table. It also records the exhaustive offline checks separately. The raw signed-clause acquisition limit documented in the previous study still applies. [Dataset](../experiments/results/cnf-palette-cubic-pencils/build.json) · [Raw clause frontier](cubic-slice-covers.md#acquisition-and-reuse)

On the **five-block 40-bit** instance the algorithm can find the connected components of the cubic monomials despite shuffled variable names and arbitrary quadratic edges between blocks. It returned and verified one physical optimum in **219,411 operations**. The checker canceled all interactions in the source error and summed all 256 points on each of the five recovered components. The 1,353-word descriptor indexes $2^{70}$ fits at distance **547,117,154,304**. The earlier catalog route requested 522,140 words on the same polynomial. Dense linear mixing *across* the five blocks gives a different result. The physical component route declines, and the catalog route exhausts its work budget. The theorem covers that input given its decomposition. Recovering the decomposition within budget remains open.

## A finite rule with unbounded selector width

Choose a degree-$m$ irreducible binary polynomial to name $\mathbb F_{2^m}$. Let $M_t$ be multiplication by the field element specified by $s$ selector bits in the first $s$ power-basis coordinates. Take $x,y\in\mathbb F_2^m$ and
\[
F(t,x,y)=x^\mathsf{T} M_t y.
\]
Every nonzero $M_t$ is invertible. Thus all polar differences have rank $2m$. The zero quadratic attains $B$ directly. At $t=0$ every term in the signed sum is positive. At each nonzero $t$, summing over $x$ kills every $y$ except zero and contributes $2^m$. This supplies an all-size strict-separation family in the range proved above. For $s>2$, claiming attainment for an arbitrary collection of full-rank differences would require a separate argument that its slice signs can be aligned. Kolokotronis and Limniotis previously derived the local distance formula for cubic Maiorana–McFarland functions arising from quadratic perfect nonlinear maps. Their Corollary 1 gives the same local distance for the displayed multiplication family. The independent-partner and hidden-coordinate arguments above give the composition and recognition results used here. [Kolokotronis and Limniotis, Corollary 1](https://eprint.iacr.org/2011/212)

For three selectors that alignment now follows for every full-rank pencil in the range $m\ge5$. Four probes suffice, and a single quadratic equation indexes every possible alignment. [Proof and classification of fit counts](three-hidden-selectors.md)

**Minimum width.** Fix the representation to linear selector coordinates with arbitrary quadratic functions on their cosets. A subspace $W$ can serve as the data space exactly when $T|_{W^3}=0$. If $\dim W\ge2m$ and $W$ contains a vector $v$ outside $U$, then $W\cap U$ has dimension at least $2m-s$. It is totally isotropic for the nondegenerate alternating form $T(v,-,-)|_U$, whose isotropic subspaces have dimension at most $m$. For $m>s$ this is impossible. Hence $U$ is the unique largest data subspace, even under invertible coordinate changes and added quadratic terms. Taking $m=2s$ gives examples on $5s$ bits needing exactly $s$ selectors and $2^s$ distinct coset labels in this representation.

The verifier uses the modulus and named coordinate order as inputs. It checks irreducibility by ruling out factors of degree $j\le\lfloor m/2\rfloor$ with binary polynomial gcds against $X^{2^j}-X$. It generates the $s$ multiplication matrices, checks every cubic coefficient, and returns the input's quadratic background as one optimum. All computations are polynomial in $m$, $s$ and the source length. At **405 bits**, it verified 16,362 cubic terms, one quadratic edge and an affine binding in **2,575,074 operations and 342,750 words**. The independent small-size audit explicitly checked every nonzero multiplication map for $1\le s\le6$.

There is also an explicit infinite sequence requiring no table of moduli. Take $s=3^j$, $m=2s$ and $p(X)=X^{2s}+X^s+1$. Every root has order $3s$, since its $s$-th power has order three. The order of 2 modulo $3^{j+1}$ is $2\cdot3^j$. Indeed $4-1=3$, and cubing an integer of the form $1+3^a b$ with $a\ge1$ and $3\nmid b$ increases the exponent of 3 in its difference from one by exactly one. Thus 4 has order $3^j$ and 2 has even order twice as large. The Frobenius orbit of a root of $p$ consequently has length $2s$, the full degree of $p$. This proves irreducibility. The same coefficient generator and verifier ran at $s=1,3,9,27,81$. Both the modulus and all of the named instances on this sequence have uniform polynomial-time constructions.

**Limit for rank-membership queries.** Suppose a router learns an unknown data space *only* by asking whether individual vectors belong to it. Every codimension-$s$ subspace occurs under an invertible mixing of the field example. For a uniformly random such space, a fixed nonzero vector belongs to it with probability $(2^{2m}-1)/(2^{2m+s}-1)<2^{-s}$. Follow a deterministic router on the transcript that misses every nonzero query. After at most $2^s-1$ probes, the union bound leaves more than a $2^{-s}$ fraction of spaces consistent with the transcript. There are at least $2^{2ms}$ spaces, by taking graphs of linear maps from a fixed $2m$-space into a fixed $s$-space. Hence at least two possibilities remain. Any exact router with just this oracle needs at least $2^s$ queries in the worst case. At eight bits, the exhaustive audit found 4,096 spaces avoiding the three points of a binary line and 4,592 avoiding three independent probes. The full cubic coefficient list gives access to richer information. Efficient recovery with growing hidden selector width is open in this investigation.

## Reproduction

Run these commands from the repository root.

    python3 -m experiments.measure_cnf_palette_cubic_pencils /tmp/pencils.json
    cmp /tmp/pencils.json experiments/results/cnf-palette-cubic-pencils/build.json
    python3 -m unittest solver.test_cnf_palette_cubic_pencils
