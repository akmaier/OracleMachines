# What a depth-one marked profile identifies

**Two different reverse-complement orbits can have exactly the same complete signed profile.** The first such collision occurs with 11 free macroletters. It persists at arbitrarily large sizes. At every odd prime number of macroletters including the mark, however, reversal with complementation accounts for every ambiguity. One additional integer query on the unmarked suffix suffices to recover the orbit at **every** length.

Use the depth-one construction $X=AB$, $Y=BA$, $M=BB$. Change the first letter of an initial $AB$ and append $s$ free pairs. Write $n=s+1$ for the number of pairs including the mark, so the signed cycle has $8n$ sites. Binary digits 0 and 1 designate $X$ and $Y$ respectively. Read words from the mark. The observation here is the closed signed profile before contraction to a physical model count. The [depth-two construction](cubic-marked-decoding.md) with its different mark identifies each individual ordered suffix. [Depth-one recognizer](../experiments/cnf_cubic_pair_mark_decoder.py) · [Measurements and exact certificates](../experiments/results/cnf-cubic-pair-mark-decoder/build.json)

## The first collision and its infinite extension

At $n=12$ take these two suffixes

```text
01001110000
01111011100
```

Neither equals the other’s reverse complement. Even the expanded marked microtile words belong to different classes under cyclic rotation, reflection and global letter exchange. Their formal trace polynomials in the common microletter trace $p$, determinant $d$ and mixed trace $q$ agree coefficient by coefficient. The archive gives all 28 nonzero coefficients indexed by $(i,j)$ for the monomials $p^{24-2i-2j}d^iq^j$. The certificate uses the integer Cayley–Hamilton multiplication on $I,A,B,AB$, beginning with $I$, multiplying each literal microletter, then taking the trace. Direct site transfer independently matched **all 19,555 nonzero physical entries on each seam** for the two words, including 578 entries in the zero-cross-edge slice. All physical specializations of the formal trace therefore coincide.

Reverse complementation always preserves the marked trace. Reversing the expanded microletters takes $AB$ to $BA$ and fixes the cyclic mark $BB$. Traces of words in two $2\times2$ matrices are invariant under reversal. For a generic pair one can diagonalize the first matrix and use diagonal similarity to make the off-diagonal entries of the second equal over an algebraic extension. Both matrices are then symmetric. Polynomial identity extends the equality to every pair.

There are 1,024 reverse-complement orbits and **1,020** complete profiles on the 2,048 words at $n=12$. Exactly four profiles each merge two orbits. The driver groups by the necessary diagonal below, computes a further scalar for groups that still contain multiple orbits, and compares every formal coefficient for every remaining pair. This also establishes minimality by exhaustive checks at smaller composite sizes and the prime theorem below. At $n=18$ there are ten full collision classes beyond reverse complementation. [Reproduction driver](../experiments/measure_cnf_cubic_pair_mark_decoder.py)

For every positive odd multiplier $m=2h+1$, substitute $(AB)^hA$ for microletter $A$ and $(BA)^hB$ for $B$. The new letters still have equal trace by exchange symmetry and equal determinant by length. Any formal trace identity survives this substitution. Each clean macroletter becomes $m$ copies of itself. The damaged mark becomes $Y^h BB X^h$. Rotate to start at $BB$. The new suffix is $X^h$ followed by $m$ copies of each original digit and then $Y^h$. This map is injective and commutes with reverse complementation. Thus the counterexample gives at least four distinct ordered preimages of one complete profile at every $n=12m$ for odd $m$. Exact re-expansion checked $m=1,3,5,9$.

## One diagonal gives a cyclic correlation and an oriented difference

Let $F(a,d,q)$ denote the marked formal trace, with $a=p^2$. At zero selected cross edges the physical variables satisfy $p=1-x^2-y^2$, $d=(xy)^2$ and $q-a+2d=-4\epsilon xy$ for seam sign $\epsilon$. For $k=0,\ldots,2n-2$ take just the coefficients $b_k=[x^{2k+1}y^{4n-3-2k}]$. This gives $2n-1$ integers. The sign follows from $\sum b_k=-4\epsilon(n^2-1)$ for $n\ge2$.

Put an upper letter at position $j$ when the $j$th bit is 0, and a lower letter there when it is 1. Position 0 is the mark and belongs to neither set. For $1\le h<n$, let $T_{h-1}$ count lower letters followed cyclically by an upper letter at distance $h$. Set $v_j=1$ for upper and $-1$ for lower, with $v_0=0$. Define $Z_j=(v_j-v_{-j})/2$, using indices modulo $n$. Write $H_{j-1}=1+Z_j$ for $1\le j<n$, and write $H,T$ for the polynomials with the indicated coefficients.

With indeterminate $r$ and $u=r^2$, the diagonal satisfies the identity

$$
n\sum_{j=0}^{n-1}u^j-1+\frac{1}{4\epsilon}\sum_k b_k r^k
=(r-1)^2 T(u)+r(r-1)H(u).
$$

Evaluation at $r=1$ gives the seam formula. Split the left side into $E(u)+rO(u)$. Then $T=(E+uO)/(1-u)$ and $H=-O-2T$. Prefix sums perform this division in linear time.

To verify the identity, let $G(a,d,\Delta)=F(a,d,a-2d+\Delta)$. On the odd diagonal of degree $4n-2$, only the term linear in $\Delta$ contributes. By homogeneity, each power of $\Delta$ decreases the top physical degree by two, and terms independent of $\Delta$ have even exponents in both shores. Divide that diagonal by $xy$ and evaluate $x^2=r,y^2=1$. The result gives $G_\Delta((r+1)^2,r,0)=-\sum b_k r^k/(4\epsilon)$. At $\Delta=0$, the trace equals that of a single repeated microletter. Its eigenvalues at this specialization are $r$ and 1. Differentiating the ordinary power trace at fixed determinant gives $G_a=n(u^n-1)/(u-1)$. Consequently $F_a=G_a-G_\Delta$ at this point.

For an independent calculation of the same derivative, realize the clean macroletters as

$$
X=\begin{pmatrix}u&t\\0&1\end{pmatrix},\qquad Y=X^T,\qquad
M_r=\begin{pmatrix}u&t r/(r-1)\\t r/(r-1)&1+t^2/(r-1)^2\end{pmatrix}.
$$

The microseeds are $d=r$, $q=u+1$, $p^2=(r+1)^2+t^2/(r-1)^2$. Indeed take $B=(M_r+rI)/p$ and $A=XB^{-1}$. Direct multiplication gives $B^2=M_r$, $BA=Y$, and both microletters have trace $p$ and determinant $r$. Write $W$ for the product of the $s$ clean macroletters. In the coefficient of $t^2$ in $\operatorname{tr}(M_r W)$ the marked off-diagonal contributes $rH/(r-1)$. A single transition in $W$ records an upper letter from the left or a lower letter from the right, giving exactly the coefficients of $H$. Two transitions contribute $T$. A lower-then-upper pair at linear distance $h$ gives the power $u^{h-1}$. An upper-then-lower pair at distance $h$ gives $u^{n-h-1}$, wrapping around the mark. The lower diagonal of the mark contributes $1/(r-1)^2$. Equating with $F_a/(r-1)^2$ gives the displayed identity in the polynomial ring.

## Exact ambiguity of the diagonal

In $R=\mathbb Q[u]/(u^n-1)$ encode $v$ by its coefficients and reverse indices by $v^*(u)=v(u^{-1})$. The autocorrelation $C=vv^*$ has $C_0=n-1$ and $C_h=n-2-2(T_{h-1}+T_{n-h-1})$ for $h\ne0$. Let $S=(v+v^*)/2$. The diagonal determines $Z$ and $S^2=C+Z^2$. Conversely $T_{h-1}-T_{n-h-1}=-Z_h$, since the cycle omits exactly the marked position. The sum and difference recover the oriented counts. Thus $(Z,S^2)$ carries exactly the diagonal’s information at fixed size and sign.

Each cyclotomic factor $\Phi_d$ for $d\mid n$ gives a field where a prescribed square has at most two roots. It suffices to choose signs on the **nontrivial** factors. Two candidate vectors agreeing on those factors differ by a constant multiple of $1+u+\cdots+u^{n-1}$, and $S_0=0$ fixes that constant. If $\tau(n)$ is the number of positive divisors, at most $2^{\tau(n)-1}$ ordered words fit the diagonal. For odd prime $n$ only $S$ and $-S$ are possible. They give exactly $v$ and $-v^*$, the reverse-complement pair. Every odd prime size therefore has exactly $(2^{n-1}+2^{(n-1)/2})/2$ complete profiles. One inverse handles this exponential number of outputs.

The diagonal bound is sharp for every $n=5^k$. For each $j=0,\ldots,k-1$ define a symmetric vector $f_j$ supported at positions divisible by $5^j$ and not by $5^{j+1}$. After division by $5^j$, put $+1$ on residues $\pm1$ and $-1$ on residues $\pm2$ modulo five. These vectors have disjoint position support. Each has Fourier support only at roots of order $5^{j+1}$ because it has period $5^{j+1}$ and sums to zero over the five lifts of every residue modulo $5^j$. Thus $f_j f_l=0$ in the cyclic convolution ring when $j\ne l$. Every sum $v=\sum_j \eta_j f_j$, with $\eta_j=\pm1$, has $Z=0$ and the same square. This gives exactly $2^k$ ordered words, or $2^{k-1}$ orbits, for one diagonal. At $n=25,125,625$ one further checked scalar separated all 2, 4 and 8 orbits respectively. The 12-pair full collision shows why that extra probe cannot establish uniqueness in general.

## Recovery, checking and cost

The implemented inverse reads the diagonal, recovers the seam, and checks divisibility, reflection and boundary conditions. On odd prime powers $n=p^k$ it lists all compatible words in polynomial time. For each divisor $d=p^j$, write $e=d-d/p$. Folding $S$ at period $d$ and subtracting the last block of $d/p$ coefficients gives its representative modulo $\Phi_d$. Each coefficient has absolute value at most $B=2n/d$.

To find one sign of this bounded integral square root, use $\pi=u-1$ in $\mathbb Z[u]/\Phi_d$. Evaluation at 1 modulo $p$ is the residue map. When $p\mid f(1)$, division by $\pi$ is exact. First subtract $(f(1)/p)\Phi_d$ before ordinary polynomial division by $u-1$. The ideal $(p)$ equals $(\pi^e)$. Indeed $p=\Phi_d(1)$ is a product of the $e$ conjugates of $1-u$, and $(1-u^a)/(1-u)$ is a unit whenever $a$ is prime to $d$, by the inverse geometric sum for $a^{-1}$ modulo $d$.

Strip the even valuation $2r$ from the square. For the remaining unit choose one root $c$ of its nonzero residue in $\mathbb F_p$. If a partial root $g$ is correct modulo $\pi^l$, the residue of $(f-g^2)/\pi^l$ divided by $2c$ gives the next digit. Since $p$ is odd, this digit is unique. Lift through $e b-r$ digits where $p^b>2B$, and restore $\pi^r$. Centering the coefficients modulo $p^b$ recovers their unique bounded integer values. The code checks the square exactly and handles the zero component separately.

To combine the factors, start with both possible total masses and lift folds from $m$ to $pm$. In each residue class the component gives $p-1$ differences from the last entry, while the parent gives the sum. One division by $p$ recovers the last entry and then all others. Discard nonintegral folds and apply the sign, anchor and binary constraints. There are at most $2^{k+1}$ sign branches including the total mass. Distinct signs on nonzero factors account for the outputs and the same arithmetic rule processes each level.

The arithmetic bound is $O(n^2\log n+n2^k)$ on an odd prime power. Each component of degree $e$ takes at most $O(e\log n)$ digit or division steps, each linear in $e$, plus a quadratic square check. Stored folds take $O(n2^k)$ integer slots. Working integers have polynomial bit length. Each exact division or lift increases it by at most $O(\log n)$ per step, starting with polynomial-size coefficients. Elsewhere the implementation enumerates the independent signs on symmetric position pairs, fixing one sign by reverse complementation. With $m$ undetermined pairs or singleton positions this visits at most $2^{\max(m-1,0)}$ trials, ending a trial at its first bad lag. A supplied work limit applies to the whole calculation. On all sizes a skew leaving at most one sign uses the direct route.

To recognize a complete supplied slice, the decoder tests each candidate orbit and compares all coefficients. When several survive the first diagonal, it first evaluates the layer of degree $4n-4$ at $(x,y)=(2,3)$ modulo $2^{61}-1$. Count adjacent unselected pairs in a cyclic independent set. Their number is $8n-2j$ for $j$ selected sites, so keeping degrees zero through eight in the ordinary two-state transfer computes this probe in $O(n)$ fixed-width operations. A modular mismatch excludes a candidate. Exact regeneration for each survivor takes $O(n^3)$ coefficient operations and $O(n^2)$ slots. For untrusted full three-variable data, verification of all supplied positive-cross-edge entries would be a further step.

## A sufficient additional measurement at every length

Suppose an independent query gives $c=\operatorname{tr}W$ on the unmarked suffix at $u=4,t=3$. Take the two marked measurements at $(p^2,d,q)=(18,2,5),(2,-2,5)$. If $W=\left(\begin{smallmatrix}a&b\\g&e\end{smallmatrix}\right)$, they are

$$
m_+=4a+6(b+g)+10e,\qquad m_-=4a+2(b+g)+2e.
$$

Now $e=(m_+-3m_-+8c)/12$, $a=c-e$, $b+g=(m_--4a-2e)/2$ and $bg=ae-4^s$. The roots of one integer quadratic recover the off-diagonal entries up to transpose. The two positive generators send a positive column to a top-to-bottom ratio above three or below $4/3$. Strip the first letter repeatedly to obtain the word up to reverse complementation. The marks and trace are positive integers of $O(s)$ bits. The two marked measurements can be evaluated from the supplied signed slice by the [existing homogeneous evaluator](cubic-marked-decoding.md) modulo $5^{2s+3}$, which exceeds their bound $26\cdot7^s$. The ordinary suffix trace is extra information. For the 11-letter collision the common marked measurements are 150,599,504 and 81,903,264. The suffix traces are **14,172,380** and **14,444,540**. The driver also evaluates each extra integer from a separately generated unmarked physical slice and charges that query separately. This proves that zero extra queries can fail and this one specified extra query always suffices for orbit identification.

## Measured boundaries

* The bounded comparison starts both inverses with the same signed diagonal and requires every compatible orbit. At 81 pairs the cyclotomic inverse completed a palindromic suffix in about 121,000 operations. Enumeration with shared skew and early rejection exhausted the 300,000-operation allowance. On a reverse-complement-fixed word both use the same direct route.
* On the two-orbit 25-pair example the extra-layer filter brings full slice verification from roughly 10.49 million to 5.32 million operations. On both seams the inverse checked full signed slices through 392 sites. The diagonal-only experiments reached 1,021 pairs and included mixed words, palindromes and reverse-complement-fixed words. The separate-query inverse recovered up to 4,096 letters from its three integers.
* Two 24-site acquisitions supplied 6,072 shuffled raw parity products in 17,915 variables, with renamed points and scrambled bases. One also transposed the grid and inverted its background. The recovered slices respectively identified a two-word orbit and a fixed word. An independent physical walk verified both model counts. The archive records acquisition, compilation, inversion, physical checking and process peak memory separately. These raw trials have three pairs. The larger tests start from a signed table or its diagonal.

The remaining question is whether the number of **complete-profile** orbits in one fiber can grow without bound. Inflation proves recurring collisions and the $5^k$ construction proves growing ambiguity for one diagonal. Determining the worst-case multiplicity of the complete profile requires an additional argument. [Focused regression checks](../solver/test_cnf_cubic_pair_mark_decoder.py)

The [follow-up on switch counts and continuations](cubic-pair-profile-fibers.md) bounds ambiguity independently of circumference for each fixed switch count, extends the complete census through 32 pairs, and recovers the ordered suffix with one additional marked observation.

Reproduce the archive and checks from the repository root with

```sh
python3 -m experiments.measure_cnf_cubic_pair_mark_decoder /tmp/pair-mark-decoder.json
python3 -m unittest solver.test_cnf_cubic_pair_mark_decoder
```
