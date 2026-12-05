# How much precision identifies a sparse marked-cycle root?

**One comparison rule separates two primitive root orbits as both their size and their spacing grow.** Write $n\ge3$ for the number of suffix ones, $k\ge2$ for their spacing, $h=2n+1$, $m=kh$ and $q=4^k$. For every infinite fivefold separator path over root $A$ and every path over root $B$, their limiting quartic densities satisfy

$$
\tfrac12(n-1)q^{-n}<Y_B-Y_A<\tfrac52(n-1)q^{-n}.
$$

Recognition and root selection from the signed root band and a sufficiently precise density observation take $O(m)$ arithmetic operations. A separate certificate orders **all four roots on 172 families** at every spacing $k\ge2$. On sixteen of those families exact binary rounding takes $4k+O(1)$ fractional bits, while discrimination in the presence of adversarial absolute error requires $6k+O(1)$ bits of accuracy. The partition depends on what the instrument reports.

The observed quantity is the limit of $5^{-d}[t^4]\log T_d$ for a marked cycle at fivefold depth $d$. It describes a fourth-order measurement on a family of compiled SAT profiles. Acquiring a physical signed graph, reconstructing its band, and generating a certified limit observation have separate costs. These theorems leave the coverage of unrestricted CNF open. [Definitions, convergence and product bound](cubic-fivefold-eventual-order.md)

## Two primitive roots on the entire band

At coarse positions $1,\ldots,2n$ let $A=0^{n-1}1^n0$ and let $B=1\,0^n1^{n-1}$, its reverse complement. Expand a coarse word by putting each one at $k$ times its position, leaving zeros at all other unmarked sites. The mark is at zero. Both expanded words begin and end in zero and give distinct canonical orbits. On the coarse circle the reverse complement preserves the band and the weight $n$.

At lag one the expanded directed crossing count is $n$. The inverse can read this count and compute $k=m/(2n+1)$, rejecting a nonintegral value or a spacing below two. At lags outside the subgroup of multiples of $k$, the skew is zero and the crossing count is $n$. At lag $kj$ inside the subgroup they are

$$
s_{kj}=\mathbf1_{2\le j\le n+1}-\mathbf1_{n\le j\le 2n-1},\qquad
c_{kj}=\min(j,h-j)-\mathbf1_{2\le j\le n+1}\quad(1\le j<h).
$$

Indeed $A$ has an interval of $n$ ones. A cyclic shift by $j$ moves $\min(j,h-j)$ of them out of that interval, and the term subtracted is the one landing on the mark. Checking every lag certifies the band, including its endpoint conditions and sign. The [subgroup inverse](cubic-fivefold-eventual-order.md#how-the-band-reveals-the-sparse-support) forces every sparse orientation into the same subgroup. The coarse skew fixes the letters on $n-2$ mirrored pairs. The two remaining pairs each have equal letters, and exactly one must be 11 to attain weight $n$. This proves completeness of the two answers without searching for placements.

Neither expanded root admits an earlier balanced fivefold factorization. Such a factorization would place ones at multiples $j m/5$ for $j=1,4$ or $j=2,3$. Both lie in the subgroup, so $5\mid h$. On the coarse circle, the five identical interiors between separators would contribute at least five changes if the interior contained both letters. Completing the marked site with zero gives only two changes for $A$ and four for $B$. A constant interior would give two or $h-3$ ones, both different from $n$ here. Reverse complementation preserves liftability. At the excluded size $n=2$, the two coarse words are themselves the two separator patterns.

## The exact difference of the two density centers

Use the [triangular pair matrices](cubic-fivefold-root-order.md#bounding-the-effect-of-the-separator-order) $U,V$, and let $X=U^k$, $Z=U^{k-1}V$. Each has determinant $q$. Write $H(T)=[t^4]\log T$. For a suffix product $F$ the common center of its limit enclosure is
$L=(H(\operatorname{tr}UF)+H(\operatorname{tr}VF))/2$. Set $c=q^{2n+1}+1$. Direct trace identities give

$$
L_B-L_A=
\frac{27q(q-4)}{16(q-1)c}
\left((n-1)q^n-nq^{n-1}+1-
\frac{(q^n-1)(q^{n-1}-1)}{c}\right).
$$

Here is a derivation uniform in $n$. A clean completion makes each coarse letter $X$ or $Z$, up to cyclic rotation in the trace. Put $T_{r,s}=\operatorname{tr}(X^rZ^s)$, $x=\operatorname{tr}X$, $y=\operatorname{tr}Z$. Let $f_0=0$, $f_1=1$ and $f_{j+1}(x)=xf_j(x)-qf_{j-1}(x)$. Expanding both powers by Cayley–Hamilton gives

$$
\operatorname{tr}(XZ X^r Z^s)-T_{r+1,s+1}
=K f_r(x)f_s(y),\qquad
K=\operatorname{tr}(XZXZ)-\operatorname{tr}(X^2Z^2).
$$

The four completions have traces $T_{n+1,n}$ and $T_{n,n+1}+K f_{n-1}(x)f_n(y)$ for $A$, and $T_{n+1,n}+K f_n(x)f_{n-1}(y)$ and $T_{n,n+1}$ for $B$. At $t=0$ both matrices are $\operatorname{diag}(q,1)$. Their entries give $x=q+1$, $y=x+v t^2$ with $v=3(q/4-1)$, and $K=\kappa\,t^2+O(t^4)$ with $\kappa=9q(q-1)^2/4$. The last identity follows from $K=\operatorname{tr}([X,Z]^2)/2$.

For clarity, $[t^2]\bigl(T_{n+1,n}-T_{n,n+1}\bigr)=-v(q^{2n+1}-1)/(q-1)$. To see this, write $T_{r,s}$ as the sum of products of corresponding eigenvalue powers plus $\gamma f_r(x)f_s(y)$, where $\gamma=\operatorname{tr}(XZ)-\lambda_X\lambda_Z-\mu_X\mu_Z$. This identity follows by spectral interpolation of each two-by-two matrix near $t=0$. The coefficient of $t^2$ in the $\gamma$ term agrees under interchange of $r,s$ since $\gamma(0)=0$. The two eigenvalues of $Z$ have quadratic corrections $qv/(q-1)$ and $-v/(q-1)$.

In the difference of the two log sums, the constant terms of $f_n f_{n-1}/T$ agree. The terms in $K^2$ and the quartic coefficient of $K$ therefore cancel. Only the difference of the quadratic terms of those ratios is needed. With $A_j=(q^j-1)/(q-1)$ one has
$f_j(q+1)=A_j$ and
$f'_j(q+1)/A_j=j(q^j+1)/((q-1)(q^j-1))-(q+1)/(q-1)^2$.
These follow by differentiating the difference of eigenvalue powers divided by the eigenvalue gap. Substitution gives

$$
L_B-L_A=\frac{\kappa\,v A_n A_{n-1}}{(q-1)c}
\left(\frac{n-1}{q^{n-1}-1}-\frac{n}{q^n-1}-\frac1c\right),
$$

which simplifies to the displayed formula. Thirty-five literal matrix-product comparisons independently check its implementation. [Measurement generator](../experiments/measure_cnf_cubic_dilated_limits.py)

### How close two physical limits can be

Let $u=(n-1)q^{-n}$. The formula gives $u<L_B-L_A<2u$ for $q\ge16$. For the lower bound the bracket exceeds $(n-1)q^n(1-2/q)$, since the fraction being subtracted is below one. Use $q(q-4)/(q-1)\ge3q/4$ and $c\le17q^{2n+1}/16$. For the upper bound use $q(q-4)/(q-1)<q$ and a bracket below $(n-1)q^n+1$.

The root product bound places every limit within $20R^4/4^{m-1}$ of its own center. The $2n+1$ triangular runs allow $R=5(2n+1)$ because the normalized product differs from its diagonal on the disk of radius $1/R$ by at most $(1+1/R)^{2n+1}-1<1/4$. This radius error is less than $u/4$ when $320(5(2n+1))^4<(n-1)q^{n+1}$. The inequality holds at $(n,q)=(7,16)$ and $(3,256)$ and persists under an increase of either parameter. In particular increasing $n$ multiplies the left side by at most $(9/7)^4$, and the right side by at least 16. For the eight remaining cases $3\le n\le6$, $q\in\{16,64\}$, exact positive matrix majorants give $R=4$ or $8$ and verify the same error bound. This proves the claimed two-sided physical gap **without prefix refinement**. [Eight rational certificates](../experiments/results/cnf-cubic-dilated-limits/build.json)

A bounded-error observation needs accuracy on the scale $u$. An error below $u/4$ suffices by midpoint comparison. An adversary allowed error $5u/4$ can return the midpoint of two physically achievable limits. This gives $2nk-\log_2(n-1)+O(1)$ bits of absolute precision in this observation model. The finite-depth measurement also has a certified tail. Its additional center offset has magnitude at most $12(2m)^4/5^d$ by the earlier coefficient bound. Thus $5^d>48(2m)^4/u$ suffices for the limiting midpoint test on an exact normalized finite measurement. This is a linear upper bound in $m$ on the sufficient depth. At $n=3,k=2$ the literal ordering is the opposite at depths one and two, and agrees with the limit at depth three.

## Four roots and exact binary rounding

For each coarse circumference $h=21,24$, the verifier enumerates reverse-complement band orbits, expands both orientations at each common weight, and keeps groups of at least four whose support generates the coarse circle. Every retained fiber has exactly four members. Under spacing $k\ge2$ the subgroup inverse gives exactly those four roots. Both coarse circumferences exclude a previous fivefold lift by the required separator positions. The census is exhaustive at these two coarse sizes for this definition of a dilated fiber. The enumeration over all coarse words is exponential in $h$.

For one fixed coarse word of weight $a$, define $S=\sum_{C=U,V}(2c[t^4]T_C-([t^2]T_C)^2)$ with $c=q^h+1$. Then $L=S/(4c^2)$. Between successive ones a gap of $j$ contributes the triangular upper run with diagonal $(q^j/4,1)$ and upper entry $(q^j/4-1)t$. The gaps, including the final one, sum to $h$. Thus $S$ is a polynomial of degree at most $2h$ in $v=q/4$, with integer coefficients. With $R=5(2a+1)$ a sufficient adjacent-pair inequality is

$$
(S_B-S_A)q^h/4-160R^4(q^h+1)^2>0.
$$

This polynomial has degree at most $3h$. Evaluating at $v=4,\ldots,4+3h$ gives its Newton forward differences. For every certified comparison the value at four is positive and all differences there are nonnegative. Newton's finite identity proves positivity for **every** integer $v\ge4$, which includes all physical spacings. If $e=2h-\deg(S_B-S_A)<h$, the physical gap is $\Theta(q^{-e})$ because the center difference has that order and the radii are $O(q^{-h})$. Checking adjacent roots suffices to order the entire band. Per fiber with four words, the certificate uses $4(3h+1)$ compact transfer evaluations, three tables of at most $3h+1$ forward differences, and $O(h^2)$ further interpolation operations per word for the precision classification. Its precomputation is independent of the spacing and lift depth.

For a binary measurement the actual bin is $\lfloor2^bY\rfloor$. Expand each center at infinity. Its coefficients through $q^{-(h-1)}$ are dyadic rationals, obtained from the high coefficients of $S$ because $(1+q^{-h})^{-2}=1+O(q^{-h})$. For an adjacent pair let $e$ be the first differing coefficient. Subtract their common polynomial through order $e-1$. The first nonzero remaining coefficient on each side gives the sign of the physical offset, provided its order is below $h$. The verifier finds both signs through order $e+2<h$ in all 516 adjacent comparisons.

* If the signs agree, the least separating precision is $2ek+O(1)$. Finer bins than the gap separate them. At $b=2ek-C$ for a sufficiently large fixed $C$, the shared polynomial lands exactly on a binary boundary for all sufficiently large $k$. Both offsets lie on its same side within one bin.
* If the signs differ, let $j<e$ be the last nonzero order of the common polynomial, using $j=0$ for an identically zero polynomial. At $b=2jk+C$ the common polynomial is a bin boundary, so the two sides separate. For $j>0$, at $b=2jk-C$ the terms before $j$ lie on a boundary and the common nonzero term of order $j$ places both roots in a single bin. This proves the sharp rate $2jk+O(1)$ in this case.

Here $C$ may depend on the coarse words. The boundary arguments use $q=2^{2k}$ and the fixed dyadic denominators of the polynomial coefficients. Taking the maximum adjacent precision suffices because the bins are ordered and nested. Let $E$ be the largest adjacent gap exponent and $J$ the exponent for the least binary precision across the four roots. The corresponding precisions are $2Ek+O(1)$ under worst-case absolute error and $2Jk+O(1)$ under exact binary rounding.

| Coarse pairs | $E$ | $J$ | Four-root bands |
|---:|---:|---:|---:|
| 21 | 2 | 2 | 8 |
| 21 | 4 | 4 | 16 |
| 21 | 5 | 5 | 4 |
| 21 | 6 | 6 | 8 |
| 24 | 2 | 2 | 32 |
| 24 | 3 | 2 | 16 |
| 24 | 3 | 3 | 88 |

For example, at spacing 128 all four roots of a 24-position coarse band give the same 64-bit fractional bin. With the full 3,072-pair band supplied and the generating words withheld, 517 fractional bits distinguish all four physical roots. At 516 bits two entire root enclosures fit the same bin. A 21-position band at that spacing needs exactly 1,533 bits. In each of the fifteen precision trials all four enclosures occupy disjoint bin sets at the reported precision, and one bit lower two entire enclosures occupy a common bin. Each contains at least one attained path limit. [Four-root certificates and exact exponents](../experiments/results/cnf-cubic-dilated-limits/census.json) · [Certificate verifier](../experiments/verify_cnf_cubic_dilated_limits.py)

## Work charged to the two-root decoder

The recognizer reads the entire signed root band. It reconstructs all directed lags and checks the formula without a supplied run length, spacing or root labels. It builds $A$ from one repeated two-letter matrix product using binary powering. The exact gap gives $B$'s center. This takes $O(\log n)$ fixed-size transfer products after $O(m)$ recognition work. The transfers and common denominator use $O(m+\log m)$ bits per integer. The signed band and lag arrays take $O(m\log m)$ bits. A $b$-bit observation also costs $O(m+b+\log m)$ bits for comparisons, with arithmetic bit cost bounded by the cost of the corresponding integer operations. The two candidate indices refer to the explicit formulas above. Expanding either layout takes another $O(m)$ slots and operations. No separator path is enumerated by the decoder.

| Root pairs | Fractional bits | Both candidates, gap formula | Both compact products | Generic inverse and two root intervals | Valid narrow bin, test only $A$ |
|---:|---:|---:|---:|---:|---:|
| 14 | 13 | 955 | 1,378 | 3,187 | 926 |
| 76 | 71 | 3,357 | 4,108 | 14,879 | 3,328 |
| 260 | 254 | 10,388 | 11,389 | 27,344 | 10,359 |
| 1,032 | 1,021 | 38,345 | 39,511 | 73,526 | 38,316 |

All four methods receive the same band and bin. Under the physical-input promise and a bin narrower than the certified gap, ruling out $A$ already identifies $B$. This saves 29 arithmetic steps over returning the enclosure matches on these trials. The two-candidate screen can also return an empty list for an impossible measurement. Membership in an enclosure provides only a necessary condition for arbitrary data. Generating the supplied observations used one independent prefix product per path after building its root, with the entire prefix enclosure inside the reported bin. The archive prices this work separately.

Two independently permuted 216-site signed graphs, one with the background inverted, gave the expected roots. Graph recognition consumed the 46,656 adjacency bit positions and 216 phase bits, tried both backgrounds and traversed the recovered cycle. Computing the physical band cost 39,960 additional metered steps before the 1,505-step density screen. The limiting observation was supplied separately. Raw CNF solving and verification of an original-label satisfying assignment are outside these prices. [Decoder](../experiments/cnf_cubic_dilated_limits.py) · [Costs, precision trials and finite-depth controls](../experiments/results/cnf-cubic-dilated-limits/build.json)

Reproduce from the repository root with

    python3 -m experiments.verify_cnf_cubic_dilated_limits /tmp/dilated-census.json
    python3 -m experiments.measure_cnf_cubic_dilated_limits /tmp/dilated-build.json
    python3 -m unittest solver.test_cnf_cubic_dilated_limits
