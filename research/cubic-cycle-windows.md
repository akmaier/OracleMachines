# One rule for every odd separation on a signed cycle

Put two negative signs on opposite shores of an otherwise positive cycle with $2h$ vertices, $h\ge2$. There are exactly $\lceil h/2\rceil$ different coefficient tables as their separation varies. A fixed two-state recurrence generates them all. For mixed signs in a repeated base, the location of the marks within the period also matters. The raw cubic counter now handles 64 of the 2,048 distance-three cases on 16 vertices within 4,096 arithmetic steps. Its previous best price was 4,739. [Census, controls and reproducible measurements](../experiments/results/cnf-cubic-cycle-windows/build.json)

## What distinguishes the separations

Use $x,y$ to count selected vertices on the two shores, and $z$ to count cycle edges with both endpoints selected. Write $F_k$ for the signed generating polynomial when the marks are $d=2k+1$ edges apart. Use the shorter separation, so $1\le d\le h$. The coefficient of $x^ay^bz^t$ is the signed multiplicity of that class of selections.

On the uniform positive base, the preceding adjacent formula gives $[x^ay^bz^t]F_0=(h-2(a+b)+2t)N(a,b,t)/h$, where $N$ is the unsigned multiplicity. For distance three the new term is exactly four times the change in the number selecting both endpoints. The one-endpoint marginals agree at every position by rotation. [Adjacent formula and shore symmetries](cubic-shore-orbits.md)

Write the single-vertex transfer as $A(x)=\left(\begin{smallmatrix}1&x\\1&xz\end{smallmatrix}\right)$. Its indices are the preceding and current selection bits. Multiplying on the right by $J=\operatorname{diag}(-1,1)$ flips the sign of the unselected contribution. With $A=A(x)$, $B=A(y)$, $M=AB$, $X=AJB$, and $\ell=h-1-k$, closing the cycle gives $F_k=\operatorname{tr}(X M^k J M^\ell)$. Set

$$
T=1+x+y+xy z^2,\qquad D=xy(z-1)^2,\qquad
U_0=0,\quad U_1=1,\quad U_{j+1}=T U_j-D U_{j-1}.
$$

Here $T$ and $D$ are the trace and determinant of $M$. The unsigned polynomial is $\operatorname{tr}(M^h)=U_{h+1}-D U_{h-1}$. The closed law for every odd separation is

$$
F_k=F_0+K U_k U_\ell,\qquad K=-4xy(1+xz)(1+yz)(z-1).
$$

Indeed, $F_k-F_0=\operatorname{tr}(X[M^k,J]M^\ell)$, where $[M,J]=MJ-JM$. Cayley–Hamilton gives $[M^k,J]=U_k[M,J]$. Direct two-by-two multiplication gives $\operatorname{tr}(X[M,J])=0$ and $\operatorname{tr}(X[M,J]M)=K$. Applying the recurrence once more proves the formula. In particular $F_1-F_0=K U_{h-2}$ gives the distance-three endpoint correction without enumerating placements. Uniformly reversing the base sign of a shore simply multiplies each coefficient by $(-1)^{h-a}$ or $(-1)^{h-b}$.

To see *how many* tables differ, put $C=[M,J]$. Cayley–Hamilton gives $MCM=DC$. Hence

$$
F_{j+1}-F_j=\operatorname{tr}(X M^j C M^{h-2-j})
=D^j K U_{h-2-2j}.
$$

Whenever there is a next shorter-separation class, $h-2-2j\ge1$ and the constant term of that $U$ in $x,y$ is one. The first nonzero difference occurs at $a=b=j+1$. Its polynomial in $z$ is $-4(z-1)^{2j+1}$. For any two distances, the first intervening difference has strictly smaller total degree than all subsequent ones. It survives their sum. Reflection identifies the two orientations of each separation, proving the exact count $\lceil h/2\rceil$. An observer restricted to profiles with at most $s$ selected vertices sees exactly $\min(\lceil h/2\rceil,1+\lfloor s/2\rfloor)$ tables. This is a lower bound for a catalog storing a separate full response per type. The recurrence uses a fixed number of rules. The proof distinguishes coefficient tables, irrespective of possible collisions in a final scalar count.

The compiler for this identity can also avoid multiplying two dense $U$ polynomials. Telescoping the last display gives $U_k U_\ell=\sum_{j=0}^{k-1}D^j U_{h-2-2j}$. Accumulate the sum from its last term as the ordinary recurrence reaches each successive order. All multiplications then have a fixed-size polynomial on one side. Each requested distance costs $O(h^4)$ coefficient operations and $O(h^3)$ live coefficient entries, since there are $O(h)$ iterations, three exponents bounded by $2h$, and a constant number of live tables. The integer coefficients have $O(h)$ bits by the fixed recurrence. At 64 vertices and separation 31, materializing the full answer took 3,219,494 steps including decoding the profiles, compared with 7,495,510 using a direct $U_kU_\ell$ product. At 16 vertices and separation three, constructing the complete uniform table alone took 16,858. The raw solver uses the clipped construction below for its budget gains. [Two evaluations of the identity](../experiments/measure_cnf_cubic_cycle_windows.py)

## What changes on a mixed base

Repeat the phases 0011 around a cycle, starting on the clique shore. Flip positions 0 and 3, or positions 2 and 5, numbering from zero. The same unmarked word, separation and signed base table lead to different answers. In the first placement the sum of right-shore signs becomes $+2$, in the second it becomes $-2$. The total product of signs is positive in both. The coefficient for selecting a single right vertex therefore distinguishes them at every length divisible by four from eight onward. The physical counts also differed at every tested size through 24. A specialization must retain information about the marked *positions* on such a base.

On this route the recovered cycle has two halves of even length $h$. The raw solver compares their phase words. A gap of three here means that the two disagreeing **half-columns** are three apart around the half. The half itself can have arbitrary signs. Rotate the cycle as in the two-mark trace identity, and let $\sigma_x,\sigma_y$ be the signs of the two interior vertices of the three-edge arc, named in traversal order. Write $S$ for the product of signs in the half, $q=h/2$ and $H=(z-1)^{h-3}$. The open path between the cut endpoints contributes $\sigma_x\sigma_y+\sigma_y x+\sigma_x yz+xy z^2$. Multiplying by the reversed path, adding the ordinary determinant and retaining the lower half of each shore count gives four rows to **subtract** from the product of the closed half traces. [Trace identity for two disagreements](cubic-marked-cycles.md)

| Selected counts in the two shores of the window | Polynomial correction |
|---|---|
| $(q-1,q-1)$ | $4S\sigma_x\sigma_y H$ |
| $(q,q-1)$ | $4S\sigma_y(1+z)H$ |
| $(q-1,q)$ | $4S\sigma_x(1+z)H$ |
| $(q,q)$ | $2S(1+z)^3 H$ |

Both shore-complement signs are negative. On a central shore row the solver applies only the lower coefficients and reconstructs the rest by reflection. The correction takes $O(h)$ coefficient operations. Separately, zero or one selected vertices always give a zero physical factor here. Both kinds of pair occur, and every vertex is incident to both kinds. With two selected vertices exactly one pair has both ends selected. Its factor is zero for an exceptional pair on positive background, or an ordinary pair on negative background. The evaluator skips those terms after preserving the full coefficient response for the other reflected selections. [Compiler and terminal filter](../experiments/cnf_cubic_shore_orbits.py)

## Same-budget results

| Positive-background 16-cycle, phase 5469 | Arithmetic steps |
|---|---:|
| Prior recursive fold and shore complements | 4,739 |
| Four-row window alone | 4,169 |
| Physical zero filter alone | 4,631 |
| Both changes with only one fold level | 4,999 |
| Both changes with recursive folds | **4,061** |

The winning plan spends 2,595 steps on setup, including 70 in template discovery, and 1,466 on evaluation. It uses three folds at depth two. The root drops from 94 temporary slots to 54. Its 42 representatives reconstruct 162 profiles, of which 158 contribute candidate physical terms after the zero filter. The negative-background recoding costs 4,040. A one-step smaller cap declines the positive instance, and a pinned raw recoding returns the lifted count at the winning price. [Boundary and endpoint tests](../solver/test_cnf_cubic_cycle_windows.py)

For **each** background separately, the 16-point portfolio goes from 948 to 1,012 admissions out of 65,536. Four previously excluded symmetry classes of 16 labels account for all the gains. The other 1,984 distance-three assignments still exceed the cap. No distance-three case fits with either change alone or with a single fold level. Full positive-background censuses on 8, 10, 12 and 14 vertices retained respectively 256, 1,024, 1,536 and zero admissions. We checked all 152,832 labeled inputs across the six censuses against physical Walsh spectra. Raw tests include eight re-encodings varying point names, basis, transposition and background sign. The three-disagreement control remains outside the recognizer. Uniform tables for all 63 size–distance pairs in the scaling panel through 64 vertices agree with independent signed transfers. Literal subset tests through 12 vertices check the endpoint joint counts directly.

These are prices for the selected arithmetic plan. The archive reports other compiler attempts, raw decoding, physical verification, elapsed time and traced Python allocations separately. The 1,680-block, 4,903-bit raw input took about a second to dispatch and reached about 22.7 MB of traced allocations. Recovering a chart and producing an independent count both have costs even when a short algebraic formula exists. [Measurements](../experiments/results/cnf-cubic-cycle-windows/build.json) · [Daily review of related research](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

The next test is a half-cycle with three or more disagreements confined to one short interval. If the halves are $PS$ and $PT$ with a common clean prefix, their trace correction is $\det(P)\operatorname{tr}(S\operatorname{adj}T)$. The interval can carry varying signs and defect counts. Test whether recognizing the shortest covering interval and compiling its local polynomial admits a genuinely new raw-input family at the same cap. Vary interval width independently of cycle length and include dispersed disagreements as controls.

~~~sh
python3 -m experiments.measure_cnf_cubic_cycle_windows /tmp/cubic-cycle-windows.json
python3 -m unittest discover -s solver -p 'test_cnf_cubic*.py'
~~~
