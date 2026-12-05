# Choosing the cut on complementary signed halves

A rolling scan brought **96 of 256** maximum-width 16-point assignments under 4,096 arithmetic steps on each background. The canonical cut admitted 16. An oracle that supplies the cheapest cut admits 128. On all 56,064 interval-eligible assignments, counting the scan and any fallback on one meter raised coverage from **4,464 to 4,544**, with 80 gains and zero losses. The portfolio that prices its selected candidate reached 5,588 of all 65,536 labels, up from 5,508. These are exact conditional counts on the signed-cycle family of cubic predicates. [Census, alternative cuts and raw measurements](../experiments/results/cnf-cubic-cycle-cuts/build.json)

## What the scan looks for

Write the cycle length as $4q$ and its sign bits as $b_i$. Suppose the preceding interval recognizer has certified $b_{i+2q}=1-b_i$ for every $i$. Every cut then gives two complementary halves. We use even $q$ so that sites a quarter apart belong to the same shore. The canonical cycle order comes from the signed graph recovered from the input.

A cut qualifies if the two quarters in its first half disagree at most once and the sum of the absolute sign imbalances on its two shores is at most two. The first condition exposes an exact or one-defect recursive fold. With one defect the adjugate correction inside that half vanishes. The second condition favors cancellation. For example, at $z=1$ the signed generating polynomial on a shore with $u$ negative signs is $(x+1)^{q-u}(x-1)^u$. When $u=q/2$, every odd power cancels. The full trace still depends on adjacency through $z$.

Define $d_i=b_i\mathbin{\mathrm{xor}}b_{i+q}$ and let $M_j$ count disagreements in the $q$ comparisons starting at $j$. For either shore let $B$ be the sum of its signs in the current half. Then

$$
d_{i+q}=1-d_i,\qquad M_{j+1}=M_j+1-2d_j,\qquad
B_{\mathrm{outgoing\ shore}}(j+1)=B_{\mathrm{outgoing\ shore}}(j)+4b_j-2.
$$

Sliding removes one comparison and adds its complement. It also removes a site of sign $1-2b_j$ and adds the opposite sign on the same shore. With random access to the recovered word, the scan takes $O(q)$ word operations and keeps three running counts and an index, each using $O(\log q)$ extra bits. The other half has the same disagreement count and opposite imbalances, so $2q$ candidate cuts suffice. When none qualifies the rule uses the original cut and pays for the scan. [Rolling implementation](../experiments/cnf_cubic_half_squares.py) · [Integration with the half-square counter](../experiments/cnf_cubic_cycle_intervals.py)

## How much can changing the cut recover?

There are $2^q$ possible comparison strings $d_0,\ldots,d_{q-1}$. Each arises from exactly $2^q$ choices of the original $2q$ signs in the first half, since its first quarter is free and the comparisons determine the second. For $q\ge4$, **exactly $2q(q-2)$ comparison strings have any cut with at most one disagreement**. This gives an upper bound on the balanced selector's coverage even if arithmetic after recognition is free.

For a prescribed cut the mismatch count is the Hamming distance from the unique comparison string giving zero at that cut. Advancing the cut toggles successive coordinates cyclically. The $2q$ resulting strings form a cycle in the $q$-dimensional cube. Distances along the shorter arc of this cycle are true Hamming distances because its first $q$ steps toggle distinct coordinates. Each cycle vertex has $q-2$ neighbors outside the cycle. Every pair of cycle vertices two steps apart shares exactly one additional neighbor outside the cycle. This counts $2q$ duplicates. No external vertex is adjacent to three cycle vertices, since a cycle of length at least eight has no triple pairwise at distance two. Adding the centers and their distinct neighbors gives $2q+2q(q-2)-2q$.

There is a sharp all-size obstruction even with **all** cuts available. The largest possible minimum disagreement count is $\lfloor(q-1)/2\rfloor$. Indeed $M_{j+q}=q-M_j$, and adjacent counts differ by one. For odd $q$ this gives a minimum at most $\lfloor q/2\rfloor$. For even $q$ a minimum of $q/2$ would force all counts equal, which the unit steps exclude. Alternating the comparison bits on the first quarter attains the bound in both cases. A fixed tolerance on the number of quarter disagreements therefore misses growing families regardless of cut choice.

An exact summary for later cut queries has a different storage cost. Suppose the input is discarded, $q$ is known, and a query may ask for $M_j$ at any specified cut. The answer vector recovers $d_j=(1+M_j-M_{j+1})/2$ for each of the first $q$ positions. Every comparison word therefore requires a distinct summary state. Storing the $q$ comparison bits suffices, so **exactly $2^q$ distinguishable states, or $q$ bits, are necessary and sufficient** in this query model. The rolling selector needs less auxiliary storage because it can still read the word.

The entire distribution has a finite counting rule. To count strings with minimum at least $k$, follow the unit-step walk for $q$ steps from $m$ to $q-m$ inside $[k,q-k]$. Each such path gives one comparison string. Its downward steps number $m$, so the starting value agrees with the number of ones. The complementary next $q$ steps stay within the same interval. Summing these path counts over $m$ gives the upper tail. Subtract successive tails for the histogram. For even $q$, the worst minimum confines the walk to three levels. A walk starting in the middle makes $q/2$ independent choices of side. A walk starting on a specified side has $q/2-1$ free side choices and must end on the opposite side. Together these give $2^{q/2+1}$ worst-case strings. For odd $q$ just two alternating walks attain the worst minimum.

| Quarter length $q$ | Comparison strings | Some cut with at most one disagreement | Worst minimum across all cuts |
|---:|---:|---:|---:|
| 4 | 16 | 16 | 1 |
| 6 | 64 | 48 | 2 |
| 8 | 256 | 96 | 3 |
| 16 | 65,536 | 448 | 7 |
| 32 | 4,294,967,296 | 1,920 | 15 |

Direct enumeration checked every comparison string at the sampled sizes through $q=14$. Independent recomputation of the shore and mismatch counts checked the implemented selector on all sign masks through half-length twelve and on larger shuffled starts. The obstruction applies to recognizing an almost-repeated quarter by moving a cut. It leaves other trace identities available. [Counting recurrence and controls](../experiments/measure_cnf_cubic_cycle_cuts.py) · [Selector tests](../solver/test_cnf_cubic_cycle_cuts.py)

## What the budget includes

Mask **3915** falls from 4,255 to **3,903** steps. The scan costs 69, chooses cut two, and builds only that cut. Two recursive folds reach depth two. Setup takes 3,088 steps and evaluation 815. The peak coefficient table has 37 slots. Disabling the nested fold costs 4,407 with the same cut. Across the 256 maximum-width labels, disabling recursion admits zero. In the single-meter interval comparison both policies also pay the earlier two-step parity gate. Eight shuffled raw encodings varied the basis, point names, transposition and sign background. Each gave the independent physical count at 3,903 selected-plan steps. On the recorded run, full raw counting took about 1.2 seconds and peaked around 23 MB of traced Python allocations on 1,680 blocks and 4,903 bits. The archive times acquisition and independent checking separately.

The strict comparison includes a failed scan followed by the canonical cut on one meter. For mask 3855 this costs 5,043 against 4,915 without scanning. The normal portfolio retains the prior candidate as a fallback and reports selected-plan prices. The separate single-meter census prevents this convention from concealing scan overhead. The 8-, 10-, 12- and 14-point panels had the same admissions before and after the change. Every admitted count in the census agreed with the independent physical spectrum. The full coefficient tables for every tested maximum-width cut also agreed with the sequential transfer.

At 64 points a sample planted with one quarter defect cost 3,559,144 after selection against 3,739,073 at the canonical cut. The sequential transfer was cheaper at 2,979,639. The 64-point alternating-comparison control had at least seven quarter disagreements at every cut. It paid 476 scan steps and fell back to the original cut. Scaling checks compared complete signed profiles through 64 points and independent physical counts through 24. A better cut within this method need not beat the sequential baseline.

## The two remaining affordable cuts

The 32 labels missed relative to free cut selection form two orbits. Masks **11565** and **11625** cost 4,194 and 4,197 under the charged rule. Their cheapest supplied cuts cost 4,078 and 4,070. The scan stops at an earlier balanced half with one defect in each case. The cheaper half has two identical balanced four-site quarters. Even perfect cut identification would leave only 18 and 26 steps for finding it at the old price.

The mismatch count and the two shore totals cannot determine a general half trace. Repeat an eight-site sign mask, either 15 or 51, exactly $2r$ times to form a half. Both have an exactly repeated quarter and zero shore imbalances at cut zero. The coefficient of $xyz$ in that half's trace is the sum of the products of signs on adjacent sites, since the total sign is positive. There are two sign transitions per eight sites for mask 15 and four for mask 51. The coefficients are $8r$ and zero respectively. The two words even have identical complete shore marginals at $z=1$.

The two missed four-site quarters have more structure. Let $T$ alternate shores with one negative sign on each shore, and let $\bar T$ flip all four signs. Write $A,B$ for their site-matrix products. They have the same trace $p$ and determinant $d$, given by

$$
p=1-x^2-y^2+x^2y^2z^4,\qquad d=x^2y^2(z-1)^4.
$$

Each shore in the four-cycle sees both sites on the opposite shore. This gives $p$ from the two balanced shore factors. Multiplying the four site determinants gives $d$. For $U_0=0$, $U_1=1$, $U_{k+1}=pU_k-dU_{k-1}$, Cayley–Hamilton gives $A^k=U_k A-dU_{k-1}I$, and the same expression for $B$. Subtraction and equality of the two single-block traces give, for every $k\ge1$,

$$
\operatorname{tr}(A^kB^k)=\operatorname{tr}(A^{2k})+
\big[\operatorname{tr}(AB)-\operatorname{tr}(A^2)\big]U_k^2.
$$

Thus one extra seed, $\operatorname{tr}(AB)-\operatorname{tr}(A^2)$, suffices for arbitrary equal powers. Its value depends on the signs at the join. If $s$ is the product of the first two site signs of $T$, direct enumeration of the two eight-site seed words gives

$$
4sxy(z-1)\big[1-(x^2+y^2)z+x^2y^2z^4\big]-8x^2y^2z(z-1)^2 .
$$

The coefficient of $xyz$ is $4s$, so $p,d$ alone cannot select the mixed trace. The archive contains all eleven terms for each sign, direct enumeration for all four balanced tiles, and independent matrix evaluations through $k=32$, including singular specializations. The two 16-point misses have $k=2$. This gives an all-size identity for the family with its block recovered. Its cost under raw recognition and physical evaluation remains open.

**Next test.** Recover the two equal runs of $T$ and $\bar T$ from the signed cycle without supplied seams. Generate their count from $p,d$ and the mixed seed. Price masks 11565 and 11625, growing equal powers, an unequal-run control and a single-site perturbation against the selected cut and sequential baselines. Charge seed selection, coefficient expansion and checking.

~~~sh
python3 -m experiments.measure_cnf_cubic_cycle_cuts /tmp/cubic-cycle-cuts.json
python3 -m unittest solver.test_cnf_cubic_cycle_cuts
~~~
