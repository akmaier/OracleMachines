# Which marked layouts share a band at a prime square?

At circumference $p^2$ for any odd prime $p$, a visible marked layout has **at most one competing reverse-complement orbit** on its signed band. Summing signs in $p$ residue classes either constructs that competitor or proves the given orbit is unique. At $p=5$ this partitions all 16,777,216 labeled layouts. Exactly 1,386 bands have two orbits. One exact quartic separates every pair at every odd inflation, both before and after any further balanced odd repetition.

For larger $p$ there is an all-size result for a particular family. Repeat a fine word of length $p-1$ with equal end bits, separating the copies by a balanced word of length $p-1$ that also has equal end bits. At any positive odd inflation $r$, the two compatible layouts agree on the lowest $r(2p-1)$ bits of their marked quartics and differ on the next bit. Any further odd repetition with a self-reverse-complement separator still has a unique measured layout. One rule therefore covers this family as size grows, even though no fixed number of low quartic bits identifies every member. Whether the exact quartic or the proposed parent statistic separates every band at larger prime squares remains open. [Definitions of the band and quartic](cubic-pair-mark-decoding.md) · [Records and exact certificates](../experiments/results/cnf-cubic-balanced-repetitions/prime-square-fibers.json)

The follow-up resolves a 33,808-band family at 49 pairs and gives an explicit lower bound on the connector context needed by local counting rules. [Three-site connectors and their quartics](cubic-three-site-windows.md)

## The other orbit, if it exists

Use signs $v_0=0$ at the mark and $v_i=1-2w_i$ elsewhere. Split $v=Z+S$ into its antisymmetric and symmetric parts under index negation. The band fixes $Z$, the support of $S$, and the cyclic convolution $S^2$. Reverse complementation takes $S$ to $-S$ and preserves $Z$. For two inequivalent compatible layouts define $P=(S+S')/2$ and $Q=(S-S')/2$. These are nonzero symmetric vectors with disjoint supports, zero at the mark, and $PQ=0$ in the rational cyclic polynomial ring.

At each of the two nontrivial cyclotomic factors $\Phi_p$ and $\Phi_{p^2}$, at least one of $P,Q$ vanishes because the quotient is a field. A vector vanishing on both factors is constant, and a constant vanishing at the mark is zero. Thus, after optionally changing the sign of $S'$, $P$ vanishes on $\Phi_{p^2}$ and $Q$ on $\Phi_p$. A multiple of $\Phi_{p^2}=1+X^p+\cdots+X^{(p-1)p}$ is constant on each residue class modulo $p$. Vanishing on $\Phi_p$ makes the residue sums of $Q$ all equal. They are zero since $P$ fills at least one class and its support is disjoint from $Q$.

This determines $P$ uniquely from $S$. Its value on a class is the mean of $S$ there. A nonzero mean must be $+1$ or $-1$ and hence saturates the entire class. The mark class must have mean zero. Conversely, if these conditions hold and both the mean vector and residual $Q=S-P$ are nonzero, they have disjoint support and $PQ=0$ because the residual sums to zero on every class. Reflecting to $P-Q$ preserves the known skew, support and cyclic square, and produces a distinct orbit. If either component vanishes, reflection gives the original orbit. This proves completeness in both directions. From bits, the class sum uses $1-w_i-w_{-i}$ per site, and the candidate bit is $1-w_{-i}-P_i$. [Decoder](../experiments/cnf_cubic_pair_mark_decoder.py)

## Counting the partition

Put $a=(p-1)/2$. The mark class has $a$ independent mirror pairs. Each of the $a$ nonzero residue-class pairs has $p$ independent mirror pairs. A mirror pair contributes a symmetric sign $+1$, $-1$ or zero in two skew orientations. The number of balanced assignments to $l$ independent pairs is therefore $B(l)=[z^0](2+z+z^{-1})^l=\binom{2l}{l}$. A nonzero class pair can instead be saturated in either of two orientations.

Require at least one saturated class pair and at least one residual sign. There are four labeled words for each ambiguous band of a fixed sign, from independently flipping the periodic and residual parts. The exact number of such bands is
$$
\frac{B(a)((B(p)+2)^a-B(p)^a)-2^a((2^p+2)^a-(2^p)^a)}{4}.
$$
It is zero at 9 pairs, 1,386 at 25, and 353,364,984 at 49. The fraction of uniformly labeled words belonging to an ambiguous band is at most $(p-1)/4^p$, by a union bound over the $a$ class pairs that could be saturated. The absolute number of distinguishable cases and the number of layouts retained for one input have different scaling.

## Why one increasingly high bit separates a whole family

Write the uninflated word as $B\,s_1\,B\cdots s_{q-1}\,B$ with $|B|=m-1$. Let $s$ be balanced with equal ends, write $s^*$ for its reverse complement, and assume $B$ has equal ends. Reversing and complementing both layouts allows us to take the end letter of $B$ to be lower. The layouts for $s$ and $s^*$ share a band. The symmetric part off the seam is periodic modulo $m$, with value zero on the seam class. The symmetric part on the seam changes sign under the swap and sums to zero there by balance. Their convolution vanishes and the skew is identical. Both components are nonzero by the endpoint conditions, so the two orbits are distinct. Odd inflation preserves their band and the full set of compatible layouts. When $q=m=p$ the preceding classification exhausts that set. [Inflation bijection](cubic-odd-inflation-fibers.md)

Here is an exact calculation of the first differing bit. Use the existing upper, lower and marked two-by-two transfer matrices at radix four, with transition variable $t$. Write $r=2j+1$, $A=4^j$, $\rho=4^r=4A^2$ and $x=\rho^{m-1}$. Let $F$ be the product for the letters of $B$, each repeated $r$ times. Its determinant is $x$. Its lower right entry $d$ has constant term one, so division by $d$ is valid in the integer power series ring (or through degree four). For $F=\left(\begin{smallmatrix}a&b\\c&d\end{smallmatrix}\right)$ write
$$
F=uv^T+(x/d)ee^T,\qquad u=(b,d)^T,\quad v=(c/d,1)^T,\quad e=(1,0)^T .
$$
Each connector is an upper or lower letter to the $r$th power. The distinguished connector is $C=L^j H U^j$, where $H$ is the marked prefix for the marked quartic or the sum of the two clean prefixes for the clean quartic sum. This incorporates both caps of the centered inflation. Expanding the cyclic trace, the term with only rank-one blocks depends just on the counts of the connectors. It cancels between $s$ and $s^*$. Terms with at least two defects are multiples of $x^2$. After dividing the difference by $x$ they vanish modulo $\rho$.

Modulo $\rho$, the two clean connectors are $(-t,1)^T(0,1)$ for upper and $(0,1)^T(-t,1)$ for lower. Since $B$ begins and ends lower, $u=d(0,1)^T$ and $v=(-t,1)^T$ at this precision. For neighboring connectors $J,K$ the one-defect weight after division by $x$ is
$$
d^{-1}(v^TJe)(e^TKu)\prod_{I\,\mathrm{elsewhere}}v^TIu.
$$
The ordinary normalized factors $v^TIu/d$ are $1+t^2$ for upper and one for lower. Internally only a lower-to-upper adjacency contributes, and reverse complementation preserves its count. At the two edges of the distinguished connector, the first-upper and last-lower indicators interchange. Put $k=|s|/2$ and $\delta=\mathbf{1}_{s_1=U}-\mathbf{1}_{s_{q-1}=L}=\pm1$. As $C$ is symmetric, subtracting these boundary terms gives
$$
\frac{\Delta\operatorname{tr}}x\equiv
\delta t^2 d^{q-2}(1+t^2)^{k-1}(C_{11}+t C_{12})\pmod\rho.
$$
Indeed $v^TCe=C_{21}-tC_{11}$ and $e^TCu/d=C_{12}$. For the marked prefix, $C_{11}=4A^2$ and $C_{12}=A(4A-2)t$. For the clean sum they are $8A^2$ and $A(8A-5)t$. Extracting degree four, with $d(0)=1$, gives $\Delta t_2/x\equiv-2A\delta$ and $\Delta u/x\equiv-5A\delta\pmod\rho$, where $u$ here denotes the clean quartic sum.

For the carry $h$, the orientation codes $f,g$ have fixed sum and fixed product residue modulo $D-1$, with $D=4^{rmq}$. The first changed separator block gives $\Delta f/x\equiv A(\rho-1)\delta\pmod\rho$ by radix-four expansion. The upper code begins with $j$ upper letters followed by at least $r$ lowers. The reversed lower code begins with at least $j+r$ lowers. Thus $f\equiv A-1$, $g\equiv-1\pmod\rho$. Using $\Delta g=-\Delta f$ and $\Delta h=\Delta(fg)/(D-1)$ gives $\Delta h/x\equiv-A^2\delta\pmod\rho$. These three residues imply
$$
v_2(\Delta t_2)=r(2m-1),\qquad
v_2(\Delta u+9\Delta h)=
\begin{cases}2m-1&r=1,\\r(2m-1)-1&r\ge3.\end{cases}
$$
In particular bit $r(2m-1)$, numbering from zero, distinguishes the two layouts. Restricting the scalar to the bits below it leaves identical observations. A query that can address the appropriate bit has different power from a fixed low-bit prefix. [Transfer and carry definitions](cubic-odd-copy-quartic.md)

The physical reader can acquire bit $b$ directly. It runs the existing signed-cycle transfer and its trace recurrence modulo $2^{b+6}$. The final exact division by 32 leaves the quartic modulo $2^{b+1}$. On the two 507-pair layouts ($p=13$, $r=3$), bit 75 gave values 1 and 0, using 81-bit residues for quartics of 1,026 bits. The two modular queries took 3,256,618 charged operations against 2,670,024 to compute both exact values. The modular reductions cost extra instructions while reducing the precision of the live transfer states. [Physical single-bit reader](../experiments/cnf_cubic_pair_trace_rows.py)

More generally, on a realizable prime-square band, candidate generation and two exact candidate evaluations suffice to choose an informative bit whenever the two quartics differ. Under the promise that the observed scalar belongs to that band, querying one differing bit recovers the orbit. If the two values coincide, both layouts survive the full scalar too. The explicit index above avoids computing the index from the two full candidate values. The existing public full-scalar inverse still verifies its supplied observation.

## Why the separation survives another balanced repetition

For $r=1$, the residues give $\Delta t_2/x\equiv2\pmod4$ and $(\Delta u-9\Delta h)/x\equiv0\pmod4$. An outer collision at $2l+1$ copies requires $\Delta t_2+l(\Delta u-9\Delta h)\equiv0\pmod D$, which fails modulo $4x$. This argument applies to this pair at all fine lengths and inner widths.

For $r\ge3$ take $m=q=p\ge5$ and $N=rp^2$. The parent separation criterion excludes every outer width whenever $D|\Delta u+9\Delta h|\ge8|\Delta t_2|$ and the center difference is nonzero. A marked trace has nonnegative coefficients. A term of degree four either switches at four of the $N$ letters, or selects the mark's quadratic diagonal and switches at two other letters. There are two starting rows and a product of selected entries contributes at most $4^N=D$. Hence $8|\Delta t_2|/D\le16(\binom N4+\binom{N-1}2)\le N^4$. On the other hand $|\Delta u+9\Delta h|\ge 2^{r(2p-1)-1}\ge (rp^2)^4$. The last inequality already holds at $p=5,r=3$. As $p$ increases by one or $r$ increases by two, the respective growth ratios on the right are at most $(6/5)^8$ and $(5/3)^4$, while the corresponding growth factors on the left are at least $2^6$ and $2^{18}$. Since the inner band has at most these two orbits, the observed outer band and quartic recover one orbit, with the inflation, both widths and both separator words withheld. [Outer collision and parent inequalities](cubic-odd-copy-width-bound.md#how-a-finite-parent-check-covers-infinitely-many-widths)

## Independent checks and costs

At circumference 25 the residue construction inspected 1,040 local pair patterns, retained 258, and considered 3,036 charts before choosing a sign for the residual. It produced 1,386 pairs. A separate exhaustive traversal of all 8,390,656 root orbits returned the identical SHA-256 digest over the ordered pairs **and their individual width certificates**. The first dominating inflation for the center polynomial is 1 on 121 pairs and 3 on 1,265. For the marked quartic itself we removed the lowest power of $X$ from its difference polynomial at $X=4^j$. A nonzero integer root divides the remaining constant term. Checking the resulting 4,189 physical radices across all pairs, at most nine per pair, excluded every positive odd inflation. The finite census costs 12,519,836 band, mate and trace steps including these additional checks. The independent census costs 4,199,605,744 band and trace steps. These offline counters omit chart generation, sorting and polynomial coefficient comparisons. The live rule holds no census table. Six individually certified pairs at 49, 121 and 169 also separate for arbitrary inflation and outer width. The mixed examples have residual signs in several classes. [Driver and complete output](../experiments/measure_cnf_cubic_prime_square_fibers.py) · [Machine-readable results](../experiments/results/cnf-cubic-balanced-repetitions/prime-square-fibers.json)

The decoder obtains the word from the ordered signed sites. With only a measured band the existing prime-power inverse can supply compatible representatives. Both input models admit polynomial reconstruction. The new physical test uses one accumulation over the root, $p$ signed counters of $O(\log p)$ bits, and at most two layouts. At child length $N$, materialization uses $O(N)$ symbols. The two optional exact quartic evaluations use $O(N)$ shifts and additions on $O(N)$-bit integers, costing $O(N^2)$ bit operations. The public route also checks the physical frame and earlier repetition charts. For a primitive prime square, scanning widths costs $O(N)$ small operations since only $p$ and $p^2$ can divide $N$ nontrivially. On inflated composites the earlier chart checks can scan $O(N\tau(N))$ symbols, in addition to polynomial integer arithmetic for any admissible period tests. Determining the maximal odd inflation uses the gcd of transition positions. The number of rules and candidate layouts is bounded while data acquisition, integer precision and output grow. For dense $V$-vertex graph inputs both physical routes share the preliminary $O(V^2)$-bit graph representation and shore/cycle recognition.

| Shuffled graph trial | Compatible band orbits | New steps from sites | Previous steps from the same sites |
| --- | ---: | ---: | ---: |
| 25 pairs | 2 | 3,532 | 114,404 |
| 49 pairs, complemented | 2 | 6,729 | 243,432 |
| 289 pairs, complemented | 2 | 39,022 | 2,579,677 |
| 289 pairs, one edited bit | 1 | 28,786 | 2,579,724 |
| 49 pairs inflated to 441, complemented | 2 | 52,415 | 1,942,610 |

Each result was checked against independent acquisition of both physical measurements and their public inverse. The previous decoder exhausted the new route's step allowance on all 15 trials. Inflating by 3 twice and inflating by 9 once had identical costs. Separate tests verified the three modular identities on 1,920 literal inflation trials. For actual outer repetitions at 343 and 1,029 pairs the two layouts had the same sign-normalized band and different physical quartics. For the two 1,029-pair inputs, acquisition of the bands and quartics took 8,499,912 steps in total. Both inverses together took 151,740 steps. [Regression controls](../solver/test_cnf_cubic_prime_square_fibers.py)

Including the complete 25-pair certificate moves the first unrestricted composite root to 26. The general width bound now gives uniqueness at every parent circumference for every odd outer width from 3 through **3,002,399,751,580,329**. All results here concern the specified marked-cycle observations. The recognition and cost of reducing unrestricted CNF into this family remain open.
