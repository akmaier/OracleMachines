# One quartic inverse for growing odd copy counts

The signed band and one exact child quartic determine the marked layout for **every self-reverse-complement separator at every odd copy count from 3 through 3,002,399,751,580,329**, at every parent circumference $m\ge2$. Every odd width is covered if the parent is any odd inflation of a root of circumference at most 25 or of prime circumference, including inflation by one. [Inflation theorem](cubic-odd-inflation-fibers.md) · [Prime-square closure and 25-pair certificate](cubic-prime-square-fibers.md) At arbitrary size, uniqueness also follows whenever $4(4^m)^2\ge q(9q+1)$. A single polynomial-time procedure lists every compatible orbit with the copy count withheld, using at most linearly many carry checks in the remaining region. [Width bound and parent certificate](cubic-odd-copy-width-bound.md)

The input is the measured band and quartic at $r=2$ on the same marked cycle. The output is the child word up to reverse complementation. This is a result about an observable SAT-cycle representation. The reduction of arbitrary CNF to instances carrying these observations remains a separate question. [Finite-scheme partition](finite-sat-schemes.md) · [Earlier five-copy proof and code conventions](cubic-fivecopy-separators.md) · [December 5 three-copy proof](pequalnp-watch.md#5-december-2026-noon--which-histories-can-share-a-state)

## What forces the parent band

Let $q=2k+1$ and let $\sigma$ be a word of $2k$ bits equal to its reverse complement. A child consists of $q$ copies of the same $m-1$ bits, with $\sigma$ between them. The mirrored differences at positions $jm$ determine the separator because its two bits on every mirrored pair differ. Verify its crossing counts on the multiples of $m$. At lag $m$, the separator alone accounts for all crossings. Any other nonconstant coset would contribute at least one, so every realization of the measured band must repeat at those positions. For a lag congruent to $j\ne0\bmod m$ the crossing count is $qT_j+k(1+s_j)$, where $T_j$ and $s_j$ are the parent crossing and mirrored difference. The decoder checks this periodicity and recovers the inner counts by division. With $q$ hidden it tries the odd divisors of the observed circumference. Any successful structural check forces that chart on all possible answers. Multiple charts can describe the same word. In the 252-pair trial, the generator used 21 copies and the decoder recognized seven. Both descriptions recovered the same layout. [Recognition and verification](../experiments/cnf_cubic_pair_mark_decoder.py)

## How one computation generates the scalar equation

Write $D=4^m$, $x=D/4$, $c=D+1$ and $\Phi=1+D+\cdots+D^{q-1}$. In the preceding five-copy proof, $F$ is the parent matrix and $A=UF,B=VF,Z=MF$ are the three block matrices of determinant $D$. Their traces are $p,b,t$. Use $z=\tau^2$ and let $v=\operatorname{tr}(AB)=pb-x(8-9z)$ and $\ell=8-2z$. The parent band supplies $s=f+g$ and $r=t_1-2s-1$, where $f,g$ are the radix-four codes for the two orientations and $t_1=[z]t$. It also supplies
$$
y=(xr)\bmod(D-1),\qquad fg=y+(D-1)h,\qquad 0\le h<D/16 .
$$
The clean traces start at $c$ with coefficients $p_1=r+3g,\ b_1=r+3f$. The lower diagonal coefficient $L=(4fg-r)/(D-1)$ increases by four for each increment of $h$.

Track twice the traces of $ZW$ times $I,A,B,AB$, truncating each trace after $z^2$. Initially $W=I$ and the four entries are $2t$, $2(tp-x\ell)$, $2(tb-x\ell)$ and
$$
K=t(pb+v)-x\ell(p+b)+3xz\big[(1-D)+(2L-r-4s-3)z\big]\pmod {z^3}.
$$
Append each separator letter to $W$. Rightward extension of the trace functional uses only the following products, from Cayley–Hamilton and polarization:
$$
A^2=pA-DI,\quad B^2=bB-DI,\quad BA=(v-pb)I+bA+pB-AB,\quad BAB=vB+DA-DpI .
$$
The first entry after the last letter is twice the measured trace. Its $z^2$ coefficient is $2J$. The program has two letter transitions and keeps twelve coefficient slots per probe. [Transfer implementation](../experiments/cnf_cubic_balanced_repetitions.py)

The unknown parent quartics $t_2,p_2,b_2$ contribute $2\Phi(t_2+kp_2+kb_2)$. To see this, any perturbation beginning at degree two interacts only with constant terms in the transfer. Replace each constant block by the diagonal matrix with entries $D,1$, perturbed at degree two by $(D,-1)e/(D-1)$ for a desired trace increment $e$. This reproduces the one-, two- and three-block initial traces and the product identities through that variation. In particular a varied factor in a product of length $j$ contributes $(D^j-1)e/(D-1)$ to its trace. Thus setting the three quartics to zero preserves $2J\bmod\Phi$.

At fixed $L$ the remaining quartic is quadratic at most in $f$, with $g=s-f$. It is symmetric in $f,g$. Indeed reversing multiplication and exchanging $A,B$ preserves the algebra above while interchanging $p,b$. It fixes the basis element $AB$ and the initial trace $K$. A self-reverse-complement word is fixed by this operation. The result is affine in $fg$ and separately affine in $L$, which occurs first at degree two. Write $T(f,L)$ for the zero-parent-quartic probe and $L_0=(4y-r)/(D-1)$. Then
$$
\begin{aligned}
\beta&=[T(0,L_0)-T(-1,L_0)]/(s+1),\\
C&=T(0,L_0)+\beta y,\\
S&=(D-1)\beta+T(0,L_0+4)-T(0,L_0),\\
2J&=C+Sh+2\Phi(t_2+kp_2+kb_2).
\end{aligned}
$$
Here the three probes evaluate a polynomial and the value $f=-1$ is a formal substitution. Only two first-order changes can produce the quadratic coefficient in $f$. Consequently $\beta$ depends on $D$ and the separator alone. The increment from $L_0$ to $L_0+4$ also depends only on the constant transfer. This permits certification of the multiplier $S_\sigma(D)$ independently of the parent band.

The integer congruence has period $P=\Phi/\gcd(\Phi,S)$. After checking divisibility by the gcd, the inverse tests the admissible carries in one residue class modulo $P$. For each carry, $s^2-4fg$ must be a nonnegative square, and the recovered code must have valid radix digits. It regenerates the parent band and the full physical child quartic for every emitted word. If the admissible list is longer than the entire labeled parent space, it can instead enumerate that smaller space. A scalar changed by $\Phi$ gives the same congruence and can fail exact checking. [Exact identity, modular aliases and full-slice controls](../solver/test_cnf_cubic_balanced_repetitions.py)

## Earlier polynomial bound and bounded-width certificates

The original three-probe proof established the following bounds. They also justify the independent coefficient checks below.

1. **Its endpoints differ.** $S_\sigma(X)$ is an integer polynomial of degree $q-1$, with leading coefficient $18k$ and constant coefficient $-18k$. To compute $\beta$, retain just the two changes linear in $f$ by setting $p=c-3u,\ b=c+3u,\ t=c$, $v=pb-2X$, $x\ell=2X$, and $\Delta=0$. Then $\beta=-[u^2]T$. At $X=0$ the product trace is $2(1-3u)^k(1+3u)^k$. At top total degree in $(X,u)$ it is $2X(X-3u)^k(X+3u)^k$. In both cases the traces multiply: every determinant or pair correction replaces two factors of degree one by a term of degree at most one, disappearing at top degree, and these corrections vanish at zero. Thus $\beta$ has degree $q-2$ with both endpoints $18k$. The other term of $S$ is $6X$ times the coefficient of $AB$ in the constant reduction of the separator. That coefficient has degree at most $q-3$ by the same product identities. All these specialized recurrences have integer coefficients.
2. **Its size on the unit circle is polynomial in $q$.** At constant order put $\delta=X-1$, $P_A=(A-I)/\delta$ and $P_B=(B-I)/\delta$ for $X\ne1$. The product relations give $P_i^2=P_i$ and $P_iP_jP_i=P_i$. Every nonempty product of these projections reduces to its first and last projections multiplied together. Expand a constant word of length $l$ in factors $I+\delta P_i$. Grouping selected positions by their first and last gives
   $$
   I+\delta\sum_iP_i+\delta^2\sum_{i<j}X^{j-i-1}P_iP_j .
   $$
   In the four-element basis, $\delta P_i$ and $\delta^2P_iP_j$ have uniformly bounded coefficients for $|X|=1$, including by continuity at $X=1$. Multiplication by a basis element is also bounded there. Every constant segment therefore has transfer norm $O((l+1)^2)$. To evaluate $S$, take $s=r=0$ and use the three probes at $f=0,-1$ and $L=0,4$. The nonconstant letter and initial coefficients are bounded by absolute constants on the unit circle. A degree-two coefficient selects at most two nonconstant factors, leaving at most three constant segments and $O(q^2)$ choices. Hence $|S_\sigma(X)|\le C_0 q^8$ for one absolute $C_0$ independent of the order.
3. **Some factor of the geometric sum constrains the carry.** The polynomial $\Phi(X)=1+X+\cdots+X^{q-1}$ has simple roots of unity and no rational root for odd $q$. It cannot divide $S_\sigma$, since they have the same degree but only $\Phi$ has equal endpoints. Take a monic irreducible factor $H$ of $\Phi$ missing from $S_\sigma$. Its degree $e$ is at least two. The determinant of multiplication by $S_\sigma$ on $\mathbb Z[X]/H$ is a nonzero integer $R$, the product of $S_\sigma$ over the roots of $H$. The adjugate gives an integer polynomial multiplying $S_\sigma$ to $R\bmod H$. Thus $\gcd(H(D),S_\sigma(D))$ divides $|R|$, which is at most $B^e$ for any upper bound $B$ on $|S_\sigma|$ on the unit circle. Since $|H(D)|\ge(D-1)^e$ and $H(D)$ divides $\Phi(D)$, the actual carry period is at least $((D-1)/B)^e$.

If $D\ge4B^2$ with $B\ge1$, the period is at least $D$ and at most one admissible carry survives. Otherwise take $B=\max(1,C_0q^8)$: the entire carry range has polynomial length in $q$. The decoder uses the actual gcd and needs neither $C_0$ nor any factorization. This proves polynomial-time exact listing across **all** odd widths, including composite ones. The [signed-correlation proof](cubic-odd-copy-width-bound.md) sharpens this bound. With input circumference $n=mq$, divisor recognition uses $O(n+n\tau(n))$ integer operations where $\tau(n)$ is the divisor count. After recognition there is one $q-1$ letter trace pass, one $q-1$ sign-correlation pass and one modular solve, followed by at most $O(1+q)$ candidate checks. Each check uses polynomial bit time in $n$. Trace and correlation intermediates have $O(n+\log n)$ bits. The band has $O(n)$ entries and storing $b$ emitted words takes $O(bn)$ bits apart from container overhead. For a fixed starting circumference and any sequence of certified odd widths, one outer inversion already returns the entire nested word. Parsing a specified chain then costs a geometric sum of its lengths.

## Independent checks on small widths and measured costs

For each supplied separator the driver generates the integer coefficients of $S_\sigma$ and checks them by evaluation at $q$ distinct multiples of four, valid by the degree proof. The coefficient absolute sum $B$ bounds $|S_\sigma|$ on the unit circle. It checks $P\ge D/16$ directly for every $D=4^m$, $m\ge2$, below $4B^2$. Together with the large-$D$ proof this certifies **4,094 separator words** over all eleven odd widths from 3 through 23. There were 43,878 small-modulus checks. For width seven, the largest coefficient norm was 522 and the finite checks ended by $m=10$. The driver needs exponentially many orders to certify an entire width this way. Inverting one observed order generates only its own transfer.

The seven-copy census recovered 16,624 distinguishable orbits from 32,752 labeled templates through parent size 12. An independent scan of all 1,056,768 child words at circumferences 14 and 21 found no outside competitor on a template band. At fixed root size $m_0$ and depth $d$, the seven-copy family has $8^d(2^{m_0-1}+F)/2$ distinct layouts, where $F=2^{(m_0-1)/2}$ for odd $m_0$ and zero otherwise. Each separator is fixed by reverse complementation, and the root determines whether the whole labeled description is fixed. The number of layouts grows even though the inverse keeps the same transitions.

| Input | Child pairs | Steps to acquire band and scalar | Verified inverse with width withheld | Parent search at the same cap |
|---|---:|---:|---:|---|
| Known ambiguous primitive parent, seven copies | 84 | 2,664 | 7,286 | Finished in 6,117 |
| Dense mirrored parent, seven copies | 896 | 29,460 | 70,613 | Exhausted |
| Dense mirrored parent, seven copies | 14,336 | 468,780 | 1,114,737 | Exhausted |
| Four mixed levels, alternating seven and three copies | 5,292 | 165,848 | 425,591 | Exhausted |
| Small parent, 127 copies | 1,524 | 47,784 | 124,946 | Finished in 95,397 |

Both searches receive the same observations and recognize the chart. The baseline uses the existing complete parent-band inverse, expands a parent orbit, checks its child quartic, and is allowed to stop at the first correct word. The data also record the cost with the actual copy count supplied. Counts are charged integer operations with a conservative division allowance for modular inversion. Compared to the three-probe inverse, the one-probe calculation reduced the 127-copy recovery from 142,728 to 124,946 steps. The small-parent enumeration baseline was still cheaper at 95,397.

On two independently shuffled 2,784-vertex graphs, including a complemented graph, the direct check from signed sites cost 31,781 steps in each case. Acquiring the band and quartic from the same sites cost 1,436,064, followed by 28,857 to recover the word. All three of parent size, width and order were withheld. For a 7,192-vertex trial outside both the parent census and the original width-23 range, the direct check took 80,152, compared with 3,712,796 for acquisition and 67,980 for inversion. Both arms share graph-chart extraction. For these single-cycle inputs the two background checks and the component walk use $O(V)$ operations on up to $V$-bit adjacency masks, plus sorting and linear-time least rotation. This is $O(V^2)$ bit work and storage for the dense $V$-row input. The step counts begin at the resulting signed sites. [Complete budgets, seeds and width certificates](../experiments/results/cnf-cubic-balanced-repetitions/build.json) · [Reproduction driver](../experiments/measure_cnf_cubic_balanced_repetitions.py)

The remaining uniqueness question requires composite $m\ge24$ and $q(9q+1)>4(4^m)^2$. A short modular period by itself would show only that the carry test admits aliases. A collision requires two distinct valid parent codes on the same band whose children have exactly the same quartic. Primitive marked words can still share their complete original profile; the extra child observation must be independently available.
