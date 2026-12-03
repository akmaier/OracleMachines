# Recovering a nearest quadratic from six hidden field selectors

The previous six-selector experiment proved that a densely mixed 30-bit cubic required at least two incorrect slice signs. Starting from the same physical coefficients, the new rule returns a quadratic and verifies that exactly two signs are wrong. It also recovers a checked optimum on 42 and 54 densely mixed bits. A term quadratic in the selectors and linear in the data creates a third class, with **exactly one** unavoidable wrong sign. It occurs on a shuffled 66-bit input. These are nearest-quadratic results for the Boolean corrections studied in the SAT palette experiments. The input to this run is a cubic coefficient list. [Measured inputs and costs](../experiments/results/cnf-palette-hidden-six-field/build.json)

## What survives a change of coordinates

Let $K=\mathbb F_{64}$, $d=12r$ and $r\ge2$. The promised cubic has six selector bits. On the $d$ data bits the polar difference for field label $t$ is that of $\operatorname{Tr}(t\sum_i X_iY_i)$. Allow any selector-only cubic, any term with two selectors and one data coordinate, and an arbitrary quadratic background. Withhold the selector forms, scalar representation, data pairs and physical mixing. Additional variables outside the cubic's essential space are allowed.

The contraction-rank gap recovers the data space and the previous recognizer checks all 63 nonzero polar differences. Write the six generator differences as $D_i$. Normalize by $D_0^{-1}$, where $D_0$ here denotes the first generator, at binary label 1. In a field chart the resulting endomorphisms are scalar multiplications. On a nonzero probe vector search their 64-element linear span for a root $T$ of $T^6+T+I=0$. Verify the equation on the **whole data space**, and verify that $I,T,\ldots,T^5$ give a basis of the original matrix span. These checks identify every label and its multiplication operator. In particular, a full-rank six-dimensional span drawn from a larger field can fail the test. The negative control has 63 invertible differences and fails it. [Reconstruction](../experiments/cnf_palette_hidden_six_field.py)

Use the nondegenerate trace pairing to reconstruct $H(u,v)\in K$ from the six binary values $D_z(u,v)=\operatorname{Tr}(zH(u,v))$. The field operators are self-adjoint for the first polar because all the $D_z$ are symmetric. This gives $K$-bilinearity, and alternation of every $D_z$ gives $H(u,u)=0$. Symplectic elimination therefore produces field pairs. Specifying their polar determines the data quadratic up to a binary-linear function on each slice.

Changing the section by a binary-linear map $h(t)$ adds $D_i h_j+D_j h_i$ to the coefficient covector of $t_i t_j$. Set $h_0=0$ and use the inverse first polar to cancel the five terms involving the first selector. This normalization loses no possible cancellation. Adding $t$ times a single field vector to $h(t)$ has zero effect on all pair coefficients and can prescribe $h_0$. The ten remaining covectors, converted to field vectors by the first polar, span at most ten field directions. Put them first in symplectic elimination. Each independent direction consumes at most one pair, so all residual terms are confined to at most ten data pairs at every size. In a fixed marked chart the space of pair coefficients has binary dimension $15d$ and the changes of section span $5d$ dimensions. The $2^{10d}$ resulting classes under these changes still share a single solution construction.

## A five-bit test and three possible optima

Take the positively matched flat slice to be zero. Translating the source by a fixed vector changes a cubic by a free quadratic and carries an optimum at any other flat slice to this case. In the recovered coordinates let $P_i(t),Q_i(t)$ be the residual data covectors, with value zero at zero. The adjustable slopes $b_i(t),c_i(t)$ are arbitrary binary-linear maps into $K$. With the constant matched, the wrong-sign truth table on $K^\times$ is a selector phase plus a free selector quadratic and

$$\operatorname{Tr}\left(\sum_i (P_i(t)+b_i(t))(Q_i(t)+c_i(t))/t\right).$$

Indeed summation over $X_i$ forces $tY_i=P_i+b_i$. On unaffected pairs only $b_i c_i/t$ remains. Linearized field maps have exponents $2^j$. The clean products therefore have exponents $2^i+2^j-1$ and their Frobenius rotations. Along with free selector terms of degrees one and two, their span $C$ on the 63 labels has dimension 58. The two missing exponent orbits have representatives 21 and 27 and lengths two and three. The implementation verifies the dimension by binary elimination on all 63 coordinates. The two absent coefficients form a syndrome in $\mathbb F_4\oplus\mathbb F_8$. Four unaffected pairs realize every word of $C$: group products by their smaller index $i$. Terms with $i=0,1$ have binary degree at most two. For $i=2,3,4,5$, use one pair with $b=t^{2^i}$ and put the entire group in its other slope. [Sign solver](../experiments/cnf_palette_six_field_syndromes.py)

Let $a$ be the syndrome of the phase and the fixed products $P_iQ_i/t$. Modulo $C$, all adjustable contributions are linear in the coefficients of the maps $b_i,c_i$, since $b_i c_i/t$ belongs to $C$ even on affected pairs. Let $R$ be their binary image. A point error at nonzero label $t$ contributes the column $(t^{-21},t^{-27})$. The 63 columns run through all 21 pairs of nonzero coordinates, each three times, by the orders of the two powers. Any syndrome with just one nonzero coordinate is a sum of two such columns. Consequently the minimum error weight for the affine space $a+R$ is

| Condition on the attainable syndromes | Minimum misses |
|---|---:|
| Contains zero | 0 |
| Excludes zero and contains a point column | 1 |
| Contains neither | 2 |

This table always gives a lower bound. To attain it, recover the data slopes giving the selected syndrome by elimination. Compute their full sign word, including their products, and encode the remaining word of $C$ on unaffected pairs. If that encoding fits, it constructs a witness for the minimum. Four spare pairs guarantee this for every refinement, hence the rule is complete for $r\ge14$. A pure selector phase uses the earlier two-pair construction for every $r\ge2$. A successful physical pullback restores the quadratic background, selector terms and data terms in the original coordinates.

For these witnesses the exact optimum correlation on the essential variables is $2^{d}+(63-2e)2^{d/2}$ at $e$ misses. The rank bound on nonflat candidates applies unchanged because it uses only the polar differences. Even the two-miss score exceeds that bound for $d/2=6r\ge12$. Extra inessential variables multiply the score by their number of assignments. [Rank proof and pure two-label construction](subfield-selector-obstruction.md#six-selectors-have-an-exact-two-label-repair)

All three classes occur. The pure phase $\operatorname{Tr}(t^{21})$ misses two signs. Add $\operatorname{Tr}(t^{12} X_0)$ and the new linear image covers the coefficient at 27 while leaving 21 fixed. The exponents of the extra sign term are $11+2^j$, including 27. The nonzero cubic coefficient then requires one miss. Instead add $\operatorname{Tr}(t^6 X_0)$ and the exponents are $5+2^j$, including 21. This image cancels the obstruction completely. The nonzero coefficient at each indicated orbit varies over its full subfield by the relative trace. Both examples leave a residual covector after changing section.

## Physical verification and the search comparison

Both routes receive the same polynomial and affine background. They pay for the same selector recognition. The search baseline builds the physical sign equations and computes their linear dependencies, filters all targets of the minimum allowed weight at once, then tries mixed slopes in deterministic scrambled order starting at zero. On the named phase-zero control it finds and checks a fit in one attempt. On the two-miss 30- and 42-bit inputs there are 63 eligible pairs of labels. The field route reconstructs the missing coordinates and never scans the mixed slopes.

The verifier takes the returned fit and the original polynomial. At most six binary substitutions eliminate the free-variable components of the physical selector pivots. It rejects a remaining data-only cubic and computes every physical slice sum by quadratic pair elimination. It uses no field chart or sign equations. Regression tests also compare it with exhaustive truth and the earlier direct physical substitution. [Physical verifier](../experiments/cnf_palette_cubic_slice_check.py) · [Replay](../experiments/measure_cnf_palette_hidden_six_field.py)

| Physical input | Wrong signs | End-to-end logical work | Baseline in the 24-million budget |
|---|---:|---:|---|
| 30 bits, named, phase zero | 0 | 2,008,226 | Checked in 2,989,538 |
| 30 bits, dense, phase exponent 11 | 0 | 4,411,493 | Budget at attempt 183 |
| 30 bits, shuffled, phase exponent 21 | 2 | 2,077,592 | Budget at attempt 206 |
| 30 bits, dense, phase exponent 21 | 2 | 4,467,015 | Budget at attempt 182 |
| 42 bits, dense, phase exponent 21 | 2 | 10,158,667 | Budget at attempt 60 |
| 54 bits, dense, phase exponent 21 | 2 | 18,690,787 | — |
| 66 bits, shuffled, refinement exponent 12 | 1 | 7,803,180 | — |
| 66 bits, shuffled, refinement exponent 6 | 0 | 7,804,740 | — |

The dense 54-bit run peaked at 133,503 logical words. The dense 66-bit pure input exhausted the work budget while recovering selectors. On the dense 30-bit exponent-12 refinement, the available unaffected pairs did not accommodate the chosen encoding. Two independent sign dependencies on the physical chart still certified that at least one sign must be missed. The ledger preserves those dependencies and the physical quadratic coefficients for every successful field fit. With a supplied field chart, ten independent data directions were admitted on 174, 390 and 774 bits. These named-input measurements include all 64 field sign checks and exclude physical chart acquisition.

## Composition and the remaining gap

For a supplied common field selector and disjoint data, the affine syndrome sets compose by set addition: the offsets add and the linear images span their sum. Four unaffected pairs reserved at the root suffice to turn the final syndrome decision into the optimum score. There are at most 2,451 affine subspaces of the five-dimensional binary syndrome space, independently of the number of factors. A score summary also needs the total data dimension. Recovering a physical witness additionally needs the input or the stored changes of basis and slope choices. The ledger varies tree depth at fixed selector width and factor count. For 255 leaves there are 254 joins at depth 8 or 254. Leaves of refinement exponent 12 give eight root syndromes and one miss. Mixing exponents 6 and 12 gives all 32 syndromes and zero misses.

The smallest open case in this construction is the one-miss dense 30-bit refinement with two field pairs. Can the slope products on the affected pair and the single spare pair realize a minimum target jointly? A negative answer requires excluding **all** slopes for that target weight. The four-pair encoder declining a word is insufficient. The separate cost bottleneck at 66 dense bits lies earlier, in selector recognition.
