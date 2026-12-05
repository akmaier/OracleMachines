# Separating different starting layouts at every fivefold depth

**The signed band and one fourth-order value distinguish every balanced fivefold layout over every starting circumference from 2 through 26 pairs, at every positive recursion depth.** At circumference $n=m5^d$ this gives $2^{m+d-2}$ distinct marked profiles in the specified family for each such $m$ and $d\ge1$. The root census is finite and exhaustive. A modular calculation proves the assertion simultaneously for infinitely many depths. We also obtain all-depth results with unbounded composite root sizes, and an obstruction to using any fixed list of integer residues for general root sizes.

A lift interleaves five copies of the same word with separator bits $0110$ or $1001$. The signed band forces this layout and the smaller band. A previous argument recovers at most one separator path over each root orbit from the band and $J_2(2)$, the fourth-order marked trace at two. Reverse complementation identifies the two orientations of a layout. The remaining question was whether paths over *different* root orbits could meet. These observations concern a closed marked profile of the SAT cycle before contraction to a physical model count. [Definition, within-root proof and measurement cost](cubic-fivefold-quartic-bits.md)

## A finite calculation for all depths

Put $P=\left(\begin{smallmatrix}2&t\\0&1\end{smallmatrix}\right)$, $Q=P^T$, $U=P^2$, $V=Q^2$, $M=QP$. The unmarked word product is $F$ and $J_2(2)=[t^4]\operatorname{tr}(MF)$. For a root with $m$ pairs including the mark, choose a prime $p>5$ for which $4^m$ has order five. For either choice of the *first* separator, the final scalar modulo $p$ is a polynomial of degree at most four in $x=5^{d-1}$. **All later separator choices give the same residue.** There are at most two polynomials per root orbit, even when the exact scalar distinguishes exponentially many paths.

To see why, first take the lift with the chosen initial separator. Its suffix length is $5m-1$, so $F(0)=\operatorname{diag}(1/4,1)$ in the field. Write $f,g$ for the coefficients of $t$ in its upper and lower off-diagonal entries. An upper letter at zero-based position $i$ contributes $3\cdot4^i$ to $f$, and a lower letter contributes $3\cdot4^{5m-2-i}$ to $g$. Each contribution from the original fine word is multiplied by $\sum_{j=0}^4(4^m)^j=0$. The four inserted bits form a palindrome, so their combined contribution to $f+g$ is $3\sum_{j=1}^4 4^{jm-1}=-3/4$ for either separator.

Set $X=UF$, $Y=VF$. Their constant matrices equal the identity. With $H=\operatorname{diag}(4,1)F$, one has $X=(I+3tE_{12})H$ and $Y=(I+3tE_{21}/4)H$. The commutator of their two linear coefficients is diagonal with first entry $9/4+3(f+g)=0$. Hence $K=[u,v]$, for $u=\log X$, $v=\log Y$, starts at degree three and commutes with both logarithms modulo $t^4$. Here the logarithm and exponential are their finite series through degree three.

One further lift multiplies both $X$ and $Y$ on the right by $C=(XY)(YX)$ or $C=(YX)(XY)$. Because $K$ is central to this precision, $\log(XY)=u+v+K/2$ and $\log(YX)=u+v-K/2$. Either order gives $\log C=2(u+v)$. For $S=(u+v)/2$ and $D=(u-v)/2$, the update is therefore
$$
S'=5S,\qquad D'=D+K,\qquad K'=5K .
$$
After $k=d-1$ further lifts, $\log X_k=5^k S+D+(5^k-1)K/4$. Every coefficient of this truncated logarithm is affine in $x=5^k$. Exponentiation gives $[t^j]X_k$ of degree at most $j$ in $x$ for $j\le3$.

The missing fourth-order trace follows from $\det X_k=4^{m5^d}=1$ in the field. For $X_j=[t^j]X_k$, the odd rows are off-diagonal and
$$
\operatorname{tr}X_4=\operatorname{tr}(X_1 X_3)-\det X_2.
$$
Since $MU^{-1}=QP^{-1}=\left(\begin{smallmatrix}1&-t\\t/2&1-t^2/2\end{smallmatrix}\right)$, the required scalar is $\operatorname{tr}X_4-(X_3)_{21}+(X_3)_{12}/2-(X_2)_{22}/2$. Its degree in $x$ is at most four. The implementation uses exact matrices at up to five consecutive powers of five to interpolate. If the subgroup has fewer than five elements, it samples the entire subgroup. [Modular transfer and interpolation](../experiments/cnf_cubic_fivefold_residues.py)

## The 12-pair collision

The unlifted words `01001110000` and `01111011100` share their entire marked profile and both have $J_2(2)=24{,}191{,}055$. Modulo 31, the powers of five are $1,5,25$ and then repeat. The two possible outputs for each root are as follows.

| Positive depth modulo 3 | First root | Second root |
|---:|---|---|
| 1 | 4, 24 | 17, 22 |
| 2 | 12, 29 | 9, 28 |
| 0 | 13, 16 | 23, 30 |

An independent breadth-first enumeration carried the complete truncated matrix of every reachable word for each root and followed both separator choices. The pair of reachable sets repeated from depth 10 at depth 13. It had at most 124 matrices across the two frontiers and stored 814 matrix references across the visited depths. It used 552,333 metered steps. Computing and comparing the small polynomial tables took 7,194, with another 951 shared steps to construct the root band and recover its two orbits. Full-state enumeration exhausted the 7,194-step cap. This measures a proof about all depths from the same roots and field. [Exact cycles, residue tables and measured costs](../experiments/results/cnf-cubic-fivefold-residues/build.json)

Powers of three expose a limitation. At moduli 3, 9, 27, 81, 243, 729 and 2,187 the reachable scalar sets overlap at every depth. More generally, fix either one separator rule and use it at every step. Its matrix map $T$ on truncated words reduces to $F\mapsto F^5$ modulo three because $U=V=I$ there. All root matrices lie in the identity class. At the identity its derivative is $5I$, so $T^2$ has identity derivative modulo three throughout this class. For each $k\ge1$, $T^{2\cdot3^{k-1}}$ returns every root matrix to its starting value modulo $3^k$. For the induction, if an iterate moves a point by $3^j B$, its next two applications add the same displacement modulo $3^{j+1}$ by the derivative formula. The third application cancels that displacement. Thus fixed three-power precision admits arbitrarily large common outputs for this pair. For the all-positive paths, the binary conditions from the root and the first two prefixes intersect in one even depth class modulo $2^{593}$. Its intersection with the multiples of $2\cdot3^{k-1}$ is infinite by the Chinese remainder theorem. Thus the three-power return witnesses survive even that binary refinement.

## Census and verification

For a fixed root band we try each pair of distinct root orbits. The binary determinant criterion first gives either disjointness or one necessary depth class modulo a power of two. For each of the four pairs of first separators we intersect this class with those from admissible odd fields. In a field where five has order $e$, a common scalar requires a zero of the difference polynomial at $5^{d-1}$. Small subgroups are scanned exactly. For a surviving depth class $d=r\bmod T$, its possible arguments form the coset $5^{r-1}\langle5^T\rangle$. With $h=e/\gcd(e,T)$, a polynomial $B$ has a root in this coset exactly when
$$
\deg\gcd\big(B(x),x^h-5^{(r-1)h}\big)>0
$$
for nonzero $B$. Exponentiation modulo the degree-four polynomial avoids constructing the large subgroup. An identically zero polynomial retains that class. The verifier checks the primality and order data for the additional fields at root size 25.

The census groups canonical words by their mirror skew and directed crossing counts. For a fixed skew, the first half of the lags determines the second half by reflection. Processing one skew at a time bounds the live word bucket. An independent test compares this grouping with the literal signed band at small sizes. Each pairwise proof contributes to a deterministic digest at its circumference. Surviving classes would be recorded as open.

| Scope | Root orbits inspected | Ambiguous root bands | Certified for every positive depth |
|---|---:|---:|---:|
| All root sizes 2 through 26 | 33,558,526 | 26,943 | 26,943 |
| Earlier sample through size 32, overlapping the first row | Complete fibers of the archived seeds | 388 | 388 |

Of the 26,943 bands, 26,875 had two orbits and 68 had four. The binary criterion alone certified 22,596 root pairs. The odd-field test certified the remaining 4,687. At size 25 all 184 binary survivors needed a field beyond the scan of primes below 1,000. Two of their bands used the field of order 4,710,883,168,879,506,001. The same calculation excludes collisions at every positive depth for all 272 formerly conditional pairs in the earlier sample. Across *all* bands at fixed $m,d$, the profile count follows by taking the $2^{m-1}$ labeled roots times $2^d$ sign paths and dividing by two for reverse complementation. This involution has no fixed path at positive depth. Seventy literal-word checks through 3,125 pairs compared independently computed exact traces with the predictions, including all three large fields. [Complete census, open outcomes and digests](../experiments/results/cnf-cubic-fivefold-residues/census.json) · [Certificate verifier](../experiments/verify_cnf_cubic_fivefold_residues.py)

## What changes when the root grows?

Consider the two four-switch words with $6s$ root pairs, $s\ge2$,
$$
A_s=U^{s-1}VU^sV^{2s-1}U^{2s},\qquad
B_s=U^{s-1}V^{2s}UV^{2s-1}U^s .
$$
They share their complete root profile and are the only two orbits on their band. The band with all letters exchanged also has exactly two. [Root classification and recognition proof](cubic-pair-profile-fibers.md)

Write $a=4^s$, $w=2(6s-1)$ and $h=(5^d-1)/2$. For the two starting roots the earlier binary contraction gives the scalar difference $\Delta A+h\Delta B\pmod{2^w}$ at every depth, for arbitrary choices on both paths. Here $A$ is the constant and $B$ the linear coefficient in $h$. The quadratic coefficients agree. The two differences for the ordinary words are $\Delta A=0$ and
$$
\Delta B=-9a(a-4)(a-2)(a-1)^2(a+1)(a+2)(a^2-a+1)(a^2+a+1)/16 .
$$
Exchanging the letters preserves $\Delta B$ and gives $\Delta A=-3a(a-4)(a-2)(a-1)(a+2)/16$. To verify the identities, substitute the run matrices $U^j=\left(\begin{smallmatrix}4^j&(4^j-1)t\\0&1\end{smallmatrix}\right)$ and $V^j=(U^j)^T$. Each entry is polynomial in $a$ of degree at most six, with rational coefficients. The tested expressions involving two traces have degree at most twelve. Exact multiplication at the thirteen distinct values $a=4^2,\ldots,4^{14}$ proves all identities, including the equality of the quadratic terms. [Identity checks](../experiments/measure_cnf_cubic_fivefold_residues.py)

Both displayed nonzero differences have binary valuation $2s$. Also $v_2(h)=1+v_2(d)$. Consequently, on the ordinary band the exact lifted scalars first differ at bit $2s+1+v_2(d)$ whenever $v_2(d)<10s-3$. On the exchanged band the scalars first differ at bit $2s$ at **every** positive depth. On the ordinary band, modulo 31 the matrices $U,V$ each have order five, so all run powers depend only on $s\bmod5$. The disjoint period-three tables for $s=2,4$ prove uniqueness at every positive depth for all $s\equiv2,4\pmod5$. These families allow both root size and recursion depth to grow independently.

**No finite list of fixed integer moduli can identify the lifted profile on this four-switch family.** Let their least common multiple be $2^b q$ with $q$ odd. Choose arbitrarily large $s\equiv1\pmod{\operatorname{ord}_q(4)}$, dropping the congruence when $q=1$. Then the two root matrices modulo $q$ equal the corresponding matrices at $s=1$, since each run power depends only on a power of four. At $s=1$ the two words are reverse complements, so opposite first separators give equal scalar modulo $q$. At the chosen $s\ge2$ the actual two scalars at depth one differ with valuation exactly $2s+1$. Taking $2s+1\ge b$ makes them equal modulo every proposed modulus while their bands also agree. At depth one exactly $2s+2$ low bits suffice to identify which of the two roots was used, and one fewer low bit leaves every cross-root pair tied. A reader with direct access to an indexed bit can inspect bit $2s+1$ alone. The lower bound concerns fixed modular observations of this scalar.

## Recovery cost on signed inputs

The cycle decoder verifies the marked frame and the five literal copies at each level, with the layout withheld. It recognizes the four-switch roots in a linear scan. For other composite roots it acquires the band at the reduced circumference, enumerates its compatible root orbits and compares their necessary binary residues at the observed depth. If competitors survive, it computes the scalar from the observed root and separator path, tests each surviving root and returns every exact match. The word recovered from the original input is already a checked candidate. This avoids acquiring the full-size physical band on recognized fivefold layouts. Root inversion on a general composite band may still take exponential work in the number of free positions. On the four-switch family, the root-band inverse lists its two orbits in linear arithmetic work. The modular filters alone can leave exceptional ordinary-root depths. The subsequent [real-valued interval proof](cubic-fivefold-root-order.md) establishes uniqueness at all of them. Testing both roots against the exact scalar also returns the complete fiber in polynomial bit complexity in the explicit input length. [Signed-cycle decoder](../experiments/cnf_cubic_pair_mark_decoder.py)

| Input | Four-switch rule enabled | General root calculation | Acquire full band and scalar |
|---|---:|---:|---:|
| 480 randomly relabeled and inverted sites, 12-pair root | 5,686 | 7,863 | 254,051 |
| 90,000 rotated and reversed sites, four lifts | 1,021,240 | 1,024,426 | Exceeded the shared cap |
| 152,400 rotated and reversed sites, 762-pair root | 1,738,170 | 1,866,347 | Exceeded the shared cap |
| 480 shuffled sites, different ambiguous 12-pair band | 9,259 | 9,066 | 255,248 |
| 120 shuffled sites, a changed copy invalidates the lift | 65,682 | 65,682 | 64,962 |

Both layout-based runs receive the same signed sites and check the same complete orbit output. Shared graph acquisition precedes the reported step counts on shuffled cases. The full-band baseline uses the existing quartic inverse. These are profile-recovery costs. Raw CNF acquisition, counting and model verification remain separate costs. [Measurements with seeds and completion flags](../experiments/results/cnf-cubic-fivefold-residues/build.json)

The fixed-field rule uses at most ten fixed-dimension sample matrices across the two first choices, processed sequentially, and stores at most ten polynomial coefficients per root. Building a chart uses $O(m)$ operations on $O(\log p)$-bit scalars. Each depth query takes $O(\log d)$ modular multiplications and constant additional field storage. A degree-four coset test requires $O(\log p)$ field operations including powering, plus arithmetic on the depth-class description. Combining many fields can create many depth classes. The census retained at most four depth classes per comparison and 4,096 words in its largest skew bucket. The small-prime search and subgroup enumeration are shared by all bands at a circumference. Three extra primes, their factorizations of $p-1$ and primitive elements are supplied offline and checked by the verifier. Finding those factorizations is outside the per-query cost. Discovering root bands still costs an exhaustive $O(m2^m)$ word-and-lag search in this census. The physical decoder uses the proven family tests and computes its other candidates from the input. It loads no census table.

Reproduce the two outputs from the repository root.

```sh
python3 -m experiments.verify_cnf_cubic_fivefold_residues /tmp/fivefold-census.json
python3 -m experiments.measure_cnf_cubic_fivefold_residues /tmp/fivefold-measurements.json
python3 -m unittest solver.test_cnf_cubic_fivefold_residues
```
