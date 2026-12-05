# One changed tile with the cyclic alignment hidden

One changed tile can be located uniquely at every substitution depth $k\ge4$, even with a one-letter root and no supplied cut. At depth three it is uniquely recoverable for all roots of length at least two, and at depth two for all roots of length at least three. At depth one an observed word can have four distinct valid repairs. A single marked transfer computes the **observed** signed profile for any of the valid explanations. On the 24-point panel this admits 24 more assignments per sign background at 14,072 steps. [Marked compiler](../experiments/cnf_cubic_tile_edits.py) · [Measurements and controls](../experiments/results/cnf-cubic-tile-edits/build.json)

## Exact distance between different clean words

Use the balanced four-site letters $A,B$ recovered from the signed cycle. Let $C_{k,m}$ contain all **labeled words** obtained by arbitrary cyclic rotations of $\sigma^k(u)$ for binary roots $u$ of length $m$, with $\sigma(A)=AB$ and $\sigma(B)=BA$. Different certificates for the very same labeled word cost zero distance and count as one reference. Write $b=2^k$ for the block size and $N=bm$ for the number of tiles. The minimum positive Hamming distance is

| Depth | Minimum distance |
|---|---|
| $k=1$ | $2$ |
| $k=2$ | $\min(4,2\lceil m/2\rceil)$ |
| $k\ge3$ | $\min(b,N/4)$ |

Two words in the same frame differ in full blocks of size $b$. For distinct frames, let their offset differ by $2^v$ times an odd number, with $0\le v<k$. They share $v$ levels of alignment. Strip those levels and multiply any remaining distance by $2^v$, since the two possible aligned blocks are complements.

The reduced frames start on opposite parities. If at least two levels remain, write the first word as complementary pairs. The parents of these pairs themselves occur in complementary pairs. At each internal switch of such a parent pair the boundary microletters are equal, and the other frame requires them to differ. These are disjoint tested pairs, forcing at least one mismatch per four reduced letters. Thus the original distance is at least $N/4$. If just one level remains, both reduced words are balanced. Distinct balanced words differ in at least two places, giving an original distance at least $2^{v+1}=b$. At depth two, balance also rounds the lower bound up to the next even integer.

Changing one root letter attains $b$ at every depth. At depth three the rotation by one place of $01101001$, followed by complementation, differs from it in exactly two positions. Repeat these two words $m$ times and apply another $k-3$ substitutions to attain $N/4$ at every $k\ge3$. At depth two the bound below four is attained by $0011$ and $0110$ for $m=1$, and by $00101101$ and $01101001$ for $m=2$. This proves the table for all root lengths. A decoder with a promised depth can guarantee correction of precisely $\lfloor(d_{\min}-1)/2\rfloor$ arbitrary tile changes in the usual radius model. The implementation here lists one-change neighbors. A depth promise is needed to interpret uniqueness when a shallower reference is also allowed.

An independent distance calculation compared every relative cut up to depth ten and root lengths one through sixteen. In two shifted fixed grids each overlap contributes either its mismatch count or its complement, according to the XOR of the two neighboring parent bits. The $2m$ choices form the edge labels of a cycle and must have even XOR. Choose the less expensive mismatch count per edge, then reverse one cheapest choice if necessary to satisfy parity. For the half-block shift a zero-cost alignment exists and the smallest positive cost is $b$. The driver also computed distances directly between distinct literal codewords on the smaller panels. [Distance and neighborhood enumeration](../experiments/measure_cnf_cubic_tile_edits.py)

## How many references can explain one change?

At the first level, each eligible pair alignment must contain exactly one equal pair. Either endpoint can be the change. Testing both alignments gives at most four positions. For each distinct position, flip that letter and run the [exact nested recognizer](cubic-tile-substitutions.md) to find its maximum depth. Filtering the list by a promised depth returns every compatible reference. The total is $O(N)$ work and $O(N)$ temporary letters. In the individual-letter query model any successful test for an exact one-change neighbor must inspect every letter. A neighbor has weight $N/2\pm1$. Flipping an unread letter gives a weight outside that pair.

At level one write $N=2h$, $h\ge2$. For a fixed parity there are $h2^h$ words with exactly one equal pair. Satisfying both parities specifies one equal edge of each parity, and all other edges alternate. Each of the $h^2$ choices gives two complementary words. Adjacent equal edges lead to three possible repairs, while disjoint edges give four. The resulting exact counts are

| Number of distinct references | Observed words |
|---:|---:|
| 2 | $2h2^h-4h^2$ |
| 3 | $4h$ |
| 4 | $2h^2-4h$ |

At $N=2$ the two neighbors each have two references. At greater depth with minimum distance at least four, the radius-one shells are disjoint and contain exactly $N\,2^k(2^m-1)$ words in total. The three exceptional deeper cells are finite. At $(k,m)=(2,1)$ eight observations have two references. At $(2,2)$ there are 64 unique and 16 ambiguous observations, and at $(3,1)$ there are 32 unique and 16 ambiguous observations. In both of the latter cases an ambiguous observation has exactly two references. All counts and all returned positions were checked exhaustively for even lengths through 16 tiles.

## Counting the changed input

For **every** one-tile change the full signed trace differs from that of any clean substituted word of the same length and seam sign. To see this in the formal trace algebra, take $A=\operatorname{diag}(t,t^{-1})$ and $B=A^{-1}$. A clean word has equal multiplicities of $A$ and $B$, hence trace two. A one-change neighbor has trace $t^2+t^{-2}$. The physical seed independence from the [substitution proof](cubic-tile-substitutions.md) transfers this polynomial distinction to both signed profiles. The final model count is a further contraction. For the concrete input $0001$, its three possible repairs give two different clean model counts, and **both differ** from the observed model count by independent physical enumeration.

For one numeric specialization, build the two intact matrices at each level by multiplying them in both orders. At a damaged block use its one intact sibling, placing it on the correct side of the damaged child. Closing with the other $m-1$ root matrices gives $3k+m-1$ matrix joins for $m>1$, and $3k-2$ for a single root. Each matrix uses four entries. Their integer bit lengths can grow linearly with $N$ at a fixed integer specialization. Recognition on the expanded input still takes linear work. At 512 tiles grown from one root this gives 25 joins after recovery, compared with 511 for sequential multiplication.

To obtain all formal coefficients, rotate the trace to start with the damaged block. Store the clean circular remainder in the four channels $I,A,B,AB$. Descending a level substitutes the previously proved seed map into each coefficient. The channel basis expands to $I,AB,BA,ABBA$ in the smaller letters. Prepend the intact sibling if the damaged child is on the left, or append it if the child is on the right, using $\operatorname{tr}(XY)=\operatorname{tr}(YX)$. Each basis reduction handles at most five letters. The implementation builds and charges its local reduction tables when first needed. At the final level the damaged pair is $H=A^2$ or $B^2$. For common trace $p$, determinant $d$, and $q=\operatorname{tr}(AB)$, the four contractions are

| Remainder basis | $\operatorname{tr}(H\cdot\text{basis})$ |
|---|---|
| $I$ | $p^2-2d$ |
| $AB$ or $BA$ | $(p^2-d)q-p^2d$ |
| $ABBA$, for $H=A^2$ | $(p^2-2d)[p^2(q-2d)+d^2]$ |
| $ABBA$, for $H=B^2$ | $p^2(q-d)^2-2d^3$ |

These follow from Cayley–Hamilton, including $\operatorname{tr}(A^4 B^2)$ and $\operatorname{tr}((B^2A)^2)$ for the last two entries. There are four channels across every depth. The grouped lifts use $O(N^3)$ coefficient operations and $O(N^2)$ formal entries, after summing the geometric sizes from root to leaf. Physical expansion retains the existing $O(N^5)$ coefficient-operation upper bound and $O(N^3)$ physical entries. The scalar counts here do not include integer bit costs.

## A single marked profile leaves at most two ordered suffixes

Fix the damaged tile at the beginning of $\sigma^k(A)$, then append $\sigma^k(w)$ for a free binary word $w$ of length $s$. For **every $k\ge2$**, at least $2^{s-1}$ distinct complete closed signed profiles occur. Each profile comes from at most two choices of $w$ at that length. This stronger bound uses just the one closed profile. It does not require querying additional suffixes.

At depth two write $X=ABBA$, $Y=BAAB$, and $M=BBBA$ for the damaged first block. The following proof uses a determinant-one specialization for the macroletters. Denote their common trace by $P$ and their mixed trace by $Q$. For any $w$, expand its matrix $W=w(X,Y)$ on the basis $B=(I,X,Y,XY)$, with coefficient vector $c(w)$. The coefficients are polynomials in $P,Q$ at macro determinant one. Distinct equal-length words give distinct vectors because the [free-monoid witness](cubic-tile-words.md) distinguishes the two expanded words already at the original positive physical specialization. Scaling its two microletter matrices by the same nonzero factor sets their determinant to one and preserves this distinction at fixed length.

Equality of two formal marked profiles $\operatorname{tr}(MW)$ gives a linear equation on their coefficient vectors for **every** microseed lift of the same macroseeds. To get three independent equations, let $u,v$ be indeterminates, $i^2=-1$, and set

$$
P=2(u^2+v^2)/(u^2-v^2),\qquad Q=2+(P-2)u^2.
$$

Here $P,Q$ are algebraically independent, since $u^2=(Q-2)/(P-2)$ and $v^2=(Q-2)/(P+2)$. Take the three microseed choices $(d,q)=(1,u),(1,-u),(i,v)$ and in each set $p^2=(P-2d^2)/(q-2d)$. Direct substitution through two levels yields $(P,1,Q)$ in each case. All traces $\operatorname{tr}(MB_j)$ have even microtile degree and depend on $p$ through $p^2$. The three rows $R_j=(\operatorname{tr}(MB_\ell))_\ell$ are therefore rational functions over the same field.

An exact certificate verifies both their rank and the quadratic calculation that follows. Reduce at $u=7,v=9,i=22$ modulo 97, where every denominator in these formulas is invertible. This gives $(P,1,Q)=(4,1,3)$ and the rows

$$
\begin{pmatrix}73&27&68&61\\95&93&81&47\\1&96&78&2\end{pmatrix}.
$$

Their signed cofactors give the nonzero null vector $(5,31,31,65)$ modulo 97. Form the macro matrix $K=\sum_j c_j B_j$ from these cofactors. At this point $\operatorname{tr}K=65$ and $\det K=43$, using $2\det K=(\operatorname{tr}K)^2-\operatorname{tr}(K^2)$. Thus the three rational-function rows have rank three and their kernel direction has nonzero trace and determinant in characteristic zero. The modular calculation certifies nonvanishing of explicit rational functions. All three linear identities arise from the symbolic lifts. Direct multiplication of two-by-two microletter matrices gave a second check at $(u,v,i)=(1,3,112)$ modulo 193. The same cofactor construction gave trace 32 and determinant 56. [Reproducible certificate](../experiments/measure_cnf_cubic_tile_edits.py)

All suffixes giving the same marked profile must consequently lie on one affine line $W_0+tK$. Each also has determinant one. The determinant constraint is quadratic in $t$, with nonzero leading coefficient $\det K$, so there are at most two suffix matrices and at most two words. If the **unmarked suffix trace** $\operatorname{tr}W$ is also supplied at depth two, the nonzero $\operatorname{tr}K$ distinguishes even those two. For $k>2$ the marked input begins with the very same damaged depth-two block. The rest of that first block and the expansion of $w$ form a word in $X,Y$. This encoding is injective in $w$ and has fixed length, so the two-word bound carries through. Algebraic independence of the physical seeds for each seam sign transfers the result to full signed profiles. Contraction to a single physical model count can merge profiles.

At depth one the mark is $BB$. Reversing the product fixes that mark and exchanges the two macroletters while reversing their order. A clean suffix and its reverse complement therefore give identical closures. With 14 free macroletters this involution has 8,256 orbits, and all 8,256 were distinguished at the test point $(2,3,2)$. At depths two, three and four all **16,384** ordered suffixes of length 14 gave distinct closed values at that point. The all-size theorem allows a collision of size two. The subsequent [marked-slice inverse](cubic-marked-decoding.md) excludes the second solution for all lengths at depths two and above.

## Measured costs and routing

The public counter first tries an intact substitution. On an eligible switched word with no intact level it can then price a damaged pair. One pair alignment suffices for the observed count, even when several clean references exist. On words of at least 32 tiles with length divisible by eight, the current selector checks all eligible positions for a deepest certificate. On smaller words it uses the first valid pair frame. The interval route also competes when a marked construction fits. This is a measured routing policy. The archive prices every available depth separately with the repair supplied and charges recognition separately for the end-to-end comparisons.

| Tiles, one flipped tile in a single-root word | Flat formal steps | First usable pair, including search | Deepest repair, including all retries |
|---:|---:|---:|---:|
| 8 | 300 | 173 | 545 |
| 32 | 13,204 | 3,276 | 5,458 |
| 64 | 84,881 | 20,611 | 20,294 |
| 256 | 4,211,054 | 866,828 | 510,485 |
| 512 | 33,287,936 | 5,741,951 | 3,104,180 |

These rows use the same changed position before a withheld rotation. A second position and a mixed three-letter root are in the archive. At 512 tiles the deepest marked build recorded 36,662 simultaneous formal coefficient slots. Every formal coefficient was compared with the flat compiler, and eight sign and numeric-specialization combinations per case were checked against direct site transfer. All four-channel physical tables were checked against the flat method through 128 sites, and independent physical model counts through 64 sites. At 128 sites one full tile construction went from 9,568,679 to 9,561,354 steps. Most of the end-to-end cost still lies in expanding and evaluating the physical coefficients.

At **14,072 steps**, coverage on the 500 framed 24-site labels rose from **452 to 476 on each sign background**. The baseline and marked candidate charged against one tile budget went from 112 to 136. A tile-first policy that also charges the interval fallback on that same meter went from 208 to 232. The gains were identical in all three comparisons. At 4,096 steps none of this panel fit, and at 15,000 every label already fit the public portfolio. The surrounding 24-site non-tile inputs are outside this census. Four raw fixtures supplied only shuffled parity products and targets with renamed points, different bases, transposition or inverted sign background. A separate physical walk verified their exact model counts. For mask 13846170 the threshold fell from 14,117 to 14,057. For mask 11715990 it fell from 14,151 to 14,072. Raw acquisition and verification timings are recorded separately from these arithmetic prices.

The raw fixtures each have 6,072 parity products in 17,915 physical variables. Both implementations took tens of seconds per raw count on this machine. The reproducible gain is the arithmetic threshold. The experiment also records process peak memory, encoding time and independent checking time.

Two changes can defeat the recognizer. Changing tiles 0 and 2 in $01101001$ gives $11001001$. The failed probe raises its tile-chart cost from 40,171 to 40,191 and the flat route supplies the checked answer. A single physical-site flip can also destroy the initial four-site tile frame. Extending the decoder to two unknown changes would need to handle balanced observations where the changes have opposite signs. The distance theorem already specifies where unique correction is possible. [Regression tests](../solver/test_cnf_cubic_tile_edits.py)
