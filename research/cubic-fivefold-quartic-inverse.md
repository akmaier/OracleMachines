# Recovering five-copy layouts with balanced palindromic separators

Five copies of any binary parent word, interleaved by either $0110$ or $1001$, can be recovered from **the child's signed band and its own fourth-order scalar at $r=2$**. The parent word, its band, its quartic, the separator and the depth are all withheld. The output is the unique marked layout up to simultaneous reversal and bit complementation. This holds for every parent circumference $m\ge2$, including dense parents, composite circumferences and parents produced by earlier lifts. The empty parent at $m=1$ has a single child orbit by inspection.

This settles the minimum-spacing conjecture. At spacing two the dilute orientation starts and ends with zero, so the two orientations are distinguishable once the layout is recovered. The parent band and child scalar alone suffice there. In a physical five-copy input the child band already supplies the parent band. The 23-position examples that defeat rounding at that spacing are included in the measurements below. [Earlier conjecture and rounding obstruction](cubic-complementary-lags.md)

## Reading the unknown word as an integer

Let the parent have $m-1$ letters, put $D=4^m$, $x=D/4$, $c=D+1$, and $z=\tau^2$. The upper, lower and marked matrices are
$$
U=\begin{pmatrix}4&3\tau\\0&1\end{pmatrix},\qquad
V=U^T,\qquad M=\begin{pmatrix}4&2\tau\\2\tau&1+z\end{pmatrix}.
$$
Write $F$ for the ordered product of parent letters. Its constant diagonal is $(x,1)$, its determinant is $x$, and its linear off-diagonal entries are $f\tau,g\tau$. If $w_i$ is the bit at site $i$, numbered $1$ to $m-1$ from the mark, then
$$
f=3\sum_{i=1}^{m-1}(1-w_i)4^{i-1},\qquad
g=3\sum_{i=1}^{m-1}w_{m-i}4^{i-1}.
$$
Both codes lie in $[0,x-1]$. The radix-four digits of $f$ give every letter. Reverse complementation replaces $F$ by $F^T$ and interchanges $f,g$. It also interchanges the two child separators. We therefore seek the parent that has separator $0110$.

From the child band the existing inverse checks every lag and extracts the parent band. In any realization the four crossings at multiples of $m$ and the total squared sign sum force all unmarked cosets to be constant and the four separator sites to be balanced and symmetric. This excludes a different, nonrepeated layout with the same band. Let $s_i=w_{m-i}-w_i$ be the parent skew and $T_i$ its lower-to-upper crossing counts. They determine
$$
s=f+g=x-1+3\sum_{i=1}^{m-1}s_i4^{i-1},\qquad
t_1=[z]\operatorname{tr}(MF)=1+\sum_{i=1}^{m-1}(9T_i+6+3s_i)4^{m-1-i}.
$$
For the second identity, choose two transitions distance $i$ apart. Two unmarked transitions contribute $9T_{m-i}$. A transition at the mark contributes $6(1-s_i)$. Using $T_{m-i}=T_i+s_i$ gives the stated coefficient. The standalone lower diagonal term of the mark contributes one. [Band recognition and the coset argument](cubic-pair-transition-rows.md#recovering-the-five-copies-without-a-layout-promise)

Let $a_2,d_2$ be the coefficients of $z$ in the diagonal entries of $F$. Put $r=t_1-2s-1=4a_2+d_2$. Taking the coefficient of $z$ in $\det F=x$ gives $fg=a_2+xd_2$, hence $4fg=r+(D-1)d_2$. The band now fixes the least nonnegative residue
$$
y_0=(xr)\bmod (D-1),\qquad fg=y_0+(D-1)h.
$$
Here $0\le h<D/16$, since $fg\le(D/4-1)^2<D(D-1)/16$. It remains to recover this one bounded carry and $f$.

## How the unknown quartics cancel

Write $P=UF$, $Q=VF$, $B=MF$ and $p=\operatorname{tr}P$, $q=\operatorname{tr}Q$, $t=\operatorname{tr}B$. These traces have constant term $c$. Their linear-in-$z$ coefficients are $p_1=r+3g$, $q_1=r+3f$ and $t_1$. All three matrices have determinant $D$. For the positive separator the measured scalar is $J=[z^2]\operatorname{tr}(BPQ^2P)$.

Set $v=pq-x(8-9z)$. The Cayley–Hamilton identity gives $PQP=vP+DQ-DqI$, since $\operatorname{tr}(P\operatorname{adj}Q)=x(8-9z)$. Likewise $\operatorname{tr}(B\operatorname{adj}P)=\operatorname{tr}(B\operatorname{adj}Q)=x(8-2z)$. Substituting these identities into $PQ^2P=qPQP-DP^2$ gives the exact child trace
$$
t\bigl(pqv-Dp^2+D^2\bigr)-x(8-2z)\bigl(qv-Dp+Dq\bigr).
$$
Define $C$ to be the coefficient of $z^2$ in this expression evaluated at $t=c+t_1z$, $p=c+(r+3s)z$, $q=c+rz$. This is computable from the band. With $t_2,p_2,q_2$ denoting the actual quartic coefficients, expansion gives
$$
\begin{aligned}
\Phi&=D^4+D^3+D^2+D+1, & A&=-9(D+1)(2D^2+D+2),\\
L&=2(D+1)s+D^2-3D+5, & K&=3DL/2,\\
J&=\Phi(t_2+2p_2+2q_2)+C-Afg+Kf .
\end{aligned}
$$
In particular the coefficient of $t_2$ is $c^4-3Dc^2+D^2=\Phi$. The derivatives with respect to the two clean quartic coefficients are both $2\Phi$. After fixing $p_1+q_1$, the quadratic polynomial in $f$ has quadratic coefficient $A$ and linear coefficient $K-As$. These three calculations remove all unobserved quartics modulo $\Phi$. [Arithmetic inverse](../experiments/cnf_cubic_quartic_inverse.py) · [Independent transfer tests, including both separators](../solver/test_cnf_cubic_quartic_inverse.py)

## Reading the carry without branching

Let $H=D^3+2D^2+3D+4$. Polynomial division gives $A(D-1)\equiv 9H\pmod\Phi$. Multiply $J-C+Ay_0$ by $2/3$ modulo $\Phi$ and take its centered residue $R$. The divisor three is invertible since $\Phi\equiv2\pmod3$. Then
$$
R\equiv -6Hh+DLf\pmod\Phi .
$$
The congruence is an **integer equality**. For $D\ge16$, $H<4D^3/3$, $h<D/16$, $0<L<2D^2$ and $f<D/4$. Each of $6Hh$ and $DLf$ is nonnegative and strictly smaller than $D^4/2<\Phi/2$. Centering therefore gives their signed difference exactly.

Reducing the equality modulo $D$ gives $R\equiv-24h\pmod D$. In particular $8\mid R$. Since $0\le h<D/8$, the carry and the desired code follow by
$$
h=(-R/8)\,3^{-1}\bmod(D/8),\qquad f=(R+6Hh)/(DL).
$$
The decoder requires exact division, in-range codes and only radix-four digits zero and three. It regenerates the parent band and independently recomputes the full child scalar. This last check rejects, for example, a scalar shifted by $\Phi$, which gives the same decoded digits. Under a genuine measurement promise, just $J\bmod\Phi$ suffices for identification. The exact-input decoder checks all the supplied bits.

Across all parents at fixed $m$, the code $f$ takes exactly $2^{m-1}$ values, one for each possible word in the positive-separator orientation. At depth $d\ge1$ this calculation reads the last parent directly. Repeatedly checking and slicing its letters recovers every earlier level down to the first parent that admits no further split, at a geometric sum in the lengths. A generator may choose to stop at any intermediate parent. Its chosen stopping point needs a specified depth or a maximal-depth convention. For fixed starting circumference $m_0\ge2$ and depth $d$, all $2^{m_0+d-2}$ possible output orbits use this same inverse. Segmentation recovers every separator, and simultaneous reverse complementation pairs the descriptions freely at positive depth. Different outputs require growing storage. The number of inversion rules stays fixed.

## Cost and controls

For $n=5m$ pairs the input has $2n-1$ band entries and one $O(n+\log n)$-bit scalar. Recognition, band reduction, radix decoding, exact validation and output each use $O(n)$ arithmetic or word operations. Integer intermediates have $O(n+\log n)$ bits, with a constant number of transfer coefficients. The existing band checker uses $O(n)$ integer slots. These give polynomial bit costs under ordinary integer arithmetic. After recognition the inverse builds and checks one candidate. Raw graph recognition, measurement acquisition and any downstream SAT solve or model check must be priced separately.

The exhaustive control independently computed the full child's band and packed run trace for **16,382** positive-separator representatives at every parent circumference from 2 through 14. They cover both separator choices modulo reverse complementation. A separate exact-identity test explicitly used both signs. The scaling controls use the former root-enumeration decoder on the identical outer observations, with the new decoder's arithmetic budget.

| Input | Child pairs | Observation steps from word | New decoder | Previous decoder at that cap |
|---|---:|---:|---:|---|
| Two difficult 23-site pairs, spacing two, either separator (8 cases) | 230 | 7,622 each | 13,108 each | All exhausted the cap |
| Dense mirrored 128-pair parent | 640 | 21,052 | 35,462 | Exhausted |
| Dense mirrored 2,048-pair parent | 10,240 | 332,452 | 556,938 | Exhausted |
| Fixed 12-pair root, depth two | 300 | 9,432 | 16,702 | 16,146 |
| Same root, depth four | 7,500 | 235,032 | 403,822 | 345,090 |

For the 2,048-pair parent the carry itself occupied 4,084 bits, the cyclotomic modulus 16,385 bits, and the numerator entering the centered reduction 36,882 bits. For the explicit family $W=10^{m-2}$ one has $f=x-4$ and $g=3x/4$, so the carry grows as $3D/64$ and needs linearly many bits as $m$ grows. The modular division still has just one in-range result. The metered step count charges integer arithmetic separately from these operand widths.

With the original minimum-spacing inputs (parent band, parent quartic and child quartic), the sparse decoder recovered the coarse word, the spacing and the separator in **7,826 steps on each of the eight cases**. The previously used inner inverse exhausted the identical cap in all eight. Construction and acquisition cost 4,802 further steps per case. The sparse entry point still checks the supplied parent quartic and uses the carry inverse when the earlier rounding certificate is unavailable. [Sparse decoder](../experiments/cnf_cubic_complementary_lags.py)

The previous decoder is cheaper when a small root can be found and reused over several levels. On two independently shuffled 480-vertex graphs, including an inverted background, direct signed-site layout recovery took 5,428 and 5,422 steps after the graph chart was available. Obtaining the band and scalar from the same signed sites cost 246,048 steps, followed by 3,798 to decode them. The shared graph input had 230,400 adjacency bits plus 480 phase bits. Those are input sizes. The comparison starts after extraction of the shared chart. [Deterministic measurements and controls](../experiments/results/cnf-cubic-quartic-inverse/build.json) · [Reproduction driver](../experiments/measure_cnf_cubic_quartic_inverse.py)

The primitive parents `01001110000` and `01111011100` have identical full marked profiles, including the same quartic 24,191,055. Their four balanced children have one common band and four different quartics. A method given only that common parent profile cannot compute which child's observation applies. The all-size result solves inversion on actual balanced children and on parents for which the additional measurement is available. The overlap in the original primitive inputs persists. [Primitive collision and its infinite family](cubic-pair-mark-decoding.md)
