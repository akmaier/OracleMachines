# One transfer rule for clustered half-cycle disagreements

The counter can recover any number of phase disagreements between the halves of a signed cycle and generate their correction with the same four matrix entries. At the 4,096-step cap, this brings 2,128 additional sign assignments on 16 points within budget on each physical background. Three consecutive changes in shuffled raw mask 22441 now cost 2,815 steps. The sequential cycle transfer on the same instance costs 12,186. The improvement is specific to the signed cubic counting family recognized by the dispatcher. [Implementation](../experiments/cnf_cubic_cycle_intervals.py) · [Measurements](../experiments/results/cnf-cubic-cycle-intervals/build.json)

## What the solver recognizes

Recover the ordered cycle from the physical input. For a cycle on $2h$ vertices with even $h$, opposite vertices belong to the same shore. Compare the phases in the $h$ opposite pairs. If there are $k\ge3$ disagreements, remove the largest cyclic gap between successive disagreements and retain its two endpoints. The resulting interval has the smallest possible number $w$ of columns containing every disagreement. Rotating the cycle gives the two halves a common prefix of length $h-w$. This takes linear time and accepts wrapped intervals and arbitrary signs on the shared prefix. The dispatcher tries the existing periodic and two-mark descriptions first. [Dispatcher](../experiments/cnf_cubic_periodic_cycles.py)

For $2\le w\le h/2$ and $2\le k\le w$, exactly $2^h h\binom{w-2}{k-2}$ labeled phase words have shortest width $w$ and $k$ disagreements. The exterior gap is uniquely longest. Choose the first endpoint in $h$ ways, include the last endpoint, choose the $k-2$ interior discrepancies, and choose the first half arbitrarily. The second half is then determined. Thus a recognizer with a fixed maximum width covers a vanishing fraction of long words. The construction below works even when $w$ grows.

## Factoring the clean prefix

At a vertex of phase $s\in\{-1,1\}$, let $u$ be $x$ or $y$ according to shore and let $z$ count cross edges with both endpoints selected. The vertex matrix is

$$
A(s,u)=\begin{pmatrix}s&u\\s&uz\end{pmatrix}.
$$

Write the two half-products as $PS$ and $PT$ where $P$ is the common prefix. For two-by-two matrices the trace of the full cycle is

$$
\operatorname{tr}(PSPT)=\operatorname{tr}(PS)\operatorname{tr}(PT)
-\det(P)\operatorname{tr}(S\operatorname{adj}T).
$$

At the first changed vertex, $\operatorname{adj}(A(-s,u))A(s,u)=su(z-1)J$ with $J=\operatorname{diag}(1,-1)$. Strip that vertex as well as $P$. Number the interval from 1 to $w$, let $S',T'$ be its two products from vertex 2 onward, and set $p=h-w+1$. The correction is

$$
\left(\prod_{\text{prefix and first change}}s_i u_i\right)(z-1)^p K,
\qquad K=\operatorname{tr}(\operatorname{adj}(T')J S').
$$

Start at $M=J$. For each of the $w-1$ remaining columns update $M\gets\operatorname{adj}(A_{\rm right})M A_{\rm left}$. Its final trace is $K$. Each update is a fixed collection of signed additions and monomial shifts. Each of the four matrix entries has at most $O(w^3)$ coefficient slots over $x,y,z$, giving $O(w^4)$ coefficient operations to construct $K$. Applying the prefix factor costs $O(hw^3+h)$ more. These are arithmetic counts. Coefficient bit lengths, half-trace products, raw chart recovery and physical evaluation have additional costs.

The compiler can recursively fold the two shorter cycles. For widths three and four it evaluates the same local correction in closed form on one or two shore-count rows and restores reflected coefficients by symmetry. Tests compare all four short forms with the matrix recurrence for every local sign, both shore orientations, and both clipped and reconstructed tables. [Local identities and raw boundary tests](../solver/test_cnf_cubic_cycle_intervals.py)

## What has to grow

The factor $(z-1)^p$ is exact as a polynomial over $\mathbb Z[x,y]$. At $z=1$ the transfer reduces to the column $(1,1)^\mathsf{T}$ times the row $(s,u)$. Multiplying along each suffix and using the last disagreement $s'_w=-s_w$ gives

$$
K(x,y,1)=4s_wu_w\prod_{j=2}^{w-1}(s_j+u_j)(s'_j+u_j).
$$

This product is nonzero and has total shore degree $2w-3$. A cache storing a distinct normalized polynomial for every possible interval therefore needs infinitely many entries over growing sizes. The four-entry recurrence generates all of them. There is also a lower bound on **explicit coefficient storage**. On a positive left half with every interval column flipped, write $n_x,n_y$ for the numbers of interior columns on each shore. Then $K(x,y,1)=4u_w(x^2-1)^{n_x}(y^2-1)^{n_y}$ has exactly $(n_x+1)(n_y+1)=\Theta(w^2)$ occupied shore-count rows. At width 32 there are 256 such rows and 5,412 nonzero terms before setting $z=1$. The factorized expression itself illustrates the scope of the storage bound.

Even the entire residue at $z=1$ can discard order information. On a positive left interval of width six, change zero-based columns $\{0,1,5\}$ or $\{0,3,5\}$ on the right. The product formula gives the same residue polynomial because the interior change stays on the same shore. At $x=2,y=3$, both values are 124,416 when $z=1$. At $z=2$ they give 8,532,000 and 9,068,760 respectively. Prepending a shared arc preserves this separation, and $h\ge12$ makes six the shortest containing width. A summary containing only the width, the changes per shore and the residue cannot recover the full correction.

## Same-budget census

| Cycle points | Labeled phases per background | Previously within 4,096 | Now within 4,096 |
|---:|---:|---:|---:|
| 8 | 256 | 256 | 256 |
| 10 | 1,024 | 1,024 | 1,024 |
| 12 | 4,096 | 1,536 | 3,228 |
| 14 | 16,384 | 0 | 0 |
| 16, each background | 65,536 | 1,012 | **3,140** |

The eight- through fourteen-point panels use the positive background. The sixteen-point panel was repeated on the complementary background. All 152,832 labels contributed to the independent physical Walsh-spectrum check via verified symmetry classes. For each newly recognized interval representative the full table also agrees with the sequential transfer, including when recursion or short forms are disabled. Every previously admitted assignment still fits at an equal or lower price. The fourteen-point case has odd $h$ and opposite columns lie on different shores.

| Shortest width, 16 points | Newly admitted on either background separately |
|---|---:|
| 3 | 384 |
| 4 | 1,472 |
| 5 | 272 |
| 6–8 | 0 |

Of the 2,128 gains, the generic four-entry rule with recursion alone admits 944. The short forms with recursion disabled admit 384. For mask 22441 the general rule costs 3,107 and the specialized recursive price is 2,815. The latter includes 79 steps of template discovery, 1,887 total setup steps and 928 evaluation steps. Three folds at depth two leave 26 representatives for 96 profiles. Eight raw encodings varied point names, basis, axis transposition and background sign. Each gave the independent count at the same price. A one-step smaller budget declines the case. The tests also check lifting a pinned count back to the physical variables. Prior cases 5469 and 21845 retain their prices of 4,061 and 2,138.

These are prices for the selected arithmetic plan. The archive records decoding, compiler attempts, physical verification and memory separately. The shuffled input for 22441 has 1,680 blocks and 4,903 bits. Dispatch took about 1.15 seconds and peaked at 22.7 MB of traced Python allocations on the recorded run. Dispersed three-change mask 37 needs 6,136 steps for the same interval method. Under the cap its interval attempt stops at 4,090 charged steps and the separate sequential attempt stops at 3,953. The dispatcher declines the input at that budget.

Scaling checks compare the full tables through 64 points, signed integer evaluations through 32 and independent physical counts through 24. Subtracting the independently generated whole-cycle trace from the product of the two half traces also recovers the predicted order and leading Taylor coefficient at $(x,y)=(2,3)$. On 64 points, 17 consecutive changes cost 2,675,828 steps against 3,114,330 sequentially. Three changes spanning 22 columns cost 3,087,764 against 3,119,820. Their generic kernels have 740 and 3,448 terms respectively. [Reproduction driver](../experiments/measure_cnf_cubic_cycle_intervals.py)

## Next test

The cheapest width-six fold on 16 points costs 5,856. If generation of the local kernel were free, 1,024 width-six labels would fit with the remaining charges. That diagnostic suggests a target for computation. Split the suffixes into $S_LS_R$ and $T_LT_R$ and contract the two boundary tables using

$$
K=\operatorname{tr}\big[(\operatorname{adj}(T_L)J S_L)(S_R\operatorname{adj}(T_R))\big].
$$

Test whether forming only the needed shore-count rows during the contraction admits any of those labels from raw inputs. Charge both boundary constructions, their storage, contraction and reflected physical evaluation. Compare with the forward rule on the same width-five and width-six phases, including different interior orderings and dispersed controls.

~~~sh
python3 -m experiments.measure_cnf_cubic_cycle_intervals /tmp/cubic-cycle-intervals.json
python3 -m unittest discover -s solver -p 'test_cnf_cubic*.py'
~~~
