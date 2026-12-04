# Two changed signs in a repeated cycle

The exact counter now handles two changed signs anywhere in an even-period template, including changes in different positions of the segment. On the 16-cycle this brought **336 additional labeled sign assignments** under the 4,096-step counting budget, raising coverage from 308 to 644 of 65,536. All 336 have the two half-cycle disagreements on the same shore. The cheapest adjacent, opposite-shore pair took 4,839 steps. The domain here is the signed cycle recovered from a cubic pair-incidence predicate. [Measurement artifact](../experiments/results/cnf-cubic-marked-cycles/build.json) · [Earlier one-change rule](cubic-periodic-cycles.md)

## What the counter recognizes

Start with the inferred alternating cycle word of length $n$. An admissible template has an even proper period $p$ dividing $n$, so it preserves the two shores. The earlier scan takes exact and one-change words first. For an even number of copies, compare the two halves column by column. Each changed sign creates at most one disagreement. Zero or one disagreement already qualifies for the earlier scan at period $n/2$. Exactly two disagreements identify both marked columns directly. Conversely, changing one sign in each of those two columns makes the halves equal. This accounts for a pair of changes even when the generating period was shorter than the recovered half. If both changes were at antipodal vertices, the two halves still agree.

For an odd number of copies, choose the majority sign in each residue class modulo each candidate $p$. This minimizes the number of repairs for that period. Record the base and the two differing vertices when the minimum is two. Comparing the physical word with the templates costs $O(n^2)$ elementary operations in the worst case after graph recovery. Together the scans recognize exactly the words at distance at most two from the union of proper even-period templates on the supported cycles. No prefix, position, period or copy count is supplied to the public counter. [Recognizer and compiler](../experiments/cnf_cubic_marked_cycles.py) · [Routing](../experiments/cnf_cubic_periodic_cycles.py)

## Why two different positions can share one rule

Use the local transfer $A(s,u)=\left(\begin{smallmatrix}s&u\\s&uz\end{smallmatrix}\right)$ from the one-change experiment. The variable $u$ is $x$ on the clique shore and $y$ on the independent shore. A sign change multiplies the transfer on the right by $J=\operatorname{diag}(-1,1)$. For any two half products $A,B$, the two-by-two adjugate identity gives

$$
\operatorname{tr}(AB)=\operatorname{tr}(A)\operatorname{tr}(B)-\operatorname{tr}(A\operatorname{adj}B).
$$

Equal halves have correction $2\det A$. With one disagreement, write $A=PQ$ and $B=PJQ$. Cyclicity of the trace reduces the correction to $-\det P\det Q\,\operatorname{tr}J=0$.

With two disagreements, rotate the **whole cycle** to end a half at the end of the shorter arc between the marked columns. Write $A=PQ$ and $B=PJQJ$, so $Q$ spans that arc. Then

$$
\operatorname{tr}(A\operatorname{adj}B)
=\det P\,\operatorname{tr}(QJ\operatorname{adj}(Q)J)
=2\det A+4\det P\,Q_{01}Q_{10}.
$$

The last equality follows by multiplying the four scalar entries of $Q$. For a short arc ending in $(s,u)$, remove that last vertex and let $Z$ be the remaining signed path sum with left endpoint unselected and right endpoint selected. Then $Q_{01}=u Z$ and $Q_{10}=s Z_{\rm rev}$, where the second path uses the reversed interior. A palindromic interior needs one path table. Every determinant is an explicit monomial times $(z-1)^{\text{length}}$. The identities use integer polynomials and also hold when a determinant vanishes. The two shorter closed traces can apply the same rule recursively. The local sequential walk handles a leaf whose halves disagree in three or more columns. [Implementation](../experiments/cnf_cubic_marked_cycles.py) · [Independent subset checks](../solver/test_cnf_cubic_marked_cycles.py)

An odd number of copies also has a uniform construction. Choose the shorter cyclic distance between defects and cut just after its first vertex. The first defect ends the last copy, and the second now lies in a different copy. Write $X,Y$ for those two altered transfers and $M$ for a clean copy. The required trace has the form

$$
F(a,b)=\operatorname{tr}(Y M^a X M^b).
$$

For either gap, increasing its length by two gives $F_{j+2}=T F_{j+1}-D F_j$ with $T=\operatorname{tr}M$ and $D=\det M$. Thus **at most four seed traces**, with both gap lengths in $\{0,1\}$, suffice for all separations and copy counts. Zero- and one-copy gaps use their seed directly. This proves closure for arbitrary positions, including marks in the same original copy. On a 42-cycle with period six and defects 20 vertices apart, four seeds and four recurrence applications gave the same response as the sequential walk, for 470,454 versus 608,916 steps.

The boundary still has two selection states. A stored polynomial can have $O(n^3)$ distinct monomials, indexed by the two shore counts and the number of doubly selected cross edges. A conservative bound for this compiler is $O(n^7)$ arithmetic operations and $O(n^3)$ live coefficient entries. A sparse multiplication costs at most $O(n^6)$, the gap recurrence uses $O(n)$ such steps, and the child lengths in the recursive half traces decrease geometrically. The coefficients in these transfers have $O(n)$ bits from the assignment and determinant expansions. The pricing of the final physical factors is the same as in the previous experiment. [Physical evaluation](cubic-cross-components.md#a-uniform-response-rule)

## Budget and independent checks

| Cycle vertices | Labeled assignments checked | Distance exactly two | Prior portfolio within 4,096 | Current portfolio within 4,096 |
|---:|---:|---:|---:|---:|
| 8 | 256 | 96 | 256 | 256 |
| 10 | 1,024 | 180 | 1,024 | 1,024 |
| 12 | 4,096 | 1,512 | 624 | 1,152 |
| 14 | 16,384 | 364 | 0 | 0 |
| 16 | 65,536 | 7,168 | 308 | 644 |

We generated all admissible templates independently in planted cycle order and measured the Hamming distance to the nearest one. A Walsh transform of literal physical subset weights supplied answers for every one of the 87,296 labeled assignments. The benchmark checked the answer of every label in each shore-preserving symmetry orbit, the sequential coefficient table of every recognized representative and both capped portfolios. Replaying all 31 chart entries from the preceding raw-input archive preserved its 21 admissions. For one 12-cycle orbit of 12 labels the dispatcher selected a more expensive affordable answer, 3,819 versus 3,732 steps. [Census, comparisons and replay](../experiments/measure_cnf_cubic_marked_cycles.py)

| Shorter distance between mismatched half columns on 16 vertices | Labeled phases | Fit with one fold level | Fit with recursive folds | Cheapest recursive count |
|---:|---:|---:|---:|---:|
| 1, opposite shores | 2,048 | 0 | 0 | 4,839 |
| 2, same shore | 2,048 | 64 | 256 | 2,795 |
| 3, opposite shores | 2,048 | 0 | 0 | 5,661 |
| 4, same shore | 1,024 | 0 | 80 | 3,745 |

For 3,264 of the 4,096 opposite-shore words, projection and terminal evaluation alone exceed the cap. On this size the common tariff charges $23m+80$ for these two steps with $m$ nonzero profiles. Cutting only the cost of constructing the transfer cannot admit those words under that tariff. The cheapest adjacent example has 142 profiles, leaving room below the cap if its construction becomes cheaper.

Allowing a second fold level added 272 answers while keeping the binary transfer and final evaluator fixed. For phase mask 5973 the winning count took 2,795 steps, including 58 for recognition and 908 for final evaluation. The sequential route took 10,891. Eight raw re-encodings varying the names, physical basis, transposition and background sign all recovered the same price and their independently checked answers. Another input fits at 4,095 and declines at 4,094. A conditioned re-encoding reproduced the price and the lifted count. At 64 vertices a period-four word with defects two positions apart retained 5,939 final coefficients and took 1,124,230 steps versus 2,758,759 sequentially. The larger cases check equality of the complete chart response. Independent supplied-geometry physical counts in the scaling panel extend through 24 vertices. [Raw runs, scaling and resource ledgers](../experiments/results/cnf-cubic-marked-cycles/build.json)

The cap measures coefficient arithmetic, including the preceding unsuccessful period search on a winning two-mark route. The raw-mask decoder, graph recognition and physical verifier have separate timings. On the 1,680-block input with mask 5973 the raw dispatcher took about 1.2 seconds. With the chart available the marked compiler peaked at 8,200 Python bytes versus 82,240 for sequential compilation. On the rejected mask 37 the template search used 88 steps and the subsequent sequential compiler spent another 3,953. The artifact records both attempts and the terminal factor tariff. The daily external review's cycle example also turns on a closure condition at the endpoints. Here the adjugate identity provides that condition for the signed counting problem. [Daily background review](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

## How far does this description reach?

On a power-of-two cycle with $h=n/2$, every proper even period divides $h$. The first half has $2^h$ choices. Zero, one or two disagreements in the second half give exactly $2^h(1+h+\binom h2)$ accepted words. Three independent disagreements exclude a word at every power-of-two size starting at eight. For general even $n$, summing the radius-two Hamming balls over all period lengths gives $O(n^2 2^{n/2})$ accepted words. Their fraction tends to zero. The same sequential boundary rule can still count every phase word in polynomial time.

**Next conjecture.** Use complementation within each shore to reduce the cost of the opposite-shore cases. For the signed coefficient $W(a,b,t)$, complementing the selected clique vertices sends $(a,b,t)$ to $(h-a,b,2b-t)$ and multiplies the weight by the product of all clique-shore phases. Complementing the independent shore similarly gives $(a,h-b,2a-t)$. Each identity follows by replacing the selected endpoint on every cross edge of that shore. We checked both identities on every distance-two representative in the five censuses. The cheapest adjacent 16-cycle has 142 nonzero coefficients in only 37 such orbits. Test whether storing and composing one coefficient per orbit can admit it after charging reconstruction and all physical evaluations. The physical weights of different members still have to be evaluated or combined exactly. [Coefficient checks](../experiments/measure_cnf_cubic_marked_cycles.py)

~~~sh
python3 -m experiments.measure_cnf_cubic_marked_cycles /tmp/cubic-marked-cycles.json
python3 -m unittest solver.test_cnf_cubic_marked_cycles solver.test_cnf_cubic_periodic_cycles solver.test_cnf_cubic_cross_components solver.test_cnf_cubic_block_counts
~~~
