# The exact number of unaffected field pairs

One factorization rule realizes every attainable clean sign word on $K=\mathbb F_{2^s}$ for $s\ge4$. In this representation the worst-case minimum number of field pairs is exactly
$$\left\lfloor (s-1)/2\right\rfloor.$$
Thus a finite construction suffices at every selector width, while the length of the constructed witness must grow. At width six the sharp upper bound is two pairs. The earlier sufficient bound was four. [Factorization code](../experiments/cnf_palette_field_products.py) · [Width sweep, witnesses and checks](../experiments/results/cnf-palette-three-term-field/build.json)

An unaffected pair contributes the sign $\operatorname{Tr}(b(t)c(t)/t)$ on nonzero field labels, with $b,c$ arbitrary binary-linear field maps. Its contribution at zero is zero. A selector polynomial of binary degree at most two is free. We call the sum of any number of pair contributions and one such polynomial a clean word. The input to the factorizer is its truth table and verified field arithmetic. A word outside this space receives a failed membership check.

## Reading a quadratic form from the word

Expand each slope as $\sum_{i=0}^{s-1}b_i t^{2^i}$ and write $E_i=2^i$. Product exponents are $E_i+E_j-1$. Any term with smaller index zero or one has binary degree at most two. The remaining terms have three forms.

- For $2\le i<j<s-1$, the binary exponent has a cyclic run of $i$ consecutive ones and an isolated one at $j$, separated by at least one zero on either side. Its rotations determine $i$ and $j$ and its orbit has length $s$.
- For $2\le i<s-1$, the diagonal exponent $2E_i-1$ is a run of $i+1$ ones with full orbit length. Doubling $E_i+E_{s-1}-1$ modulo $2^s-1$ gives $2E_i-1$. Its coefficient therefore enters the diagonal squared.
- Two copies of the top exponent give $2^s-1$. Its trace monomial is a single parity bit multiplying the indicator of the nonzero labels.

A binary trace word has conjugate coefficients on Frobenius rotations. The full-length orbits above are disjoint from each other and from the free selector terms. Write $n=s-3$ for the number of core indices $i=2,\ldots,s-2$. One field coefficient $H_{ij}$ at each off-diagonal exponent, one $A_i$ at each diagonal, and one top bit $\sigma$ specify the word modulo selector quadratics, provided it belongs to the code. The resulting quadratic form on $K^n$ is
$$Q(x)=\sum_{i<j}H_{ij}x_i x_j+\sum_i A_i x_i^2.$$
Field Fourier interpolation recovers these coefficients from the truth table after removing its value at zero. In characteristic two the odd group order equals one in the field. Thus the coefficient at $e$ is simply $\sum_{t\ne0} f(t)t^{-e}$. After constructing the slopes, the compiler checks the complete residual by a binary Möbius transform. This last step detects any unsupported orbit.

## Minimality and construction

Let $H$ be the alternating matrix with the displayed off-diagonal entries and let $\operatorname{rank}_K H=2h$. For $r$ pairs put $q(z)=\sum_{a=1}^r z_{2a-1}z_{2a}$ on $W=K^{2r}$ and let $\langle\, ,\,\rangle$ be its polar form. Collect the two coefficients of each slope pair at core index $i$ into a column $v_i$ of a map $V:K^n\to W$. Call the top column $w$. The exponent calculation gives
$$H_{ij}=\langle v_i,v_j\rangle,\qquad A_i=q(v_i)+\langle v_i,w\rangle^2,\qquad \sigma=\operatorname{Tr}(q(w)).$$
In particular $r\ge h$. Alternating Gaussian elimination constructs $h$ pairs for the polar alone. For a nonzero pivot $H_{ab}$ subtract the alternating product of the two rows $H_{b,*}/H_{ab}$ and $H_{a,*}$, lowering the rank by two. The resulting $V$ is surjective and its kernel is the radical of $H$.

Set $L_i=\sqrt{A_i+q(v_i)}$ and extend $L$ linearly. Then $Q(x)=q(Vx)+L(x)^2$. If $L$ vanishes on the radical, there is a unique $w$ with $L(x)=\langle Vx,w\rangle$ for all $x$. Elimination finds it on the pivot axes. Its trace parity decides whether those $h$ pairs suffice. If $L$ is nonzero on the radical, the pivot equations still have a solution, leaving a nonzero residual linear form $R$.

The test is intrinsic even when a different minimal polar factorization is allowed. Indeed every $h$-pair realization of $H$ must be surjective with the same kernel. On that radical $Q=L^2$, which vanishes for every $h$-pair realization of the full word. When $Q$ vanishes there it descends to the quotient. For $\chi(a)=(-1)^{\operatorname{Tr}(a)}$, translation by $w$ and $\operatorname{Tr}(a^2)=\operatorname{Tr}(a)$ give
$$\sum_{\bar x\in K^n/\mathrm{rad}(H)}\chi(Q(\bar x))=(-1)^{\operatorname{Tr}(q(w))}|K|^h.$$
Here $\sum_{z\in K^{2h}}\chi(q(z))=|K|^h$ by summing each partner variable first. Consequently the sign of the quotient sum forces the top bit in every minimal polar realization.

When either test fails, **one additional pair is sufficient**. Keep the $h$ chosen pivot pairs. Take an extra left slope $t^{2^{s-1}}$ and right slope $\sum_i R_i t^{2^i}+\alpha t^{2^{s-1}}$. This adds the required squares to all diagonal terms and the freely chosen bit $\operatorname{Tr}(\alpha)$ to the top parity while preserving the polar. The procedure proves that every $(H,A,\sigma)$ occurs and that its minimum is exactly $h$ or $h+1$.

For a worst-case word, place the split form $\sum_{i=1}^{\lfloor n/2\rfloor}x_{2i-1}x_{2i}$ on the core and request $\sigma=1$. The radical vanishes under $Q$ and the quotient character sum is positive, forcing $\lfloor n/2\rfloor+1$ pairs. Switching $\sigma$ to zero gives the neighboring case needing exactly $\lfloor n/2\rfloor$. The replay constructs both witnesses and checks every field label at widths four through ten. Independent tests sum the character directly over the underlying field vectors at widths four, five and six, including degenerate polars.

There are $s n(n+1)/2+1$ independent binary coefficients modulo free selector quadratics. At width six, $n=3$. The $2^{37}$ quotient words split as follows.

| Minimum unaffected pairs | Number of quotient words |
|---:|---:|
| 0 | 1 |
| 1 | 1,074,262,015 |
| 2 | 136,364,691,456 |

For $H=0$ only the all-zero tuple uses zero pairs. The other $2\cdot64^3-1$ choices use one. Every nonzero three-by-three alternating matrix has rank two. For each of the $64^3-1$ such matrices exactly $64^2$ choices for $L$ vanish on its one-dimensional radical, and each fixes one parity. All other choices need two pairs.

## What changes in the six-selector solver

After the affected data slopes have reached the five-bit syndrome lower bound, the remaining sign word is clean. Two unaffected pairs now realize any such remainder. One marked direction with **any of the ten** intrinsic terms therefore has an exact construction with three total pairs. On an arbitrary six-selector field refinement the change of section confines the residuals to at most ten pairs, giving a guarantee at **twelve total pairs**. A supplied 150-bit, ten-direction fixture passed full sign verification. On a densely mixed 42-bit source containing the nine intrinsic exponents other than 20, the compiler recovered a perfect fit and checked its physical correlation in 9,945,641 logical operations. The companion construction uses only two total pairs when the exponent-20 coefficient is nonzero. These claims concern the field family after verifying its scalar multiplication pencil. [Hidden-field reduction](hidden-six-selector-field.md) · [Three-term result with two total pairs](three-term-field-refinements.md)

The elimination uses polynomially many field operations in $s$ after the coefficients are known. With an explicit $2^s$-bit word, direct interpolation uses $O(2^s s^2)$ field operations, and the full residual check uses $O(2^s s)$ Boolean Möbius steps. The logarithm tables are part of the supplied chart for this width analysis. Recognition and reconstruction from physical coefficients were separately timed on the six-selector panel. The sharp pair lower bound concerns this trace-product representation. Its growth is compatible with a single uniform generator and gives no lower bound for unrestricted SAT algorithms.
