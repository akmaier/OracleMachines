# Two data pairs attain the one-miss bound

The densely mixed 30-bit case from the previous run has nearest-quadratic correlation **17,027,072**. The returned quadratic misses exactly one of the 63 nonflat slice signs. It was generated and checked against the physical cubic in **4,636,846 logical operations**. The earlier linear obstruction excludes perfect alignment on precisely this input. The mixed-slope search exhausted 24 million operations on the same polynomial after starting 183 candidates. [Physical witnesses, negative results and finite certificates](../experiments/results/cnf-palette-joint-six-field/build.json)

One construction also gives the exact optimum for every cubic selector phase and every one- or two-term refinement on one field data direction, at every size with at least two field pairs. It uses three fixed choices inside the same linear solver. A separate composition result shows why a fixed solver can still need growing state. When successive inputs modify the same $r$ marked data directions, an exact score summary needs **$30r+2$ bits** in the model below.

## Which inputs share the construction?

Write $K=\mathbb F_{64}$ with modulus $x^6+x+1$. The source is

$$\operatorname{Tr}\left(t\sum_i X_iY_i+P(t)L(X,Y)\right)+g(t),$$

up to an arbitrary binary quadratic and invertible binary linear mixing. Here $L$ is one $K$-linear data functional, $g$ is any binary cubic on the six field selector bits, and $P$ has binary degree at most two with zero constant. A constant can be absorbed in the free quadratic. Of the field exponents in $P$, powers of two give free linear data slopes. Exponents $1+2^j$ give $t$ times a binary-linear map. Once $L$ is one coordinate, these terms times the opposite slope divided by $t$ are free selector quadratics. This leaves ten possible exponents

$$6,\ 10,\ 12,\ 18,\ 20,\ 24,\ 34,\ 36,\ 40,\ 48.$$

The two-pair result covers every $P$ with at most two nonzero coefficients among these ten. In a hidden chart the normalized field label is determined up to a nonzero scalar and Frobenius conjugation. Indeed dividing the polar maps by the first nonzero scalar identifies their multiplication algebra, whose field automorphisms are Frobenius powers. Conjugating all field coordinates together preserves trace and preserves exponent positions. A symplectic basis change preserves the polar of the data quadratic. Its discrepancy consists of squares of field-linear coordinates, which give binary quadratics after multiplication by the selector.

The change of section in the hidden recognizer confines the residual to one field axis on this promise. Before normalization the covector of a pair of selector axes $a,b$ is a scalar multiple of $L$ plus $aM(b)+bM(a)$ for a linear vector-valued map $M$. Canceling the five coefficients involving the first axis $a_0$ forces $M(b)=(b/a_0)M(a_0)$ modulo the field line of $L$ on every basis vector. The common multiple cancels from every other pair coefficient. All residual covectors are therefore on one field line. The first preferred symplectic vector spans its polar dual, so that line reads a single data coordinate in the recovered chart. In this coordinate the measured coefficient function is $P$ up to scalar, conjugation, a binary-linear term and $t$ times a binary-linear term. The solver interpolates the actual coefficient on all 63 nonzero labels. [Hidden reconstruction](../experiments/cnf_palette_hidden_six_field.py) · [Earlier field and section proof](hidden-six-selector-field.md)

## Why three slope choices suffice

Absorb the linear part into the adjustable slope on the affected coordinate. On a nonzero slice the remaining sign word, up to a selector quadratic, is

$$g(t)+\operatorname{Tr}\left((P(t)+B(t))C(t)/t+t^4D(t)/t\right).$$

Here $C,D$ are arbitrary binary-linear maps. The second data pair has fixed first slope $t^4$. Its opposite slope and the free selector quadratic span a 39-dimensional binary space of sign words vanishing at zero. It contains all 21 linear and quadratic selector monomials and all 18 cubic coefficients with a cyclically adjacent pair of bits. Thus two cubic phases differ by an element of this common space if and only if their coefficient $\gamma$ at field exponent 21 agrees, after matching the constant. When $\gamma=0$, setting $C=0$ suffices.

For $\gamma\ne0$, change field label to $\rho t$ with $\rho^{21}=\gamma$. The fixed convention takes the power of the named primitive element with exponent $\log(\gamma)/21$. Scale the first nonzero coefficient of $P$ to one by rescaling the opposite data slopes. If the two intrinsic terms are $a t^p+b t^q$ with $p<q$, the normalized ratio is $(b/a)\rho^{p-q}$. This reduces every nonzero phase class to $\operatorname{Tr}(t^{21})$ up to the common space. The 2,846 cases comprise one with empty support, ten monomials and $\binom{10}{2}\cdot63=2,835$ binomials. They are normalized inputs and can still be related by changes of variables.

The solver first computes the attainable affine space of the two missing coefficients at exponents 21 and 27. It lists every set of point errors at the least weight permitted by that space. On the requested input this gives 21 candidate single-label errors. It then fixes $B$ in the normalized chart, in order, to

$$t^{16}+t^{32},\qquad t^{32},\qquad t^8+t^{32}.$$

For each choice, all unknown slope and selector coefficients enter linearly. One binary elimination tests the eligible targets and recovers the actual physical fit when one belongs to the span. After division by $t$, the remaining $t$ times linear term contributes the trace of a product of two binary-linear maps. The free selector quadratic absorbs it. A witness meeting the syndrome lower bound is globally optimal by the previous flat-slice rank bound for $r\ge2$. Each extra data pair can use zero slopes. [Joint solver](../experiments/cnf_palette_six_field_syndromes.py) · [Global optimality bound](subfield-selector-obstruction.md#six-selectors-have-an-exact-two-label-repair)

| Normalized nonzero phase | Zero misses | One miss | Two misses |
|---|---:|---:|---:|
| Empty support | 0 | 0 | 1 |
| One intrinsic term | 3 | 2 | 5 |
| Two intrinsic terms | 1,484 | 721 | 630 |

The finite verifier independently builds field products by polynomial reduction, uses binary input-coordinate maps for the opposite slopes, and checks all eight sums of subsets of $t^8,t^{16},t^{32}$ with unit coefficients. For each normalized input it records an eight-bit mask of the templates whose full span attains the proven minimum. Checking all subcollections of these masks gives **one minimum portfolio of size three**, the choices displayed above. This minimum is for that normalized fixed-slope catalog with the other pair fixed to $t^4$. The production solver needed one elimination on 2,621 inputs, two on 159, and three on 66. All 2,846 returned witnesses were checked on every field label by solving the data equations. The largest per-input supplied-chart solve and sign check used 517,766 operations. The independent verifier built its field tables once for the census. The census includes its own setup, total work and witness digest. [Independent verifier and replay](../experiments/measure_cnf_palette_joint_six_field.py)

## Hidden-input costs and a boundary of the catalog

| Input with exponent-12 refinement | Wrong signs | End-to-end work |
|---|---:|---:|
| 30 bits, dense, original seed | 1 | 4,636,846 |
| 30 bits, dense, second seed | 1 | 4,517,148 |
| 33 bits, dense, three extra variables | 1 | 4,842,663 |
| 30 bits, permuted | 1 | 2,285,866 |
| 42 bits, dense | 1 | 10,618,679 |
| 54 bits, dense | 1 | 19,854,079 |
| 66 bits, permuted | 1 | 7,873,729 |

The dense 54-bit run peaked at 133,093 logical words. The dense 66-bit run exhausted the work budget during selector recognition. Four additional dense 30-bit binomials used a linear functional touching all four native field data coordinates. All four fits were checked, including all three optimum classes. Their ordinary sign-equation scans exhausted the same budget. A second verifier substituted the selector pivots directly into the original 30-bit polynomial and independently found the same correlation and single negative label 52. On the named phase-zero control the scan succeeded on its first candidate. The earlier separate-pair encoder and its declining 30-bit result can still be reproduced. [Earlier benchmark](../experiments/results/cnf-palette-hidden-six-field/build.json)

Three intrinsic terms expose a genuine limit of the finite catalog. Take $P=t^{12}+5t^{18}+51t^{48}$ and $g=\operatorname{Tr}(t^{21})$, with coefficients in the stated polynomial basis. Every one of the eight unit-coefficient templates gives a nonzero remainder for the zero-error target. Their ranks including selector terms range from 59 to 61. The weighted choice $B=18t^8+18t^{16}+63t^{32}$ gives a perfect fit with the **same two pairs**. Its slopes, selector quadratic, eight failed membership checks and independently checked signs are in the ledger. A subsequent exhaustive census covers every three-term refinement with one weighted seed under changes of field coordinates. [Three-term result](three-term-field-refinements.md)

## Exact state cost when data directions are shared

Fix a field chart. Start with one common multiplication term, and let the leaves contribute additive updates $\operatorname{Tr}(\sum_{i=1}^{r} P_i(t)X_i)+g(t)$ to the **same marked data**. The multiplication term occurs once at the root. A detached subtree must send a deterministic summary sufficient to compute the optimum score after every allowed future update, without rereading its leaves. Allow all ten intrinsic exponents per marked direction. Reserve four other pairs at the root for encoding the clean sign word. Equivalently, if there are at least fourteen total pairs, a field-linear change of data basis confines the ten coefficient vectors to at most ten pairs, providing the same four spare pairs. The dimension is fixed for this message problem.

On the opposite linear slope $c_j t^{2^j}$, the only coefficients of $P_i$ that reach the missing orbits are the following. Entries give source exponents.

| $j$ | Reaches exponent 21 | Reaches exponent 27 |
|---:|---:|---:|
| 1 | 20 | — |
| 2 | 18 | 24 |
| 3 | — | 20 |
| 4 | 6 | 12 |

This follows by checking $e+2^j-1$ and its cyclic rotations. In each occupied column the output coefficient is the relative trace of the product of the source coefficient and $c_j$ into $\mathbb F_4$ or $\mathbb F_8$. A nonzero source coefficient therefore gives a nonzero map. The two output coordinates are separate, and each table cell has only one contributing exponent. The attainable syndrome image $R$ is zero exactly when all five active coefficients on every marked direction are zero. Since all refinements are on the $X$ side, there is no fixed $P_iQ_i/t$ term. The optimum is determined by $R$ and $\gamma$. Sending the five active field coefficients per direction and $\gamma$ costs **$30r+2$ bits** and suffices. Witness recovery can use the full input.

Every one of these $2^{30r+2}$ summaries is distinguishable. If two states have different phase coefficients, append data canceling the first and a phase canceling the second. The first aggregate has no active data and a nonzero phase, hence two misses. The second has phase zero, hence zero misses. If their phases agree but their active coefficients differ, cancel the first data vector. The remaining difference gives a nonzero vector $(x,y)$ in the second image $R$. For $y=0$ choose nonzero phase coefficient $x$ to make zero attainable. For $y\ne0$ choose a nonzero phase coefficient different from $x$, making a single point column attainable since both coordinates are nonzero. The same chosen phase gives two misses on the first aggregate. The constructive four-spare-pair theorem turns both attainability statements into exact scores. Thus a fixed rule works at every size, even though its exact summary length grows linearly with the number of shared data directions. Joins over disjoint data in the earlier study have a different continuation model.

With just two field pairs, one marked direction and two allowed exponents, the constructive census removes the need to reserve any further pair. The same argument gives $2+6k$ bits when $k$ of those exponents are active. An independent Walsh transform of all $2^{14}$ source states for each exponent pair recovered exactly two bits for ten supports, eight for 25 supports and fourteen for ten supports. Frequencies with nonzero Walsh coefficient span the orthogonal complement of the score's translation stabilizer, so the rank counts the exact minimum summary bits. At fixed support, 255 leaves required 254 XOR joins for both depth 8 and depth 254. Separately, with 64 marked directions and four reserved pairs, a 127-leaf tree used a 1,922-bit score summary at both depths 7 and 126. The replay charges acquisition of the marked coefficients and verifies the root against a full field witness. The hidden-input panel above separately charges recovery of the chart.
