# When a selector cubic prevents a perfect alignment

There is a family for which every selector-only cubic perturbation admits a perfectly aligned quadratic fit through five selectors. At six selectors, exactly one quarter of cubic parts still align. **Every instance in the other three quarters has a nearest quadratic missing exactly two of the 63 nonflat slice signs.** Two data-field pairs suffice to construct that optimum at every size in the six-selector family. A linear-algebra certificate also detected the two unavoidable misses after dense coordinate mixing on 30 and 42 physical bits. [Measured inputs, costs and certificates](../experiments/results/cnf-palette-four-selectors/build.json)

## Partition at growing selector width

Use the binary field $S=\mathbb F_{2^s}$ both as the space of $s$ selector bits $t$ and as a named data field. With $r\ge2$ field pairs $x_i,y_i\in S$, let $m=rs$ and consider

$$F(t,x,y)=\operatorname{Tr}_{S/\mathbb F_2}\left(t\sum_{i=1}^{r} x_i y_i\right)+g(t),\qquad \deg_{\mathbb F_2}g\le3.$$

The nonzero data polar differences are nonsingular. The slice upper bound on signed correlation with any quadratic is $B=2^{2m}+(2^s-1)2^m$. To attain it a quadratic must have a unique flat slice. Its label may be taken to be zero since translating the residual error and restoring the difference of translates of the cubic changes the fit by a quadratic. After matching the flat data polar and slope, the remaining data slopes are arbitrary binary-linear maps $b_i(t),c_i(t):S\to S$. At $t\ne0$, summing over $x_i$ forces $y_i=b_i(t)/t$. The sign bit on that slice, up to a selector quadratic, is

$$g(t)+\operatorname{Tr}\left(\sum_i b_i(t)c_i(t)/t\right).$$

The trace term is defined as zero at $t=0$. This formula describes every candidate attaining the upper bound. [Flat-slice necessity and rank bound](cubic-selector-pencils.md#why-the-rule-works-at-every-size)

Represent functions on $S$ by their unique polynomial of degree at most $2^s-1$. A binary-valued function has coefficients related by squaring along the orbits of exponents under cyclic binary rotation. For exponents from 1 to $2^s-1$ this is multiplication by two, reducing modulo $2^s-1$ with positive representatives. An orbit of length $h$ contributes $h$ independent binary coefficients. The coefficient on an orbit representative can be any element of $\mathbb F_{2^h}$. Equivalently a trace monomial $\operatorname{Tr}(a t^e)$ can supply any coefficient there by surjectivity of the relative trace onto this subfield. Relative trace is onto since its defining nonzero linearized polynomial has degree smaller than the field size. Each binary-linear map is a linearized polynomial on $S$.

A Boolean polynomial of degree at most $k$ has support only on exponents of binary weight at most $k$. Each coordinate is a sum of powers $t^{2^j}$, and multiplying at most $k$ such terms can only reduce the bit count by carries, including a carry around the cyclic boundary. The dimension in the Boolean monomial basis is $\sum_{j=0}^k {s\choose j}$. The allowed binary-weight orbits contribute exactly that many coefficients, including the constant. Thus every allowed binary polynomial in these orbits occurs, and cubic parts modulo quadratics correspond exactly to the weight-three exponents.

Products of two linearized maps divided by $t$ use only powers

$$ e=2^i+2^j-1,\qquad 0\le i\le j<s,$$

and their cyclic rotations after taking trace. Such an exponent of weight three always contains two cyclically adjacent ones. Conversely any triple containing an adjacent pair rotates to $3+2^j$ for some $j\ge2$. Set $b_1(t)=t^4$ and let $c_1(t)$ be a sum of the needed scalar multiples of $t^{2^j}$. One such product simultaneously supplies every desired coefficient on these orbits, with no terms of higher degree. The free selector quadratic matches all terms of degree at most two.

Consequently perfect alignment is equivalent to the vanishing of every cubic coefficient on a triple **without cyclic neighbors**. For $s\ge5$ there are

$$b_s=\frac{s(s-4)(s-5)}6$$

such independent binary coordinates. To count the triples, distinguish one selected vertex of the cycle and distribute the $s-3$ remaining vertices into three positive gaps. Dividing $s {s-4\choose 2}$ by three removes the distinguished vertex. Exactly a fraction $2^{-b_s}$ of all cubic parts attain the bound. The obstruction already occurs for $g(t)=\operatorname{Tr}(t^{21})$, whose exponent uses positions $0,2,4$. For $s=6$ its orbit has length two and the absolute trace repeats each conjugate three times. For $s\ge7$ the gaps between these three positions have no nontrivial rotational symmetry. In either case the forbidden coefficient is nonzero.

| Selectors | Independent cubic coefficients | Reproducible by mixed slopes | Independent obstructions |
|---:|---:|---:|---:|
| 5 | 10 | 10 | 0 |
| 6 | 20 | 18 | 2 |
| 7 | 35 | 28 | 7 |
| 27 | 2,925 | 648 | 2,277 |

An independent finite check interpolated the forbidden coefficient of each of the twenty ordinary six-bit cubic monomials, then visited all 1,048,576 combinations in Gray order. Each of the four possible coefficient values occurred exactly 262,144 times. This checks the partition without enumerating data slopes. [Replay and per-class counts](../experiments/measure_cnf_palette_four_selectors.py)

This also gives an exact memory requirement for one composition problem. Join blocks by sharing their field selector and taking independent data variables. Their phases add, so the vector of forbidden cubic coefficients adds by XOR. A detachable summary that must decide perfect alignment after any future such join needs **exactly $2^{b_s}$ distinguishable states**, or $b_s$ binary bits. If two unequal vectors share a state, append a cubic phase with one of those two vectors. One resulting sum aligns and the other fails. Conversely retaining the vector suffices. The input field chart is shared by the parties and the original blocks cannot be reread by the joiner. This bound concerns deciding attainment of $B$ under this composition rule. A single uniform test handles all widths when given the reduced field coefficients.

## Six selectors have an exact two-label repair

Fix $s=6$ and use the polynomial basis modulo $X^6+X+1$. The two forbidden cubic exponents are 21 and 42, one orbit. A single missed nonzero label $a$ would add its point indicator. At exponent $27$ the indicator has coefficient $a^{-27}\ne0$ by interpolation on $S^\times$. The exponent 27 has weight four and its orbit $\{27,54,45\}$ never occurs among $2^i+2^j-1$ and their rotations. Neither the source cubic nor a selector quadratic can contribute there. Thus if perfect alignment fails, one missed label is also impossible.

Two labels suffice. The following finite certificate lists the three nonzero forbidden coefficients at exponent 21 in polynomial-basis encoding. For each row set $b_2=t^8+\alpha t^{16}$ and $c_2=u t^8+v t^{16}$.

| Missed labels | Forbidden coefficient | $\alpha$ | $u$ | $v$ |
|---|---:|---:|---:|---:|
| 2, 12 | 1 | 4 | 14 | 55 |
| 1, 11 | 58 | 5 | 59 | 7 |
| 1, 6 | 59 | 17 | 58 | 21 |

To check a row, the coefficient of the two point indicators at $0<e<63$ is $a^{-e}+b^{-e}$. At $e=63$ it is zero by even weight. The coefficient at 27 vanishes. The other weight-four and weight-five orbits have representatives 15, 23 and 31, each of length six. Their coefficients are respectively $u$, $v+\alpha u$ and $\alpha v$. These are exactly the terms of $b_2c_2/t$ before taking trace. Subtracting these trace terms and the two indicators from the source with the specified forbidden coefficient leaves a cubic phase whose forbidden part is zero. The first pair, with $b_1=t^4$, and a selector quadratic handle that remainder. The implementation uses elimination on 64-entry label tables and verifies the returned signs by field multiplication on every label. [Certificate and generator](../experiments/cnf_palette_cubic_six_selector_field.py)

To see this gives the **global** optimum, consider every data quadratic twist, including one without a flat slice. If the least residual polar rank is $2a>0$, then for $a<m/2$ the loss against $B$ is at least $(2^a-1)(2^{m-a}-63)2^m$. Here $m=6r\ge12$ is even, so $2^{m-a}\ge128$. For $a\ge m/2$ the whole score is at most $64\cdot2^{3m/2}\le2^{2m}$. Either bound is strictly below $B-4\cdot2^m$. A rank-zero slice with a nonmatching slope contributes zero, and one with negative sign loses $2\cdot2^{2m}$. Every eligible optimum therefore has a positively matched flat slice. Each wrong nonflat sign costs exactly $2\cdot2^m$. The exact best correlations are $2^{2m}+63\cdot2^m$ on the attainable quarter and $2^{2m}+59\cdot2^m$ on the other three quarters. The minimum Hamming distance is half the difference between $2^{2m+6}$ and this score.

## Physical checks and hidden coordinates

On the 30-bit source with $g=\operatorname{Tr}(t^{21})$, verification of the returned quadratic against the fully expanded physical polynomial yielded signed correlation 17,018,880. The only negative labels were 2 and 12. Acquisition of the named description, solution, field checks and the expanded coefficient check used 918,726 logical operations. Named field checks also passed on 54, 102 and 774 bits. The 54-bit case received an expanded physical check as well.

With the field chart withheld, the six-selector recognizer recovers the data space by the contraction-rank gap. For a selected flat label it then writes each of the 64 required signs as a quadratic in the mixed slopes, with unknown coefficients of the orienting selector quadratic. Treat the mixed-slope monomials as independent unknowns. A dependency giving constant one proves that even this relaxation is inconsistent. Rechecking the same dependencies after each possible single sign change can exclude every one-label repair. The verifier rebuilds each weighted sign quadratic and checks its polar, slope, constant and orthogonality to every selector quadratic. Translating an optimal error to flat label zero preserves its number of bad signs, so this lower bound applies at every flat label.

| Withheld field chart | Checked conclusion | Logical work |
|---|---|---:|
| Shuffled 30-bit negative case | At least two missed labels | 4,606,466 |
| Densely mixed 30-bit negative case | At least two missed labels | 7,672,714 |
| Densely mixed 42-bit negative case | At least two missed labels | 18,714,597 |
| Densely mixed 30-bit attainable control | Linear relaxation is consistent | 7,673,762 |

The subsequent field reconstruction supplies this matching physical fit from fully mixed coefficients through 54 bits. With selector-pair/data terms a third class has one missed sign. Consistency of the linear relaxation alone still requires a constructive witness. The five-selector result above concerns subfield multiplication with selector-only perturbations. Arbitrary full-rank five-selector pencils remain open. [Hidden six-selector construction](hidden-six-selector-field.md) · [Four-selector result under arbitrary coordinate changes](four-hidden-selectors.md)
