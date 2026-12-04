# Counting signed cross paths and cycles

Three disjoint four-cycles and one twelve-cycle have the same point degrees and cross-edge count. On the recovered pair chart, the same counting rule fits all 4,096 point-phase assignments on the three squares, but only 88 on the long cycle. The cap is 4,096 coefficient steps. A single recurrence still counts either family exactly at every size. The difference comes from how often a component response repeats, how much cancellation its signs allow and how much work it takes to construct it. [Measurements](../experiments/results/cnf-cubic-cross-components/build.json)

## Recovering the components

Start with the existing signed complete-pair chart recovered from physical cubic products. For either choice of foreground edge sign, seek a clique of at least four points and an independent shore, with at most two cross neighbors per vertex. Every clique point then has degree at least three. Every independent point has degree at most two. This fixes the candidate shores for that sign. Check every clique row, every independent row and every cross degree. The matching and point-class routes already cover cross degree at most one. Every remaining accepted cross component is an isolated point, a path or an even cycle. This argument also allows unequal shores. [Signed chart recovery](cubic-pair-signs.md) · [Component implementation](../experiments/cnf_cubic_cross_components.py)

Walk from a path endpoint, or in either direction around a cycle. Label each point by its shore and phase. A path and its reversal represent the same component. A cycle also permits rotations. Take the least such word and group equal words. For the two possible sign choices, the dispatcher compares the plans it can compile. Once it has a signed adjacency matrix, it uses $O(k)$ row-mask operations for the shore and edge checks. The two scans for least cyclic rotation are linear in the word length. Sorting the words and traversing bit masks also cost polynomial time. Physical acquisition, candidate selection and checking have separate wall-clock measurements in the artifact.

## A uniform response rule

For a choice of zero points in one cross component, record the four exponents $(a,b,d,t)$ giving the numbers of zeros on each shore, the sum of their cross degrees and the number of cross edges with both endpoints zero. Its coefficient is the product of the phases of the nonzero points. Combine assignments with equal exponents by signed addition. A path step needs the preceding selection bit. Closing a cycle also needs the first bit. Adding a zero vertex increments its shore count and degree sum, and adds one to $t$ for each already selected neighbor whose incident edge is closed at that step. This counts every edge once. Isolated points, paths of up to three points and four-cycles are complete bipartite components. Their coefficient tables follow directly from the two signed binomial rows and $t=ab$.

Across disjoint components the exponents add and the signed weights multiply. Compile a local response once per distinct word. For repeated components use polynomial powers, sharing the two orders of an unequal pair of monomials when squaring. Integer keys pack the four exponents in a radix greater than $2k$, so ordinary key addition implements carry-free addition of the four exponents. With clique size $L$ and total zero count $i=a+b$, the foreground edge counts with one and two zeros are

$$
E_1=a(L-a)+d-2t,\qquad E_2=\binom a2+t.
$$

These are precisely the inputs needed by the previous signed pair product. If all components are cycles, then $d=2i$ and $E_1+2E_2=(L-1)a+2i$. Thus $(i,E_1,E_2)$ determines $(a,b,d,t)$ uniquely. The evaluator can write each final coefficient directly. On general paths several terms can coincide, so it adds them and removes cancellations. [Implementation](../experiments/cnf_cubic_cross_components.py) · [Physical reference with supplied shores](../experiments/measure_cnf_cubic_matched_pairs.py)

This proves closure under disjoint unions of arbitrarily long signed paths and cycles in this split pair graph. Each exponent has $O(k)$ values. A transfer layer needs at most four boundary assignments and $O(k^4)$ coefficient slots. A sparse product takes at most $O(k^8)$ coefficient operations. With at most $O(k)$ local builds and joins, $O(k^9)$ is a conservative total bound on the recovered chart. Only a constant number of full-sized polynomial tables need coexist in addition to the signed words. Each intermediate coefficient has $O(k)$ bits, and the final powered products have $O(k^3)$ bits. Neither the number of rules nor the boundary width depends on the number of components.

## Phase census at the fixed budget

| Cross graph | Labeled phases checked | Signed component rule admitted | Previous pair-chart portfolio admitted | Admitted without reuse | Lowest–highest component price |
|---|---:|---:|---:|---:|---:|
| Two squares | 256 | 256 | 256 | 256 | 361–1,222 |
| One 8-cycle | 256 | 256 | 0 | 256 | 949–1,723 |
| Three squares | 4,096 | 4,096 | 448 | 4,074 | 750–4,059 |
| One 12-cycle | 4,096 | 88 | 0 | 88 | 3,474–6,333 |
| Four squares | 65,536 | 12,928 | 0 | 12,544 | 1,219–9,632 |
| One 16-cycle | 65,536 | 0 | 0 | 0 | 9,913–17,215 |

The census computed every labeled physical parity sum for each graph with a Walsh transform. Separately, it ran the new count once per orbit, checked the exact answer against the transform and checked that every member of that orbit had the same physical answer. Square orbits use the counts of negative phases on each shore of each square. For a single cycle the verifier explicitly applies all shore-preserving rotations and reflections. There were 495 square orbits and 4,371 cycle orbits on sixteen points. The previous portfolio column prices the matching, point-class and exception routes on that same chart. In the last comparison column each occurrence builds its own response and joins sequentially. Gray-code enumeration on an already supplied chart also fits the eight-point cases. Its initial scan alone exceeds the cap on twelve and sixteen points. [Reproduction and census digests](../experiments/measure_cnf_cubic_cross_components.py)

At uniform phase, three squares cost 4,013 steps with reuse and 4,223 without. On six squares with one negative point per shore per square, the same rule takes 3,518 steps. In that case each square contributes four nonzero monomials. Their multiplicities in $r$ copies can be recovered from $(a,b,t)$, so exactly $\binom{r+3}{3}$ terms survive. Seven such squares cost 5,591 steps. Repeated squaring can also make the joins more expensive. With six **uniform-phase** squares, it costs 48,468 steps versus 40,883 for sequential construction. A shorter sequence of joins can multiply much denser inputs.

The coefficient tariff charges local signed binomial entries, transitions and updates, sparse products and pruning, packing and projecting the sufficient statistics, and the existing powered-factor evaluation. The public dispatcher stops a component build when its construction alone would exceed the caller's cap or the price of an incumbent plan. In that event the reported price belongs to a completed candidate. The artifact records the proposed component price from a separate unrestricted chart compilation, alongside the public outcome. The 4,096-step figures measure coefficient work on recognized structure. Timings for shuffled physical recipes include the cost of discovering that structure. The supplied-shore physical verifier, gray enumeration, old dispatcher and new dispatcher have separate entries. Peak Python allocations are recorded for a representative raw case.

The public dispatcher returned 14 exact answers on the 31 physical inputs, up from three. Replaying all twelve negative controls for the earlier single-partner recognizer raised budgeted coverage from one to four. Moving one cross edge to make a vertex of degree three excluded the proposed decomposition at all three tested sizes. Sixteen additional re-encodings tested changed point names, physical bases, factor order, transposition and opposite edge signs. The affordable twelve-cycle still returned its count through the public entry point and the over-budget paths retained their independently checked chart counts. [Matched-pair control archive](../experiments/results/cnf-cubic-matched-pairs/build.json) · [Raw comparison](../experiments/results/cnf-cubic-cross-components/build.json)

Boundary width alone did not predict these prices. Opening the uniform eight-cycle into a path dropped the boundary from two bits to one but raised the cost from 1,723 to 3,141 steps. The path has variable cross degrees, so the selected degree sum carries information beyond the number of zeros. The raw artifact also records the coefficient work spent trying each sign, including partially built candidates that lost or exhausted their construction allowance. Both sign orientations qualified on the uniform eight-cycle. Charging the second build as well brought the total to 2,832 steps. On the uniform twelve-point square input the opposite sign failed the structural check, so both the selected price and the total coefficient work for this component search were 4,013.

On the 24-point mixed-phase input, the public dispatcher took 31.02 seconds from 6,072 physical blocks. The selected plan used 2,181 steps to build its responses and 1,337 to evaluate them. Compiling and then counting on the recovered chart took 0.11 and 1.49 milliseconds respectively. The separate reconstruction that checked the inferred chart against withheld labels took 58.28 seconds. These measurements place the main end-to-end cost in recovering the structure. [Timing and search ledger](../experiments/results/cnf-cubic-cross-components/build.json)

## Why a finite catalog of closed cycles fails

Even at uniform phase, the table size of this particular scheme really can grow. On a $2h$-cycle take $r=\lfloor h/2\rfloor$ mutually separated matched edges, choosing every other pair around the cycle. Fix all other vertices to be nonzero. On each chosen edge pick neither, its clique endpoint, its independent endpoint, or both. The numbers in these four classes sum to $r$ and can be recovered from $(a,b,t)$. All coefficients are positive, so these $\binom{r+3}{3}$ profiles survive in the full response. Since $d=2(a+b)$, the cycle has only three independent exponents and $O(h^3)$ profiles altogether. This gives a tight cubic order for an **explicit monomial table** on uniform cycles with two boundary bits.

There is also a limit on which operations can generate the family. Suppose a library stores exact responses of uniform **closed even cycles** and its only composition is multiplication for disjoint union. To distinguish these responses, discard assignments with $t>0$ and sum the remaining coefficients. This gives the number of independent sets of the cross graph, irrespective of the surrounding clique. For a cycle on $n$ vertices it is the trace of the $n$th power of the two-state matrix with rows $(1,1)$ and $(1,0)$. Adjacent selections of two ones are forbidden and taking the trace enforces the closing edge. Its eigenvalues are $\phi=(1+\sqrt5)/2$ and $\psi=(1-\sqrt5)/2$. The value is $L_n=\phi^n+\psi^n$. For positive even sizes $u,v$,

$$
L_u L_v=L_{u+v}+L_{|u-v|}>L_{u+v},
$$

because $\phi\psi=-1$. Total vertex count is recorded in the full response. By repeated application, no product of two or more smaller closed even cycles of the right total size has the response of the single longer cycle. A finite catalog with only this multiplication therefore misses infinitely many cycles. On twelve vertices the independent-set counts are 322 for the long cycle and 343 for three squares. On sixteen they are 2,207 and 2,401. The signed pair counts also differ when two negative phases on one twelve-cycle move from adjacent positions to distance three, despite identical phase totals on the two shores. [Exact counts and checks](../experiments/results/cnf-cubic-cross-components/build.json)

Keeping two boundary bits until closure gives one finite rule for every one of these cycles. The lower bound applies to the specified closed-component library. This research concerns a recognized family of cubic predicates in the SAT program. Uniform efficient coverage of arbitrary CNF remains open. [Scheme definitions and partition](finite-sat-schemes.md)

**Next conjecture.** Reuse a repeated signed segment *within* a connected cycle by composing its two-by-two boundary response, then close the two ends exactly once. Compare periodic and aperiodic phase words on a single sixteen-cycle against the existing sequential walk at the same cap. Include the cost of discovering a period, support growth during powering, and a one-phase defect. The daily background review also distinguishes a spanning cycle from merely satisfying local endpoint conditions. Here the trace and the independent physical calculation explicitly check closure. [4 December background review](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

~~~sh
python3 -m experiments.measure_cnf_cubic_cross_components /tmp/cubic-cross-components.json
python3 -m unittest solver.test_cnf_cubic_cross_components solver.test_cnf_cubic_block_counts
~~~
