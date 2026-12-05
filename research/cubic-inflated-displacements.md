# One displacement rule for every odd inflation

For the family with one exceptional connector in each half, the signed band and one marked quartic recover the layout for **every pair of distinct positions and every odd inflation**. Uniqueness survives one further repetition of any odd width with a self-reverse-complement separator. This includes adjacent exceptions, exceptions touching the mark or middle seam, and two contributions at exactly the same distance. From the positions and the inflation in binary, the decoder computes the first differing quartic bit using a constant number of arithmetic operations on $O(\log p+\log r)$-bit integers. A shuffled physical graph still requires recognition and acquisition. [Decoder](../experiments/cnf_cubic_three_site_windows.py) · [Measurements and certificates](../experiments/results/cnf-cubic-balanced-repetitions/inflated-displacements.json)

## What the two positions encode

Take an odd prime $p\ge5$, put $n=(p-1)/2$, and use the homogeneous lower core of length $p-3$ and marked flanks $01$ from the three-site construction. In the ordinary connector order, symbol 0 means $000$ and symbol 1 means $111$. Write $h_i=0^i1\,0^{n-i-1}$, and $W(i,o)$ for the layout whose order is $h_i h_o^*$, with star denoting reverse complementation. The positions are zero-based. The directed layouts $W(i,o)$ and $W(o,i)$ share their band. For $i<o$ they are the only two compatible orbits. This gives $\binom n2$ distinct ambiguous bands for this family and fixed band sign, plus $n$ singleton cases at $i=o$. Odd centered inflation preserves the complete fiber. [Band classification](cubic-prime-square-fibers.md) · [Word construction and earlier separated-position proof](cubic-three-site-windows.md)

At odd inflation $r$, put $A=2^{r-1}$, $\rho=4^r$, $K=\rho^3$, $V=K-1$, $y=\rho^{p-3}$ and $q=Ky=\rho^p$. Define the effective distance from the middle junction as $j=\max(1,n-o-1)$ and $m=\min(i,j)$. Start the zero-based bit index at
$$ b=2r\bigl(p(m+1)-3\bigr). $$
Add $2r$ if $i=0$ or $i=j$. Add $1+\nu_2(j)$ if $j<i$. In the remaining case $0<i<j$, add the smaller of $2r$ and $1+\nu_2(i)$ when they differ. If they agree, use the valuation of the explicit marked coefficient below. These cases exhaust all displacements. In particular a connector touching the middle seam acts at effective distance one.

## The first surviving trace and carry coefficients

Use the difference of $W(i,o)$ minus $W(o,i)$. Let $t$ be its marked quartic difference, $u$ its difference in the sum of the two clean quartics, and $h$ its carry difference. There are integers $T,U,H$ such that
$$ (t,u,h)\equiv q^m y(T,U,H)\pmod {q^m y^2}. $$
For either trace prefix let $d=1$ for the mark and $d=2$ for the sum of the two clean prefixes. In the matrix $J=U_\rho L_A\,\mathcal H\, U_A L_\rho$ write $x$ for its linear off-diagonal entry and $a_2,b_2$ for its quadratic diagonal entries. The prefix $\mathcal H$ is respectively the original mark or the sum of the two clean prefixes. The corresponding coefficient $T$ or $U$ is
$$
\mathbf1_{i=m}\,V\bigl(a_2-K b_2-d K V+(K+1-2iV)x\bigr)
+\mathbf1_{j=m}\,2dmV^3.
$$
The carry coefficient is $H=-\mathbf1_{i=m}A^2\rho^2V$. All three are computed from the same positions. Set $s=\rho A$, $l=A-1$ and $v=\rho-1$. The prefix parameters $(d,z,e)$ are $(1,2,1)$ for the mark and $(2,3,0)$ for the clean sum, with off-diagonal $z\tau$ and quadratic lower diagonal $e\tau^2$. Multiplying $P_0\mathcal H P_0^T$ for $P_0=U_\rho L_A$ gives
$$
x=4dsl+zs+dv,\quad a_2=8dslv+2zsv+dv^2,\quad b_2=4dl^2+2zl+e.
$$

**Derivation.** Treat $y$ as an indeterminate. In the basis $(0,1)^T,(1,\tau)^T$ the lower core is $F=\operatorname{diag}(1,y)$. Write $R=\operatorname{diag}(1,0)$ and $S=I-R$. Set $X=FU_K$, $B=FL_K=R+qS$ and $Z=FJ$. The first trace is
$$ \operatorname{tr}(Z X^i B X^{n-i-1}B^{n-o-1}X B^o). $$
In this basis $X$ has rows $(\ell,b')$ and $(yc',yd')$ with $\ell=1-V\tau^2$, $b'=-V\tau(1+\tau^2)$, $c'=V\tau$ and $d'=K+V\tau^2$. Write $X=\lambda P+(q/\lambda)Q$ with $P,Q$ its complementary projectors and $\lambda$ its unit eigenvalue. The unit root exists recursively in $y$, starting at $\ell$. All divisions defining the root and projectors are by units with integer inverses through degree four in $\tau$. The expansion therefore retains integer divisibility by the common factor $K^m$.

First suppose $c=n-o-1>0$. The term choosing the unit projector in all four long powers is the same in both orders. At $y=0$, $X,B,Z$ have image in the first basis direction and both $P,R$ act as the identity on it. Any term selecting a nonunit projector has zero trace there because $Q,S$ kill that direction. After extracting $q^m$, only the terms selecting a single exponent equal to $m$ can contribute at order $y$. This includes both such terms when $i=c\ge1$. When $i=0$ there is exactly one zero exponent.

For the contribution next to the mark write the first row of $Z$ as $(g,b_J)$ and its second row as $(yc_J,yd_J)$. Expanding $P=(X-(q/\lambda)I)/(\lambda-q/\lambda)$ to first order in $y$ gives
$$
\left.\partial_y\operatorname{tr}(ZQR)\right|_0= g b'c'/\ell^2-b_J c'/\ell,\qquad
\left.\partial_y\operatorname{tr}(ZPS)\right|_0=c_J b'/\ell .
$$
Rank-one multiplication weights the first derivative by $\ell^{n-2i}$ and subtracts the second weighted by $\ell^n$. In the original basis $J$ is symmetric with constant diagonal $(dK,d)$. Substituting its three entries $x,a_2,b_2$ in the derivatives and taking degree four gives the first term in the coefficient formula. The quadratic difference vanishes, cancelling the dependence on $n$.

For the junction term put $\beta=\operatorname{tr}(PS)=\operatorname{tr}(QR)$. Its coefficient at $y\tau^2$ is $-V^2$, since $\beta/y$ at $y=0$ is $(d'-K/\ell)/\ell$. The bracket multiplying $\beta$ at $y=0$ is $\ell^n(1-\ell^{-2c})\operatorname{tr}(ZPR)|_0$. Its quadratic coefficient is $-2cdV$ and its constant vanishes. This gives $2dcV^3$.

When $c=0$, merge the adjacent $X$ factors in the first order and the adjacent $B$ factors in the second. Their traces become $\operatorname{tr}(Z X^i B X^{n-i}B^{n-1})$ and $\operatorname{tr}(Z X^{n-1}B^{n-i}X B^i)$. The difference of their all-unit terms is exactly $q\,\lambda^{n-1}(\lambda-1/\lambda)\beta\operatorname{tr}(ZPR)$. After removing $qy$, its quartic coefficient at $y=0$ is $2dV^3$. The short power $i$ has the same mark derivative as before. The other powers have exponent at least two whenever $i\ge1$ and the middle term can enter at effective distance one. For $i=0$ only the mark derivative contributes at distance zero.

For the carry the first orientation code differs first at the exceptional triple after $i$ common connectors. The code counts upper letters, so the first difference is $-A\rho V q^i y$ modulo $q^i y^2$. The total of the two codes is fixed by the band, and the difference of the backward code and the competing forward code is $-A\rho\bmod y$ from the marked flanks. Their product differences therefore start with $A^2\rho^2 V q^i y$. Divide by $4^{rp^2}-1$, which is $-1$ modulo $q^m y^2$, to obtain $H$. [Orientation-code identities](cubic-three-site-windows.md#a-rule-based-on-two-counts)

## Why every width separates

The marked coefficient $T$ and center coefficient $C=U+9H$ are nonzero. For the mark-only contribution, both constants in the affine functions of $i$ are negative and both slopes are negative. For the junction alone the coefficients are positive. In a tie, both values at $i=1$ and both slopes are positive. The replay verifies the sign algebra over **all integer caps**. Each of the eight sign tests is a polynomial of degree at most 18 in $A$. Its forward differences at 1 are all nonnegative, with positive initial value. Newton's finite expansion in $\binom{A-1}{l}$ then proves positivity for every integer $A\ge1$. [Exact difference tables](../experiments/results/cnf-cubic-balanced-repetitions/inflated-displacements.json)

For $p\ge23$, both absolute values are less than $y$. Indeed $|a_2|\le8K$, $|x|,|b_2|\le2K$ in the displayed entries, and the trace and carry expressions give the common bound $64(p+1)\rho^9<\rho^{p-3}$. Thus the first differing bit is $b+\nu_2(T)$, and $|u+9h|\ge q^m y\ge(rp^2)^4$. For the last inequality already $4^{23-3}>23^8$. Increasing $p$ or $r$ preserves it by exponential growth at each step. The parent collision bound $8|t|\le4^{rp^2}(rp^2)^4$ excludes every outer width.

For primes 5 through 19 there are just 93 unordered pairs. For each, the replay finds the lowest nonzero monomials $cA^d$ of $T$ and $C$ by exact degree-18 interpolation. Once $r-1>\nu_2(c)$, each valuation is $d(r-1)+\nu_2(c)$. Every tail passes the strict bound $d(r-1)+\nu_2(c)<2r(p-3)$ with $d\le2(p-3)$, while $q^m y\ge(rp^2)^4$ persists as $r$ increases by two. The tail starts at inflation 9 for $p=5$ and at 5 for the other primes. All 188 smaller physical radices passed. Three cases needed the exact outer test after the cheap residue tests were inconclusive. Since the band has at most these two orbits, this proves uniqueness after every self-reverse-complement odd repetition. [Outer collision criteria](cubic-odd-copy-width-bound.md#how-a-finite-parent-check-covers-infinitely-many-widths) · [Small-prime replay](../experiments/measure_cnf_cubic_inflated_displacements.py)

## Precision, state and acquisition costs

For the marked prefix, the constant mark term has valuation $2r$. Substitution gives $-\rho(2A-1)^2(2A+1)V(128A^7+64A^6+32A^5+32A^4+16A^3+4A^2+1)$, with every factor after $\rho$ odd. Its slope is $-2V^2x$ with odd $x=(2A-1)(8A^3+2A+1)$. The tie slope is $2V^2(V-x)$, of valuation $2r+1$ since $V-x=4A^2(16A^4-4A^2+2A-1)$. These valuations give the bit rule above. A cancellation requiring evaluation of the actual coefficient is possible only when $\nu_2(i)=2r-1$, hence $r=O(\log p)$. Every other case bypasses construction of the cap. On a certified 23-connector descriptor the bit is $86r+1$ even for $r=10^{100}+1$.

The correction in the cancellation case can grow without bound at fixed inflation. Write the mark coefficient as $-2(2^{2r-1}E+iG)$ with $E,G$ odd positive integers. For any requested correction $d>2r$, choose $iG\equiv 2^{d-1}-2^{2r-1}E\pmod{2^d}$ and a large enough prime to put the junction farther away. This gives $\nu_2(T)=d$. The recorded descriptors realize corrections 9, 17 and 23 at inflations 1, 3 and 7.

A single local summary can also conceal **many** different bit positions. Give the rule the marked flanks, core, $p,r$, and the entire cyclic histogram through connector length $k$. Fix $o=\lceil n/2\rceil$ and vary $i$ from $k$ to $\lfloor n/2\rfloor-1$. For $1\le k<\lfloor n/2\rfloor$ each move leaves the isolated symbol surrounded by at least $k$ zeros in its half, preserving all those counts including the mark. The effective distances are the distinct $i$. Because $\nu_2(T)<2r(p-3)$, the first bits lie in disjoint intervals. Distinguishing them given the histogram requires at least $\lceil\log_2(\lfloor n/2\rfloor-k)\rceil$ additional bits in the worst case. This holds at every odd inflation. At $p=83,k=8,r=3$, twelve exact bit positions from 4,468 to 9,948 share the same 31 occupied histogram slots. This is a lower bound for a specified query on these summaries. It places no lower bound on deciding unrestricted SAT.

The same fixed rule scans $p^2-1$ root bits and $p-1$ connectors, recognizes the two exceptions and routes to one of three distance cases. The present implementation materializes the ordered connectors and checks both halves. With certified coordinates already supplied, the index uses $O((\log p+\log r)^2)$ schoolbook bit operations and $O(\log p+\log r)$ bits of working precision. Materializing a physical answer takes $O(rp^2)$ symbols. The shuffled-graph controls withhold the positions, root, inflation, complement orientation and copy count, extract the signed sites, and verify both candidates against independent acquisition of the full band and quartic. The public route also charges frame and repetition checks. Constructing the dense graph and extracting the ordered sites are common preliminary costs using an $O(V^2)$-bit representation.

| Input from shuffled signed sites | First differing bit | New steps | Exact mate fallback |
| --- | ---: | ---: | ---: |
| 121 pairs, adjacent to the mark | 18 | 11,815 | 14,391 |
| 169 pairs inflated by 3, adjacent positions | 139 | 51,125 | 57,849 |
| 121 pairs inflated by 9, equal distances | 360 | 115,182 | 126,588 |
| 289 pairs inflated by 3, touching the middle | 187 | 87,145 | 98,480 |
| 529 pairs inflated by 3, separated positions | 259 | 159,111 | 179,644 |

Both orbits have the tabulated costs. The baseline uses the same sites with the three-site shortcut disabled and omits the shortcut's recognition cost. It exhausted the new step allowance on every listed input. Two nested inflations by 3 gave the same result and cost as one by 9. On a seven-copy outer control both routes took 75,475 steps because the earlier width bound already applied. The replay also measures exact matrix powering from the same compressed positions, reusing powers across both candidates, and records the modular physical bit query separately from full acquisition. Exhaustive literal transfers through $p=29$ checked all three residues on 239 pairs at each of three inflations. [Reproducible driver](../experiments/measure_cnf_cubic_inflated_displacements.py) · [Measured work](../experiments/results/cnf-cubic-balanced-repetitions/inflated-displacements.json)

With positions supplied at $p=149,r=3,i=32,o=34$, the two leading contributions cancel at their common lowest bit. The formula found bit 29,491 in 120 steps. Exact transfer from the same coordinates took 3,207 steps and produced two 133,218-bit quartics. On the shuffled 12,696-vertex physical trial, querying bit 259 used 265-bit residues and 5,100,509 steps per graph. Acquiring the exact 3,181-bit quartic took 4,181,892 steps. The modular query pays for masking, whereas the site decoder can use the uniqueness certificate directly. On the out-of-family 121-pair neighbor-count example inflated by three, the chart declined and the exact fallback recovered both inputs separately. The attempted chart increased the cost per input from 41,579 to 42,021 steps.

**Boundary with two exceptions per half.** At $p=11$ keep mismatch positions 1 and 3. Add a shared exceptional symbol at position 0 in both halves before reflecting the second. The first distinguishing bit becomes $40r$ for every odd inflation. Moving that shared symbol to position 4 gives $38r+1$ instead. The exact marked difference polynomials in $A$ start at degrees 40 and 38 with coefficients $3\cdot2^{40}$ and $-2^{39}$. The replay checks every small radix before that term dominates and compares with literal traces. The singleton-position recognizer declines both cases. Extending it requires information about the shared positions as well as the mismatches. [Independent polynomial checks](../experiments/results/cnf-cubic-balanced-repetitions/inflated-displacements.json)
