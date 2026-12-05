# Four transfer coefficients for arbitrarily many tile switches

On the signed-cycle family of cubic predicates, **one rule compiles any ordered sequence of a balanced four-site tile and its complement**. Four scalar channels suffice to join two independently read sequences, and four are necessary for an exact bilinear join. Yet all $2^N$ prefixes of length $N$ are distinguishable, even if the only permitted continuation is a choice of two more tiles. The number of distinct closed signed profiles also grows exponentially. These conclusions concern different costs of the same scheme. [Compiler](../experiments/cnf_cubic_tile_words.py) · [Measurements and witnesses](../experiments/results/cnf-cubic-tile-words/build.json)

## Recovering the alphabet

The input to the transfer is the recovered alternating-shore cycle, with one sign bit per site. In a valid alignment every block is either $T=(u,v,1-u,1-v)$ or its bitwise complement. Try the four offsets. At each offset check that the two later bits in each tile complement the first two, and that the XOR of the first two bits agrees across tiles. These conditions are necessary and sufficient. The first tile defines letter $A$, and its complement defines $B$. Trying four offsets costs $O(N)$ site operations and storing the decoded word costs $N$ bits plus indices in a packed representation. The implementation uses a tuple of letters. Raw tests give the counter only the physical parity-product masks and targets.

At a switch, the first two sites equal the sites two positions earlier. At every other site they differ. If there is a switch, these adjacent pairs determine the alignment modulo four. With no switches all four offsets work and yield the same pure trace. At $4N$ sites there are four pure sign words. For exactly $2r>0$ switches there are $16\binom{N}{2r}$ labeled sign words. Choose a switch set of even cardinality on the $N$ tile boundaries, the starting letter, one of two pair parities and one of four offsets. Summing gives $8\cdot2^N-12$ words, a vanishing fraction of all $2^{4N}$ sign assignments. The two-run family is the $r=1$ cell. [Two-run recognizer and proof](cubic-block-runs.md)

## A finite algebra and its cost

Use $A,B$ also for the two site-matrix products. They have common trace $p$, common determinant $d$, and mixed trace $q=\operatorname{tr}(AB)$. The seam sign selects one of two fixed polynomials for $q$. Cayley–Hamilton gives

$$
A^2=pA-dI,\qquad B^2=pB-dI,\qquad BA=(q-p^2)I+p(A+B)-AB .
$$

The last identity follows by subtracting the first two from the identity for $A+B$. These rules reduce every product to a combination of $I,A,B,AB$, including products obtained by joining two prior reductions. For instance $ABA=-pdI+qA+dB$. The compiler implements right multiplication by either letter and closes a word by taking the trace of the four basis elements, which are $2,p,p,q$.

For length $N$ the answer has the homogeneous form $\sum c_{ij}p^{N-2i-2j}d^i q^j$. The compiler records $(i,j)$, so it avoids storing the forced exponent of $p$. This is equivalent to working symbolically with $A/p,B/p$ and then restoring the homogeneous degree. The final calculation uses integer additions and multiplications and works also at $p=0$. One update per tile suffices, using $O(N^2)$ formal coefficients at a time and $O(N^3)$ coefficient operations in total. The number of controls is fixed even when every tile changes.

To recover the physical signed profile, evaluate this polynomial in $q$, then $p^2$, by Horner's rule. The fixed stencils for $p$ and $q$ have four and seventeen terms. Powers of $d=x^2y^2(z-1)^4$ enter as signed binomial rows. Both shore degrees can be clipped at $N$ because the stencils have nonnegative exponents. The existing complement rule reconstructs the omitted coefficients. At most $O(N^2)$ fixed-stencil multiplications act on tables of $O(N^3)$ possible keys, for a conservative $O(N^5)$ coefficient-operation upper bound and $O(N^3)$ live coefficient slots. Intermediate coefficients have $O(N)$ bits, by the constant stencil norms, the binomial bound and the $O(N)$ multiplication depth of each term. Final physical evaluation uses larger integers. Acquisition from shuffled physical masks and independent checking are timed separately. [Signed graph acquisition and physical cost model](cubic-cross-components.md)

## Why four channels are necessary

For words $U,V$ consider the join $\operatorname{tr}(UV)$. A scheme that independently encodes both words and joins their encodings by a bilinear form over a field factors any finite join table through its channel space. Its dimension must therefore be at least the rank of the table. Use characteristic zero and set

$$
X=A-\tfrac p2 I,\quad Y=B-\tfrac p2 I,\quad
h=\tfrac{p^2}4-d,\quad k=q-\tfrac{p^2}2,\quad C=XY-\tfrac k2 I.
$$

Here $X^2=Y^2=hI$, $XY+YX=kI$ and $C^2=(k^2/4-h^2)I$. For the trace pairing in the basis $I,X,Y,C$, the outer diagonal entries are $2$ and $2(k^2/4-h^2)$. The middle block has diagonal $2h$ and off-diagonal $k$, and the other entries vanish. The change from $I,A,B,AB$ is triangular with unit diagonal. Thus the determinant of their join table is

$$
-\big[(q-2d)(q-p^2+2d)\big]^2.
$$

The rank is four when the product is nonzero, two when it vanishes but $(h,k)\ne(0,0)$, and one when $h=k=0$. This classification includes the empty word. The four words $AA,AB,BA,BB$ also span the generic algebra. Their coordinate determinant in the original basis is $\pm p^2(q-p^2+2d)$, depending on ordering. At $(x,y,z)=(2,3,2)$ for $T=(0,0,1,1)$ their join determinant is $-283015057375573252059308569562972160000$. Here $d=36$, so multiplication by any power of $A$ is invertible. Padding these four words gives rank four even with the two input lengths fixed arbitrarily at two or more tiles. This lower bound applies to the specified bilinear interface.

## Why a fixed number of channels still has exponentially many states

At the same specialization the actual tile products are

$$
A=\begin{pmatrix}-48&342\\-86&612\end{pmatrix},
\qquad B=\begin{pmatrix}42&228\\96&522\end{pmatrix}.
$$

Let a matrix act on the ratio $t$ of the first coordinate of a column vector to its second. Both maps are increasing and defined on $[0,1]$. The image under $A$ lies between $342/612$ and $294/526$, entirely above $1/2$. The image under $B$ lies between $228/522$ and $270/618$, entirely below $1/2$. Both images stay inside $[0,1]$. Apply any word to $t=0$. Its image reveals the leftmost letter, and inverting that letter recovers the image of the rest. Induction distinguishes all $2^N$ matrices of words of length $N$.

The four length-two suffixes span the matrix algebra at this point, and the trace pairing is nondegenerate. Any two distinct prefix matrices therefore differ on at least one of the four suffix traces. **Exactly $2^N$ summary states, or $N$ bits, are necessary and sufficient** if the prefix is discarded and an arbitrary two-tile suffix can be queried later. Keeping the original $N$ letters attains the storage bound. A constant number of exact integer channels can carry those bits.

There is a consequence even if only closed traces are of interest. If $D_{N+2}$ different traces occur at length $N+2$, there are at most $D_{N+2}^4$ different vectors of four suffix answers. Hence $D_{N+2}\ge\lceil2^{N/4}\rceil$, already at this single numeric specialization. Distinct numeric values imply distinct formal signed profiles. The upper bound $2^{N+2}$ follows by counting words. This establishes exponential profile growth on a family covered by the one compiler. A further contraction maps profiles to physical model counts, so the bound does not transfer directly to the number of distinct model counts or to arbitrary SAT algorithms.

## Equal closed profiles beyond site symmetries

Exhaustive enumeration at lengths one through sixteen compared the formal polynomials with independent site-matrix traces at $(2,3,2)$. At each tested length their distinct counts matched. Cyclic rotation, reversal, and exchange of the two letters preserve the trace. Reversal fixes the generators and reverses the order of multiplication in the three defining identities above. It sends $AB$ to $BA$, which has the same trace. Letter exchange preserves $p,d,q$.

| Tiles | Labeled prefixes distinguished by two-tile continuations | Classes under the three symmetries | Distinct closed profiles |
|---:|---:|---:|---:|
| 8 | 256 | 18 | 18 |
| 11 | 2,048 | 63 | 63 |
| 12 | 4,096 | 122 | 121 |
| 16 | 65,536 | 1,162 | 1,147 |

At length twelve, the words `000100011011` and `000100111001` have identical formal trace polynomials and belong to different symmetry classes. The sequential calculation independently agrees on all 2,579 physical profile entries. Appending $AA$ distinguishes them. Repeating either whole word any positive number of times preserves equality of the two closed traces, by Cayley–Hamilton and their common determinant $d^{12}$. Their powers stay in different symmetry classes, since an equivalence of their periodic words would induce one on a twelve-tile period. Thus identifying identical closed profiles can save work, but using a closed profile as the summary of a segment that may later be joined loses information.

## Measured budgets

Two four-switch orbits on 16 points, totaling **16 labeled assignments per background**, enter the 4,096-step portfolio. Their prior prices were 4,180 and 4,226. Including repeated-word detection, alignment, coefficient construction and evaluation, their new prices are **3,519 and 3,536**. Total coverage rises from 5,620 to 5,636 of 65,536 per background. Each result also held under the exact-repeat policy that charges the period scan, tile probe and any fallback to one meter. Among the 256 exact repeats this policy went from 68 to 84 successes with zero losses. The census includes both sign backgrounds and even cycle sizes from eight to sixteen. All admitted counts matched the independent physical spectrum.

The order in which the counter tries schemes matters. An alternative that always tests for tile switches before giving the old portfolio its remaining allowance gains the same 16 labels but loses 176, leaving 5,460 successes on each 16-point background. Even a failed balance or alignment check can push an older solution over budget. On exactly four tiles, four switches force the alternating word and hence an exact eight-site period. The public route uses the period scan already needed by the old dispatcher to restrict the new probe. The public budget prices the selected construction. The separate one-meter comparisons report the cost of unsuccessful recognition.

On the 3,519-step raw case, 162 steps find the period and tile word, 2,658 total steps prepare the count, and 861 evaluate it. The compiler stores 30 signed representatives for 103 reconstructed profiles. On the recorded run, physical acquisition and counting together took 1.44 seconds and peaked at 22.7 MB of traced Python allocations on 1,680 parity-product blocks. Independent physical enumeration took about 2 milliseconds with the geometry supplied. A separate check that reconstructs hidden incidence labels took 2.30 seconds. On a transposed 20-point input with unequal runs, the new rule needed **6,562** steps and returned the independently checked count under a 7,000-step cap. The old portfolio missed that cap and its unrestricted chart price was 14,743.

| Cycle sites | Successive run lengths | Tile compiler on recovered cycle | Sequential transfer |
|---:|:---|---:|---:|
| 16 | 1, 1, 1, 1 | 3,459 | 12,389 |
| 20 | 1, 1, 1, 2 | 6,520 | 29,252 |
| 32 | 2, 2, 2, 2 | 37,493 | 188,601 |
| 64 | 3, 1, 2, 2, 3, 5 | 615,730 | 2,957,033 |
| 96 | 6, 6, 6, 6 | 2,346,517 | 14,733,875 |

The table starts at recognition on an already recovered signed word. The public prices above include the earlier search. The 16-point results were also checked from raw encodings with shuffled products, renamed points, different bases, transposition and reversed sign background. A single-site change fails frame recognition. For a two-run control the old two-run compiler costs 3,508 compared with 3,595 here, which is why the new route admits four or more switches. At 96 points sequential and balanced numerical compositions of the same four matrix entries both use 23 joins, with depths 23 and five respectively. The archived full-profile comparison uses the polynomial compiler, and independently enumerated physical counts extend through 24 points. [Benchmark driver](../experiments/measure_cnf_cubic_tile_words.py) · [Regression tests](../solver/test_cnf_cubic_tile_words.py)

~~~sh
python3 -m experiments.measure_cnf_cubic_tile_words /tmp/cubic-tile-words.json
python3 -m unittest solver.test_cnf_cubic_tile_words
~~~
