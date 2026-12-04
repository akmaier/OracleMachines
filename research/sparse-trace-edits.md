# Which edits can repair a tight cubic library?

At width 191 exactly **184 of the 188** possible single-edit exponents occur in a universal balanced partition with the minimum 34 marks. The other four exponents, 64, 95, 96 and 127, each waste at least 191 binary cubic dimensions in every such partition. At width 82 the split is **74 feasible and five impossible**, including a loss of 942 dimensions at exponent 41. These are existence counts over balanced partitions. The original seed at width 191 covered only 50 exponents at the constant residue. Each of its 134 other feasible exponents now has a full repair in a different partition, possibly obtained by reflection. [Partition searches](../experiments/results/cnf-palette-toggle-obstructions/build.json) · [Full rank certificates and reflected physical check](../experiments/results/cnf-palette-toggle-obstructions/witnesses.json)

The invariant is the sum of the edited blocks. For the clean space and mark budget of the [one-edit construction](one-edit-cubic-libraries.md), the sum after toggling exponent $h$ is $L=T+X_h$ modulo the clean powers. Here $T$ is the absolute trace and $X_h(t)=t^{2^h}$. Put this direction first in a basis. Its unrounded allowance beyond the clean space is $s(s-4)$ binary dimensions at width $s$. At an exactly tight mark count, later slots cannot compensate for a shortfall in this slot. A zero shortfall leaves the other directions to be checked.

## Exact shortfall for a single edit

For every $s\ge13$ the following table gives the exact shortfall. All congruences are modulo $s$. The edit is nonclean, so $2\le h\le s-2$. Write $H=s/2$ at even width.

| Condition, taken in order | Binary dimensions lost |
|---|---:|
| $2h=0$ | $2s-1+H(H-3)/2$ |
| $3h=0$ | $2s/3$ |
| $2h=\pm1$ or $3h=\pm1$ | $s$ |
| $2(h-1)=0$, $2(h+1)=0$ or $4h=0$ | $s/2$ |
| All other positions | 0 |

From width 36 onward the proof also covers **every nonzero edit amplitude** $\alpha$ in the supplied field. For $T+\alpha X_h$ the same table applies, with one adjustment. At $h=H$, subtract $H-1$ from the loss when $\alpha^{2^H}\ne\alpha$. Changing the amplitude therefore cannot rescue any of the four obstructed width-191 positions. The binary classifier uses a fixed number of operations on integers of $O(\log s)$ bits. The weighted antipodal test uses $H$ field squarings. At widths four through twelve a finite table covers the binary case. Exhaustive elimination bridges widths thirteen through 35 to the proof below. [Classifier](../experiments/cnf_palette_toggle_obstructions.py) · [Direct rank audit](../experiments/measure_cnf_palette_toggle_obstructions.py)

### Splitting the coefficient equations

Extend scalars from $\mathbb F_2$ to $K=\mathbb F_{2^s}$, which preserves rank. Each slope coefficient and its $s$ conjugates become independent split coordinates because the finite field extension is separable. Equivalently, the matrix of the $s$ Frobenius embeddings on a binary basis is invertible. Let $A_{ij}$ be the split coordinate at vertex $i$ for right-slope offset $j-i$. There are $s(s-3)$ entries since clean offsets $0,1,-1$ can be discarded. Let $M_{ij}$ be the corresponding mark coordinate. For each triple without a cyclically adjacent pair, the coefficient of the outer trace product is the sum over its three vertices $i$ of $M_{ij}A_{ik}+M_{ik}A_{ij}$. This direct equation includes triples with short rotation periods.

First allow a set $D$ of changed positions. For binary toggles $M_{ij}=1+[j-i\in D]$. The trace part of a triangle equation is the sum of $w_{ij}=A_{ij}+A_{ji}$ on its three edges. Set $F=\{0,1,-1\}\cup D\cup(-D)$ and $f=|F|$. The graph with offsets outside $F$ has no edited or clean edges. On its triangles the sums of $w$ vanish. When $s>f(f+2)$, every cycle is a sum of triangle boundaries. Split cycles along chords. An induced cycle has length at most $f+2$, since each vertex has only $f-1$ possible nonneighbors other than itself. Its translates of $F$, one per cycle vertex, cover at most $f(f+2)$ vertices. A vertex outside their union cones the cycle to triangles. The graph is connected by its degree. Integrating along paths now gives $w_{ij}=p_i+p_j$ on this graph, with $p$ unique up to a common constant. A single directed edit has $f=5$, which gives the width-36 threshold.

### Localizing the residual slopes

Choose $u\in D$ with $-u\notin D$. Put $B=F\cup(u+F)$. For $j-i\notin B$, the triangle $\{i,i+u,j\}$ has just one edited oriented edge. Its equation forces $A_{ij}=t_i$, independent of $j$. For a single weighted edit this follows after dividing by its nonzero conjugate $\alpha_i=\alpha^{2^i}$. On offsets outside $B\cup(-B)$ both endpoints are generic, so $p_i+t_i=p_j+t_j$. This graph is connected because the omitted offsets lie in $F\cup(u+F)\cup(-u+F)$ of size at most $3f$, and $s>f(f+2)$ with $f\ge5$. Thus $p_i+t_i$ is constant.

Subtract the self slope $t_i M_{ij}$ in each row. These $s$ independent scalars always give zero cubic output by alternation. The residual $x_{ij}$ can be nonzero only for offsets in $B$. Its symmetric edge sum vanishes on the original graph. For an edited edge, choose a third vertex outside the two translates of $B$ rooted at its endpoints. The other edges are ordinary and the two slopes from the edited endpoints to the third vertex vanish. The triangle equation forces the edited edge sum to vanish as well. Hence $x_{ij}=x_{ji}$, supported on nonclean offsets in $B\cap(-B)$. Conversely any such symmetric labeling satisfying the remaining edited triangle equations gives an actual kernel vector. The self slope is unique from generic entries. The dimension of this residual space is exactly the first-slot shortfall.

For a single directed edit the possible nonclean offsets on one side are $h,-h,h-1,h+1,2h$. Keep an offset only if its negative also occurs. If $2h$ is clean, only the distance $\pm h$ survives and its $s$ edges are free. If $3h=0$, each three-cycle of $h$ has one nonzero equation on its three edges and contributes two dimensions. In the remaining cases the chain $i,i+h,i+2h$ equates the $2h$ edge at $i$ and the $h$ edge at $i$, with nonzero scalar factors in the weighted case. If the $2h$ edge is absent, the $h$ edge vanishes. A non-involutive $2h$ survives exactly for $3h=\pm1$, where each free double edge determines one single edge. If $2h$ is the involution it has $s/2$ undirected edges. A surviving involution at $h\pm1$ likewise leaves $s/2$ free edges. This exhausts the table outside its first line.

### The antipodal edit

For $h=H$, write $I=i+H$ and $\alpha_i=\alpha^{2^i}$. Keep the $s-1$ independent potential parameters. On nonclean ordinary edges write $A_{ij}=p_i+t_{ij}$, where $t_{ij}=t_{ji}$. The $s$ directed entries on the antipodal edges are initially free. Between two antipodal pairs $A=\{i,I\}$ and $B=\{j,J\}$ that are neighbors in the quotient cycle of length $H$, two edges are clean and the other two labels are free. This gives another $2H=s$ parameters.

Each nonneighbor pair of pairs has a full $2\times2$ matrix $U$ of ordinary labels $t$. Write $e_A=(\alpha_i,\alpha_I)$, $P_A=\alpha_i+\alpha_I$ and $F_A=w_{iI}+p_i+p_I+\alpha_i p_i+\alpha_I p_I$. The two triangles through each antipodal edge impose $e_A U=F_A(1,1)$ and $Ue_B^T=F_B(1,1)^T$. Since each $e$ is nonzero, these four scalar constraints have rank three and are consistent exactly when $F_A P_B=F_B P_A$. Every consistent matrix supplies one free label, giving $H(H-3)/2$ parameters. With $\alpha$ in the half-width subfield all $P_A$ are zero. Otherwise all are nonzero and the ratios $F_A/P_A$ agree throughout the connected complement of the quotient cycle. This imposes $H-1$ independent conditions because each $F_A$ contains its own unconstrained antipodal edge sum. Subtract the $s$ self-slope dimensions from the kernel count to obtain the first line and its weighted adjustment.

## A reusable reduction for several edits

With an unpaired edited direction and $s>f(f+2)$ the localization proof works at any edit count $r=|D|$. There are at most $2f$ candidate offsets. Generate only triangles $\{0,d,j\}$ with $d\in D$ and surviving slope offset $j$, together with their translates. A row containing one edge kills that entire distance under rotation. Propagate these singleton rows, then eliminate the remaining binary equations. There are $O(rs)$ unknowns and $O(r^2s)$ rows before propagation, down from $s(s-3)$ slopes and cubically many triples. Dense packed pivots on the reduced equations may still use quadratically many bits in the reduced unknown count. One fixed procedure handles the growing family. [Reduction and counting code](../experiments/cnf_palette_toggle_obstructions.py)

For two opposite edits $D=\{a,-a\}$ there is a direct negative witness at the widths of the census. For every $c\in\mathbb F_{2^{\gcd(a,s)}}$, the slope $cT$ makes the two terms in $\operatorname{Tr}(ct(X_a+X_{-a}))$ cancel by Frobenius invariance. The remaining product $T^2\operatorname{Tr}(ct)$ is at most quadratic. These slopes contribute at least $\gcd(a,s)$ kernel bits beyond the self slope since the edited direction and $T$ are independent modulo the clean powers.

At width **785**, where exactly tight coverage would take 143 marks, the single-edit test excludes 262, 392, 393 and 523. The two-edit test classifies all **305,371** unordered pairs for the compulsory direction. **304,976** pairs attain its full allowance. All 391 opposite pairs lose capacity. Of the 304,980 nonopposite pairs, two lose one bit and two lose 785 bits. Adding position 2 to any of the four obstructed single edits restores full first-slot capacity. Singleton propagation disposed of all candidate distances for 304,974 pairs. The ledger records every negative pair, with exact deficits for nonopposite edits and lower bounds for the opposite pairs. A subsequent global rank certificate establishes full joint coverage at width 785 for the fixed pair of edits 2 and 3. [Pair census, fixed-position trials and control matrices](../experiments/results/cnf-palette-toggle-obstructions/pairs.json)

Two fixed positions already give an infinite positive result for the compulsory direction. For $D=\{2,3\}$ and $s\ge64$, use $u=2$. The only possible distances after localization are 2 and 3. The triangle $0,2,4$ forces the distance-2 entry to vanish, since distance 4 is absent. The triangle $0,3,6$ does the same for distance 3. Translating proves zero shortfall. Direct elimination at widths five through 63 extends this conclusion to **every width from eleven onward**.

Keeping those two edits in block zero and varying just the shuffle seed also gives full joint rank at all four tested tight widths. For each width the seed search started at 47101. It screened every preceding seed, then verified the successful minor at all nonbinary factors.

| Width | Marks | Seeds tried | Terms in full library |
|---:|---:|---:|---:|
| 11 | 1 | 1 | 6 |
| 22 | 3 | 7 | 21 |
| 82 | 14 | 1 | 81 |
| 191 | 34 | 3 | 190 |

## Checks and remaining question

The single-edit audit independently eliminated all 2,796,534 nonclean triangle rows across 741 width-and-edit cases from width four through 41. Original-coordinate field multiplication and ANF elimination checked binary and weighted examples, including both antipodal subfield cases. The multi-edit audit compares the reduced and unreduced matrices at widths 64 through 100.

At the four tested tight widths 11, 22, 82 and 191 the respective feasible single-edit counts are 2 of 8, 14 of 19, 74 of 79 and 184 of 188. For widths 82 and 191, reflection $i\mapsto-i$ permutes the split equations and sends every unit-coefficient support to its negative. Thus a full minor certifies a reflected partition as well. The 37 and 92 respective representative libraries each passed the constant residue and both nonbinary factors. Each nonbinary solve was multiplied back by its original matrix. At width 191 a reflected repair at position 2 was also decoded and checked in original field coordinates. These are supplied-chart cubic results. The fixed pair of edits at 2 and 3 subsequently reached full coverage at width 785. Whether a bounded search works on every tight width remains open. [Global certificates](global-cubic-dependencies.md)

The width-191 single-edit search used 29 partitions and 71,088,264 packed prefix row XORs. The direct full rank certificates use 92 minors of order 5,797 and two shifted scalar sequences of length 11,594 per minor, plus recurrence fitting, test solves and multiplication checks. The fixed two-position trial needs only three candidate partitions on the same width. Both routes use the 34-mark allowance. The breadth census pays for a witness for every feasible position.

Reproduce the three ledgers with the following commands. The native certificate driver accepts a worker count to control parallelism.

```sh
python3 -m experiments.measure_cnf_palette_toggle_obstructions /tmp/edits.json
python3 -m experiments.measure_cnf_palette_toggle_witnesses /tmp/edits.json /tmp/witnesses.json --workers 4
python3 -m experiments.measure_cnf_palette_sparse_edits /tmp/pairs.json
```
