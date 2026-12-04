# Recovering the missing cubic bits with two field pairs

In a recognized six-selector field refinement, suppose two selected data pairs have intrinsic exponents contained in $\{6,10,18,34\}$. If the columns at 10 and 18 are independent over $K=\mathbb F_{64}$, **those two pairs attain every compatible sign target**. The first and fourth columns may be arbitrary. The previous rule required the lowest slopes to supply all 18 ordinary cubic bits. The new rule also covers the cases where they miss one or six bits. It computes a single scalar specialization and returns a witness on the original labels. This closes the proposed $d_{34}=\lambda d_6$ family for every nonzero $\lambda$, under arbitrary invertible coefficient mixing and pairing. Other data pairs can be frozen at their initial feasible syndrome assignment. [Previous four-column closure](four-independent-field-pairs.md) · [Solver](../experiments/cnf_palette_cubic_row_field.py) · [Witnesses and resource ledger](../experiments/results/cnf-palette-cubic-quotient/build.json)

## Which information the lowest slopes miss

Write $D(t)=d_6t^6+d_{10}t^{10}+d_{18}t^{18}+d_{34}t^{34}$ for the intrinsic coefficient vector on the four data axes, $p(z)=z_0z_1+z_2z_3$ for their product and $\langle\ ,\ \rangle$ for its nondegenerate polar form. As in the preceding construction, remove the binary-linear part by translating an adjustable slope, account for the actual change of fixed product, and factor the high sign coefficients at $15,31,23,63$ with at most two clean pairs. A power-4 correction sets the short syndrome at 21 since $d_{18}\ne0$. At this point only the 18 bits of the ordinary cubic orbits $7,11,19$ remain modulo selector quadratics.

A slope increment $wt^2$ contributes $\operatorname{Tr}(\langle D(t),w\rangle t)$. Interactions with previously chosen slopes and its self-product are selector quadratics. Folding exponent 35 into orbit 7 gives the three free cubic coefficients

$$\big(\langle d_6,w\rangle+\langle d_{34},w\rangle^2,\ \langle d_{10},w\rangle,\ \langle d_{18},w\rangle\big).$$

Use the absolute trace pairing on $K^3$. The binary characters $(x,y,z)$ annihilating the displayed image satisfy

$$d_6 x+d_{34}x^{32}+d_{10}y+d_{18}z=0.$$

Let $U=\operatorname{span}_K(d_{10},d_{18})$ and let bars denote projection to $K^4/U$. Independence means $y,z$ are uniquely determined by $x$ when $\bar d_6x+\bar d_{34}x^{32}=0$. This gives the following exhaustive partition. The counts in the last column are ordered pairs $(\bar d_6,\bar d_{34})$ for each fixed independent pair of middle columns.

| Projected outer columns | Missing bits $h$ | Ordered projection pairs |
|---|---:|---:|
| Independent, or exactly one is zero | 0 | 16,519,230 |
| Both nonzero on the same field line | 1 | 257,985 |
| Both zero | 6 | 1 |

In the middle row $\bar d_{34}=\lambda\bar d_6$, with $\lambda\ne0$. The kernel consists of $0$ and $\lambda^2$ because $\gcd(31,63)=1$. For the originally proposed case $d_{34}=\lambda d_6$ with $d_6,d_{10},d_{18}$ independent, the missing functional is exactly $\operatorname{Tr}(\lambda^2 C_7)$ on the remaining cubic coefficient $C_7$. In the last row every $x\in K$ occurs. Each projected pair has $64^4$ lifts and there are $(64^4-1)(64^4-64)$ ordered independent middle columns. The verifier enumerated all 64 possible $x$ on each of the 67 simultaneous field-basis orbits of ordered projected pairs. These are counts of coordinate profiles on this family. [Exact integer partition](../experiments/results/cnf-palette-cubic-quotient/build.json)

## Generating one completion

Let $X$ be the remaining $h$-dimensional cubic quotient and let $H(c)$ be the class of $\operatorname{Tr}(ct^7)$. The preceding character equation shows that $H:K\to X$ is onto. Indeed a character annihilating $H(K)$ has $x=0$, hence $y=z=0$.

Additional power-4 slopes $vt^4$ preserve the fixed short syndrome whenever $\langle d_{18},v\rangle=0$. This field hyperplane has dimension three and one-dimensional polar radical $K d_{18}$. Choose $P,Q$ in it with $\langle P,Q\rangle=1$. The solver forms a basis of the hyperplane from the recovered column and normalizes its first pair with nonzero polar. No coordinate description of this plane is supplied.

Try the slope $(aP+bQ)t^4$. Its effect modulo the free low slopes and selector quadratics has the form

$$A(a)+B(b)+H(ab).$$

Here $A,B$ are binary-linear for the fixed seed, including the square contributions $p(P)a^2,p(Q)b^2$. The only mixed term is $ab\,t^7$ because the polar of $P,Q$ is one. All other terms preserve the prescribed high layer. It suffices to find one $a$ for which $b\mapsto B(b)+H(ab)$ spans $X$.

* For **one missing bit**, use $a=0$ if $B$ has any nonzero column. Otherwise use $a=1$, which supplies $H$.
* For **six missing bits**, $H$ is an isomorphism. Recover the binary-linear map $L=H^{-1}B$ from its six columns. A scalar is forbidden exactly when $a=L(b)/b$ for some nonzero $b$. There are at most 63 forbidden scalars and 64 choices. If $L(b)=k b^2+c b$, the choice is immediate after checking six basis values. Use $a=c$ for $k\ne0$, or any $a\ne c$ for $k=0$. For other maps the solver computes the 63 ratios, marks them in one 64-bit mask and selects an unmarked scalar.

In both cases the solver builds the system for the selected scalar once, solves for $b$ and finishes the power-2 correction by binary elimination. Its interaction with the new power-4 slope has exponent 5 and is absorbed into the final selector quadratic. The constructor recomputes the original physical products on all labels and checks the selector degree. One clean factorization, up to 24 short-syndrome generator words, 24 low-slope columns, six right-plane words, six product words and at most one left-plane word suffice. Bounding the binary eliminations by 46 pivots and using 64 labels in the field loops gives fewer than 400,000 charged operations inside this correction, after chart and syndrome acquisition. [Constructor](../experiments/cnf_palette_cubic_row_field.py) · [Physical routing](../experiments/cnf_palette_six_field_syndromes.py)

## Why a fixed scalar catalog can need all 64 entries

Fix the plane-selection and initial syndrome convention above and require that the resulting map span **every** missing cubic value for that seed. Each of the 64 scalars is the sole successful full-rank choice on an actual input. For desired scalar $r\ne0$ take $\alpha=1/r$, $d_{10}=e_2$, $d_{18}=(1,1,0,\alpha)$ and $d_6=d_{34}=0$. Choose a target whose difference from the fixed product is $\operatorname{Tr}(t^{21})$. For $r=0$ take $\alpha=1$ and zero difference. The high seed is zero. The initial syndrome correction is $e_0t^4$ in the nonzero case and zero otherwise.

The implementation's plane has $P=e_2+\alpha e_0$ and $Q=(e_0+e_1)/\alpha$. The low slopes freely supply orbits 11 and 19. At fixed $a$ the remaining orbit-7 coefficient as $b$ changes is

$$\alpha^{-2}b^2+(r+a)b$$

up to its value at $b=0$. Its binary rank is six at $a=r$ and five at each other scalar. Thus an input-independent catalog promising a full-rank map on this plane needs every entry, while the formula selects the correct one from the data. A deficient map can still fit an individual target. The experiment interpolated orbit 7 directly on the original field labels for all $64\times64$ fixture/scalar combinations and six basis inputs per combination. An ascending scan stopping at the first full-rank scalar would specialize 2,080 times across these 64 fixtures. The generator specialized 64 times. [Physical catalog verification](../experiments/measure_cnf_palette_cubic_quotient.py)

There is a separate, all-size memory statement. With support confined to these four exponents, take $m$ designated disjoint two-pair blocks and ask whether any block has independent $d_{10},d_{18}$ after arbitrary future additive updates. Exactly **$48m$ bits** suffice and are necessary for exact deterministic retention of this predicate. Store each $4\times2$ middle-column matrix. For distinct tuples $A,B$, choose a block $j$ and coordinate $v$ with $(A_j+B_j)v\ne0$. Choose an injective $T:K^2\to K^4$ taking $v$ to that vector. A common update $B_j+T$ in block $j$ and $A_i$ elsewhere makes every block in the first tuple deficient and block $j$ in the second injective. This separates all $2^{48m}$ retained states. All 320 replayed pairs at one through sixteen blocks had the same answer before the update and different answers afterwards. Reconstructing optimal witnesses still uses the outer columns and the phase.

## Measurements and remaining boundary

* The saved eight-trial decline now reaches its one-miss optimum on the original orientation. The checked miss is label 9 and the charged work is 545,826. On 222 further translated, mixed targets, including both values of the missing bit for each nonzero $\lambda$, both solvers found all optima. Total work fell from 178,701,074 to 117,364,070 operations. Peak storage rose from 11,456 to 16,346 logical words. In a separate sweep of all 32 absolute syndromes at each positive codimension, the previous solver declined twice. The construction checked all 64, including those two.
* Three 30-bit source-polynomial cases withheld the field coordinates. The densely mixed one-bit case used 3,243,556 operations for acquisition and selector recovery, 993,231 for solving and lifting, and 635,894 for checking the physical source. The densely mixed six-bit case used 4,856,332 in total. The sign-equation scan exhausted its identical 24-million-operation allowance in all three cases.
* The same two selected pairs finished 127 additive updates at 2, 8 and 32 total pairs in the supplied-chart tests. The remaining pairs carried arbitrary coefficients. With the six-bit quotient at 32 pairs the reconstructed summary used 3,712 bits. Balanced and left-deep trees both used 126 additions and 1,956,508 total operations, against 2,612,244 with the previous solver. Their join-only peak storage was 7,894 and 8,498 words at depths 7 and 126.
* Dependence of $d_{10},d_{18}$ removes the surjectivity argument for $H$. For example, take independent $d_6=e_0,d_{18}=e_2$ with $d_{10}=d_{34}=0$ and target $\operatorname{Tr}(t^{11})$. The zero high seed followed only by power-2 and power-4 changes can generate exponents $3,5,7,9,19,21$, none in orbit 11. The ordinary solver finds a verified perfect fit using its unrestricted slopes. A second control uses all four exponents, with $d_{34}=e_0,d_6=e_1,d_{10}=d_{18}=e_2$. A seed $e_0t^8$ gives binary image rank 41 including selector quadratics and excludes a saved target. The zero seed gives rank 42 and returns an explicit perfect fit on the same input. The replay verifies that every nonlinear interaction of the allowed low slopes belongs to their linear image modulo selector quadratics, so the exclusion holds for every low choice under the first seed.

For the next construction, let $d_{10}=\mu d_{18}$ and assume $d_6,d_{34},d_{18}$ independent. The character equation now gives $x=0,z=\mu y$, so the outstanding field coordinate is $C_{11}+\mu C_{19}$. On $\langle d_{18},v\rangle=0$, a power-4 change after a fixed high seed has projected variation $\langle d_{34},v\rangle^2+\langle B_8+\mu B_{16},v\rangle$, where $B_8,B_{16}$ are its slope coefficients. This follows by folding exponent 37 into orbit 11 and 13 into orbit 19. If the two linear forms on the hyperplane are independent, their sum with the indicated square covers the field. This identifies which vector to move when changing the high seed. The implemented guarantee in this report requires independent middle columns.

Run `python3 -m experiments.measure_cnf_palette_cubic_quotient /tmp/cubic-quotient.json` to reproduce the ledger. [Full results](../experiments/results/cnf-palette-cubic-quotient/build.json) · [Regression tests](../solver/test_cnf_palette_cubic_quotient.py)
