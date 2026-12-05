# How many copies can one marked-cycle inverse distinguish?

**One inverse recovers the marked-cycle layout up to reverse complementation at every odd copy count from 3 through 187,649,984,473,769, for every parent circumference $m\ge2$ and every self-reverse-complement separator.** The input is the signed band and one exact child quartic. The copy count and separator can both be withheld.

A later certificate extends the range to 750,599,937,895,081 by treating every root through circumference 24 under arbitrary odd inflation. [Inflated parent theorem and certificates](cubic-odd-inflation-fibers.md)

Three results give the original range. A finite check covers unbounded width at $m\le22$. The parent band also determines one orbit at every odd prime $m$. For any $m$, a bound on a single polynomial covers every separator order when $4(4^m)^2\ge q(9q+1)$. In the degenerate one-pair parent, the mirrored differences already fix every child bit. Whether unrestricted SAT admits a polynomial-time scheme remains open. [Input, forced repetition and decoder](cubic-odd-copy-quartic.md)

## Reading the effect of a separator

Write $q=2k+1$, $D=4^m$ and $\Phi(X)=1+\cdots+X^{q-1}$. On one parent band, twice the observed child quartic is
$$
2J=C+S(D)h+2\Phi(D)(t_2+ku),\qquad u=p_2+b_2,\quad 0\le h<D/16 .
$$
Here $h$ is the carry that determines the two parent codes given the band. The offset $C$ is common to every parent on that band for the given separator. [Quartic identity and parent codes](cubic-odd-copy-quartic.md#how-one-computation-generates-the-scalar-equation)

Put $e_0=0$ at the mark and $e_i=2\sigma_i-1$ on the $2k$ separator positions. Then $e_{q-i}=-e_i$. Set $E(X)=\sum_i e_i X^i$, $\delta=X-1$ and $U_d=1+\cdots+X^{d-1}$. The two terms in the carry multiplier are
$$
\beta=-18\sum_{1\le i<j<q}e_i e_j U_{j-i}U_{q-j+i},
\qquad S=\delta\beta+6E/\delta .
$$

To compute $\beta$, keep only the two first-order changes that depend on the unknown parent code. Use companion matrices $L(v)=\left(\begin{smallmatrix}v&-X\\1&0\end{smallmatrix}\right)$, with $v=1+X$ at the seam and $v=1+X+3e_i z$ at position $i$. They have determinant $X$ and mixed trace $v_i v_j-2X$, and reproduce the doubled initial trace for these changes. Their perturbation is $3e_i z$ in the upper left entry. In a product of length $q$, selecting positions $i,j$ contributes $18e_i e_j U_{j-i}U_{q-j+i}$ to the quadratic coefficient of the doubled trace, since $(L(1+X)^{d-1})_{11}=U_d$. The parent product varies as $-z^2$ in this specialization, giving the displayed sign.

For the other term, increasing the lower diagonal parameter by four adds $6X$ times the coefficient of $AB$ in the constant separator word. Write each letter $i$ as $I+\delta P_i$. The constant trace identities give $P_i^2=P_i$ and $P_iP_jP_i=P_i$ for the two letters. Group terms by their first and last selected positions. The coefficient of $AB$ is $\sum_{i<j}(\sigma_j-\sigma_i)X^{j-i-1}$, since reducing $BA$ contributes $-AB$. Multiplication by $X\delta$ telescopes the powers to $\sum_i\sigma_i(X^i-X^{q-i})=E(X)$. These expressions are integral polynomials because $E(1)=0$.

Write $c_d=\sum_{i\bmod q}e_i e_{i+d}$ and $R(X)=\sum_{d=1}^{q-1}c_d X^d$. Expanding the geometric sums and using $\sum_{i<j}e_i e_j=-k$ gives the exact identity
$$
\delta S=18[k(X^q+1)+R(X)]+6E(X).
$$
The implementation evaluates both directed distances of each sign pair with running prefix sums in one pass. One four-trace evaluation supplies the offset. The independent three-probe calculation remains a regression check. [Implementation](../experiments/cnf_cubic_balanced_repetitions.py) · [Identity and period tests](../solver/test_cnf_cubic_balanced_repetitions.py)

## A period bound uniform in every separator order

Modulo $X^q-1$, circular correlation gives $R+2k=E(X)E(X^{-1})=-E(X)^2$. Cancel $X-1$ as a polynomial factor of $X^q-1$. With $A=E/(X-1)$ and $V=\sum_{\sigma_i=1} X^i$, this gives
$$
S\equiv 6A(1-3E)\equiv-12G\pmod{\Phi},\qquad G=A(1+3V).
$$
The second equality uses $E=2V-\Phi+1$.

Every nontrivial $q$th root of unity $\zeta$ contributes a **nonzero** factor to the norm of $G$. A common monic factor of $E$ and $\Phi$ over the rationals would remain a positive-degree common factor modulo two. There $E=\Phi-1$, which rules this out. Also $E(\zeta^{-1})=-E(\zeta)$, so $E(\zeta)$ is purely imaginary and $1-3E(\zeta)$ is nonzero. Let $N$ be the absolute determinant of multiplication by $G$ on $\mathbb Z[X]/\Phi$. Its value is the product of $|G(\zeta)|$ over these $q-1$ roots. Orthogonality of the roots of unity and $E(1)=0$ give $\sum|E(\zeta)|^2=q(q-1)$. Also $|1-3E(\zeta)|^2=1+9|E(\zeta)|^2$ and $\prod|1-\zeta|=q$. Two applications of the arithmetic–geometric mean inequality give
$$
1\le N\le B^{q-1}/q,\qquad B=\tfrac12\sqrt{q(9q+1)}.
$$
This uses all the roots, including at composite widths. As an independent arithmetic check, the driver formed the integer multiplication matrix of $G$ for all 254 separator orders through width 15. Fraction-free elimination verified its nonzero determinant, the squared norm bound and the required divisibility at $D=16$. The adjugate of the integer multiplication matrix supplies a polynomial multiplying $G$ to $\pm N$ modulo $\Phi$. Therefore $\gcd(\Phi(D),G(D))$ divides $N$. The integer $\Phi(D)$ is odd, so $\gcd(12,\Phi(D))\le3$. The period $P$ of the carry congruence satisfies
$$
P=\frac{\Phi(D)}{\gcd(\Phi(D),S(D))}\ \ge\ \frac{q}{3}\left(\frac{D}{B}\right)^{q-1}.
$$
If $D\ge B$, the right hand side is at least $qD/(3B)\ge D/6$, since $B\le2q$. This exceeds the entire carry range. If $D<B$, there are at most $D/16<q/8$ carries even before the congruence. Thus the original exact list decoder needs only **linearly many candidate checks** for every odd width. Outside the proven singleton ranges its full checks still return every compatible orbit.

## How a finite parent check covers infinitely many widths

For two distinct parent orbits on one band, let $a=\Delta h>0$, $t=\Delta t_2$ and $v=\Delta u$, orienting the pair by carry. Equal carries would give the same unordered parent codes. Since $|c_d|\le 2k-1$ and $|e_d|=1$ off the seam, the exact identity above gives
$$
\left|\frac{S(D)}{\Phi(D)}-18k\right|
\le \frac{36k}{D^q-1}+\frac{36k-12}{D-1}
<\frac{36k}{D-1}.
$$
Here $\Phi(D)>3k$. Equality of the physical child quartics therefore requires **both**
$$
(D-1)|t+k(v+9a)|\le18ka,\qquad t+k(v-9a)\equiv0\pmod D .
$$
The second test follows from $S(D)/2\equiv-9k\pmod D$ and $\Phi(D)\equiv1\pmod D$. The two linear inequalities give an interval of integer half-widths $k\ge1$. Intersecting with the residue class handles an unbounded interval as well. If it is empty, the parent pair separates for every order and every width. For example, when $t=0$ and $v+9a\ne0$, its absolute value is at least nine because every clean quartic contains four factors of three. Since $a<D/16$, the inequality already excludes the pair at every width.

The exhaustive check partitioned the parent words by their mirrored differences. For each undetermined equal pair or center bit, reverse complementation flips the bit. Fixing the first free class to zero picks exactly one representative. The census covered all **2,098,174 orbits** of 4,194,302 labeled parent words at circumferences 2 through 22. It found 3,475 competing pairs sharing a band. The interval was empty for 3,473. The other two gave $a=35{,}398{,}080$, $t=-99{,}066{,}240$, $v=-318{,}427{,}200$ and the single possibility $k=637$ ($q=1{,}275$). The residue test excludes that possibility for both. Exact replay at 1,275 copies used a different seeded separator for each pair. The two child measurements within each pair had identical bands and quartic differences with residue 6,442,475,136 modulo $4^{18}$. The decoder recovered each 22,950-pair child with the description withheld.

The certificate processed 177,145 groups of mirrored differences, retaining at most 1,024 parent orbits at a time. Constructing their bands and trace signatures cost 888,618,680 charged steps. These offline counts exclude word generation, grouping and the interval arithmetic. The live decoder uses the proven cutoff and a size inequality without storing the census. An independent enumeration using literal directed pairs reproduced the ambiguity counts on every one of the 131,326 parent orbits through circumference 18. [All counts and surviving intervals](../experiments/results/cnf-cubic-balanced-repetitions/parent-widths.json) · [Reproduction driver and exact determinant checks](../experiments/measure_cnf_cubic_quartic_width_obstructions.py)

At every odd prime parent circumference the parent band already determines one orbit, by the cyclotomic square argument. A template's recovered band forces exactly this parent and its separator, so all widths are unique at every such prime. The first composite circumference outside the finite certificate is $m=24$. The largest odd $q$ satisfying $q(9q+1)\le4(4^{24})^2$ is **187,649,984,473,769**. For larger parents the period bound only improves. This number is a lower bound on coverage. It would take distinct valid words with identical child measurements to establish ambiguity at a larger width. [Prime-parent theorem](cubic-pair-mark-decoding.md#exact-ambiguity-of-the-diagonal)

## An unbounded family of primitive ambiguities separates after repetition

Start from the two 12-pair parents with identical full marked profiles, and inflate each by the same positive odd factor $2j+1$. The formal identity for the parents survives every inflation and the map preserves their distinct orbits. [Construction and proof of equal parent measurements](cubic-pair-mark-decoding.md#the-first-collision-and-its-infinite-extension)

For these parents $t=0$ and $v=0$ at **every** inflation. Set $X=4^j$. A run of $j$ identical clean letters has diagonal entries $X,1$ and its sole off-diagonal entry is $(X-1)\tau$. An inner run of $2j+1$ copies has the same form with $4X^2$ in place of $X$. There are eleven inner blocks and two end blocks. Consequently each prefixed trace coefficient used in $t$ or $v$ is a polynomial of degree at most 24 in $X$. Exact matrix multiplication verified both differences vanish at the 25 distinct radices for $j=0,\ldots,24$. Since the two parent orbits have the same band and distinct codes up to reversal, $a\ne0$. The preceding inequality separates their children for every inflation, every odd copy count, and every self-reverse-complement order. This pairwise result applies even in the region still open for arbitrary parents.
