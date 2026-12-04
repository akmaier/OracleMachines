# Reusing a signed segment inside one cycle

A four-vertex sign pattern repeated around a single 16-cycle now takes **2,138 coefficient steps** for an exact count. The sequential walk took 9,913 on the same input. Flipping one phase raised the new price to 3,392 and the sequential price to 12,220. Across all 65,536 sign assignments on this cycle, the former route fit zero under the 4,096-step cap. The new route fit 308, including 240 with a one-phase defect. These are counts on a recognized signed pair-incidence family. [Measurement artifact](../experiments/results/cnf-cubic-periodic-cycles/build.json) · [Earlier cycle boundary](cubic-cross-components.md)

## A repeated transfer and one marked vertex

The physical counter first recovers a signed pair graph with a clique, an independent shore and a single alternating cross cycle. Its canonical word records the shore and sign of each vertex. For each even proper divisor $p$ of the cycle length $n$, compare signs within each residue class modulo $p$. Their majority minimizes Hamming distance to a repeated word of length $p$. Accept the shortest template with at most one differing sign. A tied column can occur in an accepted word only with two copies and one disagreement. Either choice of sign gives a valid reconstruction. The compiled rule records the chosen segment, copy count and index of the actual difference. A separate planted-word oracle tried all single-bit repairs and tested rotations. Shuffled inputs supply none of these descriptions to the dispatcher. [Implementation](../experiments/cnf_cubic_periodic_cycles.py) · [Independent checks](../experiments/measure_cnf_cubic_periodic_cycles.py)

Let $s$ be the vertex phase, either $+1$ or $-1$. Choose $u=x$ on the clique shore and $u=y$ on the other. Counting a selected zero vertex contributes $u$, and counting an edge with two selected endpoints contributes $z$. With the previous selection as the row and the current selection as the column, the local matrix is

$$
A(s,u)=\begin{pmatrix}s&u\\s&uz\end{pmatrix}.
$$

Multiplying along the word and taking the trace counts each cyclic assignment exactly once, including its closing edge. The coefficient of $x^ay^bz^t$ is the signed weight for $a,b$ zeros on the two shores and $t$ cross edges with both endpoints zero. Each such zero has cross degree two. These three exponents therefore recover the foreground one- and two-zero edge counts used by the existing physical pair product. [Projection to the exact count](cubic-cross-components.md#a-uniform-response-rule)

Write $M$ for the matrix of one segment of length $p$ and $q=n/p$ for its copy count. Its trace $T$ is the response of the single segment with its ends joined. For $p=2$, the two vertices are connected twice on closure, so the doubly selected monomial has $z^2$. Multiplying the individual determinants gives

$$
D=\det M=\left(\prod_i s_i\right)(xy)^{p/2}(z-1)^p.
$$

Direct multiplication of a two-by-two matrix gives $M^2=TM-DI$ over this polynomial ring. Define $U_{-1}=0$, $U_0=1$, and $U_j=T U_{j-1}-D U_{j-2}$. Then $M^q=U_{q-1}M-DU_{q-2}I$. For an exact repeat the closed response is

$$
\operatorname{tr}(M^q)=
\sum_{j=0}^{\lfloor q/2\rfloor}(-1)^j\frac{q}{q-j}\binom{q-j}{j}D^jT^{q-2j}.
$$

For one defect, rotate the product to place the differing vertex at a segment boundary. Its sign flip multiplies the first column of its local matrix by $-1$. With $J=\mathrm{diag}(-1,1)$, the required response is $\operatorname{tr}(M^q J)$. Since $\operatorname{tr}J=0$, this reduces to $B U_{q-1}$, where $B=\operatorname{tr}(MJ)$ is the segment trace with just that vertex flipped. The polynomial for the recurrence is

$$
U_m=\sum_{j=0}^{\lfloor m/2\rfloor}(-1)^j\binom{m-j}{j}D^jT^{m-2j}.
$$

Both sums follow by substitution into the recurrence. The implementation caches sparse powers of $T$, expands the single binomial factor in each $D^j$ and uses the existing pair evaluator without changing its tariff. For longer marked segments one walk keeps the two coefficient tables for the distinguished vertex. Their sum gives $T$ and their signed difference gives $B$. On the 16-point input with phase mask 307 and period eight, sharing that walk brought the price from 4,687 to **4,095**. Independent physical encodings reproduced the price and the exact answer. Across the 16-point census this sharing added 112 budgeted answers.

The segment need only be discovered and evaluated once per trace type. The expansion has at most $1+\lfloor q/2\rfloor$ determinant layers, and the number of powers requested is $O(q)$. A cycle response has $O(n^3)$ possible monomials, giving $O(n^6)$ work for a general sparse multiplication. A conservative bound is $O(n^7)$ arithmetic operations with $O(n^4)$ cached coefficients. Intermediate coefficients have $O(n)$ bits by bounding the absolute sums of assignments and binomial expansions. The final physical powered factors have polynomial bit length as before. The divisor scan has an $O(n^2)$ elementary-operation bound. The rule is uniform in both period and copy count.

## Exhaustive fixed-budget comparison

| Points on one cycle | Labeled phases checked | Exact or one-defect repeats recognized | Periodic route within cap | Previous chart portfolio within cap | New portfolio within cap |
|---:|---:|---:|---:|---:|---:|
| 8 | 256 | 80 | 80 | 256 | 256 |
| 10 | 1,024 | 44 | 44 | 1,024 | 1,024 |
| 12 | 4,096 | 604 | 552 | 88 | 624 |
| 14 | 16,384 | 60 | 0 | 0 | 0 |
| 16 | 65,536 | 2,304 | 308 | 0 | 308 |

The census obtained every labeled physical answer by a Walsh transform of the literal physical subset weights. It grouped phases using independently generated shore-preserving symmetries, checked every member's transform value and compared each representative against the sequential and applicable trace-power counts. At 16 points there are 4,371 such orbits. The artifact includes the price, support, physical-answer digest and multiplicity of each recognized representative. The public pair-chart dispatcher ran with the cap on every representative. Previous and current physical-mask dispatchers also ran on selected raw inputs, including paths, multiple cycles, a degree-three near miss, arbitrary point names, opposite edge signs, transposition and changed physical bases. A conditioned-input regression checks the 4,095-step boundary and model-count lifting. [Tests](../solver/test_cnf_cubic_periodic_cycles.py) · [Reproduction and physical references](../experiments/measure_cnf_cubic_periodic_cycles.py)

At 16 points, 68 of the 256 exact repeats fit, and 240 of the 2,048 one-defect repeats fit. For the all-positive cycle the new rule costs 11,527 steps. Its 235 final profiles already require at least $235(8+15)=5{,}405$ steps to project and evaluate under the common tariff. Improving the segment build alone cannot admit that case. The four-vertex balanced template costs 4,208 steps at 20 points, exceeding the cap by 112.

For the balanced base segment, putting $z=1$ kills its determinant and gives $T=(1-x^2)(1-y^2)$. Consequently $\operatorname{tr}(M^q)$ at $z=1$ has a nonzero coefficient at each $(x^{2a},y^{2b})$ with $0\le a,b\le q$. Before specialization at least $(q+1)^2$ distinguishable terminal monomials must survive. Fixed period and a fixed two-state transfer can still produce growing work in an explicit coefficient representation.

Period search, numeric setup, cached power entries, sparse joins, terminal evaluation, capped candidate attempts and timings have separate entries in the artifact. When a repeated segment beats the existing candidates and fits the caller's cap, the physical dispatcher can use it without building the sequential response. On a miss it can continue with the sequential rule. Raw recovery, routing and independent physical checking have separate wall-clock costs from coefficient arithmetic. A public over-budget price refers to a candidate whose setup finished.

On the 23 physical inputs, budgeted answers rose from six to thirteen. All eight re-encodings of the 4,095-step case also passed. On the balanced 16-cycle the 2,138 steps comprised 1,200 for setup, including 36 for period search, and 938 for the final count. Starting from 1,680 shuffled physical blocks took 1.19 seconds. Compiling and counting once the signed cycle was available took 0.26 milliseconds. The separate reconstruction that checked the hidden coordinates took 2.20 seconds. On the aperiodic control with phase mask 37 the repeat search spent 78 steps and the subsequent sequential setup spent 3,953 before stopping. [Raw input, timing and search ledger](../experiments/results/cnf-cubic-periodic-cycles/build.json)

On the preceding fixed 31-input panel, exact budgeted answers rose from 14 to 15. The gain was the balanced 16-cycle. The earlier archive also contained 16 re-encodings of two twelve-point graphs. Both portfolios admitted all eight cycle encodings and exceeded the budget on the eight path encodings. Each comparison uses the original expected count for that physical input. [Earlier benchmark](../experiments/results/cnf-cubic-cross-components/build.json)

Outside the cap, the balanced 64-cycle used the same four-vertex segment for 16 copies. It took 236,044 steps versus 2,432,741 for the sequential transfer. The two routes produced the same 2,963 final coefficients on the supplied chart. This scaling check compares coefficient tables; the largest end-to-end physical input in this panel had 24 points.

## Where the repeat description stops

On an $n$-cycle every even proper period is at most $n/2$. For a specified period $p$, at most $(n+1)2^p$ labeled phase words lie within one edit of a repeat. Summing over the allowed periods gives $O(n2^{n/2})$ words in total, a vanishing fraction of $2^n$. For $n$ a power of two and $n\ge4$, every allowed period divides $n/2$. The exact count is $(1+n/2)2^{n/2}$: the two halves must agree or differ in exactly one place. This gives the observed 2,304 at sixteen points. The existing sequential boundary rule continues to cover aperiodic cycles at all sizes with a larger budget.

Two defects also illustrate which information a summary must retain. Start with a uniform cycle of even length $n\ge8$. Flip two phases on the clique shore at even cyclic distance $d$, where $2\le d\le n/2$. Put $x=y=1$ and $z=0$ in the response to count signed independent sets of the cross graph. Let $F_0=0,F_1=1$ denote the Fibonacci sequence, and $L_n=F_{n-1}+F_{n+1}$. A chosen vertex belongs to $F_{n-1}$ independent sets. Requiring both defect vertices to be selected splits the remaining choices into two paths and gives $F_{d-1}F_{n-d-1}$ choices, including the distance-two case with a shared forbidden neighbor. Expanding the two signs gives

$$
L_n-4F_{n-1}+4F_{d-1}F_{n-d-1}.
$$

When $d$ increases by two within the stated range, the product decreases by $F_{n-2d-2}>0$, using the Fibonacci recurrence or its two-root formula. Thus the same base period, defect count and defect shore yield at least $\lfloor n/4\rfloor$ **different response polynomials**. On a 16-cycle the four specialized values are 699, 479, 447 and 443. The full physical model counts were independently distinct at every tested distance on cycles of lengths 8, 12, 16, 20, 24, 28 and 32. The all-size separation is proved for the response polynomials. A finite rule can encode the growing distinction using the separation as a parameter. [Distance measurements](../experiments/results/cnf-cubic-periodic-cycles/build.json)

For two flips at the same position in different copies there is already an exact formula using that gap. End the base segment at the marked position. Let the two arcs contain $a$ and $b$ copies, with $a,b\ge 1$. Expanding both powers with the same two-by-two identity gives

$$
\operatorname{tr}(M^a J M^b J)=\operatorname{tr}(M^{a+b})-4M_{01}M_{10}U_{a-1}U_{b-1}.
$$

Indeed the terms involving an identity matrix cancel in the difference since $J^2=I$ and the trace permits cyclic rotation. The remaining factor is $\operatorname{tr}(MJMJ)-\operatorname{tr}(M^2)=-4M_{01}M_{10}$. Regression tests evaluated the formula against the full sequential response at three polynomial specializations, including a zero determinant, on signed segments of lengths two, four and six. [Two-marker checks](../solver/test_cnf_cubic_periodic_cycles.py)

**Next conjecture.** Test whether the two-marker formula fits the existing cap, and generalize it to different positions within the base segment. Compare changes on the same and opposite shores, adjacent and widely separated defects, and equally numerous defects that yield different physical counts. Price discovering the base word and both positions alongside composition. The daily background review's distinction between local endpoint checks and cycle closure also applies here. [4 December background review](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

~~~sh
python3 -m experiments.measure_cnf_cubic_periodic_cycles /tmp/cubic-periodic-cycles.json
python3 -m unittest solver.test_cnf_cubic_periodic_cycles solver.test_cnf_cubic_cross_components solver.test_cnf_cubic_block_counts
~~~
