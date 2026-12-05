# Which marked cycles can two coefficient rows distinguish?

**At every odd prime size $m$, one decoder distinguishes $2^{m-1}$ marked SAT profiles on $5m$ pairs.** Its input is a signed coefficient diagonal and one integer from the next physical layer. It receives neither the layout nor the fine word. The diagonal can admit two different orders with exactly the same run lengths. The extra integer distinguishes them for every fine word. This is a closure result for the five-copy family within the depth-one signed-cycle representation.

For the wider population, we enumerated **12,745,322 reverse-complement orbits** in 1,460 complete primitive run inventories. After reading the inventory and the entire second-order row, 3,239 pairs of orbits remained tied. The fourth-order row separated 2,913 of those pairs. All 326 surviving pairs shared the complete profile. Whether higher rows can first distinguish a primitive pair of orders remains open beyond the proved families. [Census by inventory, size and observation](../experiments/results/cnf-cubic-pair-rows/inventories.json)

The follow-up proves all-depth recovery on the pure fivefold diagonal and constructs families requiring unbounded Taylor precision at one expansion point. It also checks the fixed evaluation across different fine orbits of 388 ambiguous root bands. [All-depth inverse and its boundary](cubic-fivefold-centered-moment.md)

## Recovering the five copies without a layout promise

Write $W$ for any binary word of length $m-1$. Form a suffix by taking five copies of $W$, with the four separators $0110$ or $1001$. There are $n=5m$ pairs including the mark. In the signed cyclic vector $v$, the mark has value zero and the remaining positions carry $+1$ or $-1$. The physical diagonal gives the skew $Z_h=(v_h-v_{-h})/2$ and the counts $T_h$ of a minus followed by a plus at lag $h$. In particular it gives the autocorrelation $C_h=n-2-2(T_h+T_{n-h})$ for $h\ne0$, with $C_0=n-1$. [Signed-cycle diagonal identities](cubic-pair-mark-decoding.md)

In a five-copy word, $T_m=T_{2m}=T_{3m}=T_{4m}=1$. The fine vector is periodic with period $m$ and the coarse vector on the multiples of $m$ is symmetric and has sum zero. It follows that $Z$ is $m$-periodic. For $h$ outside the mark residue, the coarse-to-fine and fine-to-coarse crossings contribute $2(1+Z_h)$ in total. The smaller crossing count is therefore $(T_h-2(1+Z_h))/5$. Both separator choices give the same entire diagonal.

Conversely, let $P$ average each coset modulo $m$. Every binary word with these lag observations has

$$
\|v-Pv\|^2=C_0-\tfrac15\sum_{j=0}^4 C_{jm}=4 .
$$

A nonconstant coset other than the mark contains five signs and has variance sum at least $16/5$. The mark coset has variance $4-(\sum v_{jm})^2/5$. Its four signs come in reversal pairs since $Z_{jm}=0$. If all four had the same sign, its variance would be $4/5$. Exactly one other coset would then split four to one. The total sign sum would be congruent to $\pm4\pm3$ modulo five, which is always nonzero. But the observed correlations determine the square of the total sign sum, and a fivefold word has sign sum divisible by five. The lag conditions also give $\sum_h T_h\equiv4\pmod5$ since the nonmark residues repeat five times, and $(\sum_h v_h)^2=(n-1)^2-4\sum_hT_h\equiv0\pmod5$. Thus the mark coset balances and already uses all the variance. Every other coset is constant. Reversal symmetry leaves only the two stated separators. This argument covers even and odd $m$.

The decoder checks the lag and periodicity conditions, reconstructs the smaller physical diagonal, recursively inverts it, and expands every smaller orbit with the two separator choices. It canonicalizes the expansions under reversal and complementation. The checks on all lags ensure the reconstructed diagonal equals the input. If $m$ is an odd prime the smaller diagonal has one orbit. At successive fivefold levels the same reduction applies again. Over an odd prime root the $d$-fold diagonal has $2^{d-1}$ or $2^d$ orbits according as the root equals its reverse complement or differs from it. This counts output words, while the number of reduction rules stays one. [Decoder](../experiments/cnf_cubic_pair_mark_decoder.py)

## One scalar distinguishes the outer separator

Use the [ordinary run matrices](cubic-pair-run-inventory.md) at $r=2$, $t=(r-1)\tau=\tau$, and write $z=\tau^2$. The upper letter is $P=\left(\begin{smallmatrix}2&\tau\\0&1\end{smallmatrix}\right)$ with lower letter $Q=P^T$. Each fine bit supplies $P^2$ or $Q^2$. Let $F$ be their ordered product. For $k=|W|$ its constant diagonal is $(x,1)$, where $x=4^k$. Its two linear off-diagonal coefficients are

$$
 f=3\sum_{W_j=0}4^j,\qquad g=3\sum_{W_j=1}4^{k-1-j},\qquad 0\le j<k .
$$

Set $M=QPF$, $A=P^2F$, $B=Q^2F$. The observable is the coefficient of $z^2$ in the marked trace. Subtracting the $1001$ value from the $0110$ value gives

$$
[z^2]\operatorname{tr}(MABBA-MBAAB)
=6x(f-g)\big[(f+g)(8x+2)+16x^2-12x+5\big].
$$

For verification, substitute a matrix with arbitrary constant diagonal $(x,y)$ and off-diagonal entries $\tau f,\tau g$ for $F$. Direct multiplication gives zero at degrees zero and two in $\tau$. Its fourth-order difference is $6xy(f-g)[(f+g)(8x+2y)+16x^2-12xy+5y^2]$. Every coefficient has degree at most five in each of the four symbols since $F$ occurs five times. The independent multiplication in the benchmark verifies these identities on the complete six-by-six-by-six-by-six interpolation grid. We may accordingly replace the four constants by their actual power series in $z$. The first two zero identities leave only their constant terms in degree four. [Identity certificate and measurement driver](../experiments/measure_cnf_cubic_fivefold.py)

The bracket is positive for $x\ge1$ and $f,g\ge0$. The digits of $f/3$ and $g/3$ in base four show that $f=g$ exactly when $W$ equals its reverse complement. In that case the two expanded words already form one orbit. Otherwise the scalar distinguishes them. At prime $m$, each of the $2^{m-1}$ choices of $W$ with the first separator pattern gives a distinct orbit, and its reverse complement has the other separator pattern. The preceding global diagonal argument rules out any other word with the same two observations.

The need for additional information can persist at growing primitive sizes even if the run inventory is supplied. Take $W=0^k1$ for $k\ge2$. The two separator patterns extend two internal zero runs and two internal one runs each. The adjacent odd endpoints and the multiset of all even lengths coincide. The inventory includes length two, so its gcd is one. The diagonal is identical while the two fourth-order values differ. When $W$ has more switches the same scalar identity still applies.

### Reading the scalar from physical coefficients

Use the homogeneous chart $G(a,d,\Delta)$ with $\Delta=q-a+2d$. At $r=2$ the ordinary trace uses $a=1+z$, $d=-2$, $\Delta=-z$. To recover its $z^2$ coefficient, take the physical layer of total degree $4n-4$. Weight its entry at $(i,j)$ by $2^{\lfloor i/2\rfloor}(-1)^{\lfloor j/2\rfloor}$ and sum separately over even and odd $i$, giving $R$ and $S$ respectively. This uses $4n-3$ coefficient lookups.

Indeed, set the squared physical variables to $2/s$ and $-1/s$ and write $T^2=-2$. Multiplying the slice by $s^{2n}$ gives $G((s-1)^2,-2,-4\epsilon Ts)$ for seam $\epsilon$. Its $s^2$ coefficient is $R+TS$. At $(a,d,\Delta)=(1,-2,0)$ put $D=G_a$ and $H=G_{aa}/2$. Taylor expansion gives $R=D+4H-16G_{\Delta\Delta}$ and $S=8\epsilon G_{a\Delta}$. The requested scalar is $(36H+D-R-4\epsilon S)/32$. The equal-letter trace at $\Delta=0$ obeys $P_0=2$, $P_1=5+u$, $P_{j+1}=(5+u)P_j-4P_{j-1}$ at $a=1+u$. Three Taylor coefficients suffice to compute $D,H$ in linear arithmetic work. [Physical extraction and run evaluation](../experiments/cnf_cubic_pair_trace_rows.py)

On an ordered signed cycle, both measurements can also be acquired directly. On an $8n$-site cycle an independent set with $4n-j$ selected vertices has exactly $2j$ edges with both endpoints unselected. The band transfer keeps at most four such edges. It accumulates the number selected on the first shore in a packed polynomial whose radix exceeds twice the coefficient bound $2\binom{8n}{4}$. The locations of the four edges with two unselected endpoints and the initial bit determine a path. Reading the odd coefficients produces the signed band. For the next layer the transfer keeps at most eight unselected edges and evaluates at $x^2=2,y^2=-1$ directly. Since $y^{4n-4}=1$, an $x$-shore choice multiplies by $x/y=-T$, and a $y$-shore choice multiplies by one. Two integer coefficients per state suffice. The algorithm tries both initial bits and enforces cyclic closure. The number of live table entries is independent of cycle length. Their possible contents grow. The packed band integers occupy $O(n\log n)$ bits each, and the two scalar coefficients occupy $O(n)$ bits. The two scans together take $O(n)$ growing-integer operations, bounded by $O(n^2\log n)$ bit work. The seam follows from the sign of the recovered band sum.

## What the higher rows count

For $L=2b$ cyclic run lengths $\ell_i$, let $S$ be any subset of the runs. Write $s(S)$ for its total length and $k(S)$ for half the number of boundaries between membership and nonmembership on the cycle. Both constant masks have $k=0$. Define

$$
 E_j(r)=\sum_{S:k(S)=j} (-1)^{|S|}r^{s(S)} .
$$

The complete trace in the variables $r,z$ is exactly $\sum_{j=0}^b E_j(r)z^j(1+z)^{b-j}$. To see this, expand each upper run matrix as a sum of two rank-one matrices. The $r^\ell$ term has column $(1,0)^T$ and row $(1,\tau)$. The other term has column $(-\tau,1)^T$ and row $(0,1)$. Lower runs transpose these factors. Choosing the first term on $S$ gives a factor $\tau$ per boundary, with a minus sign at a lower-to-upper boundary. The parity of the number of such boundaries equals $|S|$ because the lower-to-upper edges form a matching covering every run once. Equal adjacent choices contribute $1+z$ on upper-to-lower edges with both selected and lower-to-upper edges with both unselected. These counts sum to $b-k(S)$. The remaining inner products are one.

Consequently, the observed rows through $z^h$ determine $E_0,\ldots,E_h$ by triangular subtraction. The inventory gives $\sum_j E_j=\prod_i(1-r^{\ell_i})$. At the other end, $E_b=(-1)^b(r^A+r^B)$ since maximum-boundary masks alternate, where $A,B$ are the sums of the two alternating classes of run lengths. The second-order row already gives $AB$. Each pair of one upper and one lower transition contributes $(r^{\ell_i}-1)(r^{\ell_j}-1)$ times a power of $r$, so the coefficient of $(r-1)^2$ in that row is exactly $AB$. Their known sum fixes the unordered pair $A,B$.

This proves an all-size stopping rule. Within a known inventory, equal trace rows through $z^{\max(1,b-2)}$ imply equal complete profiles. The inventory sum determines the one remaining coefficient after the two ends are known. With two runs the inventory alone suffices. **For at most six runs the second-order row suffices. For at most eight runs the second- and fourth-order rows suffice.** This statement concerns exact profile equality. A complete profile can still correspond to multiple cyclic orders.

The classifier packs the rows in a single integer using signed base-$2^w$ digits and $2n+1$ digits per row. In transition degree $j$, the coefficient height is at most $2^{j+1}\binom Lj$ from the choices of transitions and starting state. A radix exceeding twice this bound over the retained rows makes equality modulo the first omitted row exact, including for negative coefficients. Four matrix entries suffice. Each run takes a constant number of shifts, additions and masks. Through $z^h$ a register uses $O((h+1)n\min(L,1+h\log L))$ bits, and an update costs linear bit work in that width. The classifier still enumerates the distinct orders of each investigated inventory. The archive reports the orbit count, enumeration charges, packed widths, exact reference expansions, elapsed time and peak resident memory.

## Measurements and remaining boundary

| Input supplied to the decoder | Outcome |
|---|---|
| Diagonal and fourth-order scalar at 1,255 pairs, unknown 251-pair root | Two diagonal orbits reduced to one in 1,351,467 metered steps. The previous dispatcher exceeded the same cap. |
| Same 1,255-pair family, starting from a 10,040-site signed cycle with orientation and cut withheld | Acquiring both measurements and recovering the orbit took 6,600,500 metered steps. The full-slice baseline received the same cycle and exceeded that cap. |
| Four fivefold levels over a seven-pair root, 4,375 pairs | Eight diagonal orbits reduced to one in 1,109,378 steps. The previous dispatcher exceeded the cap. This tests one deeply nested word. |
| A 35-pair control outside the layout | Both routes recovered the same orbit. The new route used eight additional steps. |
| Independently shuffled signed adjacency at 120 and 280 sites | The acquired physical tables reproduced the intended fourth-order scalars and unique orbits under both tested signs at 120 sites and an inverted 280-site graph. After the common graph recognition at 280 sites, direct acquisition and decoding took **148,603 steps**. The frame and whole-slice route took 14,417,415 steps to generate the table and another 5,074 to extract the same measurements and decode. |
| Shuffled, transposed and inverted raw three-pair control | Acquisition from 6,072 blocks and 17,915 variables gave the same orbit, and an independent physical model count agreed. |
| Known equal six-run words at 480 pairs | The packed comparison took at most 3,176 arithmetic steps with 21,142-bit registers. Full homogeneous expansion exceeded the shared 10,000-step cap. |

The large decoder trials start with the supplied measurements. Their archive lists the separate source costs. The signed-graph trials start after acquisition of the pair-incidence chart. The raw control includes that acquisition and the model-count check. A separate exact count on 120 sites reached the final physical-product sum and was stopped before completion. The larger checks establish profile recovery. The prime-root decoder has polynomial cost on its family. It uses the existing odd-prime inner inverse, a constant number of length-$n$ output words and $O(n)$ arithmetic for each scalar. Its integer widths grow with the input. With more fivefold levels the cost includes expanding and checking every candidate. Each level charges up to a full word comparison at every comparison depth when sorting its emitted orbits. [Budgets, controls and resource records](../experiments/results/cnf-cubic-pair-rows/build.json)

The inventory census covers 123 circumferences from 5 through 480, including 6,194,257 orbits above circumference 32. It ran all orders for each selected multiset. The sample includes repeated-length grids, perturbations of earlier collision inventories and the six-run collision family. The single fourth-order scalar at $r=2$ separated exactly the same pairs as its entire polynomial on this sample. Every fourth-order tie was compared by injective complete transfer, with 352 independent homogeneous expansions at sizes through 32. A second execution reproduced every deterministic census and benchmark field. The unrestricted maximum fiber and sufficiency of two rows for arbitrary switch count are open. The next test is to take two *different* fine orbits over a composite root, lift both through the five-copy rule and compare their fourth-order values across every coarse orientation. For a fixed fine orbit the separator calculation has already ruled out an accidental merger.

From the repository root, reproduce the results with these commands.

```sh
python3 -m experiments.measure_cnf_cubic_pair_trace_rows /tmp/pair-inventories.json --limit 120000 --include-large
python3 -m experiments.measure_cnf_cubic_fivefold /tmp/fivefold.json
python3 -m unittest solver.test_cnf_cubic_pair_trace_rows
```
