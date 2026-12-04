# Exact counting on hidden grids with missing rectangles

A single counting rule handles a growing matching, a forest of disjoint stars, and arbitrary vertex-disjoint complete rectangles of missing cells. The input is an XOR of three-factor affine products in shuffled physical coordinates. The counter recovers the grid from those masks. It needs no row labels, column labels, list of holes, or stored answers for smaller grids. For a square missing a perfect matching, **four signed types suffice at every size**. With all four present, the same 4,096-step budget admits side 33 at 3,919 steps and declines side 34 at 4,151. [Measurements](../experiments/results/cnf-cubic-grid-holes/build.json)

## What the masks certify

The family has a connected surviving row-column graph, at least two cells on each surviving line, and independent character directions $u,e_1,\dots,e_r,t_1,\dots,t_c$. Cell $(a,b)$ spans $\langle u,e_a,t_b\rangle$ in the dual of the global dependency space. Under these assumptions the sets of blocks sharing a plane give the two shores up to exchange, by the same two-coloring proof as for [complete grids](cubic-plane-covers.md). The counter checks the common line, the incident planes, full independence and uniqueness of the occupied cells. The missing columns of two rows must be identical or disjoint. This condition is necessary and sufficient for all nontrivial components of the missing-edge graph to be complete bipartite graphs. Grouping equal nonempty row masks recovers the components. Each operation is polynomial in the supplied factor description. Recognition from a bare cubic polynomial or unrestricted CNF remains a separate problem. [Chart checks](../experiments/cnf_cubic_complete_grid.py)

## Why one recurrence works

With the common bit zero, let $i,j$ be the number of zero row and column bits and $h$ the number of missing edges with both endpoints zero. Each occupied zero-zero cell contributes a relative factor of $t=-3$. The weight is $t^{ij-h}$. Already at $i=j=1$, moving the zero column from a present edge to a missing edge changes the weight from $-3$ to $1$.

Fix $i$. In missing rectangle $g$, let $d,n$ be its row and column counts and $b$ the number of negative column signs. If $k$ rows in $g$ are zero, each zero column of that rectangle sees exactly $i-k$ occupied zero rows. Write $A_g(k)=[z^k]\prod_{a\in g}(z+s_a)$, where $s_a$ is the phase sign for setting row $a$ to one. Summing the column bits immediately gives the polynomial

$$
P_{g,i}(z)=\sum_{k=0}^{\min(d,i)} A_g(k)
  (t^{i-k}+1)^{n-b}(t^{i-k}-1)^b z^k .
$$

Rows with no holes give factors $z+s_a$. Columns with no holes give the same column factor with $k=0$. Since the rectangles have disjoint endpoints, taking coefficient $i$ of the product enforces the only remaining condition, the total number of zero rows. Sum these coefficients over $i$. The common-one channel contributes its sign times $2^{r+c}$ when all axis signs are positive, and zero otherwise. Multiplying the combined sum by $(-2)^N/2^{1+r+c}$, for $N$ occupied cells, yields the bias on attainable syndromes. The existing physical-rank and constant corrections give the final exact model count.

Rectangles with the same two sizes and the same two negative-sign counts share one polynomial. Write $F=\prod_s P_s^{m_s}$ over distinct types. To obtain $[z^i]F$, the implementation uses $F'=\sum_s m_s P_s'(F/P_s)$. From $P_s(F/P_s)=F$, each successive quotient coefficient needs only the last $\deg P_s$ coefficients. The divisions are exact integer divisions. The constant term used as divisor is nonzero for $i>0$. When $i$ exceeds every outer block size, reversing the full factors allows extraction at degree $r-i$ with nonzero leading terms. At $i=0,r$ an endpoint product suffices. Both orientations are priced before counting. [Recurrence and work accounting](../experiments/cnf_cubic_grid_holes.py)

The sum of degrees over distinct types is at most $r$, since each type has at least one disjoint representative. Computing all $r+1$ answers takes $O(r^3)$ coefficient operations and $O(r)$ simultaneously retained coefficients. Intermediate integers have $O(rc+r+c)$ bits, and integer powers can be evaluated in polynomial bit time. The step budget counts coefficient operations, recurrence taps and accumulator updates. It excludes mask elimination and treats an integer power or product within a coefficient as arithmetic work at the coefficient level. End-to-end timings and traced allocations in the artifact include discovery and the physical conversion.

## Where the fixed budget falls

For a perfect missing matching on an $s\times s$ square, a hole type is just the pair of endpoint signs. With $T\le4$ types the charged work is exactly

$$
3s+4+(2s+4)T+(1+3T)\lfloor s^2/4\rfloor .
$$

Indeed the requested coefficient order at row weight $i$ is $\min(i,s-i)$, and these orders sum to $\lfloor s^2/4\rfloor$. Every factor has degree one. The quotient recurrence retains at most four integers across types, in addition to the signed coefficients and powers of $-3$. The following counts used independent random affine targets with the chart withheld.

| Square with a missing matching | Signed types | Counting steps | Earlier route estimate | Fits 4,096 |
|---|---:|---:|---:|---|
| 16 × 16 | 4 | 1,028 | 4,325,376 | Yes |
| 32 × 32 | 4 | 3,700 | 558,345,748,480 | Yes |
| 33 × 33 | 4 | 3,919 | 1,151,051,235,328 | Yes |
| 34 × 34 | 4 | 4,151 | 2,370,821,947,392 | No |
| 40 × 40 | 4 | 5,660 | 178,120,883,699,712 | No |

With aligned signs the 40 × 40 case used 1,808 steps. On the 64 × 4 star cases the rule used 44–92 steps, while the earlier route priced 4,128. At 32 × 32 one mixed-star case used 12,643 steps, and one case with disjoint 2 × 2 holes used 9,365. The common recurrence covers all these sizes. Its number of signed rectangle types and the cost of each evaluation can grow. The budget declines were repeated at their quoted prices and checked against independent answers for every recognized chart.

On the four-type 32 × 32 matching, the default took 0.32 s from shuffled masks to exact count, with 8.89 MB of peak traced Python allocations. Counting from the recovered chart alone took 1.2 ms and 5.25 kB. The independent physical calculation, given the planted labels, took 6.1 ms. The previous counter spent 0.57 s pricing the same masks and exceeded the cap. These are individual timings on the measurement host. [Recorded timings and estimates](../experiments/results/cnf-cubic-grid-holes/build.json)

## Independent checks and exclusions

The reference starts from the planted physical parity equations. Translate each bit so that one matches its target. Summing over the first bit of each cell, subject to their global parity, leaves the disjoint-support and all-active cases for the two remaining bit matrices. For the disjoint count, let $p_a,q_b$ be their translated row and column parities, and $N(a)$ the occupied columns of row $a$. Fourier projection on column parity gives

$$
2^{-c}\sum_{J\subseteq[c]}(-1)^{\sum_{b\in J}q_b}
\prod_a \frac{3^{|N(a)|-|J\cap N(a)|}+(-1)^{p_a+|J\cap N(a)|}}{2}.
$$

On an unselected column a cell has three disjoint settings. On a selected column the two settings with row bit zero cancel. Projecting each row onto its parity gives the displayed factor. The reference evaluates the subset sum literally through 12 columns. At larger widths it groups subsets by total size and by size in each missing column group, using binomial coefficients and ordinary convolution. Serial and balanced convolution agree. Separate syndrome enumeration checks narrow grids, and exhaustive enumeration checks the smallest physical cases. The unit test transforms the literal character weights for every sign assignment on three small graphs. The generator scrambles the physical coordinates, rebases each affine block and shuffles the blocks. Withheld memberships and holes are compared only after reconstruction. [Reproduction driver](../experiments/measure_cnf_cubic_grid_holes.py) · [Tests](../solver/test_cnf_cubic_block_counts.py)

Of 69 new queries, 63 returned an exact answer at the cap. On 83 archived queries eight previous declines now fit and nine still exceed their budgets. A 6 × 6 pair shows why the degree sequence alone loses information. Two disjoint missing squares and a missing eight-cycle have the same row and column degree sequences and identical zero targets and syndrome. Their exact counts are respectively 1,180,178,134,930,106,089,472 and 1,180,178,139,601,822,547,968. The cycle falls back to the flat interface at 1,664 steps. On an 8 × 8 grid, a missing path of three edges also defeats rectangle recognition and the flat route needs 8,704 steps.

**Next conjecture.** Use a message at each edge of a missing tree, indexed by the shared endpoint bit and a partial zero count. Test growing paths and branching trees from shuffled factor masks. Hold boundary width fixed while changing depth, then add a cycle and measure the cost of retaining another endpoint. The rectangle and degree-sequence failures identify which information the next scheme must retain.

To reproduce, run the following commands at the repository root.

~~~sh
python3 -m experiments.measure_cnf_cubic_grid_holes /tmp/cubic-grid-holes.json
python3 -m unittest solver.test_cnf_cubic_block_counts
~~~
