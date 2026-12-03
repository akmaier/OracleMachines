# Three hidden selectors and the number of quadratic fits

For every odd essential dimension $n=2m+3\ge13$, the full-rank three-selector cubic family has **exactly $n$ different possible counts of nearest quadratic fits**. One algorithm finds the hidden selectors, counts the fits and returns any fit by index in polynomial time on the cubic coefficients. The count distinguishes at least $n$ inequivalent inputs at each such size. Several inequivalent inputs could have the same count. The optimization here is the choice of quadratic background for a Boolean correction in the four-symbol SAT compiler. [Experiment and certificates](../experiments/results/cnf-palette-three-selectors/build.json)

## Finding a best fit with four probes

Work over the binary field. Let $U$ be a $d=2m$ dimensional data space. On its eight cosets a cubic $F$ restricts to quadratics. Suppose their pairwise polar differences are nonsingular. Write $A_t$ for the polar on label $t$ minus the polar on label zero. Since $F$ is cubic, $A_t$ is linear in the three label bits and $A_t$ is invertible for every nonzero $t$.

The alternating third derivative $T$ exposes $U$ even after an invertible linear change and addition of a quadratic. A contraction by a data direction vanishes on $U\times U$ and hence has rank at most six. For a direction outside $U$ the restriction of its contraction to $U\times U$ already has rank $d\ge10$. Process the coordinate directions in order, testing a representative of each previously found quotient class. At most eight rank tests per direction suffice on a member of this family. Verify the resulting restriction of $T$ to three data directions and all seven nonzero polar differences. Recovering the essential core and restoring the original quadratic background are included in the implementation. [Coordinate recovery](../experiments/cnf_palette_cubic_pencils.py)

The slice-rank bound gives maximum possible positive correlation $B=2^{2m}+7\cdot2^m$. Equality requires the fit to cancel the polar and the slope on exactly one slice. The residual there is constant and the other seven signed sums have magnitude $2^m$. For a domain of $2^n$ points, this gives minimum distance $(2^n-B)/2$ once the signs can all be oriented positively. Whenever a block attains this bound, every optimum for its sum with any independent Boolean partner splits across the two blocks. Both statements follow from the previous rank and equality proofs at $s=3$, $m\ge5$. [Rank bound and strict separation](cubic-selector-pencils.md#why-the-rule-works-at-every-size)

Take label zero as the flat slice. Its matching condition fixes the common data slope. The remaining choices before orienting signs are three data slopes $b_1,b_2,b_3$, one per selector. They shift the linear term at $t$ by $b(t)=\sum_i t_i b_i$. Let $P(b)$ be the parity of the eight sign bits. A selector quadratic orients all eight signs exactly when $P=0$. Indeed the cubic coefficient in the unique multilinear interpolation on three bits is the parity of its eight values. When this coefficient vanishes, interpolation gives the unique orienting quadratic, including its constant.

$P$ is a quadratic in $3d$ bits. To see this, shift the input of a quadratic on a nonflat slice by $A_t^{-1}b(t)$. The shift removes the added linear term and changes its sign by a quadratic in $b(t)$ with polar $A_t^{-1}$. In the polar of $P$, the block between $b_1$ and $b_2$ is $A_3^{-1}+A_7^{-1}$, writing labels as bit masks. This is nonsingular because it equals $A_3^{-1}(A_3+A_7)A_7^{-1}$, and $A_3+A_7=A_4$. Choose a unit direction in $b_1$ and a unit direction in $b_2$ paired with it. The XOR of $P$ at zero, each direction and their sum is one. At least one of the four values is zero. This proves attainment and strict separation on the whole promised family, including cubics whose selector terms involve data slopes. [Witness and index generator](../experiments/cnf_palette_cubic_three_selectors.py)

## Counting and generating every nearest quadratic

Write $W(P)=\sum_b(-1)^{P(b)}$. For flat slice zero there are $(2^{3d}+W(P))/2$ allowed mixed slopes, each giving a distinct positive optimum. Every other flat slice has the same number. Translating the selector argument of the residual error from zero to $h$ preserves its weight. Restoring $F$ after that translation changes the fit by the difference of two translates of $F$, of degree at most two. This constructs a bijection. The unique flat slice also makes the eight sets disjoint. The total is

$$4\big(2^{6m}+W(P)\big).$$

The compiler orthogonalizes the polar of $P$ and retains the change of basis. In these coordinates $P$ consists of independent binary products, a constant and a linear form on its radical. A nonzero radical coefficient fixes one bit after all other choices. Otherwise the number of settings of $p$ remaining products with parity $c$ is $(4^p+(-1)^c2^p)/2$. These counts let the decoder skip entire groups when returning an indexed fit. The descriptor and each decode require polynomial space and work although listing every answer can take exponentially many steps.

### Why there are exactly $2m+3$ counts

The block $(i,j)$ of the polar $K$ of $P$ is $\sum_{t\ne0}t_i t_j A_t^{-1}$. For a slope in its kernel set $z(t)=A_t^{-1}b(t)$ on the seven nonzero labels. The kernel condition says that each coordinate of $z$ is orthogonal to the three functions $t_i$. Their orthogonal complement has dimension four. It consists of the restrictions of the affine functions of $t$, since each product of a label coordinate and an affine function has even weight on the seven labels. Hence $z(t)=u+\sum_i t_i v_i$, uniquely.

Write $D_i=A_{2^{i-1}}$. The function $A_t z(t)$ must be linear in $t$ and vanishes at zero. This holds precisely when $D_i v_j=D_j v_i$ for each pair. The first two equations determine $v_2=D_1^{-1}D_2v_1$ and $v_3=D_1^{-1}D_3v_1$. The last is $Cv_1=0$ for

$$C=D_2D_1^{-1}D_3+D_3D_1^{-1}D_2.$$

Conversely every $u$ and $v_1$ satisfying these conditions gives one element of the kernel of $K$. The matrix $C$ is alternating as it is a matrix plus its transpose. If its rank is $2e$, $0\le e\le m$, then $\dim\ker K=d+(d-2e)$ and $\operatorname{rank} K=d+2e$. The paired normal form gives zero bias for a nonzero radical slope, and bias $\pm2^{5m-e}$ otherwise. This gives at most $1+2(m+1)=2m+3$ possible counts.

All of them occur. The experiment supplies explicit blocks on $2b$ data bits for $b=4,5,6,7$, each with the same three label coordinates. For every $0\le j\le b$ there is a block with bias $+2^{5b-j}$, and each size also has a block of bias zero. Their exact monomials, seven polar ranks, alignment ranks and biases are in the certificate. For each of the 30 blocks the verifier computes all seven signed Walsh spectra directly from its truth table and checks the alignment quadratic on inputs of weights zero, one and two. Those evaluations determine every coefficient. An independent quadratic sum then verifies the claimed bias. The four-pair blocks serve as algebraic ingredients even though the sufficient bound for the global optimum starts at five pairs. [Constructions and finite checks](../experiments/measure_cnf_palette_three_selectors.py)

Every $m\ge5$ is a sum of these base sizes. Share all three selectors and add block cubics on disjoint data variables. Data polar differences are block diagonal. On each label, the signed sum factors over the data blocks. Thus the alignment parity is the sum of the base parities on disjoint mixed slopes, and its bias is their product. Distribute any desired $e\in[0,m]$ among the base capacities. This realizes $+2^{5m-e}$. Adding the product of all three selectors switches the sign. Using a balanced base makes the bias zero. Together with the upper bound this proves the exact count spectrum for all $m\ge5$.

### Consequence for fixed donor libraries

Each cubic in this family has an indecomposable essential third derivative. Suppose its essential variables split into disjoint nontrivial spaces $V_1,V_2$ with no mixed third derivatives. Some $v\in V_1$ is outside $U$ after interchanging blocks if needed. Its contraction has rank at least $d$ and is supported on $V_1$, so $\dim V_1\ge d$. The same cannot hold in $V_2$ since $2d>d+3$. Thus $V_2\subset U$. But $T(v,V_2,U)=0$ would put $V_2$ in the radical of a nonsingular form on $U$. This forces $V_2=0$.

Consider a library allowed to rename coordinates by invertible affine maps, add a quadratic, add unused directions and join donors on independent variables by XOR. On the essential space these operations preserve the fit count under affine changes and quadratic additions, and a nontrivial independent join gives a decomposable tensor. Padding preserves optima by the strict-separation result. Each of the $2m+3$ counts therefore needs a distinct donor of that essential dimension in this library. Across $5\le m\le M$ this gives at least $M^2+4M-32$ donors. Allowing three **shared** selector coordinates is enough to generate examples of all the count types from 30 fixed blocks and a sign switch. The hidden-coordinate algorithm above handles every member, including inputs for which no such construction was supplied.

## Cost on physical inputs

The common budget is 24,000,000 logical work units and 500,000 logical words per route. The numeric-slope baseline receives the same coordinate recovery and physical checker. Acquisition starts with a cubic coefficient list or the entire truth table as indicated.

| Input | Four-probe route | Compile all fits, return one and check it | Numeric-slope baseline |
|---|---:|---:|---|
| 15-bit densely mixed field example, 32,768 truth-table entries | 3,429,251 | 3,440,817 | 3,432,716, five attempts |
| 27-bit coefficient list with selector cubic, canonical order | 268,696 | 320,497 | Work cap on attempt 1,233 |
| 67-bit globally mixed cubic on shared selectors | 22,550,948 | 23,815,637 | Unmeasured |
| 83-bit globally mixed cubic on shared selectors | Work cap checking the source | Work cap checking the source | Unmeasured |

On the 15-bit truth table the returned fit disagreed on 14,112 entries and the descriptor indexed 279,172,874,240 nearest quadratics. On many mixed examples numeric order finds a fit quickly too. The 27-bit example exposes an order-specific obstruction. For its first $2^{12}$ mixed-slope choices, only the first selector's coefficients on the first half of the data change. Summing over the other half forces the first half to zero on every nonflat field slice. The signs therefore retain the odd parity introduced by the selector cubic. The four-probe construction changes a direction paired across the two slope groups and succeeds.

The input with one physically shuffled two-selector block and one three-selector block gave a checked correlation of 399,872 and 4,573,968,371,548,160 indexed fits. Mixing the two blocks together by a dense global substitution made the physical-component recognizer decline. A single three-selector block tolerates dense mixing. The two singular-difference controls and the two data-only-cubic controls also declined. On six data bits, direct enumeration of all 262,144 mixed slopes per case found respectively 147,456, 114,688 and 131,072 alignments at label zero for the plain, selector-cubic and balanced examples. This checks sign alignment below the dimension range of the optimality theorem.

For a supplied tree of 256 verified base-block labels, both chain and balanced evaluations used eight selector labels and 255 joins. Depth 255 cost 8,197 operations and 2,824 peak words. Depth eight cost 7,153 operations and 1,168 peak words. These measure combining supplied descriptions. The dense-input measurements above include discovering the coordinates. Reproduce the ledger with the following command.

~~~sh
python3 -m experiments.measure_cnf_palette_three_selectors experiments/results/cnf-palette-three-selectors/build.json
~~~
