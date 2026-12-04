# Counting complete pair-incidence grids with exceptional signs

**A fixed rule recovers a symmetric grid from shuffled cubic masks and does exact counting on the graph of sign exceptions.** With $k$ points, the full missing-edge graph has width $k-1$. The new rule admits arbitrary sizes whenever either sign class, viewed as edges between points, has treewidth at most two. At 20 points the physical input had 190 pair vertices and 3,420 cubic blocks. Uniform signs cost **179 counting steps**, and one flipped pair cost **729**. The previous counter priced both at 799,014,912. [Measurements](../experiments/results/cnf-cubic-pair-signs/build.json)

## Recovering the scheme

Start with the existing grid certificate for an XOR of affine three-factor products. Each occupied cell spans the independent common, row and column directions incident to it. Shared planes identify the two shores, and the recovered affine targets determine a phase bit on each axis. The candidate point shore has size $k\ge4$ and the opposite shore has size $M=\binom{k}{2}$. The algorithm checks that every opposite vertex is missing exactly two distinct points and that the $M$ resulting pairs are distinct. These checks certify the complete pair set. A changed input with two duplicate pairs passes every degree check in the experiment and fails the distinct-pair check. Changing the representative of an axis plane by its common direction can change the common phase coordinate. The coefficient on that axis stays fixed. The driver checks every point and pair phase against the withheld labels after recovery. [Recognition and counter](../experiments/cnf_cubic_pair_signs.py) · [Grid certificate](cubic-grid-boundaries.md)

Try each sign $s\in\{+1,-1\}$ as background. Put an edge in the exception graph for every pair with sign $-s$. A width-two graph on $k$ vertices has at most $2k-3$ edges by its elimination order. A candidate passing that test goes through the width-two recognizer. Price both successful candidates and keep the cheaper one. This matters even with six points. Six negative pairs forming $K_4$ have width three. Using negative as the background gives nine exceptional edges of width two. Choosing the smaller exception set would miss this input.

The dispatcher can also avoid constructing expensive flat plans. In a certified grid with $r,c$ lines, only the check for a row can be supported entirely in that row. Each column touches at least two rows, and the common check touches every cell. Independence leaves $1+c$ crossing checks for a row partition. Each row has at least one local counting state. Thus the two flat plans cost at least $(1+r)2^{1+c}$ and $(1+c)2^{1+r}$ respectively. If the certified polynomial plan beats both bounds and the incumbent, it can be selected immediately. [Routing and lower-bound comparison](../experiments/cnf_cubic_block_counts.py)

## Counting after summing out all pair bits

Hold the number $i$ of zero point bits fixed, and let $t=-3$. A pair with $d$ zero endpoints sees $i-d$ occupied zero points. Summing its own bit contributes $t^{i-d}+s_e$, where $s_e$ is the sign of that pair. The numbers of pairs in the three endpoint classes are

$$
C_0=\binom{k-i}{2},\qquad C_1=i(k-i),\qquad C_2=\binom{i}{2}.
$$

Ignore empty classes. When all signs are $s$, multiply $\prod_d (t^{i-d}+s)^{C_d}$ by the signed number of point assignments at weight $i$. The point signs can be arbitrary. The existing signed binomial recurrence obtains all those coefficients in $k+1$ entries. Adding the common-one channel and applying the grid normalization gives the bias and then the physical model count.

For exceptional signs write $B_d=t^{i-d}+s$ and $F_d=t^{i-d}-s$. At a weight where every active $B_d$ is nonzero, set $D=\prod_{d:C_d>0}B_d$. Give an exceptional edge with $d$ zero endpoints the integer weight $Q_d=F_d(D/B_d)$. Sum the products of exceptional weights and point phase signs over point assignments of weight $i$. Multiply the result by $\prod_d B_d^{C_d}$ and divide by $D^m$, where $m$ is the number of exceptions. The division is exact because each exceptional edge replaces precisely one background factor. Unattainable endpoint classes may receive zero in the intermediate tables because they cannot contribute at the requested total weight.

This sum uses the same elimination program, polynomial convolutions, table indices and work accounting as the missing-edge counter. Only the local edge weights and the set of marked vertices change. A message stores a partial point count and at most two remaining point bits. Isolated points contribute signed binomial coefficients. Marking nonzero points when $i>k/2$ bounds the needed degree by $\min(i,k-i)$. For $v$ points incident to exceptions the work is $O((k+1)(v+1)^3)$ coefficient operations, with $O((v+1)^2+k)$ retained coefficients. Each integer has $O(k^3)$ bits, and integer powers can be evaluated in polynomial bit time. The compiled exception program has $v$ eliminations. A fixed exception graph therefore takes only linear growth in coefficient operations as additional symmetric points are introduced. Reading the physical factor masks and writing the possibly large integer answer have their own costs.

Negative background signs need an exact treatment at $i=0,1,2$. The factor $B_i$ is zero, so every pair with $i$ zero endpoints must be exceptional for an assignment to contribute. At $i=0$ this requires every pair to be exceptional. At $i=1$ the single zero point must have exceptional degree $k-1$. At $i=2$ the two zero points must form an exceptional edge $ab$. Its numbers of exceptions with two, one and zero zero-endpoints are $1$, $\deg(a)+\deg(b)-2$, and the remaining exceptions. A scan of the points and edges groups these surviving assignments with their signed multiplicities. Direct multiplication by the background and flipped powers then handles the zeros without division.

## Fixed budget and equal-input controls

The following queries used random affine targets in the supplied factors. The program saw the encoded masks, their targets and the physical width. The source pair list, point order, signs and transformation were withheld. The step cap was 4,096.

| Points | Exceptional pairs | Background | Boundary bits | Peak message entries | Counting steps | Previous estimate |
|---:|---|---|---:|---:|---:|---:|
| 12 | Spanning path | Negative | 1 | 38 | 2,118 | 1,089,536 |
| 12 | Spanning cycle | Negative | 2 | 76 | 4,671 | 1,089,536 |
| 14 | Spanning path | Negative | 1 | 44 | 3,194 | 5,996,544 |
| 14 | Branching tree | Negative | 1 | 46 | 4,092 | 5,996,544 |
| 14 | Branching tree | Positive | 1 | 46 | 4,580 | 5,996,544 |
| 20 | None | Negative | 0 | 0 | 179 | 799,014,912 |
| 20 | One edge | Positive | 1 | 7 | 729 | 799,014,912 |

Across the 60 physical inputs in the main panel, 51 fit the cap, including 35 that the previous counter declined. The 14-point path had message depth eight. The tree had depth four. The extra convolutions at branches still made the tree more expensive. Six encodings of the same 10-point signed path, with the two shores exchanged and three independent mask transformations, all returned the same answer in 1,308 steps. Replaying all ten earlier pair-incidence queries reproduced every count, including four previous budget declines. Two adjacent negative edges and two disjoint negative edges gave different verified counts at each of 5, 8, 12 and 16 points.

Uniform pair signs cost exactly $9k-1$ under the implementation's coefficient-step model. There are $3k-3$ nonempty endpoint classes across all point weights. Each class contributes a scalar weight and a powered factor. The rest of the price covers the signed coefficients, powers of $t$, and sums. With a single exceptional edge on a positive background, the selected two-vertex program costs $37k-11$ for $k\ge4$. For each of the two endpoint weights its work after setup is 17 steps, the two next-to-endpoint weights cost 29 each, and each other weight costs 35. Setup and the final channels add $2k+2$. This gives a sharp boundary of **4,096 steps at 111 points** and **4,133 at 112**. These last two experiments start with the supplied incidence chart. Both full integer answers were computed and independently checked, and the artifact stores their bit lengths and SHA-256 digests. The largest end-to-end shuffled-mask example in this panel has 20 points.

The step metric charges scalar class evaluations, powered factors, clearing the denominators, convolution multiply-adds, local scales and coefficient accumulations. For singular weights it also charges the point and edge scan and evaluation of the surviving profiles. Recognition, scheduling and physical count checking are measured separately. A direct alternative uses a Gray order on all point subsets, maintains induced negative-edge and degree totals, and batches equal products. It has $2^k$ label visits even when few final histogram keys survive. The archived results include its cap outcome and, through 16 points, its exact count, work and histogram size. On the 12-point negative-background path, enumeration grouped 4,096 labeled assignments into 98 classes and cost 17,339 steps. With the chart supplied, the message calculation took 0.44 ms and enumeration took 1.38 ms in the recorded run. Starting from the physical masks, the default counter took 153 ms with 4.29 MB of peak traced Python allocations. The previous counter and the new counter were compared on the identical physical inputs. [Measurement driver](../experiments/measure_cnf_cubic_pair_signs.py)

## Where this representation stops

Color a clique on half the points negative and every other pair positive. The negative graph contains the first clique, and the positive graph contains a clique on the other half. Either choice of background therefore forces width at least $\lfloor k/2\rfloor-1$ for an explicit exception-edge elimination. The new route declined these controls at 8, 12 and 16 points. The existing flat route also exceeded the budget. A supplied partition into the two point groups still permits a polynomial exact count. For each of the two zero counts, the number of pairs of each sign and endpoint class follows from ordinary binomial products. At 16 points this gives 81 weight profiles. This limitation belongs to explicit exception-graph messages.

The independent reference eliminates the physical selector bits and projects column parities over point subsets. For large symmetric controls it groups that physical sum by point classes, explicitly verifying constant pair signs within and between the supplied classes. On small controls this agrees with the ungrouped physical sum. The Gray-code calculation independently checks the character expression. Tests exhaust all 2,048 point, pair and common phases on four points. They also cover the exact budget with a physical pin, an output flip and a free bit. [Independent physical calculation](../experiments/measure_cnf_cubic_grid_holes.py) · [Regression tests](../solver/test_cnf_cubic_block_counts.py)

**Next conjecture.** Recover groups of interchangeable points from the signed pair neighborhoods. Price the product of their weight counts alongside exception width. Start with the two-clique controls, then perturb individual signs and test whether a small graph of exceptional interactions can be combined with a class-based background whose signs depend on both classes.

~~~sh
python3 -m experiments.measure_cnf_cubic_pair_signs /tmp/cubic-pair-signs.json
python3 -m unittest solver.test_cnf_cubic_block_counts
~~~
