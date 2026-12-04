# Four boundary channels for signed cycle intervals

Splitting the interval at its middle brought the first width-six and width-seven cases below 4,096 steps. On the 16-point signed cycle, coverage rose from **3,140 to 4,804 of 65,536** labeled sign assignments on each background. Of the 1,664 gains, 1,040 have width five, 208 have width six and 416 have width seven. Width is the shortest cyclic interval containing all disagreements between the two halves. [Census, raw encodings and scaling measurements](../experiments/results/cnf-cubic-split-intervals/build.json)

## What crosses the cut

The [forward interval rule](cubic-cycle-intervals.md) extracts the determinant of the common prefix and first differing column. Its remaining correction is proportional to $K=\operatorname{tr}(\operatorname{adj}(T')J S')$, where $J=\operatorname{diag}(1,-1)$. Write $L,R$ for the products at the $m=w-2$ interior columns of the two lanes. The last column also has opposite signs. With $s$ its left sign and $u$ its shore variable, direct multiplication gives

$$
A(s,u)\operatorname{adj}(A(-s,u))
=suD,\qquad D=\begin{pmatrix}1+z&-2\\2z&-(1+z)\end{pmatrix}.
$$

Hence $K=su\operatorname{tr}(J L D\operatorname{adj}R)$. Expand each interior matrix as $A(s,u)=s(1,1)^\mathsf{T}e_0^\mathsf{T}+u(1,z)^\mathsf{T}e_1^\mathsf{T}$ with $e_0,e_1$ the coordinate columns. A path selecting bits $i_1,\ldots,i_m$ contributes its vertex weights, a factor $z$ per adjacent selected pair, and an outer product with endpoint vectors $(1,z^{i_1})^\mathsf{T}$ and $e_{i_m}^\mathsf{T}$. Contracting two such paths gives an endpoint factor $z^i+z^j$ at **each** outer end. This follows by taking the determinant of the two initial columns after applying $J$ to the first, and of the two final rows after applying $D$ to the first. The interaction between adjacent interior bit pairs $(i,j),(i',j')$ is $z^{ii'+jj'}$.

Generate a boundary from each end. Its four entries are the empty amplitude, the symmetric single amplitude, the double amplitude and the antisymmetric single amplitude. If the single amplitudes are $P,N$, the amplitudes for selecting the left and right lane alone are $P+N,P-N$. At a vertex of signs $s,t$ the weights for empty, left alone, right alone and double are $st,tu,su,u^2$. A disagreement interchanges the symmetric and antisymmetric single channels. The two boundary vectors contract across their common edge with

$$
H=\begin{pmatrix}
1&2&1&0\\
2&2(z+1)&2z&0\\
1&2z&z^2&0\\
0&0&0&2(z-1)
\end{pmatrix}.
$$

Each partial term carries five exponents for $x,y,z,1+z,z-1$. Joining two terms adds those exponents. The compiler drops a pair as soon as its shore counts exceed the required corner. It combines matching terms before expanding the prefix and binomial factors. For $F=(1+z)^a(z-1)^b$, $(1-z^2)F'=(a-b-(a+b)z)F$ generates the needed low coefficients by exact integer division. The only coefficient cache lives inside this correction. [Boundary construction and contraction](../experiments/cnf_cubic_split_intervals.py)

## Which states are necessary?

**Four scalar channels suffice at every width, and four are necessary for a bilinear join of independently generated segment messages over $\mathbb Q(x,y,z)$.** The four physical choices of $s,t$ at one outer vertex span all four channels. The sums of the two equal-sign choices and of the two opposite-sign choices give independent empty/double vectors. Their differences isolate the two single channels. Also $\det H=4(z-1)^4\ne0$. One more fixed vertex on each half multiplies by an invertible edge transfer and nonzero vertex weights. Choosing a fixed mismatch there guarantees at least four changes including the endpoints. The resulting width-six examples are therefore in the many-change family. A clean prefix gives shortest width six for $h\ge12$.

As an independent check, the original forward matrices on these 16 joins give a determinant of **180,551,034,077,184** at $(x,y,z)=(2,3,2)$. A join using $r$ linear scalar channels on each side has rank at most $r$. The lower bound applies to recovery of the complete correction in this message model. A selected physical specialization, a nonlinear encoding or further constraints can change the rank. The split also recovers the earlier order-sensitive example. Moving the middle change from column 1 to 3 with endpoints 0 and 5 preserves the residue 124,416 at $z=1$ but changes the normalized kernel from 8,532,000 to 9,068,760 at $z=2$, with $x=2,y=3$ throughout.

There are still infinitely many responses within the same four-channel scheme. Force exactly one selected lane at each of $m$ consecutive interior columns and omit the external endpoint factors. Each equal orientation across an edge contributes $z$ and each unequal orientation contributes 1. The symmetric and antisymmetric transfer eigenvalues are $z+1$ and $z-1$. Start in the symmetric channel and toggle at each sign disagreement. An odd number of toggles gives zero on symmetric closure. For a positive left lane and just two disagreements at distance $d$, the response is exactly

$$
2(z-1)^d(z+1)^{m-1-d}.
$$

The order of vanishing at $z=1$ distinguishes all $m-1$ positive separations for fixed $m$. This statement concerns the conditioned single-occupancy run. Direct enumeration of orientations verifies every flip mask at lengths 3, 5 and 8, and every positive separation at length 12. [Independent matrix and orientation checks](../experiments/measure_cnf_cubic_split_intervals.py)

## Budget and limits

| Shortest width, 16 points | Forward portfolio within cap | Split portfolio within cap | Split with a single fold level within cap |
|---:|---:|---:|---:|
| 5 | 272 | 1,312 | 256 |
| 6 | 0 | 208 | 0 |
| 7 | 0 | 416 | 0 |
| 8 | 0 | 0 | 0 |

These are interval-eligible assignments on either background separately. Earlier templates retain priority. The complete panels cover 152,832 labels across 8, 10, 12, 14 and 16 points, including a separate complementary 16-point panel. On 12 points, admissions rose from 3,228 to 3,504. On 8, 10 and 14 points they held at 256, 1,024 and zero. The odd half-length at 14 points exchanges the two shores. Every previously admitted label still fits at an equal or lower price. Every eligible representative's full signed coefficient table agrees with the sequential transfer, and counts agree with the independent physical Walsh spectra. [Measurement driver](../experiments/measure_cnf_cubic_split_intervals.py)

Mask 6101 has three changes spanning six columns. Its sequential price is 12,358, its forward fold costs 5,864 and its split fold costs **3,986**. The latter spends 3,038 on setup, including 71 for template discovery and 786 for the split correction, then 948 on evaluation. There are 18 boundary terms across the two ends, 54 candidate pairs, 24 retained products and 13 distinct factored terms. Three folds at depth two are needed. Eight shuffled raw encodings varied the basis, point names, transposition and sign background. On each background they returned the independent physical count at the same price. Five-change mask 9644 fits at exactly 4,096 and fails at 4,095. A pinned recoding verifies lifting back to the original variables. Dispersed three-change mask 37 still costs 5,047. [Raw threshold and table tests](../solver/test_cnf_cubic_split_intervals.py)

The cap measures the chosen plan's arithmetic steps. The raw fixture contains 1,680 blocks and 4,903 bits. The archive times decoding and verification separately, records traced memory, and shows each attempted compiler on a budget miss. The raw path takes about a second on the recorded machine and reaches about 22.7 MB of traced Python allocations. A smaller arithmetic plan need not shorten raw dispatch by the same proportion.

Four channels bound the interface dimension. Their polynomial entries grow with the interval. Five bounded exponents give a coarse $O(w^5)$ bound on factored terms per channel and $O(w^{10})$ candidate products for the present join. On 48 points at width 12, a fully changed interval costs 22,904 correction steps against 45,573 forward. Three dispersed changes at the same width cost **93,010 against 64,047**. At width 20 the dispersed split checks more than two million term pairs. The dispatcher tries the split on widths five through eight and retains the forward fallback. The scaling experiment forces both algorithms outside that range and holds width fixed while increasing the clean prefix. [Routing and fallback](../experiments/cnf_cubic_periodic_cycles.py)

## Next test

All 256 width-eight words in the 16-point panel have opposite signs at every paired column. A selected set of shore counts $(a,b)$ changes its sign by $(-1)^{h-a-b}$ between halves. More generally, a rotation or reflection preserving the shores followed by sign changes on whole shores gives a known sign per row. The second half trace can then be read from the first. The product of the two traces is, up to a global sign, the difference of the squares of its positive- and negative-parity sectors. The benchmark checks the proposed relation offline by scanning at most $h$ motions of $h$ columns each.

The cheapest width-eight plan still costs 4,722. Supplying the second trace for free admits zero labels at this width. Supplying both that trace and its product for free would admit 192. On width six, 1,040 labels have dihedrally related halves with a shore sign change allowed. Zero of these fit today, 96 would fit with the second trace supplied, and 896 would fit with the product also supplied. In each detected case two independent half traces verify the inferred sign character coefficient by coefficient. Test whether a charged parity-sector square can bridge the gap. Recover the relation after rotation or reflection, count unordered coefficient pairs once, and compare with the current independent traces and ordinary product. Include cases with identical shore sign totals and no such relation.

~~~sh
python3 -m experiments.measure_cnf_cubic_split_intervals /tmp/cubic-split-intervals.json
python3 -m unittest discover -s solver -p 'test_cnf_cubic*.py'
~~~
