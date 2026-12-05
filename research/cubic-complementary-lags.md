# Recovering a sparse marked-cycle root from complementary lags

**The half-circumference precision conjecture fails.** Two roots on the same 23-position coarse band first differ at order 14. The example extends to roots of circumference $23g$ whose first difference occurs at order $14g$, for every $g\ge1$. On the original 23-position band at spacing 128, it takes exactly 3,581 binary fractional bits of the limiting quartic density to distinguish the two roots.

**Every nonempty sparse dilation with sufficiently large spacing nevertheless has a uniform inverse.** Let $h$ denote the coarse circumference, $S$ the set of occupied unmarked sites generating that circle, $a=|S|$, $k\ge2$ the spacing, $m=kh$ and $q=4^k$. From the signed root band and two exact physical quartics, one at the root and one at its first balanced fivefold lift, the inverse recovers $S$, the spacing and every compatible first separator. It requires no candidate list and no advice about $S$. The sufficient spacing condition is $q\ge2^{18}(a+1)^4$. At fixed weight the same spacing works for unbounded circumference. A rounded limiting density supplies another input to the same inverse.

These are results on a specified observation model for compiled marked SAT-cycle profiles. The signed band and the extra scalar measurements must be acquired. An explicitly presented signed graph also permits direct layout recovery, which wins on the two-graph control below. The question of efficient recognition and solution on arbitrary CNF remains open. [Previous two-root and four-root results](cubic-dilated-limit-gaps.md)

## A coefficient identity that recovers the missing bits

Write $s_j=w_{-j}-w_j$ for the coarse skew and $c_j$ for the number of occupied sites shifted to an unoccupied site other than the mark. Positions are modulo $h$, $w_0=0$ and $w_j=\mathbf1_{j\in S}$. Both rows are determined by the signed band. The recovered word uses the sparse orientation of the marked orbit. On the outer band, lag one gives $a$ and the gcd of deficient lags with the circumference gives $k$. The lags in its subgroup give the coarse rows. All other crossing counts equal $a$ and their skews vanish. [Subgroup proof](cubic-fivefold-eventual-order.md#how-the-band-reveals-the-sparse-support)

Put $z=1/q$. Complete the mark first with the upper letter and then with the lower letter. The sets of lower sites on the coarse circle are $T=S$ and $T=S\cup\{0\}$. Normalize each completed trace by $q^h$ and write $1+z^h+\lambda_T\tau^2+\mu_T\tau^4+O(\tau^6)$, where $\tau$ is the transfer variable. The mean log-quartic of these two completions is the root center $L$. Define its integer numerator
$$
P(z)=64(1+z^h)^2L
=\sum_T\bigl(32(1+z^h)\mu_T-16\lambda_T^2\bigr).
$$
At degree $2j$ in a closed walk at most $j$ top-row factors can supply a denominator of four: a top diagonal insertion costs two degrees, and each transition out of the top state must be paired with a return. Hence the displayed factors clear all denominators. The polynomial has degree at most $2h$, and $p_0=[z^0]P=-9(2a+1)$.

For $1\le j<h$ define three cyclic pattern counts in a completed set $T$.

* $C_T(j)$ counts occupied pairs at directed distance $j$.
* $K_T(j)$ counts such pairs with one selected occupied site strictly inside the forward arc.
* $W_T(j)$ counts ordered pairs of intersecting or touching forward arcs of positive lengths $r$ and $j-r$, for $1\le r<j$, with all distinct endpoints occupied. Shared endpoints are allowed. For the first arc $[i,i+r]$ the second starts at $i+v$ with $-(j-r)\le v\le r$.

Use subscripts $\Sigma$ to sum over the two completions. Then
$$
p_j=36C_\Sigma(j)+270K_\Sigma(j)-81W_\Sigma(j).
$$

To derive it, conjugate the two coarse letters $U^k$ and $U^{k-1}V$ by the eigenvector matrix of $U^k$ and divide each by $q$. They become $D=\operatorname{diag}(1,z)$ and
$$
D\begin{pmatrix}
1+3\tau^2/4&-3\tau(1+\tau^2)/4\\
3\tau&1-3\tau^2
\end{pmatrix}.
$$
A closed walk picks up one factor of $z$ per step in its lower state. With $t=|T|$ and $C(z)=\sum_{j=1}^{h-1}C_T(j)z^j$, its quadratic trace is $\lambda_T=(3/4)(t-4tz^h-3C(z))$. At fourth order, a single lower arc gives the cubic transition term $-9C_T(j)/4$ and the diagonal insertion term $-27((t-2)C_T(j)-5K_T(j))/16$. Two disjoint lower arcs contribute $81Q_T(j)/16$, where $Q_T$ counts them without ordering their starting points. In $32\mu_T-16\lambda_T^2$ the terms involving $tC_T$ cancel. The coefficient from two arcs is $81(2Q_T-[z^j]C(z)^2)=-81W_T(j)$, since the convolution also counts the intersecting and touching arcs. This proves the formula, including coincidences of endpoints.

The band gives $C_\Sigma(j)=2(a-c_j)-s_j$. Hence
$$
D_j=(p_j-36C_\Sigma(j))/27\equiv K_\Sigma(j)\pmod3.
$$
The two open arcs between a pair partition all its other sites. Therefore $K_T(j)+K_T(h-j)=(|T|-2)C_T(j)$, also when the two lags coincide. It follows that
$$
C_{S\cup\{0\}}(j)\equiv D_j+D_{h-j}-(a-2)C_\Sigma(j)\pmod3.
$$
Twice this residue minus $C_\Sigma(j)$ gives $w_j+w_{-j}$ modulo three. Its actual value is 0, 1 or 2. The band skew supplies their difference, so the two individual letters are determined.

The decoder can omit the last lags. Unequal mirrored pairs are fixed by their skews. At even circumference the midpoint is fixed by the parity of the remaining weight. Among the remaining equal mirrored pairs let $r_1<r_2<\cdots$ be their distances from the mark. If the weight forces every pair, the band suffices. Otherwise $p_1,\ldots,p_\ell$ with $\ell=h-r_2\le h-2$ recover every pair except the nearest one. The total weight fixes that last pair. In particular two distinct candidates always differ at some numerator coefficient of order at most $h-2$. For fixed coarse candidates the first differing order $e<h$ gives a physical limit gap of order $q^{-e}$ as spacing grows, because the limit enclosure radii are $O(q^{-h})$.

## Reading the digits with one lift

Let $H_0,H_1$ be the log-quartics of the marked root and a single balanced lift. Either separator sign works. The [product estimate](cubic-fivefold-root-order.md#bounding-the-effect-of-the-separator-order) gives
$$
\left|\frac{H_1-H_0}{4}-L\right|\le 100R^4/q^h,\qquad R=5(2a+1).
$$
Indeed the five-block product has one marked and two of each clean prefix, with total error at most $100R^4/4^{m-1}$ before division by four. The $2a+1$ triangular runs justify the stated radius. For any path limit $Y$ the corresponding bound is $|Y-L|\le80R^4/q^h$. Thus the same coefficient inverse works at fixed lift depth one or with an observation of an infinite path.

Here is an explicit no-carry bound. At most $a+1$ sites in a clean completion have nonconstant transfer entries. In a closed walk of degree $j$, the initial state, the selected sites, and the positive degrees at those sites determine the path. Each selected entry has magnitude at most three in the normalized matrices. Summing absolute coefficients in $z$ therefore gives at most $2(4(a+1))^j$ for $j=2,4$. In particular $\|P\|_1\le98{,}304(a+1)^4$. For an observation $y=(H_1-H_0)/4$, multiply by $64(1+z^h)^2q^\ell$ and round to the nearest integer. The omitted polynomial tail contributes at most $98{,}304(a+1)^4/q$. The physical center error contributes at most $25{,}600 R^4/q^{h-\ell}$. With the stated spacing and $h-\ell\ge2$ the sum is below $0.38$. Each individual digit has magnitude below $q/2$. Centered radix-$q$ division consequently returns the integers $p_0,\ldots,p_\ell$ exactly, including their signs. A limiting density supplied as a dyadic bin of $2k\ell+12$ fractional bits adds at most $256/4096$ error after scaling. This also stays below the rounding threshold. For a fixed band all paths from a root therefore lie in the same nearest-integer rounding cell with a strict margin, and distinct roots occupy different cells. Fewer bits and smaller spacings can work on individual bands.

The two physical measurements may be the ordinary integer fourth coefficients $J_2$ at the root and lift. Their corresponding $J_1$ values can be computed without recovering the word. In the same coarse basis the marked block at zero is
$$
D\begin{pmatrix}1+\tau^2/2&-\tau(1+\tau^2)/4\\2\tau&1-\tau^2\end{pmatrix}.
$$
Four times the normalized marked quadratic has constant $3a+2$, top-degree coefficient $-12a-4$, and coefficient $-9(a-c_j)+3s_j$ at $z^j$ for $0<j<h$. This follows by counting the two transitions, with the mark as a possible endpoint. Evaluating at $z=1/q$ and undoing the normalization gives $J_1$. For the lift the weight is $5a+2$, the coarse skew repeats five times, and the crossing count at lag $j$ is $5c_{j\bmod h}+2(1+s_{j\bmod h})$ off the seam multiples and one at the nonzero seam multiples. [Balanced-lift band identity](cubic-fivefold-root-residues.md)

At circumference $v$, $H=J_2/(4^v+1)-J_1^2/(2(4^v+1)^2)$. The implementation rounds its scaled difference using integer division. It checks the recovered coarse crossings, recomputes the original root quartic, and checks both first separator choices against the supplied lifted quartic. It rejects inconsistent scalars. A limiting-bin match can certify the only possible root for a promised physical value. Intersection with the enclosure alone certifies only a necessary condition on an arbitrary bin. [Decoder](../experiments/cnf_cubic_complementary_lags.py)

## Why the first difference can come after the halfway point

At $h=23$ the two strings below have eleven ones, the same coarse band, and distinct orientations after spacing. The second is the coarse reverse complement of the first.

    1001111000011011010010
    1011010010011110000110

Their centers agree through order 13 at $z=0$. The coefficients at order 14 are $-6273/16$ and $-3123/8$, giving a difference of $27/16$. The exact local count formula gives $p_{14}(B)-p_{14}(A)=108$. Independently, 47 evaluations determine each complete score polynomial of degree at most 46. Newton's forward-difference certificate separates the entire physical limit intervals at every spacing $k\ge2$. Both first differing coefficients are negative, so the least aligned binary precision is $28k+O(1)$ by the [dyadic boundary criterion](cubic-dilated-limit-gaps.md#four-roots-and-exact-binary-rounding). At spacings 2, 18 and 128 the exact thresholds are 55, 501 and 3,581 bits. In each trial two attained root ranges share a bin one bit below the threshold.

An exhaustive census through coarse circumference 26 checked 1,880,183 distinct candidate pairs with equal weights, equal complete signed bands and support generating the coarse circle. Exactly two pairs exceed the halfway mark, both at circumference 23 and related by reflection. The enumeration includes single coarse reverse-complement orbits which split under dilation, plus all equal-weight orientations of different coarse orbits. It prices an exponential search for evidence. The inverse above uses the signed band directly. [Per-size counts, exceptions and digests](../experiments/results/cnf-cubic-complementary-lags/census.json) · [Local coefficient verifier](../experiments/verify_cnf_cubic_complementary_lags.py)

The obstruction also scales in coarse circumference while the support still generates the entire circle. On $H=23g$ sites put zeroes at $gS$ and ones at every other unmarked site. Do this for each witness. They have the same weight and signed band: zero padding preserves the inner band on its subgroup, and complementing both unmarked words reverses the directed crossings and negates their skews. For $g>1$ site one is occupied. These are fivefold-primitive after outer spacing: a previous factor requires $5\mid H$ by its two separator positions. In that case $5\mid g$ and the weight $23g-12$ is three modulo five, whereas every balanced lift has weight two modulo five.

To compute the center difference, use two matrices $A,B$ of equal determinant $Q$ and constant term $\operatorname{diag}(Q,1)$. For the balanced 23-position witness pair, the products of the two clean traces are interchanged by swapping $A,B$. Reversal of a word in two matrices preserves its trace. One proof diagonalizes the first matrix generically and uses a diagonal similarity which transposes the second, then extends by polynomial identity. Trace polynomials in $x=\operatorname{tr}A$, $y=\operatorname{tr}B$, $z'=\operatorname{tr}(AB)$ and $Q$ follow from Cayley–Hamilton and $BA=yA+xB+(z'-xy)I-AB$.

The difference between the two trace products is antisymmetric in $x,y$. After division by $x-y$ it still vanishes on generic commuting pairs, since the multisets of clean letter counts are the same. It is also divisible by
$$
K=(z')^2-xyz'+Q(x^2+y^2)-4Q^2=-\det[A,B].
$$
Indeed for generic $x,y,Q$ the two alignments of the diagonal eigenvalues give distinct roots of this monic quadratic in $z'$. The linear remainder of polynomial division vanishes at both. Thus the product difference is $(x-y)K$ times a universal polynomial for this word pair. Both factors start at order $\tau^2$. The quartic center difference for any two such matrix choices at the same $Q$ is proportional to $[\tau^2]\bigl(x-y\bigr)[\tau^2]K$, since the constant trace product and the remaining polynomial's constant evaluation coincide.

Take $X=U^k$, $Z=U^{k-1}V$, and $Q=q^g$. A dense coarse block uses $A=Z^g$, $B=Z^{g-1}X$. Relative to the standard sparse matrices at $Q$, the factor $[\tau^2]K$ is unchanged. In fact $[Z^g,Z^{g-1}X]=Z^{g-1}[Z^g,X]$, and $[Z^g,X]=f_g(\operatorname{tr}Z)[Z,X]$ with $f_g(q+1)=(Q-1)/(q-1)$. Taking the determinant gives the same coefficient $9Q(Q-1)^2/4$. The new trace difference equals $\operatorname{tr}(Z^{g-1}(Z-X))$. Its quadratic coefficient, divided by the standard coefficient $-3(Q-4)/4$, gives the exact multiplier
$$
-\frac{3q^{g-1}(q-4)-(6q+12)(q^{g-1}-1)/(q-1)}{3(Q-4)}.
$$
For each fixed $g$ this tends to $-1$ as $q$ grows. The earlier order-$14$ difference at $Q=q^g$ therefore gives order $14g$ on the $23g$-position dense band. Its physical path errors are $O(q^{-23g})$ for each fixed $g$. The separation also holds uniformly at the smallest spacing. For $Q\ge2^{27}$ the two base numerator norms give a total tail below $31Q^{-14}$ after the leading term $108Q^{-14}$, since $2\cdot98{,}304\cdot12^4<31\cdot2^{27}$. Dividing by $64(1+Q^{-23})^2$ gives a base center gap between $Q^{-14}/5$ and $3Q^{-14}$. The absolute multiplier above is between $1/2$ and $1$ for $q\ge16$. For the lower bound use $(2q+4)/(q-1)\le12/5$ in its numerator, and for the upper bound drop its subtracted term. The two dense path radii sum to at most $160(230g)^4/Q^{23}$. For $g\ge2$, $Q^9>3200(230g)^4$ already at $g=2,q=16$ and the ratio increases with $g$. For $g=1$ the same inequality holds throughout the stated high-$Q$ range. For the remaining $kg\le13$, exact rational arc bounds check each integer pair $k\ge2,g\ge1$. Consequently **every pair of dense path limits has a gap between $q^{-14g}/20$ and $4q^{-14g}$ for all $g\ge1,k\ge2$**. This rules out a universal half-width bound even as coarse circumference grows at a fixed physical spacing. [Independent matrix evaluations and interpolation data](../experiments/results/cnf-cubic-complementary-lags/build.json)

## Recognition, information and work

For the finite-scalar inverse the input is a signed band of $2m-1$ entries and two integers of $O(m+\log m)$ bits. The decoder uses $O(m)$ integer operations including the gcd scan, $O(h)$ centered digit and mirrored-pair updates, one coarse crossing check per lag on $h$-bit words, and a fixed number of truncated transfer channels. Run powers and their repeated gaps take at most $O(h)$ matrix or integer multiplication steps. Intermediate integers have $O(m+\log m)$ bits. The band and directional counts occupy $O(m\log m)$ bits. These arithmetic step counts do not price a long multiplication as a bit operation. A schoolbook bit-cost upper bound is polynomial. The compact output identifies the original orientation and spacing. Materializing the root and first lift adds $O(m)$ slots and steps. For a limiting measurement its bit length also enters the comparison cost.

Both baselines use the same subgroup scan, compressed transfers and two exact observations, and stop on a checked match under the same uniqueness result. One reuses the inner band inverse. The other tries only equal-pair choices of the correct weight and rejects a trial at its first failed lag.

| Coarse pairs | Root pairs | Placements after skew and weight | New decoder | Inner inverse | Fixed-weight search |
|---:|---:|---:|---:|---:|---:|
| 23, first witness | 414 | 6 | 16,362 | 24,803 | 16,732 |
| 23, second witness | 414 | 6 | 16,332 | 26,106 | 15,126 |
| 24 | 456 | 35 | 17,693 | 40,914 | 19,300 |
| 64 | 1,472 | 206,253,075 | 53,674 | exceeded cap | exceeded cap |
| 126 | 2,898 | 465,428,353,255,261,088 | 105,448 | exceeded cap | exceeded cap |

The cap in each large trial is the new decoder's cost. The placement count is the size of the initial fixed-weight search space. Early lag checks can eliminate placements cheaply. The archive prices generation of the two measurements separately. A band whose skews already determine the layout is accepted even below the general spacing threshold.

On the 23-position witness the uniform bound admits spacing 17. Bypassing the spacing check for diagnosis produced all 19 correct digits at spacings 12 and 16. At spacing 8 it produced four wrong digits, and at spacing 2 even the constant digit was $-183$ in place of $-207$. Carries defeat this particular rounding step. Whether the exact two measured quartics still distinguish every root at spacing two remains open.

The physical control uses independently shuffled signed graphs with 520 and 2,600 sites, with the lifted graph's background inverted. Recognition reads 7,030,400 adjacency bit positions and 3,120 phase bits, tests two backgrounds per graph, and reconstructs both cycles. After that shared stage the physical band and two quartics cost 1,121,968 steps to acquire and the scalar inverse used 3,417 steps. Given the two ordered cycles, direct structural recovery and verification cost only 39,769 steps. The savings from avoiding candidate search apply when the scalar observations are available. The first lift is a linear-size construction from a known physical word. A root band shared by several words cannot supply that companion measurement on its own. [Costs and controls](../experiments/results/cnf-cubic-complementary-lags/build.json)

Reproduce from the repository root with

    python3 -m experiments.verify_cnf_cubic_complementary_lags /tmp/complementary-census.json
    python3 -m experiments.measure_cnf_cubic_complementary_lags /tmp/complementary-build.json
    python3 -m unittest solver.test_cnf_cubic_complementary_lags
