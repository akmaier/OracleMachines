# How much order must a marked-cycle decoder remember?

For a family of 49-pair marked layouts, the signed band and one quartic identify the layout at **every odd inflation and every subsequent odd copy count** with a self-reverse-complement separator. There are 33,808 bands in this family with two competing layouts. The decoder recognizes the family from the sites and needs no table of layouts. At growing prime-square sizes, keeping counts of all short connector sequences has a provable limit. Even given exactly two candidates, predicting the first quartic bit that distinguishes them can require windows whose length grows linearly with the number of connectors. On the constructed family a single formula reading two global positions gives the exact bit.

These are reconstruction results for the observed marked-cycle family. A reduction that efficiently brings general CNF into this family remains open. [Prime-square band theorem](cubic-prime-square-fibers.md) · [Decoder](../experiments/cnf_cubic_three_site_windows.py) · [Exact results](../experiments/results/cnf-cubic-balanced-repetitions/three-site-windows.json)

## The layouts being compared

Take an odd prime $p\ge5$. Around a cycle of $p^2$ pairs, alternate $p$ copies of the same word $B$ of length $p-3$ with connectors $C_i=(a_i,s_i,b_i)$. The middle of $C_0$ is the mark. All other letters are bits, with 1 denoting the lower triangular transfer and 0 the upper. Starting just after the mark gives the word
$$
b_0\,B\,C_1\,B\,C_2\cdots B\,C_{p-1}\,B\,a_0.
$$
Require $\sum_{i>0}s_i=(p-1)/2$ and $\sum_i(a_i+b_i)=p$. Let the other word keep $B$ and replace $C_i$ by the reverse complement of $C_{-i}$, with the mark sent to itself. For the symmetric sign at a site $j$, the band theorem uses $1-w_j-w_{-j}$ and zero at the mark. Away from the connectors its values repeat modulo $p$. On the three connector residues $0,\pm1$ the symmetric signs have sum zero in each residue by the two balance equations. The replacement negates this zero-mean part and preserves the skew part. Its convolution with the periodic part is zero. Thus both words have the same band. A common letter at the two ends of $B$ gives a nonzero periodic part. Whenever the reflected connectors differ from the originals the band then has exactly two orbits. Otherwise it has one. Odd centered inflation by $r$ preserves the entire band fiber. [Band classification](cubic-prime-square-fibers.md) · [Inflation theorem](cubic-odd-inflation-fibers.md)

## A rule based on two counts

Normalize by reverse complementation so $B$ begins and ends with at least $s$ lower letters. If the entire core is lower, take $s=p-3$. Write $A=2^{r-1}$, $\rho=4^r=4A^2$, $M=\rho^s$, $\eta=1-a_0-b_0$, and $d=\#000-\#111$ among the ordinary connectors. Use the first word minus its connector reflection throughout. Let $t$ be the difference of marked quartics, $u$ the difference of the sums of both clean quartics, and $h$ the difference of the integer orientation-code carries. The three residues modulo $M$ are
$$
\begin{aligned}
 b &=-2\rho^2(\rho-1)^3d,\\
 t &\equiv b-8A^3(2A-1)^3(2A+1)^2(\rho+2A-1)\eta,\\
 u &\equiv 2b-4A^3(\rho-1)^2(32A^3-16A+5)\eta,\\
 h &\equiv A^2\rho(\rho-1)\eta .
\end{aligned}
$$

Here is an algebraic check for all sizes. Put $v^T=(-\tau,1)$, $u_0=(0,1)^T$ and $R=u_0v^T$. A lower run of length $rs$ is $R$ modulo $M$. A core with such runs at both ends reduces to a scalar multiple of $R$ because $RXR=(v^TXu_0)R$. For an entirely lower core use the run directly. The scalar has constant term one and is common to both layouts. The remaining trace is a product of $g_J=v^TJu_0$ over connectors. Normalize each factor as $g_J/g_J(0)=1+\alpha_J\tau^2+\beta_J\tau^4+\cdots$. The quadratic coefficients add, as do the quantities $\ell_J=\beta_J-\alpha_J^2/2$. When the quadratic sums agree, the difference of the quartic coefficients is the difference of the $\ell$ sums times the common constant term. This also removes the common core scalar. Perform this identity over the rationals before reducing the resulting integers modulo $M$.

Use representatives $000,001,010,100$ for the four ordinary reverse-complement pairs. If $d_i$ is the count of representative $i$ minus the count of its partner, balance gives $d_0=d$, $d_2=-d-\eta$ and $d_3=-2d-d_1-\eta$. Each total difference in $\alpha$ or $\ell$ is linear in $(\eta,d,d_1)$. For the distinguished connector the difference for two upper flanks is the negative of that for two lower flanks, and complementary flanks are fixed. Multiply the three ordinary letter transfers with radix $\rho$. For the mark use the central matrix $L_A H U_A$, taking $H$ to be the mark matrix or the sum of the two clean prefix matrices. The constant term of $g$ for that connector is respectively one or two. Each $g$ coefficient has degree at most six in $A$, so each normalized $\ell$ has degree at most twelve with a constant denominator. The replay verifies the zero quadratic difference and the two displayed quartic polynomials on the three basis vectors at **13 distinct values of $A$**. Polynomial interpolation makes this an identity. [Executable exact-arithmetic proof](../experiments/measure_cnf_cubic_three_site_windows.py)

For the carry, the first orientation code counts upper letters from the right flank of the mark, and the second counts lower letters backward from the left flank. Write $f,g$ for these codes, and primes for their counterparts in the competing layout. Their sum and the remainder of their product modulo $D-1$, $D=4^{rp^2}$, are fixed by the band. Reading the flanks, inflation caps and adjacent lower runs gives $f-f'\equiv A(\rho-1)\eta$ and $g-f'\equiv-A\rho\bmod M$. Thus $fg-f'g'=(f-f')(g-f')$. Dividing by $D-1\equiv-1\bmod M$ gives the stated carry.

Two consequences predict the zero-based **first differing bit** without both full traces.

* With complementary marked flanks and $d\ne0$, it is $4r+1+\nu_2(d)$ whenever this is below $2rs$. Every subsequent balanced repetition also separates, since $u-9h$ is divisible by a higher power of two than $t$. This holds for every $p\ge7$ and every odd $r$ with homogeneous core. Indeed the balance equations give $4|d|\le p-1$, and $4r+1+\nu_2(d)<2r(p-3)$. For examples at every such prime take flanks $01$, the four connectors $000,101,011,110$, and fill the remaining positions with $010,101$ pairs.
* With equal marked flanks and $s\ge2$, the first differing bit is $3r$. At $r=1$, $u-9h$ again has greater valuation, proving separation at every outer width. For other cases the decoder also tests whether the least absolute residue of $u+9h$ modulo $M$ is at least $(rp^2)^4$. This suffices since $8|t|/D\le(rp^2)^4$. A failed sufficient test leaves the candidate for a more precise comparison. [Outer collision congruence and interval](cubic-odd-copy-width-bound.md#how-a-finite-parent-check-covers-infinitely-many-widths) · [Quartic magnitude bound](cubic-prime-square-fibers.md)

## What neighboring connectors add

For homogeneous lower core of length $L$, put $Y=\rho^L$. Its full transfer equals $R+Yef^T$ with $e=(1,\tau)^T$ and $f=(1,0)^T$. Modulo $Y^2$ at most one core can contribute its second summand. With $G_i=v^TJ_i u_0$, $H_i=v^TJ_i e$, $K_i=f^TJ_i u_0$, the trace becomes
$$
\prod_i G_i\left(1+Y\sum_i \frac{H_i}{G_i}\frac{K_{i+1}}{G_{i+1}}\right)\pmod {Y^2}.
$$
Each $G_i$ has constant term one for the individual marked, upper and lower prefixes. Truncation at degree four therefore uses ordinary integer arithmetic. The first term uses the connector inventory. The second also uses directed adjacent counts, including the marked connector. The first and last $2L$ root digits suffice for the carry modulo $Y^2$. There are at most nine connector types per layout and 81 directed count slots, independent of $p$ and $r$.

On a deterministic sample of 172 of the 33,808 competing pairs at $p=7$, the inventory predicted the first differing bit on 113 pairs at each of $r=1,3,5$. Including adjacent counts raised this to 165, 166 and 166. The local all-width tests certified 134, 166 and 166 pairs respectively. All three residues were compared with direct literal transfers on all 516 trials before using the separate census certificate.

**Even with two known competing orbits, adjacent counts can miss the precision required.** Take $p=11$, a homogeneous lower core, and marked flanks $01$. Let each digit in the two orders $1110010100$ and $1110010010$ denote a connector of three copies of that digit. They have identical connector inventories, endpoints and directed adjacency counts including the mark. Each layout has its own reflected competitor. At $r=1$ the first differing bits within the two pairs are respectively 39 and 42. For every odd $r\ge3$ they are $38r+1$ and $38r+2$. Both quartic difference polynomials in $A=4^j$, $r=2j+1$, start at degree 38, with coefficients $-2^{39}$ and $-2^{40}$. The replay uses the existing signed coefficient bound to recover the polynomials, checks smaller physical radices exactly, and verifies literal transfers at $r=1,3,5,9$. Once $2j$ exceeds the valuation of the leading low-degree coefficient, all higher powers have strictly greater valuation. [Difference-polynomial bounds](cubic-odd-inflation-fibers.md) · [Coefficients, checks and digests](../experiments/results/cnf-cubic-balanced-repetitions/three-site-windows.json)

## No fixed window length decides band multiplicity

Consider a decoder that retains the histogram of cyclic length-$k$ connector strings, with the marked connector a distinguished symbol. This also determines the entire histogram at every shorter length by marginalization. Give the decoder $p$, the core and the marked flanks as well.

For any prime $p$ with $n=(p-1)/2\ge2k+2$, use the same homogeneous core and $01$ flanks as above. Write $h=0^k1\,0^{n-k-1}$ and $h'=0^{k+1}1\,0^{n-k-2}$. Compare the two ordinary connector orders $h\,h^*$ and $h'\,h^*$, where the star reverses and complements. Both have precisely $n$ connectors of each kind. Moving the isolated 1 by one position preserves its surrounding $k$ zeros on each side. In either string the windows containing this 1 contain every possible position of a single 1 exactly once. Other affected windows consist entirely of zeros. The first and last $k$ positions of the edited half agree, so windows across its boundaries also agree. The two histograms including the mark are identical.

The first order is fixed by connector reflection and has one band orbit. The second differs from its reflection and has two. Global reverse complementation switches the lower core to upper, so it cannot identify these two lower-core representatives. Thus on this observation model, a correct rule at prime $p$ requires $k>\lfloor(p-5)/4\rfloor$ in the worst case. The replay checks direct band and mate calculations through $p=67$ and $k=15$. The unrestricted visible-word rule simply compares mirrored connectors and works for every $p$. [Daily review on when histories can be merged](pequalnp-watch.md#5-december-2026-noon--which-histories-can-share-a-state)

## Two ambiguous bands can require different bits at any window length

Write $h_i=0^i1\,0^{n-i-1}$, with $p=2n+1$ and $W(i,o)$ the layout with connector order $h_i h_o^*$. Its competitor is $W(o,i)$. At inflation one, assume $i\ge1$, $o\ge i+2$ and $n-o-1\ge i+2$. Set $c_i=209412+87318i$. If $6i+\nu_2(c_i)<2(p-3)$, their first distinguishing quartic bit is
$$
2p(i+1)-6+\nu_2(c_i).
$$
The decoder identifies the lone $111$ in the first half and the lone $000$ in the second, checks their spacing, and reads the bit index from this formula. It uses two positions of $O(\log p)$ bits each after recognizing the connector order.

**Proof.** Give the lower core an indeterminate radix $y$ with transfer $F_y=\left(\begin{smallmatrix}y&0\\(y-1)\tau&1\end{smallmatrix}\right)$. Its physical value is $y=4^{p-3}$. Put $X=F_y U^3$, $T=F_y L^3$, $Z=F_y U\,{\rm MARK}\, L$, using single-letter transfers of radix four. The trace of the first word is
$$
\operatorname{tr}(Z X^i T X^{n-i-1}T^{n-o-1}X T^o).
$$
Subtract the trace with $i,o$ interchanged. Both $X$ and $T$ have determinant $q=64y$. Work through degree four in $\tau$ and as a formal power series in $y$. The trace of $X$ at $y=0$ is $1-63\tau^2$, a unit. The quadratic characteristic equation therefore has one unit root $\lambda$ and another root $q/\lambda$. The unit root is obtained recursively in $y$ since the derivative at $y=0$ is a unit. Write $X=\lambda P+(q/\lambda)Q$ with $P=(X-(q/\lambda)I)/(\lambda-q/\lambda)$ and $Q=I-P$. These are complementary projectors. For $T$ the corresponding decomposition is exactly $R+qS$ with $S=I-R$.

Expand the four long powers using these projectors. Choosing all unit terms gives the same trace in both orders. Of the four exponents, only $i$ is less than $i+2$, so modulo $y^{i+2}$ the difference is
$$
q^i\left[\lambda^{n-1-2i}\operatorname{tr}(Z Q T P R X R)-
           \lambda^{n-1}\operatorname{tr}(Z P T P R X S)\right].
$$
At $\tau=0$ the unit root is exactly one, and its $\tau$ expansion is even. Each $\lambda^a$ through order four is $1+a(\lambda-1)+\binom a2(\lambda-1)^2$, valid also for negative exponents. The quartic coefficients at $y^0,y^1$ in the brackets are therefore polynomials of degree at most two in $n,i$, independent of $o$. They are respectively **zero** and **$-209412-87318i$**. To verify the arithmetic, the replay multiplies the original matrices at the nine grid points $n=16,17,18$ and $i=1,2,3$ with $o=i+3$. Three points in each variable determine both polynomials. For exact signed coefficient extraction the replay uses $y=2^{12p+10}$. The maximum absolute row sum over all polynomial coefficients is at most 3 for $F_y$, 127 for a clean triple, and 294 for the marked triple. Hence each coefficient of the trace difference has absolute value at most $4\cdot1024^p$, strictly below half the extraction radix.

The physical quartic difference starts with $-64^ic_i y^{i+1}$ and all higher coefficients are integers. Under the valuation inequality every higher term has strictly greater valuation. Substitution of the physical $y$ gives the claimed bit.

For any $k\ge1$ choose any prime $p\ge4k+17$. Set $o=k+4$ and compare the two cases $i=k,k+1$. The same isolated-letter argument proves equality of their complete cyclic length-$k$ histograms including the mark. Each case has two band orbits. Both satisfy the spacing and valuation conditions, since $c_i<2^{19+k}$ and $2(p-3)\ge8k+28$. Their first bits belong to disjoint intervals $[2(p-3)(i+1),2(p-3)(i+2))$. Thus even a rule promised two orbits requires $k>\lfloor(p-17)/4\rfloor$ to predict the first differing bit from these histograms in the worst case. This bound concerns that prediction query. A global decoder can use the displacement rule or compare the full quartics. At $p=83$ the literal check gives bits **2,818 and 2,983** despite identical counts through length 16. [Grid certificate and physical comparisons](../experiments/results/cnf-cubic-balanced-repetitions/three-site-windows.json)

## Coverage and cost

The displacement formula now covers close positions, every odd inflation and every balanced outer width. The follow-up also gives a two-exception counterexample with identical mismatch positions. [Complete single-displacement rule](cubic-inflated-displacements.md)

At $p=7$ and fixed homogeneous lower core there are $\binom{14}{7}\binom63=68{,}640$ labeled orders. Exactly $2\cdot8^3=1{,}024$ are fixed under connector reflection. Every other order occurs in one pair. Of the 33,808 pairs, 15,840 have equal marked flanks, 6,720 have complementary flanks and nonzero $d$, and 11,248 tie on both leading counts. For every pair the replay constructs the mate, compares the bands, and checks the marked difference polynomial at all candidate physical roots. The latter requires 126,176 radices in total. The independent outer-width polynomial certificate starts its dominating tail at inflation one on 9,314 pairs and three on 24,494. The remaining smaller inflations passed their exact width tests. There were zero unresolved pairs. Reverse complementation covers the all-upper core as well. This census concerns a subset of the 353,364,984 ambiguous 49-pair bands. It costs 268,382,832 instrumented band, mate and transfer steps, in addition to enumeration and polynomial arithmetic. The live decoder stores the proved chart condition.

| Shuffled graph, first representative | First differing bit | New steps from sites | Previous steps from sites |
| --- | ---: | ---: | ---: |
| 49 pairs, nonzero inventory difference | 5 | 4,876 | 6,400 |
| Same root inflated by 9 | 37 | 46,833 | 51,931 |
| 121 pairs with a mixed core, inflated by 3 | 13 | 36,711 | 43,213 |
| 289 pairs, equal flanks | 3 | 27,589 | 34,832 |
| 49 pairs, tie on the leading inventory | 10 | 4,797 | 6,397 |
| 121 pairs, equal-neighbor witness | 39 | 14,833 | 14,391 |
| 529 pairs, displaced connector | 87 | 50,515 | 61,018 |

Both orbits were recovered on every graph with the generating description withheld. The earlier decoder was rerun on identical sites at the new budget and without a cap. On the equal-neighbor witness the recognition attempt added 442 steps before fallback. The earlier width bound already covers the physical seven-copy control, where both decoders cost the same. Replacing a single inflation by 9 with two nested inflations by 3 also gave identical costs on both orbits. The replay independently acquires the band and quartic from each set of signed sites and checks the measurement-only inverse. These steps count integer operations. Graph construction and extraction of the ordered signed sites precede both costs and use the same dense graph representation of $O(V^2)$ bits.

On the 4,232-vertex displacement trial the physical query returned 1 and 0 respectively at bit 87. The modular calculation retained 93-bit residues including the division guard and took 1,699,039 steps per graph. The exact quartic had 1,065 bits and took 1,393,004 steps. The modular query saves precision and pays for masking. The 50,515-step visible-site decoder uses the uniqueness certificate directly. These three measurements answer different cost questions.

Recognition scans $p^2-1$ root bits. The two leading counts have $O(\log p)$ bits each. The adjacent calculation reads $O(p)$ connectors after this scan and uses boundedly many transfer coefficients with $O(rp+\log p)$ bits. The implementation materializes the ordered connectors and normalizes their orientation when needed. At $N=rp^2$ physical pairs the public route also checks the frame, considers possible repetitions, and materializes its $O(N)$-symbol answer. General quartic fallback uses $O(N)$-bit integers. Neither the number of formulas nor the number of candidate orbits measures total running time. [Physical decoder](../experiments/cnf_cubic_pair_mark_decoder.py) · [Replay](../experiments/measure_cnf_cubic_three_site_windows.py) · [Regression tests](../solver/test_cnf_cubic_three_site_windows.py)
