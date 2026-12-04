# Reusing complementary shore counts on a signed cycle

On the 16-point cycle, 948 of the 65,536 labeled point-phase assignments now fit the 4,096-step counting budget. The preceding two-mark solver admitted 644. The 304 gains include the first 64 cases with disagreements in adjacent columns on opposite shores. One case falls from 4,839 to 3,897 steps. The same construction uses 37 signed coefficients to evaluate 142 distinct physical terms. [Measurements and independent counts](../experiments/results/cnf-cubic-shore-orbits/build.json)

## What the counter reuses

The input is a hidden cubic pair-incidence grid. The decoder recovers a clique and an independent shore of size $h$ joined by a cycle of length $2h$. The existing periodic-word recognizer checks the signs on antipodal positions. The new route handles even $h$ with exactly two disagreeing half-columns, after the shorter-period and one-defect checks. It takes the positions and signs from the recovered cycle. [Recognized templates and recursive trace identity](cubic-marked-cycles.md)

Let $W(a,b,t)$ be the signed multiplicity of selections with $a$ selected clique vertices, $b$ selected independent vertices and $t$ cross edges selected at both ends. Complementing the clique selection sends $(a,b,t)$ to $(h-a,b,2b-t)$, since the $b$ vertices touch $2b$ cycle edges. The signed coefficient changes by the product of all clique phases. The independent-shore reflection sends the triple to $(a,h-b,2a-t)$ with its own shore sign. They commute. A coefficient fixed by a reflection of negative sign vanishes.

The solver multiplies the two half traces only for output rows with $2a,2b\le h$. On a central row it stores one side of the remaining reflection in $t$. Child traces still use the full two-state recurrence. For adjacent disagreements, the two determinant terms from the trace identity have a common signed monomial $M$ and combine to $2M(z-1)^{h-1}(z+1)$. Their row is central on both shores. Both shore signs are negative, so its central coefficient vanishes and only its lower half needs direct construction. For larger separations the same corner projection uses the full arc correction. [Coefficient construction](../experiments/cnf_cubic_shore_orbits.py)

Different members of an orbit generally contribute different physical weights. At fixed $i=a+b$, set $d=\binom a2+t$. The exceptional pair counts with exactly two and exactly one selected ends are $d$ and $e=(h-1)a+2i-2d$. Write $r_j=(-3)^{i-j}+s$ and $f_j=(-3)^{i-j}-s$ for background sign $s$. In the existing six-factor product, increasing an exceptional exponent by one replaces a factor $r_j$ by $f_j$. Consequently the ratio of physical factors for two profiles of the same $i\ge3$ is

$$
\left(\frac{r_0 f_1}{f_0 r_1}\right)^{(h-1)\Delta a}
\left(\frac{f_0 r_1^2 f_2}{r_0 f_1^2 r_2}\right)^{\Delta d}.
$$

A direct product seeds each sector. One numerator and denominator per distinct jump suffice for subsequent terms, and each jump divides exactly. Reflected rows reuse the same differences in $t$ and point to the same stored coefficients. Small sectors $i\le2$ use direct evaluation to handle zero factors. [Physical product and normalization](../experiments/cnf_cubic_point_classes.py)

## A fixed rule and a growing table

For the uniform positive cycle, write $N(a,b,t)$ for the unsigned multiplicity. Give one vertex on each shore a negative phase. Within a class, the fraction of assignments selecting a given clique vertex is $a/h$ and the fraction selecting a given independent vertex is $b/h$, by rotation. If the two marked vertices are adjacent, shore-preserving rotations and reflections are transitive on all $2h$ cross edges. The fraction selecting both marked endpoints is therefore $t/(2h)$. Expanding the product of the two sign flips gives the all-size identity

$$
W_{\rm adjacent}(a,b,t)=\frac{h-2(a+b)+2t}{h}\,N(a,b,t).
$$

Thus a single transformation of the unsigned table covers all cycle sizes and placements of this adjacent pair. The exact 3,897-step case also has signs in its repeated base. Its compiler uses the more general signed trace construction above. Substituting the adjacent multiplier at distance three gave an incorrect table at every tested size from 8 through 64 in the scaling panel.

There is a sharp limit on storing one entry per nonzero shore-complement orbit, even on the uniform base with just these two marks. At any distance, the joint selection probability is nonnegative, so $W\ge(1-2(a+b)/h)N$. Take $r=\lfloor(h-1)/4\rfloor$ mutually isolated matched edges of the cycle, for example every second edge of one alternating perfect matching until $r$ edges are chosen. On each choose neither endpoint, only its clique endpoint, only its independent endpoint, or both. The numbers of the four choices determine $(a,b,t)$ and can be recovered as $(r-a-b+t,a-t,b-t,t)$. This realizes $\binom{r+3}{3}$ distinct nonzero coefficients because $a+b\le2r<h/2$. Distinct triples here cannot be reflections of one another, as reflecting either shore sends its count above $h/2$. There are at most $(h+1)^2(2h+1)$ profiles in total. The explicit orbit table therefore requires $\Theta(h^3)$ entries on this family. The proof counts entries in this representation. The number of construction rules stays fixed, and a different representation could compute the final scalar with less storage.

## Budget and controls

| Cycle vertices | Labeled phases checked | Prior portfolio within 4,096 | With shore symmetry |
|---:|---:|---:|---:|
| 8 | 256 | 256 | 256 |
| 10 | 1,024 | 1,024 | 1,024 |
| 12 | 4,096 | 1,152 | 1,536 |
| 14 | 16,384 | 0 | 0 |
| 16 | 65,536 | 644 | 948 |

| Separation of disagreeing half-columns on 16 vertices | Eligible phases | Prior admissions | Current admissions | Cheapest orbit count |
|---|---:|---:|---:|---:|
| 1, opposite shores | 2,048 | 0 | 64 | 3,897 |
| 2, same shore | 2,048 | 256 | 384 | 2,530 |
| 3, opposite shores | 2,048 | 0 | 0 | 4,739 |
| 4, same shore | 1,024 | 80 | 192 | 3,380 |

Every eligible representative was checked against the sequential coefficient table. An independent physical subset spectrum checked all 87,296 labeled phases, with both portfolios evaluated wherever they fit. In the 64-point scaling panel we checked the full table against sequential transfer. Independent integer evaluations extend through 32 points and physical counts on supplied geometry through 24. A three-disagreement control and the earlier exact-period inputs kept their previous routing. [Benchmark and controls](../experiments/measure_cnf_cubic_shore_orbits.py)

For phase 5463 on 16 points, the 3,897 steps consist of 2,447 in setup, including 58 in template discovery, and 1,450 in evaluation. Three fold applications reach depth two. The root has 49 temporary slots. Its 37 representatives provide 77 row views, 45 distinct inner steps, 90 sector-specific jump types and 20 direct seeds. Free expansion followed by the old terminal evaluator costs 4,546. Using the new terminal moves alone costs 4,704. Computing the full root product costs 4,806, and using a single fold level costs 4,784. None of these four variants admits an adjacent case at this cap.

Eight raw recodings varied the basis, point names, transposition and background sign. All recovered the 3,897-step price and agreed with independent physical counts for their own sign. A pinned input with a free variable also recovered the lifted count. The cap prices the arithmetic of the selected counting plan. Raw decoding, failed alternative attempts and verification have separate measurements. On 1,680 raw cubic blocks of width 4,903 the dispatcher took about a second and peaked at about 22.7 MB of traced Python allocations. With the chart supplied the ratio evaluator allocated more temporary memory than the direct product and ran slower in the instrumented measurement. The tariff counts integer multiplication, powering and exact division as arithmetic operations. A reduction in this price establishes budget coverage under that tariff. It does not establish a wall-time or bit-complexity speedup. [Resource ledgers and timings](../experiments/results/cnf-cubic-shore-orbits/build.json)

The next open separation is three. For a uniform base, recording the joint occupancy of the marked endpoints at distance three would supply the missing term in the sign expansion. Test whether a local length-three window computes this moment cheaply, then check what information survives for a signed periodic base. The current cheapest distance-three case is 643 steps over budget.

~~~sh
python3 -m experiments.measure_cnf_cubic_shore_orbits /tmp/cubic-shore-orbits.json
python3 -m unittest solver.test_cnf_cubic_shore_orbits solver.test_cnf_cubic_marked_cycles solver.test_cnf_cubic_periodic_cycles solver.test_cnf_cubic_cross_components solver.test_cnf_cubic_block_counts
~~~
