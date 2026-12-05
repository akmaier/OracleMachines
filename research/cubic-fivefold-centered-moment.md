# When does one coefficient recover a recursively marked cycle?

**One decoder distinguishes all $2^{d-1}$ marked profiles on the pure fivefold diagonal at $n=5^d$ pairs, for every $d\ge1$.** After checking the diagonal, the decoder reads one integer with $O(\log n)$ bits and recovers one separator per base-five digit. At 390,625 pairs it returned one explicit word from a diagonal shared by 128 orbits. The same coefficient fails on a different family at 85 pairs. There the first difference in the fourth-order polynomial occurs in Taylor degree ten. We construct related pairs whose first difference occurs at arbitrarily high degrees.

The objects being distinguished are the closed signed profiles of the depth-one marked SAT cycles. A profile precedes contraction to a physical model count. These results classify the information needed for profile recovery inside this representation. [Definition of the marked SAT family](cubic-pair-mark-decoding.md)

## Which inputs share the diagonal?

The follow-up proves that evaluating the fourth-order row at $r=2$ recovers every separator over a fixed starting orbit, at any recursion depth. It also bounds the remaining ambiguity for composite roots. [Fourth-order inverse and cross-root bounds](cubic-fivefold-quartic-bits.md)

Write $\phi_s(W)$ for five copies of the binary suffix $W$, with separators $0110$ for $s=+1$ and $1001$ for $s=-1$. Starting from the empty suffix, apply this rule $d$ times, using signs $s_0,\ldots,s_{d-1}$ from the innermost level out. The mark and suffix together contain $n=5^d$ pairs. Simultaneously negating all signs gives the reverse complement. Choosing $s_0=+1$ selects the lexicographically first representative.

The five-copy variance argument forces every word with the observed diagonal to have this same decomposition. Recursing from the mark gives exactly $2^{d-1}$ orbits. The skew vanishes. At lag $0<h<n$, the directed crossing count is
$$
T_h=(3\cdot5^{d-1-\nu_5(h)}-1)/2.
$$
Indeed, the four nonzero multiples of the fine size have count one. Each remaining lag has five times its fine count plus two. Set $T_0=T_n=0$. At seam $\epsilon$, entries $2j$ and $2j+1$ of the physical band equal $4\epsilon(T_j+T_{j+1}+1-n)$ and $-4\epsilon(2T_{j+1}+1)$, omitting the last odd entry. Checking all $2n-1$ coefficients takes one pass with two successive lags in memory. All divisions that measure the power of five in the lags total less than $n/4$. The check needs neither the generating word nor a promised layout. [Global diagonal characterization](cubic-pair-transition-rows.md)

## An identity for the separator signs

Use $r=1+u$, $t=u\tau$, the upper letter $P=\left(\begin{smallmatrix}r&t\\0&1\end{smallmatrix}\right)$ and the lower letter $Q=P^T$. The mark is $M=QP$ and the suffix bits use $U=P^2,V=Q^2$. Define $H=[u^8\tau^4]\operatorname{tr}(M\,W(U,V))$. In the fourth-order row $J_2(r)=[\tau^4]\operatorname{tr}(M\,W(U,V))$, this is the eighth Taylor coefficient at $r=1$. At a lift, replace each of $M,U,V$ by itself followed by the same block $UVVU$ or $VUUV$. The dimension of this transfer is fixed at every recursion depth.

On the pure family the exact formula is
$$
H_d(s)=K_d+\sum_{0\le i<j<d} C_{i,j,d}s_i s_j,\qquad
C_{i,j,d}=64\,5^{d-2+i+j}\,[2\,5^{d-1}(1-8(d-1-j))-1].
$$

Here is a finite recurrence certificate for every index and depth. Work in the noncommuting letters $m=M-I,x=U-I,y=V-I$, discarding words above length eight. Each discarded word starts above degree eight in $u$. Put $A=\sigma_+$ and $D=\sigma_+-\sigma_-$. The substitution sends a letter $w$ to $(1+w)C_s-1$, with $C_+=(1+x)(1+y)^2(1+x)$ and $C_-$ obtained by exchanging $x,y$. The products $C_+,C_-$ agree through length two. Consequently $D$ raises the minimum word length by at least two, while either substitution preserves a lower bound on length. Four differences starting with $m$ have length at least nine. Every fourth mixed difference in distinct signs therefore vanishes, also with arbitrary other signs fixed. In the multilinear expansion on the sign cube the degree is at most three. Simultaneous sign reversal preserves the trace by transposition and cyclicity, leaving just the constant and pair terms.

Write $L$ for the coefficient and trace functional defining $H$. For $a=i,b=j-i-1,c=d-j-1$, the mixed difference at all other signs positive is $L A^a D A^b D A^c(m)=4C_{i,j,d}$. On words of length $\ell$ modulo higher lengths, $A$ acts by the tensor power of its linear substitution $x\mapsto3x+2y$, $y\mapsto2x+3y$, $m\mapsto m+2x+2y$. Its linear eigenvalues are $5,1,1$ with a full eigenbasis. Thus $\prod_{h=0}^\ell(T-5^h)$ annihilates its action on that grade. Multiplying these polynomials over the retained grades gives a monic annihilator on the filtered space, even with repeated eigenvalues across grades.

The initial $c$ applications require grades 1–4 because two differences follow. The $b$ applications require grades 3–6, and the final $a$ applications require grades 5–8. The corresponding recurrence orders in $(a,b,c)$ are $(30,22,14)$. In gap coordinates the proposed pair coefficient is
$$
3200\,625^a125^b25^c(1-8c)-320\,125^a25^b5^c.
$$
It satisfies those same recurrences, including the repeated root $25$ for the linear factor in $c$. The verifier constructs the truncated substitutions independently of the formula, evaluates both sides on the complete $30\times22\times14$ initial grid and checks equality at all 9,240 positions. Univariate recurrence in each coordinate extends the identity to all nonnegative triples.

The all-positive reference $B_d=H_d(+1,\ldots,+1)$ has the analogous recurrence from grades 1–8, of order 44. The decoder evaluates it as a degree-eight polynomial in $5^d$ whose coefficients are at most quadratic in $d$. Its fixed table obeys the grade recurrence by the degrees and multiplicities of its terms. The verifier checks the first 44 values and exact divisibility of the common numerator there. Equality with the integer transfer sequence extends to every $d$. All matrix checks use carry-free integer packing. Through $u$-degree eight the $\tau$-degree is at most eight, and coefficients on $2n$ microletters are bounded by $2\cdot 2^8\binom{2n}{8}$ at degree eight. [Recurrence verifier](../experiments/verify_cnf_cubic_fivefold_moment.py) · [Certificate](../experiments/results/cnf-cubic-fivefold-moment/identity.json)

## Reading the digits and checking the physical input

After fixing $s_0=1$, divide $H-B_d$ by $64\,5^{d-1}$. A noninteger result rejects the input. Let $S_j=\sum_{i<j}s_i5^i$, $S_j^+=(5^j-1)/4$ and $F_j=2\,5^{d-1}(1-8(d-1-j))-1$. The quotient is
$$
\sum_{j=1}^{d-1} 5^{j-1}F_j(s_j S_j-S_j^+).
$$
At position $j$, the residue of the remaining quotient modulo five is zero for $s_j=1$ and two for $s_j=-1$, since $S_j\equiv S_j^+\equiv1$ and $F_j\equiv-1$. Subtract that term and divide by five. The decoder checks every residue and requires a final remainder of zero. It takes $O(d)$ operations on $O(d)$-bit integers, including validation. A record with fewer than $2^{d-1}$ possible values cannot distinguish the orbits sharing this band. Retaining $d-1$ orientation bits is sufficient after decoding. The degree, rule count and number of possible retained records measure different costs.

The scalar can be acquired directly from the signed physical layer of total degree $4n-4$. In the earlier homogeneous chart $G(a,\delta,\Delta)$ put $a=u^2$, $\delta=-r$, $\Delta=0$, $D_1=G_a$ and $A_2=G_{aa}/2$. On that layer weight $(i,j)$ by $(-1)^{\lfloor j/2\rfloor}r^{\lfloor i/2\rfloor}$ and sum into $R$ for even $i$ and $S$ for odd $i$. The substitution $x^2=r/s$, $y^2=-1/s$, $T^2=-r$ gives $G((s-u)^2,-r,-4\epsilon Ts)$ after scaling. Its $s^2$ coefficient is $R+TS$. Expanding both here and at $(a,\Delta)=(u^2(1+\tau^2),-u^2\tau^2)$ gives
$$
J_2=u^4 A_2+\frac{u^4(D_1+4u^2 A_2-R)}{16(1+u)}
       -\frac{\epsilon u^3 S}{8}.
$$
Only degrees 0–4 of $R$ and 0–5 of $S$ are needed. At $\Delta=0$ the equal-letter trace with trace parameter $a+2r$ and determinant $r^2$ is
$$
2r^n+\sum_{j=1}^n \frac nj\binom{n+j-1}{2j-1}r^{n-j}a^j.
$$
Substitution in the two-term trace recurrence verifies the coefficients and gives the required derivatives with bounded-order binomials.

On an ordered signed cycle, the existing independent-set transfer keeps at most eight edges with both endpoints unselected. Multiplication for one $x$-shore choice sends the even and odd components $(R,S)$ to $((1+u)S,-R)$ before its phase sign. Six Taylor coefficients per component suffice. The absolute coefficient bound $2\binom{8n}{8}(8n)^5$ for the completed paths allows signed radix extraction with $O(\log n)$-bit registers. Intermediate digits may use modular arithmetic because the final coefficient bounds ensure unique unpacking. Acquiring the entire band from an ordered cycle separately still costs up to $O(n^2\log n)$ bit work with the previous packed transfer.

With ordered sites, `recover_pair_mark_cycle(cycle, work, centered=True)` first finds the balanced tile frame and its unique equal pair in a valid pairing, rotates the mark to the front, and checks the full word against its inferred orientation sequence. This direct certificate bypasses measuring the coefficient layers on a recognized pure layout. Other inputs fall back to acquisition and checking. Calling the cycle decoder with its default options requests the earlier $r=2$ observation. When only a complete physical slice is supplied, the decoder extracts $H$ and the band, then regenerates and compares the entire slice to certify its answer. [Decoder routes](../experiments/cnf_cubic_pair_mark_decoder.py) · [Physical extraction](../experiments/cnf_cubic_pair_trace_rows.py)

## A family that defeats every fixed Taylor order

For even $k\ge0$, let $W_j$ be the parity of the number of set bits in $j$, $0\le j<\ell=2^k$. This finite Thue–Morse word is palindromic because reversing the index complements its $k$ binary digits. Its reverse complement is the other binary word obtained by complementation. The two fivefold expansions $\phi_+(W),\phi_-(W)$ share the full signed band.

At every $r$, their fourth-order row difference factors as
$$
(r-1)^4 r^{2\ell+1}(r+1)^3
(r^{2\ell+2}-1)(r^{2\ell+1}-1)
\prod_{h=0}^{k-1}(1-r^{2^{h+1}}).
$$
It is nonzero at $r=2$, and its order of vanishing at $r=1$ is **exactly $k+6$**. In particular at $n=5(2^k+1)$ pairs the required Taylor degree for distinguishing this pair in the fourth-order row grows as $\log_2(n/5-1)+6$.

For the factorization, use an arbitrary fine matrix $F=\left(\begin{smallmatrix}x&tf\\tg&y\end{smallmatrix}\right)$. Put $M=QPF$, $U=P^2F$, $V=Q^2F$. The coefficients of $t^0,t^2$ in $\operatorname{tr}(MUVVU-MVUUV)$ vanish identically. Its $t^4$ coefficient is
$$
rxy(r+1)(f-g)\big[(f+g)r(r-1)(r^2x+y)+(r^2x-y)^2-2ry(x-y)\big].
$$
The degree in $r$ is at most ten from the ten microletters, and the degree in each of $x,y,f,g$ is at most five. Independent multiplication checks the whole identity on the complete $11\times6^4$ interpolation grid. Nonnegative coefficients at those grid inputs fit the chosen radix, as the trace at $t=1$ is at most $2\cdot 11^{10}10^5$. Since the two lower coefficients vanish identically, $x,y,f,g$ can also be power series in $t^2$ and only their constant terms enter $t^4$.

For a palindrome $W$, these constants obey $x=r^{2\ell}$, $y=1$, $f+g=(x-1)/(r-1)$ and $f-g=(r+1)\sum_j(-1)^{W_j}r^{2j}$. The bracket reduces to $(r^2x-1)(r+1)(rx-1)$. For the chosen word the signed sum factors over binary digits into the displayed product. Substituting $t=(r-1)\tau$ finishes the proof. The first nonzero fourth-order differences measured at 85, 325 and 1,285 pairs were in Taylor degrees 10, 12 and 14. [Exact orders and coefficients](../experiments/results/cnf-cubic-fivefold-moment/composite.json)

There is also a lower bound for observing **all** transition rows through any fixed Taylor degree. Start with the fine matrices $A_0=P^2,B_0=Q^2$ and repeatedly form $(A_{j+1},B_{j+1})=(A_jB_j,B_jA_j)$. They are the matrices of the word and its complement. At $u=0$ both matrices are the identity. If $A_j-B_j$ is divisible by $u^{j+1}$, the commutator $[A_j-B_j,B_j-I]$ is divisible by $u^{j+2}$. The initial difference is divisible by $u$. Thus at stage $k$ their entire matrices agree modulo $u^{k+1}$ over $\mathbb Z[\tau]$. Applying the same fivefold construction to each matrix preserves this congruence. By reverse complementation, the two profiles after the first common positive lift are exactly the two profiles just separated at $r=2$.

The obstruction persists when the subsequent lift starts from **two different fine orbits**. Both fine words are palindromes of equal length. For such words the outer $r=2$ separator difference above is a nonzero common factor times the signed positional sum $\sum_j(-1)^{W_j}4^j$. This value distinguishes ordered binary words of a given length by uniqueness of base-four digits. The two separator differences are unequal. Hence at least one *common* separator choice retains distinct $r=2$ fourth-order values for the two words. Their shared band and their matrix congruence propagate through that lift. Both new words remain palindromes, so the argument iterates to arbitrary further depth. The implementation checked this construction through three fivefold levels and 32,125 pairs. A fixed Taylor order at one point loses information in this family. The single evaluation at a different point still distinguishes the constructed pair, using integers whose bit width grows with size.

## Coverage and comparable costs

| Input and starting point | Checked outcome |
|---|---|
| Supplied band and scalar at 390,625 pairs | 781,249 band entries and a 142-bit scalar yielded one 390,624-letter word in 4,687,690 metered steps. The existing band enumerator exceeded this cap. A second baseline sharing the cheap recognizer, the reference formula and uniqueness theorem tried compact orientations before expanding just the answer. It examined 29 of 128 records and took 4,688,578 steps. The band scan and the output dominate both compact routes here. |
| Already certified pure band, compact output at depth 64 | A trace transfer independently generated the 1,182-bit scalar in 6,268 steps with packed registers up to 93,247 bits. The decoder recovered all 63 free signs in 1,095 steps. This trial uses the compact description and excludes scanning a length-$5^{64}$ band or emitting the flat word. |
| Ordered signed cycles with cut and direction withheld | The direct recognizer recovered the unique 78,124-letter suffix on a rotated and reversed 625,000-site cycle in 6,972,704 steps. Computing the physical layers on the same input exceeded that cap. |
| Two independently shuffled 200-site signed graphs | After common graph recognition, direct layout recognition and recovery used 2,288 and 2,317 steps. Reading both layers from each same signed cycle and decoding used 117,171 steps. Both agreed with a separately generated 2,502-entry physical slice. The two fixtures exercise opposite seams and one inverted graph. |
| Shuffled, transposed and inverted raw control outside the pure family | Acquisition from 6,072 blocks and 17,915 variables gave the predicted coefficient and orbit. A separate physical walk reproduced the model count. This bounded raw control checks a different starting representation from the large band trials. |

Each explicit-output scaling trial charges expansion and checks the returned representative against a word independently indexed by its lags. The reference comparison in the benchmark is outside the solver's work cap. Generation of test inputs from a supplied layout is recorded separately from measurement acquisition. For the compact enumeration baseline the order of its search matters. It fit the same caps at depths one through three. When the input consists of the band and scalar, both compact routes use a fixed rule with $O(n)$ arithmetic work on the pure family, since even enumerating the $2^{d-1}$ sign records costs less than reading $n=5^d$ entries asymptotically. The digit inverse eliminates that enumeration for a compact, previously certified band. Its arithmetic registers use $O(d)$ bits in total and its sign list holds $d$ binary choices. Constructing the flat answer and recognizing the layout on a signed cycle each use $O(n)$ word slots. [Matched budgets and compact trials](../experiments/results/cnf-cubic-fivefold-moment/recovery.json) · [Graph and raw controls](../experiments/results/cnf-cubic-fivefold-moment/controls.json)

Outside the pure family we took every ambiguous root band through 14 pairs and the complete diagonal fibers of selected archived collision witnesses through 32 pairs. This yielded 388 different root bands at 12 sizes. One lift produced 1,552 orbits and 1,552 comparisons between different fine orbits. Seven pairs within fine orbits tied on $H$. Their fourth-order rows separated, and the evaluation at $r=2$ separated every pair in these 388 lifted bands. A further two and three levels on one ambiguous band each at 10, 12 and 14 root pairs gave 48 and 192 additional cross-root comparisons. Both scalars separated all pairs in those smaller trials. The constructed palindromes above give cross-root ties for bounded Taylor precision beyond that sample. Global sufficiency of $J_2(2)$ on recursively lifted arbitrary bands is open. [Census, witnesses and explicit counterexamples](../experiments/results/cnf-cubic-fivefold-moment/composite.json)

To reproduce the proofs and measurements from the repository root, run

```sh
python3 -m experiments.verify_cnf_cubic_fivefold_moment /tmp/fivefold-identity.json
python3 -m experiments.measure_cnf_cubic_fivefold_moment /tmp/fivefold-composite.json composite
python3 -m experiments.measure_cnf_cubic_fivefold_moment /tmp/fivefold-recovery.json recovery
python3 -m experiments.measure_cnf_cubic_fivefold_moment /tmp/fivefold-controls.json controls
python3 -m unittest solver.test_cnf_cubic_fivefold_moment
```
