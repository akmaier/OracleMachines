# Recovering every fivefold separator from one quartic value

**At any recursion depth, the signed band and one evaluation of the fourth-order row recover at most one layout over each possible starting orbit.** If the starting circumference is an odd prime $m$, the decoder identifies every one of the $2^{m+d-2}$ closed profiles at $5^d m$ pairs, for every $d\ge1$. The root word, individual separators and their orientations can all be withheld. The same proof covers the pure fivefold family. On that smaller family the earlier centered coefficient uses fewer measurement bits. [Centered decoder and its precision boundary](cubic-fivefold-centered-moment.md)

For composite roots, we also certified disjoint outputs over two *different* root orbits at every depth for 116 ambiguous root bands. All 388 studied root bands have disjoint outputs for every positive depth through $2^{585}$. This bound comes from solving congruences in the depth variable. The direct experiments ran at small depths. General cross-root uniqueness remains open.

## A determinant removes all unknown outer choices from the low bits

The follow-up certifies disjoint outputs at every positive depth for all 388 earlier root bands and for every root band through 26 pairs. It also proves a growing-precision obstruction on unbounded four-switch roots. [Cross-root certificates and their limits](cubic-fivefold-root-residues.md)

Use $P=\left(\begin{smallmatrix}2&t\\0&1\end{smallmatrix}\right)$, $Q=P^T$, and write $M=QP$, $U=P^2$, $V=Q^2$, $z=t^2$. A fine suffix $W$ of $L$ bits has matrix $F=W(U,V)$ and determinant $x=4^L$. Its marked scalar is $[z^2]\operatorname{tr}(MF)=J_2(2)$. A lift repeats $W$ five times with separator bits $0110$ or $1001$. The full physical band recognizes that layout and forces the smaller band at every lift. [Five-copy characterization](cubic-pair-transition-rows.md)

For any two-by-two matrices over the polynomial ring,
$$
F B F=\operatorname{tr}(BF)F-\det(F)\operatorname{adj}(B).
$$
This follows by multiplying $BF+\operatorname{adj}(BF)=\operatorname{tr}(BF)I$ by $F$ on the left. Modulo $x$, two occurrences of $F$ separated by $B$ therefore contract to a scalar times $F$. Put $m(z)=\operatorname{tr}(MF)$, $p(z)=\operatorname{tr}(UF)$ and $q(z)=\operatorname{tr}(VF)$. After any $s$ further balanced lifts there are $5^s$ copies of the fine word, with $h=(5^s-1)/2$ separators of each type. Repeated contraction gives the entire marked trace modulo $x$ as
$$
m(z)[p(z)q(z)]^h \pmod{x}.
$$
Only the two separator counts enter. This also applies to balanced outer strings with the same counts in other orders. For the unlifted case take $h=0$.

## The exact bit where siblings separate

Let $G_+$ and $G_-$ be the *unmarked* matrices of the two one-step lifts of the same $F$. For either child define $m,p,q$ as above using that child matrix, and write $\Delta$ for the positive child minus the negative child. To derive their low rows first take $F=\left(\begin{smallmatrix}x&tf\\tg&y\end{smallmatrix}\right)$ with four independent scalar entries. Both $\Delta m$ and $\Delta(pq)$ vanish in degrees $z^0$ and $z^1$. The next coefficients are
$$
\begin{aligned}
[z^2]\Delta m &=6xy(f-g)\big[(f+g)(8x+2y)+16x^2-12xy+5y^2\big],\\
[z^2]\Delta(pq)&=-216x^2y^2(f-g)(4x-y)^2(4x+y)(16x^2+y^2).
\end{aligned}
$$
The second identity controls what happens to the first difference during every later lift. For verification, form each $G=F B_1F B_2F B_3F B_4F$ from the literal separator matrices. The three marked traces have degree at most five in each fine entry, and the product $pq$ has degree at most ten. Independent multiplication checks both displayed differences and both vanished lower orders at every point of the $11^4$ interpolation grid. All coefficients are extracted with exact integers. Since the identities in the two lower orders hold identically, $x,y,f,g$ can themselves be series in $z$ and only their constant terms enter the displayed differences. [Verifier](../experiments/verify_cnf_cubic_fivefold_quartic.py) · [Certificate](../experiments/results/cnf-cubic-fivefold-quartic/certificate.json)

For an actual fine word $y=1$ and the constant off-diagonal difference is
$$
 f-g=3\sum_{i=0}^{L-1}(1-W_i-W_{L-1-i})4^i.
$$
Unless $W$ equals its reverse complement, let $a$ be the first index at which $W_i=W_{L-1-i}$. The first nonzero signed digit is $+1$ or $-1$, giving $v_2(f-g)=2a$. The bracket in $[z^2]\Delta m$ is odd, as are the three parenthesized factors in $[z^2]\Delta(pq)$. Their respective valuations are
$$
 b=1+2L+2a,\qquad b+2+2L.
$$

Now extend the two children by *any* choices of the same number of further lifts. They have common length $5L+4$ and determinant $4^{5L+4}$. Their three trace constants are one modulo that determinant. Contraction of the remaining copies and equality of the two lower orders leave
$$
 \Delta J_2(2) \equiv [z^2]\Delta m + h[z^2]\Delta(pq) \pmod{4^{5L+4}}.
$$
The second term has strictly higher valuation. Since $a\le (L-1)/2$, bit $b$ lies below the modulus. **Bit $b$ is the lowest differing bit of the final scalar, whatever separators either branch chooses later.** The claim allows different outer choices on the two branches.

If the initial root equals its reverse complement, simultaneous reverse complementation exchanges both initial choices and negates every later sign. Fix the positive first choice as an orbit representative. Its child has first equal mirrored pair at index $L$, at the first new separator. For any other root the first equal mirrored pair stays at the same index on every lift because the word begins and ends with the original fine word. After this normalization the first difference between two sign paths always occurs over a non-self-complementary fine word and the bit argument applies.

For a fixed non-self-complementary root this partitions its $2^d$ paths into singletons under the scalar. For a self-complementary root the count is $2^{d-1}$ for $d\ge1$. An odd prime circumference has one fine orbit per band. Across all $2^{m-1}$ labeled roots and all $2^d$ separator strings, the reverse-complement involution has no fixed points because it flips the separators. This gives the stated $2^{m+d-2}$ distinct complete profiles, including different bands. The proof concerns the closed marked profile before contraction to a physical model count.

## Decoding and costs

The decoder strips every forced fivefold level from the supplied band and runs the existing inverse on the remaining root band. For each root candidate it first checks the contraction residue modulo $4^L$. At a separator it computes the positive child and its predicted outer residue modulo $2^{b+1}$. A discrepancy of zero chooses the positive child. A discrepancy of $2^b$ chooses the negative child. Any other discrepancy rejects the candidate. Maintaining the five matrix coefficients through $t^4$ suffices for each update. The decoder compares the final exact scalar before expanding the one surviving path. Every compatible root orbit is considered. [Decoder and transfer](../experiments/cnf_cubic_pair_mark_decoder.py) · [Bit inverse](../experiments/cnf_cubic_fivefold_quartic.py)

Let $R$ be the number of root orbits, $m$ the root circumference, and $n=m5^d$. Reading and reducing the flat band costs $O(n)$ arithmetic operations, in addition to the root inverse. Per root, the initial transfer costs $O(m)$ operations and the sign path costs $O(d)$ fixed-dimension matrix products. Register widths grow geometrically with the length, up to $O(n+\log n)$ bits for the fourth-order coefficient. Reading the supplied scalar is charged in bit complexity. With multiplication cost $M(k)$ a conservative per-root bound is $O(m^2+dM(O(n)))$ bit operations, plus scanning the observations, generating matched output and sorting the returned representatives. Root inversion may still enumerate exponentially many possibilities for mixed circumferences. The recognizer carries no root-specific advice. The number of compatible final records cannot exceed $R$, independently of depth.

The flat band occupies $O(n\log n)$ bits. The decoder stores the surviving root words, a constant number of growing matrix registers for the active candidate, one sign per level and the matched output words. On a certified signed cycle, the default $r=2$ route first tries to recover the tile frame and mark and checks the five repeated substrings at each level. A terminal circumference of one, two or an odd prime certifies a unique orbit, so this route can return the verified word directly in linear arithmetic work. It falls back to actual measurement acquisition for other roots. When given a full signed slice it verifies a candidate by regenerating the entire slice. The previously documented physical-coefficient and raw-block acquisition costs remain distinct from inverse costs.

## Certifying disjoint outputs across different roots

For one root word, write $m_i,p_i,q_i$ for the coefficients of $z^i$, and $w=2L$. Modulo $2^w$ the three constant terms are one. The necessary residue of the final scalar is a quadratic in $h=(5^d-1)/2$,
$$
 R_h=A+hB+\binom h2 C,\quad A=m_2,\quad B=p_2+q_2+p_1q_1+m_1(p_1+q_1),\quad C=(p_1+q_1)^2 .
$$
Two words on the same physical band have the same $C$. The band gives $m_1$ from the signed interval row and $f+g$ from its skew. Multiplying the three constant prefixes gives $p_1+q_1=2m_1-(f+g)-2$. Thus the residue difference at *every* depth is $\Delta A+h\Delta B$. [Recovery of the second-order row from the physical band](cubic-pair-run-inventory.md)

For $G=\gcd(2\Delta B,2^w)$, if $G$ fails to divide $\Delta A$ the two root orbits have disjoint scalar sets at every depth. Otherwise there is a single possible class of $h/2=(5^d-1)/4$ modulo $2^w/G$. Consequently there is a single possible class of $d$ modulo that same power of two. Indeed $v_2(5^{2^j}-1)=j+2$ by repeated squaring, so powers of five run through every residue equal to one modulo four at the required precision. An integer bit lift solves this discrete logarithm and the verifier checks the result by modular exponentiation. Modulus one gives the unrestricted depth class.

We applied the criterion to every root in the earlier [ambiguous-band sample](cubic-fivefold-centered-moment.md). Each of the 388 selected bands has exactly two root orbits. For 116 bands the root congruence already excludes every depth. For the remaining 272 bands we also form every pair of first children, and then every pair of second children. Each equal-band pair supplies its own necessary depth class, shifted by its prefix length. Intersect it with the earlier classes, and restrict to total depths at least the prefix length. These are necessary conditions for an equality of scalars. A surviving class alone supplies no actual collision.

| Maximum prefix expanded for the proof | Compatible pairs of prefixes | Smallest positive depth still allowed anywhere in the sample |
|---|---:|---:|
| Root | 272 | 32,768 |
| One separator | 1,088 | 244,805,436,489,884,707,299,892,003,667,968 |
| Two separators | 4,352 | A 586-bit integer greater than $2^{585}$ |

The earlier rows cover depths shorter than the refined prefixes. Thus every distinct lifted orbit in this sample is separated through at least $2^{585}$ positive levels. This is a finite collection of starting bands with a proved bound on depth. Independently, flat run evaluation on all 4,656 orbits at depths one and two checked the root residues, the recovered sign paths and uniqueness across roots. The archive retains the exact first possible depths and a representative congruence for each remaining root pair. The two-prefix analysis examines up to $4^2$ prefix pairs per pair of roots. It serves as an offline proof and contributes no advice to the production decoder. [Certificates by root](../experiments/results/cnf-cubic-fivefold-quartic/certificate.json)

## Measurements on the three input representations

With the signed band and scalar supplied, the flat baseline lists full words for the band and tests the scalar for each. The compact baseline shares the root recognizer and fixed-dimension products with the inverse. It can stop after its first matching leaf per root, using the same uniqueness theorem. Both receive the same input. The table counts arithmetic steps. The archive also records scalar bit lengths, source costs, timings and which capped searches completed. [Measurements](../experiments/results/cnf-cubic-fivefold-quartic/build.json)

| Pairs | Root pairs | Levels | Layouts on the band | Direct inverse | Compact enumeration |
|---:|---:|---:|---:|---:|---:|
| 35 | 7 | 1 | 2 | 3,535 | 3,188 (first leaf matched) |
| 7,500 | 12 | 4 | 32 | 345,940 | 362,025 (32 leaves) |
| 109,375 | 7 | 6 | 64 | 4,981,620 | Exceeded the shared cap |

Each inverse returned one checked layout. The largest supplied input contained 218,749 band entries and a 218,778-bit scalar. Flat scalar acquisition alone took 1,265,657 additional steps from the literal word. Two-level cases with withheld Thue–Morse roots at 17 and 257 pairs also recovered the generating orbit.

On a randomly relabeled and inverted 600-site graph, the cycle decoder used 6,911 steps after common adjacency recognition. Acquiring the two observations from the recovered ordered sites and applying the same inverse took 316,823. A rotated and reversed 175,000-site cycle took 1,985,196 steps by direct layout recognition. Measurement acquisition exhausted that budget. On the 480-site shuffled composite-root control the prime-root test failed and cost extra. The default route used 256,664 steps, compared with 254,051 through direct measurement acquisition. These costs measure profile recovery.

A separate transposed, renamed and inverted raw control used 6,072 blocks and 17,915 variables on 24 sites. Its independently computed physical model count agreed. This control exercises the existing raw path outside the fivefold family. The large-site trials start from graphs, ordered cycles or supplied observations.

Run the certificate and measurements from the repository root with these commands.

```sh
python3 -m experiments.verify_cnf_cubic_fivefold_quartic /tmp/quartic-certificate.json
python3 -m experiments.measure_cnf_cubic_fivefold_quartic /tmp/quartic-build.json
python3 -m unittest solver.test_cnf_cubic_fivefold_quartic
```
