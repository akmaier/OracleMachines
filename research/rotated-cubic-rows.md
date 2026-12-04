# Four high-seed orientations suffice on cubic rows with a nonzero column at 18

Two selected data pairs attain the syndrome lower bound for every six-selector field refinement whose intrinsic exponents on those pairs lie in $\{6,10,18,34\}$ and whose column $d_{18}$ is nonzero. The other pairs may stay at their initial feasible syndrome assignment. The new part covers $d_{10}=\mu d_{18}$ for **every** $\mu\in K=\mathbb F_{64}$ and arbitrary outer columns $d_6,d_{34}$. It includes the rank-three case proposed in the gap analysis, the lower-rank cases, and zero coefficients. Independent middle columns already have a construction. This is a result about the optimum sign fit inside a recognized SAT-related family. General CNF recognition and growing selector width remain open. [Previous cubic-row result](cubic-row-quotient.md) · [Constructor](../experiments/cnf_palette_rotated_row.py) · [Replay ledger](../experiments/results/cnf-palette-rotated-row/build.json)

## The six bits left by dependent middle columns

Write $A=d_6$, $Z=d_{34}$, $\eta=d_{18}\ne0$. Let $p(x)=x_0x_1+x_2x_3$ and $\langle\ ,\ \rangle$ be its polar form. After a translation removes the linear part, the data are $D(t)+tM(t)$ with $D(t)=t^2 L(t)$ and $L,M$ binary-linear. A clean factorization using at most two pairs fixes the high coefficients at orbits 15, 23, 31 and 63. We can apply any field-linear isometry of $p$ to the high seed $B(t)$. Its own sign is preserved pointwise. Its cross term with $D(t)$ divided by $t$ has the form $t\langle L(t),B(t)\rangle$ of Boolean degree at most three. Its cross term with the section $tM(t)$ has degree at most two. The changes under consideration cannot alter the forbidden orbit 27. The preliminary syndrome assignment on all pairs already fixed that orbit.

Modulo selector quadratics, the lowest changes $ut^2$ have ordinary cubic coefficients at orbits $(7,11,19)$ equal to

$$
\big(\langle A,u\rangle+\langle Z,u\rangle^2,\ \mu\langle\eta,u\rangle,\ \langle\eta,u\rangle\big).
$$

A character $(x,y,z)$ of these three coordinates survives precisely when $Ax+Zx^{32}+\eta(\mu y+z)=0$. Write bars for reduction modulo $K\eta$. For each $x$ satisfying $\bar A x+\bar Zx^{32}=0$, the character equation allows any $y$ and determines $z$. The quotient has $6+h$ bits, where $h$ is the binary dimension of the allowed $x$. Adding $H(c)=\operatorname{Tr}(ct^7)$ to the low span supplies exactly $h$ bits by duality. The remaining six-bit coordinate is $Y=C_{11}+\mu C_{19}$. Here $C_j$ is the folded field coefficient in orbit $j$.

| Outer columns in $K^4/K\eta$ | Extra bits $h$ | Ordered projected pairs |
|---|---:|---:|
| Independent, or exactly one is zero | 0 | 68,702,961,726 |
| Nonzero and proportional | 1 | 16,515,009 |
| Both zero | 6 | 1 |

In the middle case $\bar Z=\lambda\bar A$ and the only nonzero $x$ is $\lambda^2$. The quotient has $64^3$ elements, each projected pair has $64^2$ lifts, and $(64^4-1)64$ choices give $(\eta,\mu)$. The replay checks every field scalar on each of the 67 projected-pair orbits, with their multiplicities. Including the earlier independent-middle result gives $(64^4-1)64^{12}$ ordered coefficient profiles with $d_{18}\ne0$. Some of these profiles also admit older specialized fits. [Exact counts](../experiments/results/cnf-palette-rotated-row/build.json)

## Orient the high seed before lifting

Let $B_8,B_{16}$ be the power coefficients of the clean high seed and $W=B_8+\mu B_{16}$. For a change $vt^4$, the two short bits at orbit 21 are the relative trace to $\mathbb F_4$ of $\langle\eta,v\rangle$. On the field hyperplane $\eta^\perp$, the ordinary change in $Y$ is

$$
\langle Z,v\rangle^2+\langle W,v\rangle .
$$

Indeed $34+4-1=37$ folds by squaring into 11. The contribution at $10+4-1=13$ folds by the sixteenth power into 19 and vanishes on this hyperplane. The exponent-7 self-product does not enter $Y$.

* If $Z$ is outside $K\eta$, accept $W\in K\eta$ or $W$ outside $\operatorname{span}(\eta,Z)$. The square alone maps onto $K$ in the first case. In the second the two linear forms on the hyperplane are independent and can be set separately.
* If $Z\in K\eta$, arrange $\langle\eta,W\rangle\ne0$. The linear form of $W$ on the hyperplane is then onto. This stronger condition also leaves a nondegenerate plane for the final correction.
* If $W=0$ in the second case, the clean factorization has a spare pair. Indeed $B_8=\mu B_{16}$ implies $\langle B_8,B_{16}\rangle=0$, so the orbit-23 polar coefficient is zero. The other two core off-diagonals of the clean high word, at 11 and 19, are zero by construction. The zero-polar factorization uses at most one pair for diagonal and parity terms. Add a single $t^8$ on the unused pair. This has zero product and gives a nonzero $W$.

To find an orientation, identify the four coordinates with $X=\left(\begin{smallmatrix}x_0&x_2\\x_3&x_1\end{smallmatrix}\right)$. Its determinant is $p(x)$. Fix $T=\left(\begin{smallmatrix}0&1\\1&a\end{smallmatrix}\right)$ with $a\ne0$ and $\operatorname{Tr}(1/a^2)=1$. This determinant-one matrix has no field eigenline, since a root of $s^2+as+1$ would give a solution to $r^2+r=1/a^2$. The implementation computes $a$ from its field table.

For a **rank-one** $W=uv^\top$, use the four matrices $W,TW,WT,TWT$. The two column vectors $u,Tu$ and the two row vectors $v^\top,v^\top T$ are bases. Their four outer products span the matrix space. For **invertible** $W$, use $W,TW,(I+E_{12})W,(I+E_{21})W$. The four left multipliers are linearly independent. Their span contains both off-diagonal matrix units, and $I,T$ have independent diagonals. Right multiplication by $W$ preserves independence. Each transformation preserves the determinant on every input. An independent field-rank calculation verified a four-vector basis and equal norms on all 266,305 nonzero projective directions, including all 4,225 rank-one directions. Apply the selected map to all six columns of the original high seed.

Consequently at most **four vector checks** suffice, from six fixed transformations in total. The solver constructs the full witness for just one orientation. For the transversality criterion $\langle\eta,RW\rangle\ne0$, four candidates are sharp for lists fixed before seeing $\eta$, even when the list can depend on $W$. Every three images have a common nonzero polar annihilator. On a clean orbit-23 word the replay chooses each of the four dual basis vectors as $\eta$, for both seed ranks. In all eight cases only the prescribed image passes and the original-label witness is checked. This lower bound concerns this orientation criterion. A different lifting rule or a target-specific fit can succeed with an image that fails it.

The earlier four-column obstruction provides an independent orientation check. On its exact saved high seed $e_0t^8$, the low-slope image including selectors has binary rank 41 and excludes the saved target. The second candidate moves that seed to $e_3t^8$. Direct physical product differences give rank 42, and the recovered slopes reproduce the previously excluded target on all 64 labels. The ordinary constructor also solves the same input from its own clean seed.

## Finish the physical witness

Reduce the 24 single-axis $t^4$ columns modulo the low columns, selector quadratics and $H(K)$. Their rank is exactly eight. The relative trace supplies the two short bits and the restriction to $\eta^\perp$ supplies the six bits of $Y$. The remaining $h$ bits can vary with the self-product $H(p(v))$, which was removed by this projection. Binary elimination selects an initial $v_0$ and returns 16 kernel vectors. The actual residual after applying $v_0$ is recomputed including its self-product.

* At $h=0$ the low columns and selector quadratics finish directly.
* At $h=1$ the final bit is a quadratic function on the 16-dimensional affine kernel. Its polar form on the ambient 24 binary dimensions is $\operatorname{Tr}(x\langle v,w\rangle)$ for the unique nonzero allowed $x$. This is nondegenerate by the field trace pairing. A totally isotropic subspace has dimension at most 12. If the bit needs changing, try the 16 basis increments. If all preserve the bit, two basis vectors have a nonzero mutual polar and their sum changes it. At most 120 cheap pair checks suffice. A saved sparse example requires the two-vector correction.
* At $h=6$ both outer columns are in $K\eta$. The plane $\eta^\perp\cap W^\perp$ is nondegenerate since $\langle\eta,W\rangle\ne0$. Project the physical unit vectors into this plane and choose $P,Q$ with $\langle P,Q\rangle=1$. Both the short coordinate and $Y$ stay fixed there. The change from $(aP+bQ)t^4$ on the remaining quotient has form $F(a)+G(b)+H(ab)$, and $H$ is an isomorphism onto those six bits. Each nonzero $b$ forbids at most one scalar $a$ for an invertible linear map on $b$. The existing plane fitter selects an available scalar and builds its system once.

Finally solve for the low slope and recover the actual quadratic selector on the original labels. Cross terms of exponents 2 and 4 have exponent 5 after division by $t$, and cross terms between low slopes have exponent 3. Both are selector quadratics. This construction uses the same four axes at every total data width. Acquisition, the frozen pairs, decoding, and checking the returned physical polynomial have separate costs. [Shared plane fitter](../experiments/cnf_palette_cubic_row_field.py) · [Regression tests](../solver/test_cnf_palette_rotated_row.py)

With the field chart and chosen pairs supplied, this is a uniform efficient scheme as the number of data pairs grows. At $n$ pairs the preliminary syndrome calculation has at most $72n$ slope generators (two sides, six powers and six scalar basis elements per pair). Each generator reads at most 64 labels and reduces against at most five syndrome pivots. Testing the zero-, one- and two-miss choices on 63 nonzero labels takes a bounded number of operations. The two-pair construction then has fixed size. Evaluating the products and checking all labels visits each pair a bounded number of times. This gives linear field-operation and storage bounds in $n$ on coordinate arrays. Repeated extraction from packed $12n$-bit words can cost up to quadratic total limb work. These bounds start from the supplied chart. Dense source acquisition is measured below.

## What grows under composition

On $m$ designated disjoint two-pair blocks in shared field coordinates, consider the decision “does any block satisfy the cubic-row support condition and have $d_{18}\ne0$?” If every future additive update is confined to the four allowed exponents, the exact deterministic summary size is **$24m$ bits**. Keep the four field entries of $d_{18}$ per block. For two distinct summaries $A,B$, adding $A$ zeros the first and leaves a nonzero block in the second.

If arbitrary updates may contain any of the ten intrinsic quadratic exponents, the exact size is **$168m$ bits**. Each block needs the column at 18 and all six off-support columns. To separate two records, pick a differing block. If its forbidden columns differ, cancel the second record's forbidden columns and give it a nonzero column at 18. The first retains a forbidden coefficient. If only the columns at 18 differ there, cancel the shared forbidden columns and the first record's column at 18. In either case cancel the first record at every other block. This common update separates the two answers. Hence every assignment of the recorded bits is distinguishable. The replay verifies 640 prefix pairs through 16 blocks and checks example continuations by interpolating actual field evaluations. These bit counts concern exact future recognition in a named additive interface. Computing a witness uses additional coefficients and the phase.

## Measured coverage and cost

* On 1,536 unshifted targets, the bounded construction checked every optimum, including ten declines by the previous bounded solver. Work fell from 1,396,865,012 to 908,101,878 logical operations, a 35.0% reduction. The first recovered decline was a perfect fit at rank three. Nine others needed one missed label. The ledger contains the original coefficients, phase, selector and slopes for each of the ten.
* On 192 mixed and translated inputs, covering all 64 values of $\mu$ in each of the three quotient dimensions, both solvers checked every optimum. Work fell from 154,524,534 to 113,621,508 and measured peak storage rose from 11,456 to 19,046 logical words. A separate 96-target test covered all 32 absolute syndromes at each dimension, with four perfect and 28 one-miss targets in each sweep. These counts are for the panels specified in the replay.
* Four 30-bit source-polynomial tests withheld the field coordinates, including three dense relabelings. Each returned a checked physical quadratic. The dense six-bit-quotient case used 3,287,832 operations to acquire and recognize the input, 1,024,835 to solve and lift, and 636,430 to verify. The direct sign-equation scan exhausted the identical 24-million-operation allowance on all four sources.
* With supplied coordinates the same two pairs finished after 127 additive updates at 2, 8 and 32 total pairs, with arbitrary coefficients on frozen pairs. At 32 pairs the root used 3,736 bits. Both balanced and left-deep trees took 126 additions and 1,976,246 total operations, against 2,442,170 previously. The join-only peak grew from 8,029 to 8,627 words at depths 7 and 126.
* In the separate wider hidden-source panel, the router used the older three-pair or core-plane rules after recovering the coordinates. Dense 42- and 54-bit sources were checked. Dense 66- and 78-bit sources exhausted the work budget during selector recovery. All four corresponding variable permutations were checked. These wider source runs measure the end-to-end portfolio.

The remaining general closure question on this support is $d_{18}=0$. Some of these inputs already have verified fits. For example take $d_6=e_1,d_{10}=e_2,d_{34}=e_3$ and target the original product plus $\operatorname{Tr}(t^{21})$. The clean high word is zero and every $t^2,t^4$ increment from the zero seed misses orbit 21. A single $e_0t^{16}$ gives the exact physical witness. When $d_6\ne0$, the high coefficient $B_{16}$ sets the short syndrome via $\operatorname{Tr}_{K/\mathbb F_4}\langle d_6,B_{16}\rangle$. The next test is to prescribe that trace while preserving the high product and enough free directions to lift orbit 19. When $d_{10}\ne0$, the power-4 response there is $\langle d_{10},v\rangle^{16}+\langle B_{16},v\rangle$. This suggests orienting $B_{16}$ outside the line of $d_{10}$ and checking both requirements together.

Run `python3 -m experiments.measure_cnf_palette_rotated_row /tmp/rotated-row.json` to reproduce the measurements. [Replay code](../experiments/measure_cnf_palette_rotated_row.py) · [Full ledger](../experiments/results/cnf-palette-rotated-row/build.json)
