# Two field pairs solve every one-direction refinement on six selectors

For the structured field family below, **two total data pairs attain the global optimum for every quadratic coefficient function on one data direction**. One algebraic construction covers all $64^{10}=2^{60}$ intrinsic coefficient vectors, every cubic selector phase, and every larger number of pairs. Expanding a seed catalog as the support grows is unnecessary in this family. The construction also reduces the sufficient number of total pairs for an arbitrary six-selector field refinement from twelve to **eleven**. [Solver](../experiments/cnf_palette_six_field_syndromes.py) · [Census, source witnesses and resource ledger](../experiments/results/cnf-palette-four-term-field/build.json)

The objective is to find a quadratic of maximum correlation with
$$f(t,X,Y)=\operatorname{Tr}\!\left(t\sum_{i=1}^{r} X_iY_i+P(t)L(X,Y)\right)+g(t).$$
Here $K=\mathbb F_{64}$, $r\ge2$, $L$ is one $K$-linear functional, and $g$ is a binary cubic of degree at most three. Invertible binary mixing and arbitrary quadratic backgrounds are allowed. The previous section theorem puts $L$ on one recovered coordinate. The adjustable left slope absorbs the binary-linear part of $P$. Terms $t$ times a binary-linear function change only the free selector quadratic after multiplication by the opposite slope and division by $t$. Write $a_e$ for the remaining ten coefficients, at exponents $6,10,12,18,20,24,34,36,40,48$. The input guarantee concerns the optimum inside this SAT structural analysis. [Hidden-field reduction](hidden-six-selector-field.md) · [Source normalization and global correlation bound](joint-six-selector-slopes.md)

## Prescribing a slope without enumerating its partner

For any selector width $s\ge4$, an unaffected pair contributes $\operatorname{Tr}(B(t)C(t)/t)$. Fix the complete binary-linear function $C$, including its top coefficient $c$ at $t^{2^{s-1}}$. Call its coefficients at $t^{2^i}$ for $2\le i\le s-2$ the vector $\lambda$. An unaffected sign word modulo selector quadratics is represented by a quadratic form $Q$ on $n=s-3$ field variables and a parity bit $\sigma$. Its alternating polar is $H$. The earlier factorizer requires $h$ or $h+1$ pairs when $\mathrm{rank}(H)=2h$. [Form, parity test and proof](minimum-field-products.md)

**When $\lambda\ne0$, the exact minimum with the first right slope prescribed equals the ordinary form-and-parity factor count for**
$$Q'(x,y)=Q(x)+y\lambda(x)+c^2 y^2,\qquad \sigma'=\sigma.$$
The ordinary count here is the same alternating elimination and quadratic-type test, applied to the augmented matrix. To see necessity, write the field coefficient columns of a realization in the split space of all pairs. Adjoin the unit vector on the first *left* coordinate. Pairing this unit with the original columns gives $\lambda$, and pairing it with the top column gives $c$. The square correction to its quadratic value is $c^2$.

For sufficiency, pivot first on the appended row. The pivot decomposition uses its row as the first right row and normalizes the partner row so its appended coordinate equals one. Every other column component of the appended vector is zero. Its diagonal equation forces the first right top coefficient to be $\sqrt{c^2}=c$. Deleting the appended axis now realizes the original word with the prescribed slope. Restoring the two low coefficients of $C$ only adds a selector quadratic. The compiler checks that residual on all labels.

If $\lambda=0$ and $c\ne0$, the mandatory pair contributes arbitrary diagonal squares via its free left core and arbitrary parity via its left top. The other pairs need exactly $\mathrm{rank}(H)/2$ factors for the polar. If $\lambda=c=0$, the mandatory pair contributes only to the free selector quadratic, and every ordinary factor stays necessary. Counting the mandatory slot, the respective sharp worst cases are $\lfloor s/2\rfloor$ for nonzero core, $\lfloor(s-1)/2\rfloor$ for top only, and $1+\lfloor(s-1)/2\rfloor$ for low coefficients only. For the nonzero-core bound, pair the appended axis with a core vector on which $\lambda=1$, use split planes on the remaining core, and choose the opposite parity. The mate can have quadratic value zero for any specified $c$. Independent tests evaluated the augmented quadratic character and radical at widths four and five, and reconstructed sharp words at every width through ten. [Implementation](../experiments/cnf_palette_field_products.py) · [Independent count and slope checks](../solver/test_cnf_palette_four_term_field.py)

## Forcing a two-pair certificate

Work with one affected left axis. Fix a minimum-weight error word $E$ allowed by the five-bit syndrome lower bound. After choosing a right slope $C$ on that axis, the remaining target is
$$W=g+E+\operatorname{Tr}(PC/t).$$
The required syndrome of $PC/t$ is known. Its attainable image is binary-linear in $C$. Once $W$ has zero syndrome it belongs to the clean code. The factorization above includes the affected pair's still-free left slope.

At width six the augmented alternating matrix is four by four. Write $(u,v,w)$ for the coefficients of $C$ at powers $4,8,16$. Its Pfaffian is
$$F=u\,H_{23}+v\,H_{13}+w\,H_{12},$$
where $H_{23},H_{13},H_{12}$ are the Fourier coefficients of $W$ at exponents $23,19,11$ respectively. If $F=0$, the rank is at most two. The factor count is then at most two for either parity. For nonzero $a_{20}$ the earlier cubic cancellation $C=b t^2$ already gives perfect alignment. Assume from here that $a_{20}=0$. This proof for the other supports applies to **any reachable target word**, including a higher-degree word left by another component.

1. **Zero required syndrome.** Set $C=t^{32}$. Its contribution through $P$ has zero syndrome at both missing exponents. The top-only case uses at most two pairs because a three-by-three alternating matrix has rank at most two.
2. **At least one of $a_6,a_{10},a_{12}$ is nonzero.** Start with a core slope $(u,v,w)$ producing the required nonzero syndrome. Only powers 4 and 16 can affect that syndrome in this case, and the full core map has binary rank at most five. Adding $z t^{32}$ leaves it unchanged and changes the Pfaffian by
   $$D z^2,\qquad D=u a_{12}^2+v a_{10}^2+w a_6^2.$$
   This follows by doubling $12+31$, $10+31$ and $6+31$ modulo 63 to obtain $23,19,11$. These are the only contributing exponents. The nonzero field-linear functional $D$ has binary rank six on the 18-bit core. Thus the syndrome kernel contains a vector with nonzero $D$. If the starting $D$ vanishes, one binary elimination supplies such a kernel vector. Now set $z=\sqrt{F/D}$ to make $F=0$.
3. **All three coefficients vanish.** A nonzero required syndrome now needs $a_{18}$ or $a_{24}$, and only the power-4 coefficient $u$ affects it. Start with that $u$ and the other slope coefficients zero. In this support class changing $w$ leaves all three entries of $H$ unchanged. It changes $F$ by $w H_{12}$. If $H_{12}=0$ and $a_{18}\ne0$, setting $v=1$ changes the entry by $a_{18}^8$. Otherwise $a_{24}\ne0$. Adding $b t^2$ changes the entry by $(a_{24}b)^8+(a_{36}b)^2$. This nonzero linearized polynomial has degree eight, so some binary basis vector gives a nonzero value. With $H_{12}\ne0$, changing $w$ by $F/H_{12}$ finishes the repair.

The exponent identities come from the trace monomials with exponent $e+2^j-1$ and their Frobenius rotations. The implementation checks both the resulting syndrome and the Pfaffian, computes the slopes, and lifts them to the source chart. For $m$ missed nonflat labels the optimal correlation is $2^{12r}+(63-2m)2^{6r}$ in the essential variables. Extra pairs can use zero slopes. Hidden selector recognition has a separate input-dependent cost.

## Exact partition and reuse on shared data

First allow updates on the same $r$ marked $X$ coordinates of a supplied field chart, with a single additional unmarked pair. Compute any syndrome solution on all marked partners, and freeze the slopes on all but one marked pair. If that chosen mark has $a_{20}=0$, the remaining target is reachable there by the original syndrome choice. Apply the arbitrary-target proof above to that pair and the unmarked one. If it has $a_{20}\ne0$, ignore the other marks and use the cubic cancellation on the original phase. Their opposite slopes are zero. This proves attainment with **one spare pair** at every marked width.

For arbitrary field refinements, the changes of section leave at most ten field coefficient vectors. Their span of dimension $k\le10$ and alternating rank $2h$ occupies $k-h$ pairs in a symplectic basis. The elimination pairs two preferred independent vectors whenever their pairing is nonzero. It pairs each remaining radical direction with a new partner. If at most nine pairs are occupied, eleven total leave two clean pairs. Ten occupied pairs require $k=10,h=0$ and are one-sided, so eleven total again suffice. The ledger contains an eleven-pair, **138-bit** witness with a triangular coefficient matrix of full field rank ten which used the one-spare construction. On a densely mixed 42-bit source with two independent marked directions, this construction recovered a fit with two misses and checked its physical correlation in 10,769,387 operations.

There is also a direct score test. In the following count $r$ denotes the number of marked directions. At fixed nonzero forbidden phase $\gamma\in\mathbb F_4$, any nonzero exponent-20 coefficient gives zero misses. Otherwise concatenate the coefficients at 18 and 6 into $a\in K^{2r}$ and those at 24 and 12 into the corresponding $b$. The syndrome map on opposite slopes has the form
$$(\operatorname{Tr}_{64/4}(a\cdot x),\operatorname{Tr}_{64/8}(b\cdot x)).$$
For $a=b=0$ there are two misses. For $a=0,b\ne0$ there is one. When $a\ne0$, the target $(\gamma,0)$ is reachable except when there exists a dependency $s a=t b$ with $s\in\mathbb F_4^*,t\in\mathbb F_8^*$ and $\operatorname{Tr}_{4/2}(s\gamma)=1$. This follows by taking the binary dual using the nondegenerate absolute trace pairing. A dependency is unique because the two subfields intersect in $\mathbb F_2$. In the exceptional case a single point suffices since the point syndromes cover $\mathbb F_4^*\times\mathbb F_8^*$. For $b=d a\ne0$, the dependency exists exactly when $d$ lies in the subgroup of order 21, and $s=d^7$. Zero phase always gives zero misses.

| Minimum misses | Active coefficient assignments at fixed nonzero phase, $r$ marks | Assignments at one mark |
|---|---:|---:|
| 0 | $64^{5r}-15(64^{2r}-1)-1$ | 1,073,680,398 |
| 1 | $15(64^{2r}-1)$ | 61,425 |
| 2 | $1$ | 1 |

For each nonzero $a$, two of the three possible $s$ have bad trace, each with seven choices for $t$. Adding the $a=0,b\ne0$ cases gives the middle row. Each assignment in the table has $64^{5r}$ completions by the inactive coefficients. In particular these counts partition all $2^{60}$ one-direction vectors, including their scalar and coordinate equivalents. The exact detachable score message still needs $30r+2$ bits under arbitrary future additions by the earlier cancellation argument. With one spare pair the replay tested 127 leaves at depths 7 and 126, varying the message from 32 bits at one mark to 1,922 bits at 64. Both the proportionality test and the independently reconstructed full witness gave the same root score. At 64 marks, decoding the packed root cost 34,088 logical operations versus 205,302 for building the syndrome span. At one mark the original decoder was cheaper at 1,182 versus 12,106 operations, which includes acquiring the log tables for the new decoder. [Distinguishability proof](joint-six-selector-slopes.md#exact-state-cost-when-data-directions-are-shared)

## Independent four-term census and source costs

A separate exhaustive calculation fixed the forbidden phase to one, normalized the leading coefficient, and computed all four-term cases with exponent 20 absent. Polynomial-basis arithmetic, independent binary slope coordinates and the original $t^4$ clean slope were used for this census. The verifier partitioned each support by field scaling and Frobenius conjugation, reconstructed a witness for every representative and checked its selector degree and all 64 physical field signs. The earlier coordinate-transport identity supplies the witness for the rest of each orbit. [Orbit action](three-term-field-refinements.md#how-one-witness-covers-an-orbit) · [Replay and per-support profiles](../experiments/measure_cnf_palette_four_term_field.py)

| Four-term normalized inputs | Zero misses | One miss | Two misses |
|---|---:|---:|---:|
| Exponent 20 absent, exhaustive | 21,642,075 | 8,613,612 | 1,250,235 |
| All supports, including the direct exponent-20 class | 42,646,023 | 8,613,612 | 1,250,235 |

The exhaustive row covers 31,505,922 inputs in 311,787 orbits. The former 14 seed choices failed on 54 orbits comprising 4,872 inputs. The ledger preserves all 14 nonzero elimination remainders on each representative. Additional Frobenius conjugates of the same seed solved them all, with a latest first hit at probe 33. The algebraic solver independently attained the exact bound on every former failure without enumerating weighted seeds. A second panel tested all 1,024 support masks with generated coefficients, free terms and four phase classes, checking all 4,096 returned fits.

| Supplied chart panel | Algebraic solver | Seed and coordinate changes | Direct weighted enumeration |
|---|---:|---:|---:|
| One reproducibly sampled input per four-term support without 20, 126 inputs | 21,508,530 | 42,702,450 | 115,524,120 |
| Former seed failures, 54 representatives | 8,786,380 | 93,772,574 | 41,018,126 |

Entries are total logical work with the same input and sign verifier. Direct enumeration can beat the seed on difficult representatives. The finite census separately used 416,973 binary span eliminations, a 250,047-byte orbit bitmap per support and 19,954,368 reconstructed sign checks. The algebraic construction takes the coefficients directly and requires no orbit census at runtime.

| Hidden source | Algebraic result | End-to-end logical work |
|---|---|---:|
| 30-bit dense, earlier portfolio failure | Perfect | 4,613,521 |
| Same source, expanded seed | Perfect | 7,273,879 |
| Same source, direct enumeration | Perfect | 4,747,387 |
| 30-bit dense, six intrinsic terms | One miss | 4,624,271 |
| 42-bit dense, five terms | One miss | 10,706,044 |
| 54-bit dense, five terms | Two misses | 19,150,708 |
| 66-bit permuted, nine terms | Perfect | 8,010,524 |
| 66-bit dense, nine terms | Budget reached during selector recognition | 23,999,993 |

Each successful source run includes recognition from the cubic coefficients, lifting the fit and checking its signed physical correlation. The earlier two-pair encoder left **two independent marked directions and no spare pair** unresolved. For $t^{12}X_0+t^{24}X_1$ and phase $\operatorname{Tr}(t^{21})$, the five-bit bound permits one miss. That encoder declined. The ledger checks a one-miss fit with three total pairs. The subsequent [two-direction construction](two-direction-field-closure.md) attains one miss with two pairs and covers the complete three-exponent rank-two family.

Reproduce the ledger from the repository root with `python3 -m experiments.measure_cnf_palette_four_term_field /tmp/four-term-field.json`.
