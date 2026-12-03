# Four hidden selectors always admit an optimal alignment

Every full-rank four-selector cubic with $2m$ data directions, $m\ge7$, attains signed correlation $B=2^{2m}+15\cdot2^m$ with a quadratic. A single uniform algorithm recovers the hidden coordinates, counts every nearest quadratic and returns any one by index. The earlier separation theorem now applies to each of these cubics and any independent Boolean partner. The objective is the choice of quadratic background for a correction in the four-symbol SAT compiler. [Previous rank and equality proofs](cubic-selector-pencils.md#why-the-rule-works-at-every-size) · [Measured results](../experiments/results/cnf-palette-four-selectors/build.json)

## Why all five sign tests have a simultaneous solution

Let $d=2m$. On the sixteen cosets of a data subspace $U$ the cubic restricts to quadratics. Subtract the polar on the zero coset. The remaining data polars have the form $A_t=\sum_{i=1}^4 t_iD_i$ for four-bit labels $t$. The promise is that each $A_t$, $t\ne0$, is invertible. The alternating third derivative recovers $U$ from the cubic coefficients. Data directions have contraction rank at most eight, while every other contraction has rank at least $d$ on $U$ alone. The recognizer tests at most sixteen quotient representatives per coordinate and verifies the recovered data restriction and fifteen polar differences. Arbitrary affine changes of variables and added quadratic backgrounds preserve this property. [Coordinate recovery](../experiments/cnf_palette_cubic_pencils.py)

Equality in the correlation bound requires a unique flat slice. Choose label zero for it. Matching its polar and slope leaves four free mixed slopes $b_i\in\mathbb F_2^d$. Label $t$ receives slope $b(t)=\sum_i t_i b_i$. Each of its nonflat sign bits is a quadratic in $b(t)$ with polar $A_t^{-1}$. This follows by shifting the data by $A_t^{-1}b(t)$ in its signed sum. All signs can be oriented positively if their table on four bits is quadratic. This is equivalent to orthogonality to the constant and four label coordinates. Indeed each product of a quadratic and an affine label function has degree at most three and sums to zero over the sixteen labels. The quadratic code has dimension eleven and these five tests are independent.

For each affine label weight $f$, let $P_f$ be the corresponding parity of the signs. The blocks of its polar $K_f$ are

$$ (K_f)_{ij}=\sum_{t\ne0} f(t)t_i t_j A_t^{-1}. $$

For a **nonconstant** $f$, choose independent label coordinates $a,b$ such that their span excludes the linear part of $f$. The mixed block for $a,b$ sums $A_t^{-1}$ over exactly two nonzero labels $u,v$ with $a=b=f=1$. The sum equals $A_u^{-1}(A_u+A_v)A_v^{-1}$ and is invertible. Thus $\operatorname{rank}K_f\ge d$ for all thirty nonconstant weights.

For the **constant-one** weight, the diagonal blocks satisfy

$$ \sum_i D_i(K_1)_{ii}=\sum_{t\ne0}A_t A_t^{-1}=I. $$

There are fifteen summands in the last sum. Rank subadditivity implies $4\operatorname{rank}K_1\ge d$, and an alternating matrix has even rank. In particular the previously open possibility of identically odd total sign parity is impossible.

Write $\beta_f$ for the average of $(-1)^{P_f}$ over the $2^{4d}$ slopes. A quadratic of rank $2h$ has absolute bias at most $2^{-h}$ by pair elimination. Expanding the indicator that all five tests pass gives the aligned fraction $(1+\sum_{f\ne0}\beta_f)/32$. The bounds above give

$$ \Pr[\text{all signs align}]\ \ge\ \frac{1-30\,2^{-m}-2^{-\lceil m/4\rceil}}{32}>0 \qquad(m\ge7). $$

This proves attainment for arbitrary full-rank pencils, including noncommuting examples. The earlier strict equality condition then excludes every nonzero quadratic interaction with an independent Boolean partner. Other flat slices have equally many alignments by translating the residual error and restoring the quadratic difference of translates of the source. Hence sixteen times the number of aligned mixed slopes is the exact number of nearest quadratics. [Translation and physical lifting](three-hidden-selectors.md#counting-and-generating-every-nearest-quadratic)

## Indexing all fits without scanning slopes

The compiler constructs the five quadratic equations and the 31 nontrivial sums of them in Gray order. For each sum it chooses a symplectic basis preserving every prefix of the original slope coordinates. While inserting a new direction, eliminate its interactions with settled pairs. If it pairs with a radical vector, use the earliest such vector to clear the later radicals and form the new pair. Each replacement adds an earlier vector to a later one, preserving all prefix spans.

After fixing the high bits, a prefix with $k$ free bits and $p$ completed pairs has signed sum zero if its radical carries a nonzero slope. Otherwise the magnitude is $2^{k-p}$, with the sign determined by its offset and the two linear coefficients on each pair. The descriptor stores the paired positions, the radical mask at each prefix and how a physical bit flip changes the linear coefficients. Summing these 31 signed counts and the trivial $2^k$, then dividing by 32, gives the exact number of completions. A descending bit traversal returns an arbitrary indexed solution. For four selectors the number of quadratic forms is fixed, and acquisition, compilation and individual output have polynomial cost on a cubic coefficient list. [Prefix sums and decoding](../experiments/cnf_palette_cubic_four_selectors.py)

### Independent count formula for field pencils

In the field case, write the four-dimensional label space as $S\subset K=\mathbb F_{2^m}$. In trace-dual data coordinates the nonflat sign from mixed slopes is $\operatorname{Tr}_K(b(t)c(t)/t)$. The two slopes range independently over binary-linear maps $S\to K$. On a $k$-dimensional subspace $H$ such a map has a unique expression $\sum_{i=0}^{k-1}b_i t^{2^i}$ on $H$. Injectivity follows from the root bound for a polynomial of degree at most $2^{k-1}$, and the dimensions agree.

The subspace polynomial $L_H(X)=\prod_{t\in H}(X-t)$ is additive with nonzero constant derivative. Adjoining one independent direction $v$ replaces $L$ by $L^2+L(v)L$, starting from $L=X$. Lagrange interpolation gives $\sum_{t\in H}t^j=0$ for $0\le j<2^k-1$ and $L_H'$ for $j=2^k-1$ by comparing leading coefficients. In the product of the two linearized maps divided by $t$, the maximal exponent $2^k-1$ occurs only when both indices are $k-1$. Consequently sign parity over $H$ is one nondegenerate trace pairing of the two top coefficients, of binary rank $2m$.

The constant-one test and the fifteen indicators of linear hyperplanes therefore have rank $2m$. Each remaining support is the complement of a linear hyperplane $H$ in $S$. Its parity is the sum of the pairings for $S$ and $H$. Their top coefficient functionals are independent, as the power $t^{2^{k-2}}$ for $k=\dim S$ shows. Its rank is $4m$. All character sums are positive for the plain bilinear field pencil. A selector-only phase $g$ of degree three has even total parity. For a genuine cubic, the parity changes over the fifteen hyperplanes are the values of a nonzero linear functional on the fifteen nonzero label weights. Seven signs stay positive and eight change. The two exact total fit counts are therefore

| Selector phase | Number of nearest quadratics |
|---|---:|
| Degree at most two | $(2^{8m}+16\cdot2^{7m}+15\cdot2^{6m})/2$ |
| Nonzero cubic part | $(2^{8m}-2^{6m})/2$ |

These are checks on the physical compiler, which receives no field coordinates. Earlier work studies the second-order nonlinearity of cubic Maiorana–McFarland functions and computes subsets of optimal quadratic approximations. [Kolokotronis and Limniotis](https://eprint.iacr.org/2011/212)

### More counts at the same dimension

Two explicit 24-data-bit donors use multiplication by $1,X,X^2,X^3$ modulo $X^{12}+X^3+1$. The second adds $t_4x_0(y_2+y_5)$ in the named binary coordinates. This rank-one change to the last matrix cannot commute with multiplication by $X$, since its one-dimensional image would have to be invariant. The independent certificate computes all fifteen inverse matrices and the ranks of the 31 resulting bilinear character forms. All biases are positive. Of the 31 ranks, fourteen rise from 24 to 28, fourteen rise from 48 to 52, one rises from 24 to 36 and two stay equal. [Donor certificate and composition measurements](../experiments/measure_cnf_palette_four_selectors.py)

Join $p$ donors on disjoint data variables **sharing** their four selectors. The signed sums at each label multiply, so the character biases multiply. Replacing a plain donor by the modified donor strictly decreases some positive biases and increases none. The fit counts for zero through $p$ replacements are therefore all different at the same $24p+4$ essential bits. A single indexed algorithm covers all these types. With 256 supplied donor labels, a balanced tree and a chain each performed 255 joins, retained 31 nontrivial character ranks per active summary and used 121,183 work units. Peak storage rose from 3,952 to 18,768 logical words as depth rose from eight to 255. This measures assembling verified donor descriptions.

## Measured limits

All three routes have the same 24-million-work and 500,000-word caps. The two single-witness baselines also acquire the physical input, recover the data space and build the five sign equations. They try slopes in numeric order or in a fixed shuffled order with no repetitions. Both check every returned fit in the original coordinates.

| Input | Indexed family, including one checked fit | Numeric scan | Shuffled scan |
|---|---:|---:|---:|
| 18-bit dense physical truth table | 11,246,273 | 9,916,590 | 9,947,292 |
| 28-bit named selector cubic | 5,149,571 | Work cap | 985,660 |
| 28-bit dense noncommuting donor | 7,682,773 | 2,810,573 | 2,804,212 |
| 36-bit dense selector cubic | 14,181,537 | Unmeasured | 5,714,243 |
| 44-bit dense selector cubic | Work cap during physical check | Unmeasured | 11,041,407 |

The first descriptor represented 40,565,381,995,167,744 fits. Checking all 262,144 truth-table entries gave distance 121,920. A shuffled scan often costs less when only one witness is needed. On the named phase $t_2t_3t_4$, every choice confined to the first slope group fails because the cubic remains on $t_1=0$. Singular-difference and data-only-cubic controls declined. A separate sign control passed total parity but failed the $t_1$-weighted test. For a growing number of selectors, a specific family defeats perfect alignment and admits a different finite rule. [Six-selector obstruction and exact repair](subfield-selector-obstruction.md)

Reproduce the full ledger from the repository root.

~~~sh
python3 -m experiments.measure_cnf_palette_four_selectors experiments/results/cnf-palette-four-selectors/build.json
~~~
