# Four-switch roots separate at every fivefold depth

The two ordinary four-switch roots on the same signed band have strictly ordered fourth-order measurements after any positive number of balanced fivefold lifts. Every lift of the second root lies above every lift of the first, even when their separator choices differ at every level. Both the root size and the recursion depth can grow independently. This closes the exceptional depths in the [modular analysis](cubic-fivefold-root-residues.md).

Write the root circumference as $m=6s$, with $s\ge2$, and the lifted circumference as $n=mN$, with $N=5^d$ and $d\ge1$. Given a physical signed band and a fourth-order measurement from this family, one can discard at least

$$
b=2n-2s+\lfloor\log_2N\rfloor-5
$$

low bits and still identify the root. The full scalar distinguishes exactly $2^{d+1}$ layouts on this band. There are two root orbits and the [within-root inverse](cubic-fivefold-quartic-bits.md) recovers each of the $d$ separator signs. Each root has equal first and last suffix letters, so reverse complementation fixes neither. At depth zero the two ordinary roots share even their complete marked profile. These claims concern recovery of the marked SAT-cycle profile. Deciding general SAT and counting assignments from a raw CNF require additional steps.

## Bounding the effect of the separator order

Use $P=\left(\begin{smallmatrix}2&t\\0&1\end{smallmatrix}\right)$, $Q=P^T$, $U=P^2$, $V=Q^2$, $M=QP$. If $F$ is the product of the $m-1$ suffix letters, put $T_C=\operatorname{tr}(CF)$ and $X=\det F=4^{m-1}$. A lifted trace $T$ is the trace of a cyclic product of $N$ blocks $C_i F$. Exactly one prefix is $M$ and $h=(N-1)/2$ each are $U$ and $V$. Each lift inserts a palindrome containing two of each separator between five copies of the previous word. Thus the representation and counts hold by induction for either choice at every level.

For any of these even trace polynomials let $H(T)=[t^4]\log T$. The constant of the lifted trace is $T_0=4^n+1$. Its quadratic coefficient $J_1$ is fixed by the signed band. Hence

$$
H(T)=\frac{J_2(2)}{T_0}-\frac{J_1^2}{2T_0^2}.
$$

On a shared band, a difference in $H$ multiplied by $T_0$ is exactly the difference of the physical quartic observations. [Signed-band quadratic identity](cubic-pair-run-inventory.md#recovering-cyclic-order-from-one-signed-diagonal)

**Product bound.** Write $F=a\left(\begin{smallmatrix}1&u\\v&uv+\rho\end{smallmatrix}\right)$ with $\rho=X/a^2$. Suppose on the complex disk $|t|\le1/R$ that $R\ge4$, $X\ge256$, $|a|\ge3X/4$, $\max(|u|,|v|)\le17/16$ and $\min(|u|,|v|)\le2/3$. For every arrangement of the prescribed blocks,

$$
\left|H(T)-H(T_M)-h\big(H(T_U)+H(T_V)\big)\right|
\le \frac{20NR^4}{X}.
$$

To prove the bound, use $S=\left(\begin{smallmatrix}1&-u\\0&1\end{smallmatrix}\right)$. For one prefix $C$, put $\gamma=C_{21}+C_{22}v$ and $p=C_{11}+C_{12}v+u\gamma$. Then

$$
\frac{S^{-1} C F S}{ap}
=D=\begin{pmatrix}1&\rho q\\r&\rho e\end{pmatrix},
\qquad (q,r,e)=\frac{(C_{12}+uC_{22},\,\gamma,\,C_{22})}{p}.
$$

Here $C_{11}=4$, $|C_{12}|,|C_{21}|\le3/4$ and $|C_{22}|\le17/16$. The hypotheses give $|p|\ge4-(3/4)(17/16+2/3)-(17/16)^2(2/3)=749/384$. Each numerator has modulus at most $3/4+(17/16)^2$, so $|q|,|r|,|e|\le1$. Set $\eta=2/X$. We have $|\rho|\le16/(9X)<\eta\le1/100$.

The induced map of the coordinate $z$ on a vector $(1,z)$ is $(r+\rho e z)/(1+\rho qz)$. On $|z|\le2$ its magnitude is bounded by $(1+2\eta)/(1-2\eta)<2$ and its derivative by $2\eta/(1-2\eta)^2<1/2$. Composing in matrix-product order yields a unique periodic sequence of these coordinates inside the disk. Its entries are analytic in $t$ by uniform convergence of the contraction iterates starting at zero. The corresponding eigenvalue $\Lambda$ of the normalized product is the product of the $N$ first-coordinate factors $1+\rho q_i z_{i+1}$. Summing their analytic logarithms bounds $|\log\Lambda|$ by $3N\eta$.

The other eigenvalue divided by $\Lambda$ is $\prod_i\det D_i/\Lambda^2$, of modulus at most $(2\eta/(1-2\eta)^2)^N\le(3\eta)^N$. Its contribution to the logarithm of the trace has magnitude at most $4N\eta$. The individual normalized traces are $1+\rho e_i$, whose logarithms together cost at most $2N\eta$. The factors $ap_i$ cancel in the ratio of the product trace to the product of individual traces. We have therefore constructed an analytic log of this ratio with modulus at most $9N\eta\le20N/X$. Cauchy's coefficient bound on the disk gives the asserted fourth-order error.

**Why five runs suffice at $R=4$.** Each triangular run of length $j$, normalized by $4^j$, has diagonal $(1,4^{-j})$ and a single off-diagonal entry $(1-4^{-j})t$. For five alternating runs starting upper, count the possible off-diagonal transitions of a path. With $r=1/4$ they give

$$
|a/X-1|\le3r^2+r^4,\qquad
|F_{12}|/X\le3r+4r^3+r^5,\qquad
|F_{21}|/X\le2r+r^3 .
$$

For example, there are three admissible ordered upper-lower transition pairs and one upper-lower-upper-lower quadruple. The two off-diagonal bounds count odd-length alternating selections starting in their respective rows. Pad shorter sequences by identity runs and use transposition in reversed order for a sequence starting lower. The resulting bounds are $|a|/X\ge207/256$, $\max(|u|,|v|)\le833/828$ and $\min(|u|,|v|)\le44/69$. They satisfy the product lemma.

For more runs, the implementation doubles $R$ until the integer majorant at $t=1/R$ certifies the same disk hypotheses. All coefficients of $F$ are nonnegative, so $2X-a(1/R)$ is a lower bound for $|a(t)|$. The off-diagonal entries at $1/R$ bound their moduli on the disk. This terminates for $k$ runs. Each normalized factor differs from its diagonal by at most $1/R$ in maximum row-sum norm, giving a total difference at most $(1+1/R)^k-1<1/4$ once $R\ge5k$. The resulting interval can be too wide to decide the order. [Integer interval calculation](../experiments/cnf_cubic_fivefold_order.py)

## The gap between the two roots

The [four-switch classification](cubic-pair-profile-fibers.md) gives exactly the two roots

$$
A=U^{s-1}VU^sV^{2s-1}U^{2s},\qquad
B=U^{s-1}V^{2s}UV^{2s-1}U^s .
$$

Their marked traces agree before lifting. For $z=4^s$, let $\Delta\sigma$ denote the value of $H(T_U)+H(T_V)$ for $B$ minus that for $A$. Exact multiplication gives

$$
\Delta\sigma=
\frac{9z(z-4)(z-2)(z-1)^2(z+1)(z+2)(z^2-z+1)(z^2+z+1)}
{16(z^6+1)^2}.
$$

The verifier evaluates $2c[t^4]T_C-([t^2]T_C)^2$ from individual letters, where $c=z^6+1$ is the common constant. The run-power identity makes each matrix entry polynomial in $z$ of degree at most six, by summing the exponents in the five run lengths. Hence the numerator identity after clearing $2c^2$ has degree at most twelve. Equality at the thirteen distinct points $4^2,\ldots,4^{14}$ proves it identically. The same check gives zero marked-score difference.

For $z\ge16$, use $z-4\ge3z/4$, $z-2\ge7z/8$, $z-1\ge15z/16$ and $z^6+1\le(17/16)z^6$. The last two quadratic factors multiply to $z^4+z^2+1$. These inequalities give $\Delta\sigma\ge42525/(147968z)>1/(4z)$. Since $h\ge2N/5$, the centers of the two product intervals differ by more than $N/(10z)$. The sum of their two error radii is $40N4^4/X=40960N/z^6$. Already at $z=16$, $40960/z^5<1/20$. Thus the lower endpoint for $B$ exceeds the upper endpoint for $A$, and every pair of paths satisfies

$$
J_2(B)-J_2(A)>\frac{(4^n+1)N}{20z}.
$$

A bin determined by the high bits above position $b$ has width $2^b\le4^nN/(32z)$, strictly smaller than the gap between the two certified intervals. It can meet at most one interval. With a physical input it meets exactly one. The earlier impossibility of using a fixed list of modular observations still holds. The position and precision of this observation depend on the input size.

## What the decoder spends and what remains open

Given only a signed band and the high bits, the decoder validates and reduces the band and recovers the compatible root orbits. It obtains the common quadratic coefficient from one legal path using $d$ compressed transfer updates. It then intersects the input bin with each root interval using exact integer arithmetic. An overlap is a possible root. The interval alone does not certify that an arbitrary supplied bin contains a physical measurement. At depth zero the decoder checks the quartics directly. [Prefix decoder and signed-cycle recognition](../experiments/cnf_cubic_pair_mark_decoder.py)

On this family the explicit signed band has $2n-1$ entries. Checking successive fivefold reductions takes $O(n)$ arithmetic steps, including the linear two-root inverse. A run scan takes $O(m)$ steps and five run powers build each root matrix. The comparison uses a fixed number of truncated matrix entries and $O(d)$ transfer applications with integers of $O(n+\log n)$ bits. The two root words cost $O(m)$ slots, and the explicit band and its reductions cost $O(n)$ slots. For arbitrary roots the adaptive radius calculation costs $O(k\log(2k))$ arithmetic operations on integers of $O(m+k\log(2k))$ bits. Acquiring all compatible roots for a general band can still be exponential. Full physical measurement, solving and original-label model checking are outside the supplied-band costs.

Both baselines use the same validated band inverse, triangular run powers, shared transfer prefixes and early exit at the first qualifying leaf per root. The full enumeration checks every candidate root. A second baseline receives the same two-root uniqueness theorem and the promise of a valid measurement. It searches only the first root and infers the second after a miss. Counts include the common band work and exclude generation of the supplied input.

| Root pairs | Depth | High bits / full bits | Shared band work | Interval screen | Enumerate both | Search first root under promise |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 1 | 13 / 126 | 2,695 | 4,321 | 4,422 | 3,672 |
| 12 | 2 | 16 / 611 | 12,599 | 14,639 | 16,028 | 13,765 |
| 12 | 5 | 23 / 75,025 | 1,547,111 | 1,550,393 | 1,569,792 | 1,567,378 |
| 192 | 2 | 76 / 9,611 | 201,779 | 204,911 | 206,656 | 204,766 |
| 768 | 2 | 268 / 38,411 | 807,155 | 813,743 | 816,640 | 812,446 |

At depth five the first-root baseline examined 32 leaves. After shared band work it spent 20,267 steps and the interval screen spent 3,282. The same baseline wins on several shallower inputs. An independent signed-site trial recovered the full layout on a randomly renamed and inverted 480-site graph with the generating word withheld. After common graph acquisition the signed-cycle route used 5,679 steps and the full physical measurement route used 253,681. The graph trial checks the existing route with the strengthened family criterion. It uses different inputs from the prefix trials. [Reproducible measurements, seeds and controls](../experiments/results/cnf-cubic-fivefold-order/build.json)

Two negative controls delimit the result. At $s=2,d=2$, paths $(+,+)$ and $(-,+)$ over $A$ share the same 16-bit prefix, 39,160, and differ in their exact quartics. On another common band, the 10-pair roots 000101000 and 010000010 reverse order between the all-positive paths at depths one and two. Applying the permanent-order interval criterion to every ambiguous band at circumferences 5 through 20 certified 1,966 of 2,131 pairs and left 165 inconclusive. The modular census had already established disjointness on these bands. A next question is whether each such pair admits an eventual fixed order, allowing an initial segment with reversals. Overlapping intervals alone do not witness a collision.

The [eventual-order analysis](cubic-fivefold-eventual-order.md) resolves all 165 inconclusive pairs, extends the complete census through 28 pairs, and exhibits a primitive family whose first reversal can occur arbitrarily late.

Reproduce the certificate, archive and focused regressions from the repository root.

    python3 -m experiments.measure_cnf_cubic_fivefold_order /tmp/fivefold-order.json
    python3 -m unittest solver.test_cnf_cubic_fivefold_order solver.test_cnf_cubic_fivefold_residues
