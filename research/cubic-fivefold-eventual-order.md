# When the order of two SAT-cycle profiles reverses

**There is no root-size-independent depth at which the observed quartic order is guaranteed to have stabilized.** In an explicit family the order reverses exactly once. Its reversal depth grows linearly with root circumference and is computable without generating a lifted word. For example, the first reversal is at depth 3 on 14 root pairs, depth 110 on 448 pairs, and depth 440 on 1,792 pairs. The statement compares *every* separator path over each root at the same depth.

The inputs are marked SAT-cycle profiles. A lift repeats a root suffix five times and inserts either 0110 or 1001 between the copies. All paths over a common root band share the lifted signed band. Their physical fourth-order measurement is $J_2(2)$. The logarithmic trace coefficient $H=[t^4]\log T$ has the same ordering on that band because the constant $4^n+1$ and the quadratic coefficient agree at circumference $n$. [Definitions, interval lemma and prior four-switch result](cubic-fivefold-root-order.md)

## One threshold for an unbounded family

Mark position zero on a cycle of $m=7k$ pairs, $k\ge2$. The suffixes $A$ and $B$ have ones at $k\{2,3,4\}$ and $k\{1,2,6\}$ respectively. These are the only two root orbits on their band. Neither sparse word can itself be a balanced fivefold lift, since the number of ones in such a lift is two modulo five. Reverse complementation preserves the property of being a lift.

Put $z=4^k$ and $N=5^d$ for positive depth $d$. The exact rule is

$$
C_k=\left\lfloor\frac{4z^2+10z+7}{24}\right\rfloor,\qquad
\begin{cases}
J_2(B)<J_2(A)&N\le C_k,\\
J_2(B)>J_2(A)&N>C_k.
\end{cases}
$$

The first reversed depth is $1+\lfloor\log_5 C_k\rfloor=k\log_5 16+O(1)$. Two root orbits and $d$ independently chosen signs give $2^{d+1}$ distinct exact profiles on this band by the [within-root decoder](cubic-fivefold-quartic-bits.md). The root alone is identifiable after discarding $2n-6k-2$ low bits of the quartic at $n=7kN$. This claim assumes a measurement from a physical layout. Arbitrary bins can pass an interval test without containing an actual measurement.

### Proof of the reversal

Let $F$ be the suffix matrix and $T_C=\operatorname{tr}(CF)$ for the marked prefix $M$ or a clean prefix $U,V$. Define the score $s_C=2c[t^4]T_C-([t^2]T_C)^2$, with $c=z^7+1$, so $H(T_C)=s_C/D$ for $D=2c^2$. Write $F_0=\Delta s_M$, $G=\Delta(s_U+s_V)$, taking $B-A$. With $L=(z^7+1)/(z+1)$ and $P=2z^4+z^3+2z^2+z+2$ one obtains

$$
8F_0=-9z(z-4)(z-1)(z+1)(z^3+3z^2-3z-2)L,\qquad
4G=27z^3(z-4)(z-1)^2(z+1)P .
$$

For each gap of $j$ coarse positions the upper run power has diagonal $(z^j/4,1)$ and upper entry $(z^j/4-1)t$. The sums of the gap lengths are seven, so each trace coefficient has degree at most seven in $z$ and the score has degree at most fourteen. The verifier multiplies the individual letters at fifteen distinct scales to prove both polynomial identities. [Certificate and generator](../experiments/measure_cnf_cubic_fivefold_eventual.py)

By the product bound, the center of the normalized difference is $G(N-\theta)/(2D)$, with $\theta=1-2F_0/G$. Its combined error radius is at most $40NR^4/X$, where $X=4^{m-1}=z^7/4$. We may take $R=16$ uniformly. There are seven alternating triangular runs. After normalization each off-diagonal entry is bounded by $r=1/16$, and each diagonal entry by one. Counting even nonempty selections of transitions bounds the deviation of the top-left entry from one by $21r^2+35r^4+7r^6<1/10$. Each off-diagonal is bounded by $7r+35r^3+21r^5+r^7<1/2$. These bounds also pass the positive-majorant test in the decoder and satisfy the hypotheses of the product lemma.

Polynomial division gives

$$
\theta=Q+
\frac{z^6-z^5+5z^4+13z^3-2z^2-8z-16}{24z^2(z-1)P},
\qquad Q=\frac{4z^2+10z+7}{24}.
$$

For $z\ge16$ the displayed remainder has magnitude at most $1/(12z)$, by bounding its numerator by $2z^6$ and using $P\ge2z^4$ and $z-1\ge z/2$. Since $z\equiv16\bmod24$, $Q$ has fractional part $5/8$. Thus $\theta$ has floor $C_k$ and its distance to any integer exceeds $1/3$.

For $k\ge6$ we have $z\ge4096$, $G\ge10z^{11}$ and $D\le3z^{14}$. In units of $G/(2D)$ the error radius is $\delta N$ with $\delta\le96\cdot16^4/z^4$. For $N\le z^2/4$ this is at most $3/32$. For $N>z^2/4$, $\theta<3z^2/16<3N/4$ and $\delta<1/8$. In both ranges $|N-\theta|-\delta N>1/5$. The intervals are strictly ordered as claimed and their physical gap exceeds $(4^n+1)/(3z^3)$.

An independent integer certificate checks the full bin gap directly at $N=C_k$ and $N=C_k+1$, together with the positive lower slope after the cutoff. Substituting $C_k=(4z^2+10z-8)/24$ and clearing the positive denominators gives three polynomials of degree at most twenty. For each polynomial $f$, the archived forward differences $\Delta^j f(4096)$ are nonnegative for $0\le j\le20$ and its constant value is positive. Newton's identity $f(4096+i)=\sum_j\binom{i}{j}\Delta^j f(4096)$ proves positivity for all integers $i\ge0$.

For scales $k=2,3,4,5$, the computed interval inequalities give first reversed depths $3,5,6,8$. The verifier checks the first and last powers of five below each cutoff, the first power above, and a nonnegative slope on the subsequent tail. The signed lower gap is affine in $N$ on each side, so these checks cover every positive depth. Each normalized gap exceeds $1/(4z^3)$, including its endpoint errors. For all scales a bin of width $2^{2n-6k-2}=4^n/(4z^3)$ therefore meets at most one root interval. [Exact endpoint inequalities](../experiments/results/cnf-cubic-fivefold-eventual/build.json)

## How the band reveals the sparse support

On a marked cycle of $m$ pairs, let $S$ be the positions of suffix ones, $t=|S|$, and $c_h$ the number of ones that land on a zero after shifting by $h$. The mark is excluded. We can choose the sparser orientation of the suffix and its reverse complement. The total $\sum c_h=t(m-1-t)$ determines its number of ones. For $h\ne0$ the deficit is

$$
t-c_h={\bf1}_{-h\in S}+\#\{(a,b)\in S^2:b-a=h\},
$$

with positions modulo $m$. Every negative support position is a deficient lag, and every deficient lag belongs to the subgroup generated by $S$. Consequently the gcd of $m$ and the deficient lags equals the gcd of $m$ and the support. A nonempty support confined to a proper subgroup has $t=c_1$. The inverse tries that value, checks the total and nonnegative deficits, and computes the stride without a support or template description.

For stride $g>1$, all lags outside the subgroup have count $t$ and zero skew. At subgroup lags the entire crossing and skew rows are exactly those of the smaller marked cycle of circumference $m/g$. Conversely, any oriented solution on that cycle with $t$ ones produces the observed band by inserting zeros off the subgroup. Its outer end bits are both zero, so it is already canonical. This proves completeness of decoding by the existing inner inverse, including for untrusted bands that pass the algebraic consistency checks. Each inner orbit supplies one admissible orientation if its two letter counts differ. At equal counts the full fiber has $2R-f$ orbits, where $R$ is the number of inner orbits and $f$ the number fixed by reverse complementation. The scan costs $O(m)$ arithmetic operations, followed by inner decoding, sorting inner words and $O(m)$ slots and work per expanded output. If the stride is one, this reduction offers no saving. [Band inverse](../experiments/cnf_cubic_pair_mark_decoder.py)

On the seven-block family the stride is exactly $k$. Checking the twenty triples of six unmarked positions gives precisely the two oriented strings 011100 and 110001, which are reverse complements on the inner cycle. Expansion separates them into two distinct orbits. This gives linear arithmetic work for root recognition at all $k$. Given compact $k,d$ alone, the order decision uses $O(k)$-bit integers and can decide immediately when $d$ exceeds the bit length of $C_k$. For an explicit signed band the decoder checks $O(n)$ entries, inverts the root band, builds two run transfers, and evaluates the shared quadratic along one path using $O(d)$ fixed-dimension products on $O(n+\log n)$-bit integers. A fixed number of rules handles a growing threshold. Raw CNF acquisition, solving and original-label model checking remain separate costs.

## Certifying eventual order on other roots

For two roots of the same size, let $X=4^{m-1}$, $D=2(4^m+1)^2$, $a=X\Delta s_M$, $b=X\Delta(s_U+s_V)$ and $e=20D(R_A^4+R_B^4)$. An order sign $v\in\{-1,1\}$ is certified at $N$ when

$$
(vb-2e)N+v(2a-b)>0 .
$$

A positive slope gives the first certified infinite tail by integer division and comparison with powers of five. A zero slope also works with a strictly positive intercept. When the test is inconclusive, try the four pairs of first children, covering both initial choices on each side. Agreement of their eventual orders certifies the same order beyond the largest of the four thresholds plus one. Opposite strict orders for two child pairs would witness persistent interleaving. For early depths, disjoint intervals settle a comparison immediately. Exact extrema of the remaining finite sets can be computed by shared-prefix transfer enumeration. The archive distinguishes these exact checks from the infinite-tail proofs.

There is a uniform **linear upper bound in $m$ on the stabilization depth whenever the root-slope certificate succeeds**. Each prefix trace is a product of $2m$ microletters with diagonal at most two and off-diagonal coefficient at most one. A coefficient of degree $j$ is at most $2\cdot4^m(2m)^j$ by choosing the transitions and initial state. Each score is therefore at most $K=12\cdot4^{2m}(2m)^4$ in magnitude. The absolute intercept is at most $8KX$, and a strictly positive integer slope is at least one. Any $5^d>96(2m)^4 4^{3m}$ suffices. For a fixed number $p$ of prefix refinements, replace $m$ by $5^p m$ and add $p$ to the depth bound. The seven-block lower bound attains the linear growth rate already with the root-slope test. A root-size-independent stabilization cutoff fails on this class.

For every pair of distinct root orbits on a common band from 2 through 28 root pairs, the range order is strict at every positive depth. Among 136,166 comparisons from 135,586 ambiguous bands, 130,333 retain one order and 5,833 reverse exactly once. This extends exact cross-root separation beyond the previous exhaustive cutoff of 26. The band and exact scalar thus distinguish all $2^{m+d-2}$ lifted profiles at each of the two new circumferences $m=27,28$ and every $d\ge1$, counting across their root bands. The latest reversal occurs at depth eight in this census. Seven pairs needed the four first-child comparisons for their infinite tails. These results include roots that can themselves be lifted. The seven-block obstruction above uses roots where this cannot happen. An independent check rebuilt the signed bands of representative pairs and evaluated 1,680 literal quartics across all separator choices at depths one through three. The census scans words by skew, an exponential acquisition cost in root size. The per-pair check uses two root charts and at most four child charts for this refinement. [Census, per-size digests and example pairs](../experiments/results/cnf-cubic-fivefold-eventual/census.json) · [Verifier](../experiments/verify_cnf_cubic_fivefold_eventual.py)

## What infinite sign paths retain

For an infinite sequence of separators over a fixed root set $Y_d=H(T_d)/5^d$. **The sequence converges uniformly over all paths from that root.** Fix the first $p$ signs and use their resulting word of circumference $m'=5^p m$ as the new root. With $L_p=(H(T_U)+H(T_V))/(2\cdot5^p)$ and $B_p=H(T_M)/5^p-L_p$, the product bound gives

$$
\left|Y_d-L_p-B_p5^{p-d}\right|\le
\eta_p=\frac{20R_p^4}{5^p4^{m'-1}}\qquad(d>p).
$$

The radius test allows $R_p\le10m'$ once $m'\ge5$. Thus $\eta_p$ tends uniformly to zero. At fixed $p$ there are only finitely many $B_p$, so their contributions vanish uniformly as $d$ grows. These two observations give the uniform Cauchy criterion. Limits from one prefix lie in $[L_p-\eta_p,L_p+\eta_p]$. The limit is a continuous function of the sign sequence. Disjoint ordered limit ranges imply eventual strict order by uniform convergence. In that case finite prefix refinement eventually certifies the positive gap because every prefix has a nonempty limit set and its enclosure width tends uniformly to zero. Strictly interleaved limit extrema give interleaving at every sufficiently large depth. Touching limit ranges require additional information.

For any non-self-reverse-complement root with $m\ge16$, **different infinite sign paths give different limiting values**. To see the separation at the first differing sign, put $x=4^{m-1}$ and $f,g$ for the two linear off-diagonal coefficients of the common root. The first unequal balanced choices give two children. By the [exact sibling identities](cubic-fivefold-quartic-bits.md#the-exact-bit-where-siblings-separate), their difference in $H(T_U)+H(T_V)$, positive child minus negative child, is

$$
\frac{-216x^2(f-g)(4x-1)^2(4x+1)(16x^2+1)}{((4x)^5+1)^2}.
$$

The lower coefficients of the two products $T_UT_V$ agree, which permits taking the log by dividing the quartic difference by their common constant. The signed-digit identity gives $|f-g|\ge1$. Since $(4x)^5+1\le1025x^5$, the displayed magnitude exceeds $1/(10x^3)$. Before the common path-depth scaling the two limit centers therefore differ by more than $1/(20x^3)$. The combined radii are at most $40(50m)^4/(256x^5)$. They are smaller than the center gap for every $m\ge16$, since $256x^2>800(50m)^4$ at sixteen and the ratio of the two sides increases with $m$. An asymmetric word stays asymmetric under lifting because it occurs at both ends. The same argument applies after every common prefix. A self-reverse-complement word acquires asymmetry after one chosen lift. Even from smaller roots, fixing enough initial signs therefore gives continuum many distinct limiting densities. Their covering by $2^p$ intervals of superexponentially decreasing width also gives Hausdorff dimension zero. This quantifies the outputs of a fixed recursion on the marked profiles. It supplies no complexity lower bound against other SAT algorithms.

### Only the two constant tails can be extremal after startup

The sign of $f-g$ is inherited by both children of an asymmetric word. In the signed base-four expression $3\sum_i(1-W_i-W_{L-1-i})4^i$, the highest nonzero digit determines the sign. In a lifted word the last copy of $W$ reproduces those digits and is paired with the first copy under reflection. Its highest nonzero digit comes after every separator. Thus the sibling order proved above has the same direction at every subsequent vertex. At the first differing separator the limiting densities follow a strict lexicographic order, with the positive choice lower when $f>g$.

Consequently, from any asymmetric word of at least sixteen pairs the minimum and maximum occur on the two paths that repeat a single sign forever. Every root of size at least two reaches that regime after at most two startup lifts. An initially symmetric root has asymmetric children, and the smallest initial circumference grows from two to fifty in two lifts. Enumerate at most four startup states and then advance two constant paths per state. This encloses the global extrema to the same uniform precision scale at refinement $p$ with $O(p)$ fixed-dimension products. The largest integers still use $O(m5^p+\log(m5^p))$ bits. Precision and the number of paths searched are separate costs.

The endpoint decoder also supplies a conservative depth beyond which a certified limiting order holds on the finite words. Put $m'=5^p m$. From the score bound above, every prefix satisfies $|B_p|\le 12(2m')^4/5^p$. Its finite-depth density differs from its path limit by at most $2\bar\eta_p+12(2m')^4/5^d$, where $\bar\eta_p$ uses $R_p=10m'$. A certified gap $g$ between two limiting extrema transfers to all finite depths satisfying $4\bar\eta_p+24(2m')^4/5^d<g$. This also certifies persistent interleaving when both opposite comparisons have a positive gap. With $k=2$ and two prefix levels, this general estimate guarantees the final order by depth 23. The exact seven-block calculation puts the switch at depth 3. Touching intervals remain open. [Endpoint implementation](../experiments/cnf_cubic_fivefold_limits.py)

Starting from 21 pairs at five prefix levels, the endpoint method computed the same extremum enclosures as a depth-first traversal of all 32 prefixes. It used 10 child products and 4,500 metered steps, against 62 products and 21,944 steps. Both methods build truncated transfers and pay for the common denominator. At a single level both need two products. The small-root control starts with four states after two startup lifts. An independent endpoint comparison certified strictly separated limiting ranges after one prefix level for all 2,131 pairs through 20 root pairs. Its orientation agreed with the finite-depth tail certificate on every pair. [Endpoint comparisons](../experiments/results/cnf-cubic-fivefold-eventual/build.json)

## Matched observations

Both band baselines receive the same signed coefficients with all generating positions withheld. One runs the previous inverse. The other infers the sparse count from the band, enumerates possible support positions indicated by deficits, and checks all directed pair differences. Both sparse routes can sort before materializing the canonical output. Figures count arithmetic steps including recognition and output.

| Root pairs | Inner pairs | Subgroup inverse | Sparse subset search | Previous inverse |
|---:|---:|---:|---:|---:|
| 14 | 7 | 1,935 | 2,002 | 3,688 |
| 28 | 7 | 2,579 | 2,492 | 719,095 |
| 1,792 | 7 | 83,723 | 64,232 | Exceeded the 83,723-step cap |
| 192 | 12 | 9,712 | 33,238 | Exceeded the 9,712-step cap |

The sparse baseline tries twenty triples on the seven-block band and 210 subsets on the twelve-position control. In a separate end-to-end trial the supplied 13,125-pair lifted band and 41 leading quartic bits identified one root in 546,229 steps. The full scalar had 26,271 bits. The archive charges its generation separately. Both routes on a shuffled, inverted 560-site graph first read 313,600 adjacency bit positions and 560 phase bits, check two possible graph backgrounds and traverse the 560-site cycle. This stage uses $O(v^2)$ bit work and storage on these $v$-site bitset graphs, including normalization and canonical rotation. Subsequent full profile recovery took 9,702 steps through the signed-cycle route and 297,299 through physical measurement and inversion. [Benchmarks, caps and independent controls](../experiments/results/cnf-cubic-fivefold-eventual/build.json)

Reproduce the two archives and focused tests from the repository root.

    python3 -m experiments.verify_cnf_cubic_fivefold_eventual /tmp/fivefold-eventual-census.json
    python3 -m experiments.measure_cnf_cubic_fivefold_eventual /tmp/fivefold-eventual-build.json
    python3 -m unittest solver.test_cnf_cubic_fivefold_eventual
