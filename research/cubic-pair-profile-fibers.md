# How many ordered constructions can one marked profile hide?

For the depth-one signed SAT cycles, **unbounded ambiguity requires an unbounded number of switches between the two clean tiles**. A word with at most $k$ internal switches has at most $2^{2k}$ reverse-complement orbits compatible with a single coefficient diagonal, at every length. The complete profile can only reduce that number. The exhaustive maximum for the complete profile through 32 pairs is **two orbits**. A single additional scalar after a known extension recovers the *ordered* word at every length, even when the original complete profile merges two orbits.

Use the [previous signed-cycle construction](cubic-pair-mark-decoding.md). The leading mark is $BB$. Each following pair is $X=AB$ or $Y=BA$, encoded by 0 or 1. There are $n$ pairs including the mark and $s=n-1$ letters in the ordered suffix $W$. A switch is a change between consecutive letters *within* $W$. One reverse-complement orbit contains $W$ and its reversal with 0 and 1 exchanged, which can coincide. A fiber comprises all words with the same observation at fixed size and seam.

## A bound independent of length for words with few switches

Encode $W$ by $v_0=0$ at the mark and $v_j=\pm1$ elsewhere on the cyclic index set. Put $v^*_j=v_{-j}$, $Z=(v-v^*)/2$ and $S=(v+v^*)/2$. The previous diagonal inversion gives $Z$ and the convolution square $S^2$. It also gives the autocorrelation at lag one. This equals $n-2-2k$, since the two edges meeting the mark contribute zero. Every compatible word therefore has the same switch count.

Let $L=\min(n-1,2k+1)$, and let $t$ count the distinct orders of the roots $\exp(2\pi i h/n)$ for $1\le h\le L$. Then the diagonal admits at most **$2^{t-1}$ orbits**. Orders where the symmetric component vanishes may be omitted, with a bound of one if all vanish.

To prove it, at each order the symmetric component is an element of a rational cyclotomic field. A given square has at most two roots there. Choosing its sign fixes the evaluations at *all* primitive roots of that order, so those $t$ signs fix the indicated Fourier samples of $v=S+Z$. Consider the cyclic first difference $D_j=v_j-v_{j-1}$. Its support consists of two fixed mark boundaries and $k$ internal switches. Two candidates with the same samples have a difference of their $D$'s supported on at most $2k+2$ positions. Its Fourier samples vanish at $h=1,\ldots,L$, and also at zero by telescoping. For support size $b$, the first $b$ samples form a Vandermonde system on $b$ distinct roots of unity. Its determinant is nonzero. Thus the differences agree everywhere, and $v_0=0$ fixes $v$. Negating all spectral signs produces $-v^*$, the same orbit. This proves the bound, including when $L=n-1$.

In particular $t\le 2k+1$. If the least prime divisor of $n$ exceeds $2k+1$, one diagonal identifies exactly one orbit, including at composite sizes. For example, four-switch words have that guarantee at $n=11\cdot13$. At $n=p^a$ the bound is at most $2^{\lfloor\log_p(2k+1)\rfloor}$. The proof bounds output ambiguity. From an untrusted diagonal a simple constructive method for fixed $k$ is to try the two starting bits and the $\binom{n-2}{k}$ possible switch sets and regenerate the diagonal. Its polynomial degree grows with $k$.

## What the exhaustive and targeted searches found

| Pairs including mark | Reverse-complement orbits | Complete profiles merging two orbits | Largest fiber in orbits |
|---:|---:|---:|---:|
| 12 | 1,024 | 4 | 2 |
| 18 | 65,536 | 10 | 2 |
| 20 | 262,144 | 8 | 2 |
| 24 | 4,194,304 | 80 | 2 |
| 25 | 8,390,656 | 0 | 1 |
| 27 | 33,558,528 | 14 | 2 |
| 28 | 67,108,864 | 16 | 2 |
| 30 | 268,435,456 | 72 | 2 |
| 32 | 1,073,741,824 | 0 | 1 |

The archive covers every composite circumference through 32. The earlier prime theorem covers the remaining sizes. The 27-pair collisions and the earlier odd inflation imply collisions at **every** $3^a$ for $a\ge3$. At 32 pairs all 2,147,483,648 ordered words form two-word orbits, each with a distinct profile. [Complete census and colliding words](../experiments/results/cnf-cubic-pair-continuation/census.json)

The census compares just the canonical half-word pairs. If the halves have indices $i,j$, transpose represents reverse complementation, so one triangular half of their product table suffices, with a middle-bit tie rule at odd lengths. It sorts a 64-bit linear combination of the two observable traces and expands every tie into exact formal coefficients. At $n=32$ all 13 ties in the fingerprint separated. The largest sort buffer there occupied 268,526,064 bytes, with additional temporary arrays for generating rows and finding ties. The search enumerates exponentially many words. [Reproduction driver](../experiments/cnf_cubic_pair_profile_census.py)

For these homogeneous trace polynomials, even the full signed slice at zero selected cross edges preserves all formal coefficients. Write the homogeneous variables as $a,d,\Delta=q-a+2d$. On that slice $a=(1-x^2-y^2)^2$, $d=(xy)^2$ and $\Delta=-4\epsilon xy$ for seam $\epsilon=\pm1$. A monomial $a^{n-i-j}d^i\Delta^j$ becomes a nonzero constant times $a^{n-i-j}(xy)^{2i+j}$. Those pairs of exponents uniquely determine $i,j$, and $a,xy$ are algebraically independent. Indeed $x^2+y^2$ and $xy$ are independent, and squaring $1-x^2-y^2$ preserves independence. Hence an exact formal discrepancy yields a physical slice discrepancy at either seam.

### An exact two-orbit fiber at every circumference $6m$ with $m\ge2$

The following four-switch suffixes have identical full marked profiles

$$
 U_m=X^{m-1}YX^mY^{2m-1}X^{2m},\qquad
 V_m=X^{m-1}Y^{2m}XY^{2m-1}X^m.
$$

Both begin and end in $X$ for $m\ge2$. Their first $Y$-runs have different lengths and their reverse complements begin in $Y$, so they give distinct orbits. To verify equality at every size, work first with generic invertible microletters of equal trace and equal determinant. The clean matrices $X=AB$ and $Y=BA$ are similar and generically diagonalizable with the same eigenvalues $\lambda,\mu$. Split each $m$-dependent matrix power into its two spectral projectors, absorbing fixed inverse powers into constant factors. In either word the sum of the coefficients of $m$ in the exponents is six. The difference of their marked traces therefore has the form

$$
 \sum_{j=0}^{6} c_j(\lambda^j\mu^{6-j})^m
$$

with coefficients independent of $m$. The seven bases are generically nonzero and distinct. Exact coefficient comparisons for $m=1,\ldots,7$ give zero in each case. The resulting Vandermonde system forces every $c_j=0$. Polynomial identity then includes singular and repeated-eigenvalue specializations as well. At $m=1$ the two words already belong to one orbit. [Seven exact certificate checks](../experiments/results/cnf-cubic-pair-continuation/build.json)

**These are the only two orbits, even from the diagonal alone.** Number the suffix positions $1,\ldots,6m-1$ and let $D$ be the positions of $Y$. The observed skew vanishes away from $m,5m$, puts $m$ in $D$ and excludes $5m$. The endpoints match. Choose the unique representative of each orbit with both endpoints $X$. The four switches force $D$ to consist of two intervals. The square of the total mass at frequency zero fixes $\big|6m-1-2\,\#D\big|=2m-1$, so $|D|$ is $2m$ or $4m-1$. The set $P=D\setminus\{m\}$ is invariant under reflection $j\mapsto6m-j$.

* If $m$ is isolated in $D$, then $P$ is one interval centered at $3m$. Its length is odd, so it has length $2m-1$ and equals $[2m+1,4m-1]$. This gives $U_m$.
* If $m$ is an endpoint of a longer interval, $P$ consists of two intervals exchanged by reflection. Its size is even, so each interval has length $2m-1$. The interval adjacent to $m$ cannot end at $m-1$, since that would extend past the left endpoint. It must start at $m+1$. Reflection fixes the other interval, giving $V_m$.
* If $m$ is interior to an interval, $P$ consists of three intervals. It has occupied neighbors on both sides of the gap at $m$, hence also on both sides of $5m$. These two gaps use both boundaries between successive intervals. The middle interval would contain $[m+1,5m-1]$, already $4m-1$ sites, exceeding the maximum $|P|=4m-2$.

Thus a single layout rule lists precisely four ordered words at every size in the family.

The band decoder now recognizes these layouts from the supplied coefficients, including global letter exchange and either seam. For $U_m$, compute each directed crossing count from $D=\{m\}\cup[2m+1,4m-1]$. Subtract from $|D|$ the overlap of $D+h$ with $D$ and its possible hit on the mark. The interval self-overlap is $\max(0,2m-1-h)+\max(0,2m-1-(n-h))$. Two point-in-interval comparisons give the singleton cross-terms. Checking all lags costs linear time, with only counters beyond the input, parsed lag vectors and returned words. A mismatch falls through to the existing general decoder. At 12,288 pairs, a withheld layout was recovered from 24,575 signed coefficients in **749,547** metered operations under a common 798,720-step cap. The earlier skew-based baseline must try $2^{n/2-2}$ sign choices to return all compatible orbits on this family and exhausted that cap. The cost starts with the signed diagonal in hand. Its entries and the running crossing counts use $O(\log n)$ bits each.

For a *supplied seed word* we can certify every member of its fiber without searching the whole circumference. For each divisor $d\mid n$, multiply the sums of $S$ in each residue class modulo $d$ by $d$. This is $n$ times the projection onto periods dividing $d$. Subtract the projections already computed at proper divisors to isolate its primitive-order component. Try its two signs when nonzero, fixing the first sign by reverse complementation. At each period the resulting fold divided by $d$ must be a sum of the available free signs in that residue class. Test integrality, parity and magnitude. At period $n$ these tests impose the entire binary constraint. Check the two calibrated traces and exact formal coefficients of each remaining candidate. There can be exponentially many sign choices in the divisor count.

The independent fold search reproduced the two-orbit classification on every tested $U_m$ with $m\ge2$. At $n=1260$, 36 primitive orders were active. The fold checks tried 105 sign extensions and retained at most two sign vectors after any period. Other words at circumference 1260 remain unclassified. [Seed-fiber algorithm](../experiments/measure_cnf_cubic_pair_fibers.py) · [Measured sizes and costs](../experiments/results/cnf-cubic-pair-continuation/fibers.json)

## Why two independent replacements cannot multiply a fiber

At the two existing calibrated observations the word matrices and marks are

$$
 X=\begin{pmatrix}4&3\\0&1\end{pmatrix},\quad Y=X^T,\quad
 M_+=\begin{pmatrix}4&6\\6&10\end{pmatrix},\quad M_-=\begin{pmatrix}4&2\\2&2\end{pmatrix}.
$$

Write $F(W)=(\operatorname{tr}(M_+W),\operatorname{tr}(M_-W))$. Its rational kernel is spanned by $K=\left(\begin{smallmatrix}1&-2\\-2&2\end{smallmatrix}\right)$ and $J=\left(\begin{smallmatrix}0&1\\-1&0\end{smallmatrix}\right)$. In fact $\ker F=\mathcal F J$, where $\mathcal F$ is the field spanned by $I,KJ^{-1}$. The latter generator squares to $2I$. Every nonzero kernel element is consequently invertible.

Suppose two subwords at disjoint positions could each take two distinct values independently, all four results sharing $F$. Absorb the fixed surrounding factors into invertible matrices so the four products are $A,LA,AR,LAR$. For example, a change of prefix $P_0$ to $P_1$ acts by $L=P_1P_0^{-1}$, with the corresponding right ratio for a suffix change. Distinct equal-length words give distinct matrices by the letter-peeling rule below. Then $E=AR-A$ and $LE$ are nonzero kernel elements. Their ratio $L=(LE)E^{-1}$ lies in $\mathcal F$. The nonzero $L-I$ has its inverse in the same field. Since $(L-I)A$ lies in $\mathcal F J$, so does $A$. This contradicts the positive marked trace of $A$. At every cut, two different prefixes can therefore have at most one common suffix in a fixed fiber. Higher multiplicity would have to involve correlated changes.

## One more physical scalar recovers the ordered word

Supply a known nonempty sequence $V$ of clean pairs, appended on the right *inside* the marked closure. The query returns $\operatorname{tr}(M_+WV)$. **Every** such $V$ works, so one fixed choice $V=X$ suffices for all words. The observation requires access to the oriented extension. It carries information unavailable in the original closed profile.

Write $W=(a,b;c,e)$ and $V=(p,q;r,s')$ in row order. The base measurements fix $2a-e$ and $4a+b+c$. Vary $a$ along the line determined by all three observations. Per unit increase in $a$, the changes in $b,c,e$ are $-L/H,-G/H,2$, where

$$
 G=4p+6q-4r-4s',\quad H=6p+10q-4r-6s',\quad L=4H-G.
$$

Here $G\ge0,L>0,H>0$. For a pure $V=Y^j$, $G=0,L=8(4^j-1)>0$. Otherwise write $V=Y^jT$, with $T=(A,B;C,D)$ beginning in $X$. Then $A\ge3C,B\ge3D$ and $A,B>0$. With $t=4^j$,

$$
 G=4(A+B-C-D)+2tB,\qquad
 L=(8t+12)A+(14t+20)B-12C-20D.
$$

On the nonnegative part joining any two word matrices, the determinant has strictly positive derivative $e+2a+(G/H)b+(L/H)c$. Since the determinant is fixed at $4^{n-1}$, only one word matrix can occur. The implementation substitutes the three linear observations into the determinant, chooses the quadratic root with positive derivative, and checks divisibility and nonnegativity. The quadratic coefficient after clearing denominators is $(G-2H)^2-2H^2\ne0$. To peel each letter, apply the matrix to $(1,1)^T$. A first $X$ gives a top-to-bottom ratio above three and a first $Y$ gives a ratio below $4/3$. Apply that generator's inverse, requiring exact integer entries, and finish at the identity. Transposition gives the same separation for left extensions.

The inverse uses a constant number of scalar matrix entries, one exact square root, $O(s+|V|)$ arithmetic operations and $O(s+|V|)$-bit integers. It produces an $s$-bit ordered word. For a nonempty suffix supplied as a sparse base slice, it reads both calibrated base observations, infers the seam and regenerates the entire base slice for comparison. The scalar inverse also handles the empty suffix when its length is supplied. Regeneration costs $O(n^3)$ coefficient operations and $O(n^2)$ slots. The counted checks concern the supplied base slice and continuation scalar. A raw acquisition must also establish that the additional experiment represents the desired oriented continuation.

For the original 12-pair collision the four ordered words give four different continuation scalars with $V=X$, namely 603,458,384, 1,134,944,528, 620,017,808 and 1,106,410,064. The inverse recovered every binary word through 15 suffix letters and selected words through 4,096. Two independently shuffled pairs of raw acquisitions, each with a 16-site base and a 24-site extension, recovered opposite orientations and passed independent physical count checks. Larger checks start from supplied scalars or coefficient tables.

Both budgeted routes received the same base table and continuation observation. The baseline uses the cheaper single diagonal, orients its candidates with the continuation and only regenerates surviving candidates. On the 36-pair palindrome and negative seam the quadratic inverse plus checking cost 15,804,397 steps and the baseline cost 45,111,024. Including generation of both tables and reading the extra scalar gives totals of **48,570,199** and **77,876,826**. On the 12-pair collision the diagonal baseline was cheaper by 3,689 steps. Materializing and checking the observations dominates these costs. [Decoder](../experiments/cnf_cubic_pair_mark_decoder.py) · [Physical and scalar benchmarks](../experiments/measure_cnf_cubic_pair_continuation.py) · [Results and controls](../experiments/results/cnf-cubic-pair-continuation/build.json)

The open question is whether fibers can grow without bound as both circumference and switch count increase. The switch bound and the obstruction to independent replacements restrict where to search. These results concern reconstruction within the signed-cycle representation.

The [run-length follow-up](cubic-pair-run-inventory.md) reduces this question to primitive run orders, tests correlated changes at both one and three interleaving levels, and recovers a high-switch family from one signed diagonal.

To reproduce the three archives from the repository root, run the commands below. The exhaustive census uses NumPy. Both inverse measurements use the Python standard library.

    python3 -m experiments.cnf_cubic_pair_profile_census /tmp/pair-census.json 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 20 21 22 24 25 26 27 28 30 32
    python3 -m experiments.measure_cnf_cubic_pair_fibers /tmp/pair-fibers.json 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 24 30 32 36 42 48 60 70 84 96 105 120 140 168 210
    python3 -m experiments.measure_cnf_cubic_pair_continuation /tmp/pair-continuation.json
    python3 -m unittest solver.test_cnf_cubic_pair_mark_decoder
