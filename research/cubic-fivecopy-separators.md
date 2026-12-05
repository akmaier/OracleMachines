# Which five-copy layouts need a quartic measurement?

**All sixteen four-bit separators admit a uniform inverse at every parent size.** Given a child's signed band and one exact fourth-order scalar at $r=2$, the decoder recognizes five copies, recovers the parent and determines the separator up to simultaneous reverse complementation. Ten of the sixteen orders need only the band for identification. The other six can each put distinct layouts on the same band. A single scalar then resolves the ambiguity.

| Separator in the supplied orientation | What the band determines | Additional information for identification |
|---|---|---|
| Zero, one, three or four ones (10 orders) | Entire child orbit | None |
| $0011,0101,1010,1100$ | Exact separator and the parent band | Child quartic recovers the unordered parent codes |
| $0110,1001$ | The two separator choices and the parent band | Child quartic recovers the parent oriented to $0110$ |

The input contains the child alone. The parent, its band, separator, orientation and nesting depth can all be withheld. An exact-scalar request checks the supplied integer in every class. A complete-slice request can proceed straight to full coefficient verification when the band already determines a unique child. These are inverse results for the marked SAT-cycle representation. Recognition, counting and model checking of arbitrary CNF retain their own costs. [Earlier palindromic inverse](cubic-fivefold-quartic-inverse.md) · [Band, scalar, signed-site and full-slice entry points](../experiments/cnf_cubic_pair_mark_decoder.py)

## How the band forces the copies

Let the child circumference be $5m$. Its word contains five copies of the $m-1$ unmarked parent bits. The four intervening bits occupy positions $m,2m,3m,4m$. The band gives the mirrored differences $s'_i=w'_{-i}-w'_i$ and the counts $T'_i$ of lower bits followed at lag $i$ by upper bits, with the mark excluded. Start with $s'_m,s'_{2m}$. Each nonzero difference fixes the two actual bits in its mirrored pair. If both differences are nonzero, they fix the separator exactly. If just one is nonzero, the two completions of the remaining equal pair are reverse complements. Choose its zero completion.

If both differences vanish, the four possibilities are $0000,1111,0110,1001$. When $T'_m=0$, a balanced completion would itself contribute one crossing, leaving the two constant completions. When the measured crossings at all four multiples equal one, the balanced case is forced by the mark-coset variance and total sign sum. This last distinction matters because a constant completion and a mixed nonmark coset would otherwise be a competitor. [Proof for the balanced palindromes](cubic-pair-transition-rows.md#recovering-the-five-copies-without-a-layout-promise)

For each of the other fourteen separators the normalized coarse bits fix their own contribution at lag $m$, including when the reversed orientation gives the same count. Check that the entire observed $T'_m$ is accounted for. A nonconstant nonmark coset, read cyclically in steps of $m$, necessarily contributes at least one further lower-to-upper crossing. Thus every such coset is constant in **every** realization of this band. The implementation also checks the other three coarse crossings and periodicity of the off-coset measurements. At $m=1$ the ten four-bit reverse-complement orbits are directly distinguishable by their bands.

Let $l$ be the number of lower bits in the normalized separator and let $w_j,T_j,s_j$ belong to the parent. For $1\le j<m$ and any $i\equiv j\pmod m$,
$$
T'_i=5T_j+l(1-w_j)+(4-l)w_{-j}
     =5T_j+l+(4-2l)w_j+(4-l)s_j .
$$
The first term counts transitions confined to copies. A lower separator can start a crossing to $1-w_j$, while an upper separator can end a crossing from $w_{-j}$. With $l=0$ or $1$, the two possible residues modulo five differ. Each observation determines one parent bit and one parent count. Regenerating the parent band checks the whole reconstruction. With $l=2$, the parent bit disappears from this equation, giving just the parent band. Every compatible parent realizes that same child band for the prescribed separator.

For example, the two 12-pair parents $01001110000$ and $01111011100$ already share their entire marked profile. They give distinct children on the same band for each of the six balanced separators. The known odd inflations of this pair make the band-only obstruction recur at unbounded sizes. [Primitive collision and its inflation](cubic-pair-mark-decoding.md)

## Recovering repetitions when the copy count is hidden

The band-only rule extends to an unbounded number of copies. Suppose the child has $n=qm$ pairs, with $q,m\ge2$. The $q-1$ separator bits lie at the nonzero multiples of $m$. Pair indices $k$ and $q-k$. Suppose the observed differences fix the bits in every such pair except one class. For odd $q$, that class is an equal pair. For even $q$, it is the single middle bit. Reverse complementation exchanges its two completions while preserving every forced bit, so choose the all-zero completion there.

At lag $m$, the bits at multiples of $m$ alone account for the measured crossings of a repeated child. The other residue classes therefore contribute zero. Each such class is a cycle of $q$ binary sites, and a cycle with both bits contributes at least one crossing. This forces each class to repeat for any competing child, including when $q$ is composite. If the normalized separator has $l$ lower bits and $u=q-1-l$ upper bits, the off-class formula becomes
$$
T'_j=qT_j+l+(u-l)w_j+u s_j,\qquad 1\le j<m .
$$
The difference $u-l$ is two for odd $q$ and one for even $q$. Its two possible contributions are distinct modulo $q$, including $q=2$. This gives the entire oriented parent bit by bit. The recognizer checks the crossings on the multiples of $m$, periodicity elsewhere and the regenerated parent band.

With $q$ hidden, try the divisors $2\le q\le n/2$. Any successful candidate proves uniqueness of the **child orbit** among all realizations of the band. The same word can have more than one repetition description. A direct scan takes $O(n+n\tau(n))$ integer operations, where $\tau(n)$ is the number of divisors, with $O(n)$ integer slots and masks of at most $O(n)$ bits. Thus both recognition and recovery take polynomial bit time in the observed circumference. [Band-only recognizer](../experiments/cnf_cubic_pair_mark_decoder.py)

An independent enumeration grouped all 191,400 labeled child words of composite circumference through 18 by signed band. Across the 95,207 bands, the recognizer issued 729 certificates. Every certified band contained exactly the returned orbit.

In the seeded trials the decoder recovered all 13 child layouts with the copy count and parent withheld. At 257 copies of a 12-pair parent, acquisition took 61,680 steps and recovery took 118,202. At seven copies of a 1,024-pair parent the costs were 143,360 and 301,176. The general band inverse finished within the same recovery budget in one trial, at five copies. [Matched budgets and all copy counts](../experiments/results/cnf-cubic-fivecopy-separators/build.json)

## Reading the unordered parent codes

The four newly solved balanced separators equal their own reverse complements. Transposing the parent leaves the separator fixed and gives the same child orbit. Hence it suffices to determine the unordered pair of parent codes $f,g$. Set $D=4^m$, $x=D/4$, $c=D+1$ and $z=\tau^2$. The previous inverse reads the following quantities from the reconstructed parent band.
$$
s=f+g,\quad t_1=[z]\operatorname{tr}(MF),\quad r=t_1-2s-1,\quad
y_0=(xr)\bmod(D-1),\quad fg=y_0+(D-1)h,\quad 0\le h<D/16 .
$$
Here $F$ is the product of parent matrices and $f,g$ are its linear off-diagonal entries. The radix-four digits of $f$ encode the parent word and those of $g$ encode its reverse complement. If $d_2$ is the lower diagonal coefficient of $z$ in $F$, the determinant identity is $4fg=r+(D-1)d_2$. Incrementing the carry $h$ increments $d_2$ by four. [Code definitions and determinant bound](cubic-fivefold-quartic-inverse.md#reading-the-unknown-word-as-an-integer)

Use $U,V,M$ for the upper, lower and marked matrices of the preceding proof. Write $A=UF$, $B=VF$, $Z=MF$, with traces $p,q,t$, and put $E=pq$, $v=E-x(8-9z)$ and $\ell=8-2z$. The traces all have constant term $c$, and $v=\operatorname{tr}(AB)$. The quadratic coefficients of the clean traces are $p_1=r+3g$ and $q_1=r+3f$. The new ingredient is the oriented three-block trace. For $\Delta=\operatorname{tr}(ZAB)-\operatorname{tr}(ZBA)$,
$$
\Delta=3xz\left[(1-D)+(2d_2-r-4s-3)z\right]+O(z^3).
$$
Indeed $FUF=pF-x\operatorname{adj}U$ and $FVF=qF-x\operatorname{adj}V$. Subtraction reduces $\Delta$ to $x\operatorname{tr}((\ell(V-U)-M(\operatorname{adj}U\,V-\operatorname{adj}V\,U))F)$. The matrix in parentheses is $3z\left(\begin{smallmatrix}-4&-4\tau\\-4\tau&1-3z\end{smallmatrix}\right)$. Its trace against $F$ gives the displayed coefficients.

Let $\epsilon=+1$ for a separator starting with zero and $-1$ otherwise. Twice the three-block trace in its selected order is $K=t(E+v)-x\ell(p+q)+\epsilon\Delta$. Cayley–Hamilton gives the following expressions for twice the observed quartic $J$.

| Order | $2J$ is the coefficient of $z^2$ in |
|---|---|
| Alternating ($0101,1010$) | $vK-2D^2t$ |
| Grouped ($0011,1100$) | $EK-2Dt(p^2+q^2)+2Dx\ell(p+q)+2D^2t$ |

The first row squares $AB$ or $BA$. The second expands $A^2B^2$ or $B^2A^2$, using the common determinant $D$. Define $C$ by evaluating the applicable row at $h=0$ and $p_2=q_2=t_2=0$, where subscript two denotes the quartic coefficient. All required terms are symmetric in $f,g$. In particular $p_1+q_1=2r+3s$ and $p_1q_1=r(r+3s)+9y_0$ at carry zero.

Set $\Phi=D^4+D^3+D^2+D+1$. Expansion of the two rows yields
$$
2J=C+2\Phi(t_2+2p_2+2q_2)+2Gh,\qquad
G=9(D+1)(2D^2+aD+2)(D-1)+3\epsilon Dk .
$$
For the alternating rows $(a,k)=(-1,D^2+1)$, and for the grouped rows $(a,k)=(3,c^2)$. To see the coefficient of $h$, change $p_1q_1$ by $9(D-1)$, $p_1^2+q_1^2$ by $-18(D-1)$, and $d_2$ by four. The $\Delta$ term contributes the orientation-dependent part. The coefficient of $t_2$ in $J$ is $\Phi$ in either row, and substituting one unit of either clean quartic gives $2\Phi$. Thus all three unobserved quartics cancel modulo $\Phi$.

## Four short certificates suffice even at singular moduli

Each row below gives coefficients in ascending powers of $D$. Direct polynomial multiplication verifies $G\equiv6B\pmod\Phi$ and $BH\equiv31\pmod\Phi$.

| Separator | $B$ | $H$ |
|---|---|---|
| $0011$ | $(-6,-7,-2,2)$ | $(-25,23,-27,7)$ |
| $1100$ | $(-6,-8,-4,1)$ | $(-50,-2,-27,-34)$ |
| $0101$ | $(-6,-1,-3,-4)$ | $(-5,16,27,18)$ |
| $1010$ | $(-6,-2,-3,-5)$ | $(11,32,27,9)$ |

Consequently the least nonnegative residue of $H(2J-C)$ modulo $\Phi$ equals **the integer $372h$**. Its upper bound $372D/16$ is smaller than $\Phi$ at every $m\ge2$. This works even if $31$ divides both $G$ and $\Phi$, as it does for $m=2$ and $0101$. Exact division recovers the one possible carry. The discriminant $s^2-4(y_0+(D-1)h)$ must be a nonnegative square. The two solutions of the parent-code quadratic, $(s\pm\sqrt{s^2-4fg})/2$, are precisely the two reverse-complement orientations. The inverse checks radix digits, regenerates the parent band and independently evaluates the complete child scalar. A change to $J$ by $\Phi$ gives the same candidate and fails the final check. [Arithmetic inverse](../experiments/cnf_cubic_quartic_inverse.py) · [Polynomial certificates and exhaustive tests](../solver/test_cnf_cubic_fivecopy_separators.py)

## Scaling, recognition and cost

At $n=5m$ pairs the child has $2n-1$ band entries. An exact quartic has $O(n+\log n)$ bits. The decoder uses $O(n)$ arithmetic operations, including recognition, radix decoding, independent validation and writing the result. It also uses one integer square root on $O(n)$ bits in the four self-reverse-complement cases. Fixed-degree integer expressions and the packed verification trace have $O(n+\log n)$-bit intermediates. The band scans use $O(n)$ slots. Bit complexity is polynomial. When given just signed sites, extracting and checking the repeated layout can be cheaper than acquiring both measurements.

For a fixed starting circumference $m_0$, allow any four-bit separator at each of $d$ levels. Segmentation is injective on the labeled descriptions. With $F_{m_0}=2^{(m_0-1)/2}$ for odd $m_0$ and zero otherwise, there are
$$
\frac{2^{m_0-1}16^d+F_{m_0}4^d}{2}
$$
distinct marked orbits. The second term counts descriptions fixed by reverse complementation. One outer inversion recovers the word with its whole nested structure. Factoring it to a specified or maximal depth costs a geometric sum in the word lengths. The number of possible outputs grows with both size and depth while the decoder uses a fixed set of arithmetic rules.

An exhaustive check obtained **32,886 distinct output orbits from 65,520 labeled cases** at all parent circumferences through 12. A second check allowed arbitrary competing child words at circumferences 5, 10, 15 and 20, covering **541,200 labeled words** with reverse-complement pruning. No outside layout shared a tested template band.

| Inputs | Child pairs | Steps to obtain band and scalar from the word | Verified inverse | Search with the same recognition and budget |
|---|---:|---:|---:|---|
| Two colliding primitive parents, each of four new balanced orders | 60 | 1,912 | 3,860 | First parent finished in 3,690, second exhausted cap |
| Dense mirrored parent, $0101$ or $1100$ | 640 | 20,852 | 39,623 | Exhausted |
| Dense mirrored parent, $0101$ or $1100$ | 10,240 | 340,852 | 638,027 | Exhausted |
| Four nested levels, four different separators | 7,500 | 236,032 | 453,747 | Exhausted |

The search receives the same outer band, scalar, separator routing and uniqueness guarantee, enumerates compatible parent orbits and stops at its first verified match. For an imbalanced $1101$ child on 10,240 pairs, the band alone recovered and checked the layout in 450,616 steps. The prior generic band inverse exhausted that cap. Checking the supplied scalar raised the total to 586,623 steps. These counts price integer operations separately from operand widths.

On three independently shuffled 480-vertex signed graphs, direct layout checks took 5,428 steps once the graph chart was available. Measuring the band and quartic on those same signed sites cost 246,048 steps, followed by 3,443 to 3,860 to invert them. The shared input contained 230,400 adjacency bits and 480 phase bits. The comparison starts after extraction of the shared chart. [Deterministic measurements, seeds and completion flags](../experiments/results/cnf-cubic-fivecopy-separators/build.json) · [Reproduction driver](../experiments/measure_cnf_cubic_fivecopy_separators.py)

A primitive pair can still share its entire profile. Constructing a companion observation from that common profile would give the same answer for both. The recognition and inversion result concerns actual five-copy child instances and independently available companion measurements.
