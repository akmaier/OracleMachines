# Recovering an ordered tile word from one signed profile slice

A fixed leading change identifies all following macroletters in the family studied in [one changed cyclic tile](cubic-tile-edits.md). For every substitution depth $k\ge 2$ and every suffix length $s$, the $2^s$ ordered suffixes give **exactly $2^s$ different closed signed profiles**. The coefficients with zero selected cross edges already distinguish them. One uniform polynomial-time inverse recovers the word and checks that every supplied coefficient belongs to it. An exact interface that distinguishes these outputs therefore needs at least $s$ bits in the worst case, even though the inverse uses the same rules at every length.

Here $\sigma(A)=AB$ and $\sigma(B)=BA$. Start with $\sigma^k(A)\sigma^k(w)$ and change the very first $A$ to $B$. The inverse returns the suffix in this anchored convention. The two letters denote complementary balanced four-site patterns on the signed cycle. Absolute vertex names and the observer’s choice of cyclic origin are immaterial. The measured object is a signed table. Whether a single final model count can identify the suffix remains open. [Implementation](../experiments/cnf_cubic_marked_decoder.py) · [Measurements](../experiments/results/cnf-cubic-marked-decoder/build.json)

## Why the second matrix is impossible

Write $p,d,q$ for the common microletter trace, common determinant and mixed trace. At depth two the clean matrices are $X=ABBA$ and $Y=BAAB$, and the damaged prefix is $M=BBBA$. Write $P,D,Q$ for the corresponding clean macroseeds. Cayley–Hamilton expands every suffix $W$ on $I,X,Y,XY$ with coefficients determined by the macroseeds. The trace against $M$ satisfies the homogeneous identity

$$
\operatorname{tr}(MXY)-P\operatorname{tr}(MX)-P\operatorname{tr}(MY)
 +(P^2-D)\operatorname{tr}M=0.
$$

This can be checked in the formal polynomial ring before choosing any matrices. The archived driver expands the four traces, multiplies by $P$ or $P^2$, substitutes $D=d^4$, and checks every coefficient of the difference. At $D=1$ the null direction is the matrix $K=XY-P(X+Y)+(P^2-1)I=X^{-1}Y^{-1}-I$.

Choose $P=17/4$, $D=1$, $Q=3$. For $(d,q)=(1,2/3),(1,-2/3),(i,2/5)$ with $i^2=-1$, set $p^2=(P-2d^2)/(q-2d)$. All three choices give the same macroseeds because $P=p^2(q-2d)+2d^2$ and $Q=q^2(P-2d^2)+2d^4$. At each choice evaluate $\operatorname{tr}(M)$, $\operatorname{tr}(MX)$, $\operatorname{tr}(MY)$ and $\operatorname{tr}(MXY)$. Reducing modulo 97 with $i=22$ gives

$$
\begin{pmatrix}10&59&78&60\\92&83&44&37\\46&17&90&70\end{pmatrix}.
$$

The first three columns have determinant 29 modulo 97. All denominators are units there. Thus the rows are independent in characteristic zero and the three measurements determine the suffix coefficient vector up to the single null direction above.

Use this realization of the macroseeds

$$
X=\begin{pmatrix}4&4\\0&1/4\end{pmatrix},\qquad
Y=\begin{pmatrix}1/4&0\\1/4&4\end{pmatrix},\qquad
K=\begin{pmatrix}1&-1\\-1&0\end{pmatrix}.
$$

If $W=\left(\begin{smallmatrix}a&b\\c&e\end{smallmatrix}\right)$ is a suffix, every rival has form $W+tK$ and determinant one. Expanding that determinant gives two roots, $t=0$ and $t=b+c+e$. The latter gives

$$
W^*=\begin{pmatrix}a+b+c+e&-c-e\\-b-e&e\end{pmatrix}.
$$

Every product of the displayed generators has nonnegative entries and $e>0$, including the empty product. The second root therefore cannot be a suffix. More generally the other root in any invertible kernel direction is $W^*=-K\,\mathrm{adj}(W)\,K/\det K$, obtained by applying Cayley–Hamilton to $K^{-1}W$.

The letters themselves are recoverable. Acting on a positive column, $X$ sends its top-to-bottom ratio above one and $Y$ sends it below one. Apply $W$ to $(1,1)^T$, read the first letter, remove it, and repeat to the identity. At higher depth the damaged prefix still begins with $M$ and every following block is an $X$ or $Y$. Restore the first clean block, then collapse aligned $AB$ and $BA$ pairs to recover each compatible root. At fixed depth the expansion is injective. Across depths several explanations can describe the same word.

## Why the zero-cross-edge slice is sufficient

Let $x,y$ count selected points on the two shores, $z$ count selected cross edges, $N$ be the number of microtiles and $\epsilon\in\{-1,1\}$ be the seam sign. With $t=xy$ and $z=0$, the explicit four-site transfer gives

$$
p=1-x^2-y^2,\qquad d=t^2,\qquad \Delta=q-p^2+2d=-4\epsilon t.
$$

In fact for **any equal-length tile words at a fixed seam**, equality of this slice is equivalent to equality of their formal traces. Change variables from $q$ to $\Delta$. By homogeneity, each monomial $p^{N-2i-2j}d^i\Delta^j$ maps to a nonzero constant times $p^{N-2i-2j}t^{2i+j}$. Those exponent pairs determine $i,j$ uniquely. Also $p,t$ are algebraically independent, since $x^2,y^2$ are algebraic over them as roots of $T^2-(1-p)T+t^2$. Distinct terms remain linearly independent. This preserves genuine collisions too. For example, the inequivalent unmarked words 000100011011 and 000100111001 have equal formal traces and equal slices on both seams. [Unmarked collision and separating continuation](cubic-tile-words.md)

The slice on the $x$ axis is $(1-x^2)^N$, so its degree gives $N$. The coefficient of $xy$ is $-4\epsilon r$, where $2r$ is the number of changes around the cyclic microtile word. To see this, set $d=0$ to first order in $xy$. The rank-one letters satisfy $A^2=pA$, $B^2=pB$. A mixed cycle then has trace $p^{N-2r}q^r$, since $AB$ has trace $q$ and determinant zero. Substituting $q=p^2-4\epsilon xy$ to first order gives the claimed coefficient. The damaged prefix contains both letters, so the sign can be read from this coefficient.

## Constructive inverse and costs

The algorithm evaluates the slice at the three macroseed lifts without interpolation. For one lift write $a=p^2$, $\delta=q-a+2d$, $\lambda=16d/\delta^2$, $t=-4\epsilon d/\delta$ and $\rho=\lambda a$. Use an auxiliary $u$ satisfying $u^2=\rho$, with $x^2+y^2=1-u$ and $xy=t$. These choices give physical seeds $p=u$, $d_{\rm phys}=\lambda d$, $q_{\rm phys}=\lambda q$. For $i>j$, paired symmetric monomials evaluate to $t^j H_{(i-j)/2}$ where $H_0=2$, $H_1=1-u$ and $H_r=(1-u)H_{r-1}-t^2H_{r-2}$. Diagonal monomials give $t^j$. A valid trace is even in $u$ at the lengths used here. Take the constant part of the sum and divide by $\lambda^{N/2}$.

At depth two write $s=N/4-1$. The row sums of $4X,4Y$ are at most 32, so every entry of $4^s W$ is an integer in $[0,32^s]$. Start at modulus 97 and square it until $m>2\cdot32^s$, lifting the square root of $-1$ by Newton’s formula each time. The same three probes work for every length. The first three calibration columns give a representative with zero $XY$ coordinate by Cramer’s rule. After multiplying by $4^s$, read the three integer invariants $E=e$, $U=a+b$, $V=a+c$ of the scaled matrix. They kill the null direction, and the modulus exceeds even the column-sum bound $2\cdot32^s$. The desired $a$ is the smaller root of

$$
a^2-(E+U+V)a+UV+16^s=0.
$$

An exact integer square root recovers it. The generator test then peels precisely $s$ letters with shifts, comparisons and subtraction. Three modular residues from an untrusted source yield a candidate. The public slice recognizer regenerates the signed table at $z=0$ and checks every coefficient, rejecting even alterations by a multiple of the modulus. To certify additional coefficients at $z>0$ one must also check them.

* Acquisition from a supplied sparse slice with $L$ entries scans and validates $L$ coefficients. The three evaluations use $O(L+N)$ arithmetic operations and $O(N)$ auxiliary residues. The precision grows to $O(N)$ bits after $O(\log(N+1))$ squarings. Modular inversions, the integer square root and all other arithmetic have polynomial bit cost. Peeling uses $O(s)$ integer operations and returns $s$ letters.
* Exact checking by direct signed transfer processes $4N$ sites with four tables of at most $O(N^2)$ coefficients each. It takes $O(N^3)$ coefficient operations. Coefficients have $O(N)$ bits because there are at most $2^{4N}$ subsets. Recovering a slice from an already expanded three-variable profile additionally scans the supplied table. Raw mask acquisition, physical compilation and final model-count checking are separately timed in the archive.
* Under a common 4,096-operation allowance after acquiring the three values and calibrating, the inverse took 204 operations at eight free letters and 496 at 32. Lexicographic prefix enumeration, which shares every prefix and receives its fourth calibration column free, exhausted the allowance on the last word at both lengths. At two letters enumeration took 108 operations and the inverse took 128. These are counts under the driver’s arithmetic model. Multiprecision operations have size-dependent costs. Exact slice checking is common to either way of finding a candidate.

## Checks and the remaining boundary

At each of the integer points $(2,3,2)$ and $(3,2,3)$, all **262,144** suffixes of length 18 had distinct residues at depths two and three, hence distinct integer traces. Depth one produced exactly the **131,328** orbits of reverse complementation at each point. The proof at depths two and above uses three algebraic evaluations. Extending a single integer-point observation to all lengths is an open question.

An independent four-coordinate algebra recurrence supplied the three probe values for every length-18 word. The inverse reconstructed all 262,144 words in order using a 106-bit modulus. It also recovered mixed and repeated words of up to 2,048 free macroletters. These longest runs used a 13,517-bit modulus and 24,700 inversion steps after calibration. Full signed slices were independently generated and checked through 512 sites on both seams. At that size the slice had 16,386 entries with coefficients up to 201 bits. The entire recognition and checking run took 89,153,573 steps on each seam, including 88,735,374 for exact regeneration. The largest individual transfer table held 32,897 entries.

Three raw fixtures supplied only shuffled parity products and targets to the acquisition code. They used renamed points, scrambled physical axes and new block bases. Two 16-site cases tested opposite seams. The transposed 32-site case also inverted the sign background. Its 14,880 blocks in 44,111 variables yielded 791 physical profile entries. From the 66 zero-cross-edge coefficients the decoder recovered the negative seam and suffix $B$. The same observation has a one-letter clean root at depth three. Indexing the raw blocks and recovering the chart took 417.35 seconds in this run, with a process peak of 816 MB. Once the slice was available, its exact inversion and verification took 1.24 milliseconds and 23,780 metered steps. An independent physical walk checked the model count in all three fixtures. Raw acquisition still dominates this example.

The adjacent open classification concerns **depth one**. Its mark is $BB$. Reversal exchanges the two macroletters while preserving the marked trace, so a word and its reverse complement coincide. Determine whether these are all possible identifications for every length. An affirmative result would give an exact partition and a route to recovering the orbit. An inequivalent colliding pair with matching formal coefficients would refute it. [Reproduction driver](../experiments/measure_cnf_cubic_marked_decoder.py) · [Regression tests](../solver/test_cnf_cubic_marked_decoder.py)

From the repository root, reproduce the measurement archive and run the focused checks with

```sh
python3 -m experiments.measure_cnf_cubic_marked_decoder /tmp/marked-decoder.json
python3 -m unittest solver.test_cnf_cubic_marked_decoder
```
