# Three mixed pairs suffice at six field selectors

Every recognized six-selector field refinement attains the five-bit optimum with **three total data pairs**, even when both sides of all three pairs carry corrections. The previous sufficient count was four. The proof covers every compatible sign target, including the higher-degree residual left by freezing other pairs. It also provides a test for two pairs. Among the 210 four-exponent supports with four independent coefficient columns, 172 pass the two-pair existence test. These results concern nearest-quadratic witnesses for the promised SAT palette family. The general two-pair question remains open. [Earlier four-pair result and source model](conditional-field-slopes.md) · [Constructor](../experiments/cnf_palette_field_fiber.py) · [Measurements and witnesses](../experiments/results/cnf-palette-three-mixed-field/build.json)

## Freeing the low slopes on both sides

Let $K=\mathbb F_{64}$, let $H$ be the 58-dimensional clean sign space at zero constant, and let $g\le5$ be the dimension of the attainable dirty syndrome space modulo $H$. Choose a minimum-error target and first solve its syndrome. After including those slopes in the two data coefficients $P_i,Q_i$ and subtracting their actual products, the required change is a clean word $f$. Every field slope is binary-linear, with powers $1,2,4,8,16,32$.

On each right side fix an increment $C_i$ at the four high powers. Allow a further low increment $c_i t^2$ along with **all** left slopes $B_i$. The interaction $\operatorname{Tr}(B_i c_i t^2/t)$ is a selector quadratic. The solver can therefore solve simultaneously for the low increments, the left slopes and a selector quadratic by binary elimination. It then adds this interaction back to the selector and verifies the physical witness. A right increment at power 1 contributes only selector quadratics for quadratic data. Thus this parameterization includes a representative of every attainable sign correction.

Let $S$ be the syndrome space of the free-left and low-right columns before fixing $C$, and $q=\dim S$. Restrict the high right increments to those with the syndrome of $\sum_i\operatorname{Tr}(P_i C_i/t)$ in $S$. This homogeneous kernel has dimension at least $24n-5$ for $n$ selected pairs. Each trial in it has the correct residual syndrome for the remaining linear system. The solver uses a deterministic permutation to replay the trials. The four-pair route and the deterministic three-one-sided construction remain available. [Solver integration](../experiments/cnf_palette_six_field_syndromes.py)

## Counting the remaining characters

For a binary sign-table character $\chi$ vanishing on selector quadratics, write $m_e=\sum_{t\ne0}\chi(t)t^e$. Squaring rotates the exponent. On products of binary-linear slopes the character is represented by the symmetric field matrix

$$M=\begin{pmatrix}
a^2&y&z&a\\y&b^2&h&b\\z&h&c^2&c\\a&b&c&\epsilon
\end{pmatrix}.$$

The six field moments at $7,15,31,11,19,23$ are $a^2,b^2,c^2,y,z,h$ respectively. The other moments are $u=m_{21}\in\mathbb F_4$, $v=m_{27}\in\mathbb F_8$ and $\epsilon=m_{63}\in\mathbb F_2$. Together these are all 42 binary coordinates of the character. For any dirty coefficient $D$, define $F_j(D)=\sum_{t\ne0}\chi(t)t^{2^j-1}D(t)$. A surviving character must have $F_1(D)=0$ on **both** sides because the low slopes are free. The power-1 condition holds automatically.

Write $d_e$ for the column of intrinsic coefficients of **all selected sides** at exponent $e$. Put $x=a^2$. All low constraints hold precisely when the binary-linear map $L$ on 20 bits vanishes.

$$
L(x,y,z,u)=d_6x+d_{34}x^{32}+d_{48}x^{16}
+d_{10}y+d_{24}y^8+d_{36}y^{32}
+d_{12}z^4+d_{18}z+d_{40}z^{32}+d_{20}u.
$$

This follows by reading $m_{e+1}$. Let $k$ be its binary rank, $k_0$ its rank at $x=0$, and $k_u$ its rank when only $u$ varies. Write $T=2^{20-k}$, $T_0=2^{14-k_0}$ and $U=2^{2-k_u}$. Here $k_u$ is either zero or two. With $s=64$, the numbers of remaining characters of each field rank after this low constraint are

$$
N_0=8U,\qquad
N_1=8(T-T_0+s^2U),\qquad
N_2=8\big(s^2T+(s^3-1-s^2)U\big),
$$
$$N_3=8s^3T-N_1,\qquad N_4=8s^3T-N_2-N_0.$$

For $\epsilon=1$ the rank is one precisely when $y=ab,z=ac,h=bc$. Given $a\ne0$, one choice of $b,c,h$ works. At $a=0$ it requires $y=z=0$, leaving $s^2$ choices. The remaining matrices have rank three. For $\epsilon=0$ and $a\ne0$, rank two requires $h=(b/a)z+(c/a)y+bc$, giving $s^2$ choices. At $a=0,(y,z)\ne(0,0)$ the condition is $cy+bz=0$, again giving $s^2$ choices including the alternating matrices with $b=c=0$. At $a=y=z=0$ there are $s^3-1$ rank-two choices and one zero matrix. The others have rank four. Every count includes eight choices of $v$. An independent elimination over $K$ exhaustively checked 1,572,864 matrices across the three cases for $a,y,z$. [Counting implementation](../experiments/cnf_palette_low_field_characters.py) · [Independent replay](../experiments/measure_cnf_palette_three_mixed_field.py)

There is a second restriction on rank-one characters with $a=0$. Their matrix kills the coordinate at slope power 4. For a character that kills the free-left system, $F_2(Q_i)$ must vanish on the right coefficients. For a nonzero bias of the full two-sided construction, $F_2$ must vanish on both sides. Reading $m_{e+3}$ with $a=0$ gives

$$d_{12}b^2+d_{36}(b^2)^{32}+d_{48}(b^2)^{16}
+d_{20}bc+d_{40}(bc)^{32}+d_{18}u+d_{24}v=0.$$

When $b\ne0$, $b^2,bc$ are independent field variables apart from $b^2\ne0$. At $b=0$, $bc=0$ and $c$ is arbitrary. The implementation counts both cases by binary ranks after restricting $u$ by $d_{20}u=0$. It tries the orientations of the selected pairs and retains the best bound. The replay compares both moment expressions with direct character sums on the 63 original labels.

## From counts to witnesses

For a clean character of field rank $j>0$, failure to span the free-left system imposes an affine field equation of rank $j$ on each high right increment. Before conditioning its probability is at most $64^{-nj}$. Every character on the space above $S$ has $2^{5-q}$ extensions to the full sign space. Conditioning the high increments costs at most $2^{g-q}$, because the total syndrome dimension is at most $g$. Nonzero functionals on $S$ that vanish on $H$ cannot annihilate the columns generating $S$. The probability that a uniformly drawn trial fails to span is therefore at most

$$2^{g-5}\sum_{j=1}^4 N'_j\,64^{-nj},$$

where $N'_1$ uses the right-side rank-one restriction and $N'_j=N_j$ for $j>1$. A bound below one proves attainment of every compatible target and gives an expected-trial bound for **independent uniform** draws.

A second test proves existence even when that span bound is inconclusive. In the full map with all left and right slopes independent and uniform, a character of rank $j$ has bias of absolute value $64^{-nj}$ or zero. Averaging over the left slopes first imposes $M c_i=A_i$ for each right slope. Averaging over translations in the kernel of $M$ then forces the left-side compatibility as well. A clean-rank-zero character is constant on every attainable output exactly when it kills the entire dirty slope image. There are $2^{5-g}$ such characters, each contributing $+1$ to the Fourier count for a syndrome-compatible target. The sum of the absolute contributions from the other characters is bounded by the same rank sum, now using **both** sides for $N'_1$. If the normalized sum is below one, the number of representations is positive for every compatible target. The deterministic kernel enumeration and linear reconstruction cover these representations. This second test alone gives no short expected search time.

## Why every three-pair geometry is covered

Let $r$ be the field rank of the ten intrinsic columns. The $K$-span of the image of $L$ equals the span of those columns. A field projection vanishing on the image kills the coefficients of each independent linearized polynomial in $x,y,z$ and the coefficient of $u$. Conversely, killing the columns kills $L$.

Each nonzero scalar projection of any of the three field-variable polynomials has binary rank at least three. In each polynomial two consecutive Frobenius coefficients are absent. A rank-two scalar map would have the form $p_1\operatorname{Tr}(s_1t)+p_2\operatorname{Tr}(s_2t)$ with $s_1,s_2$ binary-independent. Two consecutive zero coefficients force $p_1=p_2=0$ by the invertible two-row Moore matrix. The rank-one case follows from one zero coefficient. For $d_{20}=0$, choose $r$ field-independent vectors in the image and project along $r-1$ of them. The binary image loses at least $r-1$ dimensions and its surviving nonzero projection has rank at least three. Hence $k\ge r+2$. If $d_{20}\ne0$ and $r\ge2$, the image contains the binary plane $\mathbb F_4 d_{20}$. Kill its field line and $r-2$ further field-independent image vectors. This loses at least $r$ binary dimensions, so $k\ge r+3$.

For $n=3$, the fixed-span bound already suffices in several cases at the maximal syndrome rank $g=5$.

- If $k\ge7$, the failure bound is below 0.755. If $k=6,k_u=2$, it is below 0.634. If $k=6,k_u=0,k_0\le5$, it is below 0.993.
- At $k=k_0=6,k_u=0$, the first low constraint alone gives a bound just above one. If $r\ge4$, some orientation makes the second displayed constraint nonzero on at least one right side. Otherwise all columns except $d_6,d_{10},d_{34}$ vanish. At $a=0$, $u$ is free. A nonzero binary-linear constraint excludes at least $2^{16}$ of the $2^{17}$ tuples in $(b^2,bc,u,v)$ before imposing $b\ne0$. At most $2^{11}$ excluded tuples have first coordinate zero. Removing these at least 63,488 incompatible rank-one characters drops the bound below 0.759.

This covers all $r\ge4$, and also $r=3$ with $d_{20}\ne0$. In these regimes, the largest exact rational bound in the ledger gives at most 130.032 trials in expectation under independent uniform draws.

For the remaining ranks, put the data span in a symplectic basis. One may remove a binary-linear term by changing an adjustable slope. A coefficient $tM(t)$ with binary-linear $M$ contributes only a selector quadratic against an adjustable partner, and its fixed contribution goes into the residual target. Under symplectic reorientation the form $p(X,Y)=\sum X_iY_i$ can change by a field-linear square $\ell(V)^2$, since its polar is preserved. In the trace divided by $t$, this equals $\operatorname{Tr}(\ell(V)\sqrt t/t)$. Nondegeneracy of the polar realizes this linear term by a fixed binary-linear slope translation proportional to $\sqrt t$. Its remaining fixed top bit belongs to $H$. These operations thus preserve feasibility in the syndrome quotient and lift witnesses back.

- A span of rank at most one, or a nondegenerate plane of rank two, leaves two clean pairs. They realize every clean residual after a syndrome assignment.
- An isotropic plane of rank two leaves two one-sided axes and one spare. Choose one marked coordinate with zero coefficient at exponent 20, which is always possible by a field change in this plane. Freeze the other syndrome contributions. The earlier one-direction construction with a spare handles every compatible residual on the chosen coordinate.
- An isotropic span of rank three has three one-sided axes, covered by the core-plane construction. A rank-three span with nonzero polar has a nondegenerate plane, a one-sided axis and one spare. The outstanding case has $d_{20}=0$ throughout. Freeze the occupied plane at its syndrome assignment and use the one-direction construction on the axis and spare. [Arbitrary-target one-direction proof](one-direction-field-closure.md) · [Three one-sided pairs](conditional-field-slopes.md)

Freezing extra pairs after solving their syndrome proves the same statement at every larger data width. On supplied charts the exhaustive replay has at most $2^{72}$ high-right candidates for three selected pairs. The measured trials below and the probabilistic bounds describe different costs. Physical source recognition is charged separately.

## Evidence and remaining boundary

| Withheld-coordinate source | Wrong labels | End-to-end logical work | Direct mixed-slope scan |
|---|---:|---:|---|
| 42 bits, six distinct mixed coefficients, dense | 0 | 10,142,013 | Exhausted 24M allowance |
| 42 bits, repeated exponent 12, permuted | 1 | 3,728,773 | Exhausted 24M allowance |
| 42 bits, repeated exponent 10, dense | 2 | 9,766,407 | Exhausted 24M allowance |
| 30 bits, two mixed pairs, dense | 0 | 4,748,005 | Exhausted 24M allowance |
| 66 bits, five mixed pairs, permuted | 0 | 8,803,996 | Unmeasured |

The dense 42-bit six-direction witness used one trial. Native tests include fully mixed targets with zero, one and two wrong signs, arbitrary sign tables and a repeated exponent-20 example whose numeric bound exceeds one. With two pairs the solver can try up to eight candidates when the numeric test is inconclusive. An exponent-10 chart with both sides occupied in both pairs reached its two-miss optimum on the third probe.

With two pairs and four independent columns on four distinct exponents, the four side polynomials span the corresponding monomial space. The joint moment conditions and the syndrome rank depend only on this span, so the 172 certified supports cover arbitrary invertible coefficient mixing on those four exponents. For the listed assignment of columns to sides, 169 of the 210 also pass the fixed-span probability test. Independently mixing the four coefficients and drawing a sign table on each support gave 210 checked witnesses. One target on exponents 6, 10, 18 and 34 missed the first four specializations and had a perfect fit on the fifth. The 38 supports outside the joint bound remain open for arbitrary targets and mixing. Four-exponent profiles with fewer independent columns form a separate boundary.

For 127 additive updates on supplied mixed charts, the benchmark retains the ten field coefficients on both sides and one phase bit, an upper bound of $120n+1$ bits. At 3, 8 and 32 pairs the resulting 361-, 961- and 3,841-bit roots were identical at depths 7 and 126, and the witness was checked once per distinct root. Each tree uses 126 XOR joins. The ledger charges stored inputs, live reduction values, evaluator frames, expansion of the root into field values and checking the witness. Minimality of this mixed-update state remains open.

Run `python3 -m experiments.measure_cnf_palette_three_mixed_field /tmp/three-mixed.json` to reproduce the ledger.

The subsequent two-pair result covers all 210 full-rank four-exponent supports. [Four-column proof and the remaining dependent case](four-independent-field-pairs.md)
