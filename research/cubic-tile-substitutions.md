# Recovering a recursive tile rule from a signed cycle

The substitution $\sigma(A)=AB,\ \sigma(B)=BA$ can be recognized from the recovered cycle with both its depth and its cuts withheld. One rule then computes the trace at every depth. For a single starting tile, a numeric trace takes one seed update per level, while writing the formal trace in the original seeds requires quadratically many distinct monomials in the number of tiles. The two 16-point orbits with physical masks 11565 and 11625 now cost 3,278 steps each, down from 3,577. [Compiler](../experiments/cnf_cubic_tile_substitutions.py) · [Measurements](../experiments/results/cnf-cubic-tile-substitutions/build.json)

## What the recognizer partitions

Start with $N$ letters recovered by the [balanced four-site tile recognizer](cubic-tile-words.md). Try both cyclic alignments of pairs. An alignment works exactly when both letters in every pair differ. Taking the first letter of each pair recovers the parent. Both alignments work only for an alternating word, where the two parents are constant complements and have the same closed trace and terminal depth. At a successful level retain its offset bit. Substituting the parent and rotating right by that bit reconstructs the exact labeled child. Reading the successive words costs $O(N)$ in total, uses $O(N)$ temporary letters and leaves a root of length $m$ and $k$ offset bits. Certifying even the first level on an accepted input requires reading every letter in the worst case when only individual letters are available. Flipping any unread letter destroys balance, which every substituted word must satisfy.

For $k\ge1$ and $N=2^k m$, exactly $2^k(2^m-1)$ **labeled** words of length $N$ admit at least $k$ levels. The count is zero unless $2^k$ divides $N$. For one level each alignment contributes $2^{N/2}$ words and their intersection consists of the two alternating words. At subsequent levels the admissible parents are balanced and nonconstant, so the two images are disjoint, and the count doubles from the previous parent length. Subtract successive counts for the cells of exact depth. The driver enumerates every labeled word through 16 tiles and reconstructs its original alignment.

## What remains distinguishable at every depth

The tile matrices $A,B$ share trace $p$ and determinant $d$, with $q=\operatorname{tr}(AB)$. Cayley–Hamilton gives the following substitution on seeds, since the mixed trace of the two new letters is $\operatorname{tr}(ABBA)=\operatorname{tr}(A^2B^2)$.

$$
\Phi(p,d,q)=(q,d^2,p^2(q-2d)+2d^2).
$$

A parent of length $m$ at depth $k$ needs $k$ applications of $\Phi$ and $O(m)$ four-channel operations for one numeric evaluation. This counts arithmetic operations. At a fixed integer specialization the entries can have $O(N)$ bits, and recognition still reads the supplied word.

Two roots have the same formal closed trace after substitution **if and only if** their original formal traces agree. Indeed, $q$ and $d^2$ are algebraically independent, and the third image is linear in $p^2$ with nonzero leading coefficient $q-2d$. Taking the highest degree in the third generator proves that the induced substitution on rational polynomials is injective. This also applies after any number of iterations.

The same statement holds for full signed physical profiles of equal-length words with the same seam sign. The physical polynomials $p(x,y,z),d(x,y,z),q(x,y,z)$ have Jacobian determinant $1{,}797{,}120$ and $-1{,}589{,}760$ at $(2,3,2)$ for the two signs, respectively. Independent subset enumeration supplies the derivatives. If a nonzero polynomial relation of minimum total degree existed, differentiating and inverting the Jacobian over the rational function field would make each partial derivative another relation. At least one such derivative is nonzero and of smaller degree in characteristic zero. In the finite check the 4, 18 and 121 closed classes at root lengths 4, 8 and 12 persisted at depths zero, one and two on both signs. In particular the twelve-tile collision persists at all depths. Further contraction of the signed profile to a single model count may merge additional classes.

The four-channel join still has rank four at every depth at the positive specialization used for the [original join witness](cubic-tile-words.md). Write $E=q-2d$ and $\Delta=q-p^2+2d$. One update gives $E'=p^2E$ and $\Delta'=-E\Delta$, with $p'=E+2d,\ d'=d^2$. The starting $p,d,E$ are positive and $\Delta$ is nonzero, so both join factors stay nonzero. The four length-two macroletter suffixes thus span the matrix algebra at every depth. Distinct aligned root words give distinct expanded words, whose matrices are separated by the original free-monoid witness. Consequently an exact summary that discards an $m$-letter aligned root and later answers any two-macroletter continuation requires $m$ bits, attained by keeping the root. The channel count and the bits in those channels measure different resources.

## The cost of expanding one recursive tile

For a pure root let $N=2^k$. Its expanded trace has terms $p^{N-2i-2j} d^i q^j$, so at most $\binom{\lfloor N/2\rfloor+2}{2}$ monomials occur. A matching asymptotic lower bound follows without enumerating the word. Change the sign of the original $d$, which preserves support. In the coordinates $P,D,E=q-2d$ the update is $(E+2D,D^2,P^2E)$. After two steps the three polynomials are

$$
P_2=p^2q+2p^2d+2d^2,\qquad D_2=d^4,\qquad E_2=q^2p^2(q+2d).
$$

All have nonnegative coefficients and all later updates preserve this. To find a large power of $P_2$, consider $j=k-2$ further updates in formal starting coordinates $(P,D,E)$. Temporarily set $D=E=1$ and $w=P^2$. The first two resulting traces are $3$ and $2+w$. The recurrence $P_{j+2}=2+P_j^2(P_{j+1}-2)$ gives degrees in $w$ starting at $0,1$ and then $a_{j+2}=2a_j+a_{j+1}$. Positivity prevents cancellation. The unspecialized $j$th trace therefore contains a term with $P$ exponent $L=2(2^{j-1}+(-1)^j)/3$ for $j\ge1$. The three $(d,q)$ exponent pairs of $P_2$ are noncollinear, so its $L$th power alone contributes $\binom{L+2}{2}$ distinct pairs. Multiplication by one fixed monomial from the other factors preserves that many. As $L$ grows linearly in $N$, the expanded support is $\Theta(N^2)$. This lower bound applies to materializing coefficients in this representation.

For a parent trace of length $m$ with coefficients $c_{ij}$, put $r=i+j$. Expand the third seed first in $p^2(q-2d)$ and $2d^2$, accumulating

$$
B_{r,\ell}=\sum_{j=\ell}^{r} c_{r-j,j}\binom{j}{\ell}2^{j-\ell}.
$$

Each surviving pair then contributes $B_{r,\ell}p^{2\ell}q^{m-2r}d^{2(r-\ell)}(q-2d)^\ell$. Expanding the last binomial once per pair gives $O(m^3)$ coefficient operations and $O(m^2)$ live formal entries per lift. Summing the geometrically increasing lengths costs $O(N^3)$ operations including the flat root. Directly expanding the mixed seed for each input term costs $\Theta(N^4)$ on this family. For the lower bound select a positive fraction of the $L$ copies of the $q$-bearing monomial of $P_2$ above, allowing its multiplicity and one other multiplicity each to range independently over intervals of length proportional to $L$. This yields $\Omega(N^2)$ distinct input terms with $q$ degree proportional to $N$. The direct trinomial expansion per term has quadratically many distinct summands. The homogeneous input bound and the largest possible mixed-seed degree give the matching upper bound.

| Pure-root tiles | Terms | Flat formal steps | Per-term lift | Grouped lift including recognition |
|---:|---:|---:|---:|---:|
| 16 | 10 | 1,392 | 405 | 349 |
| 64 | 114 | 62,493 | 7,641 | 3,501 |
| 256 | 1,650 | 3,942,234 | 676,301 | 94,871 |
| 512 | 6,429 | — | 8,782,484 | 628,449 |

Flat coefficients were checked through 256 tiles and independent site-matrix traces through 512 tiles at four specializations. The physical expansion after the formal lift still has the previous $O(N^5)$ coefficient-operation upper bound. [Flat compiler and bit-cost model](cubic-tile-words.md)

## Effect on the counted input

At 16 points the two recovered runs of length two certify a rotation of $\sigma^2(A)$. Expanding that seed directly prices each target orbit at 3,278, including 147 search steps within 2,393 setup steps, followed by 885 evaluation steps. Under a cap of 3,277 the raw case in the regression suite fails. At a cap of 3,300, portfolio coverage rises from 1,156 to 1,188 labels **per sign background**. On the eligible intervals, charging a failed route and its fallback to one shared meter gives 640 to 672. Both comparisons gain the same 32 labels per background with zero losses. At 4,096 the same cases already fit, and coverage stays at 5,636 per background. Across 152,832 labels on the recorded size and sign panels, no previous success was lost at either cap.

A 32-site pure input drops from 36,344 to 36,238 public steps. On a mixed 24-site input the nested tile chart is cheaper than the flat tile chart, but the interval route costs only 8,931. Comparing the eligible interval plan keeps that lower price. On the two single-tile edits in the archive, the failed nesting test adds six tile-chart steps. On the pure 128-site word, expanding the physical seeds directly at any positive depth exhausted twice the flat compilation allowance. Reusing the formal polynomial and expanding only at the end reduced the full tile-chart price from 8,830,233 to 8,822,821.

Raw-mask acquisition and independent checking are timed separately. Eight recodings vary the basis, point names, transposition and sign background. On the traced 1,680-block input, the new full raw count took 1.72 seconds against 1.63 seconds for the previous one, with roughly 22.7 MB of traced Python allocations each. That run demonstrates the lower metered threshold and does not establish a wall-clock speedup. Two independent executions reproduced every archived field except timing and allocation measurements. [Raw regression cases](../solver/test_cnf_cubic_tile_substitutions.py) · [Benchmark driver](../experiments/measure_cnf_cubic_tile_substitutions.py)

The next boundary is recovery with one altered tile and an unknown cyclic alignment. In a known alignment, two distinct depth-$k$ roots differ in at least $2^k$ expanded positions, so one substitution error is uniquely correctable at $k\ge2$. With the cut withheld that bound can fail. The distance between labeled words for root length two is two at depth two and four at depth three. A perturbed input still needs its own physical count. The next comparison is to recover candidate alignments, price all retries, insert the actual tile change into the four-channel product and compare with the flat route.
