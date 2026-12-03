# Two marked field directions without a spare pair

The six-selector instance with corrections $t^{12}X_0+t^{24}X_1$ and phase $\operatorname{Tr}(t^{21})$ attains the five-bit lower bound with exactly two pairs. Its optimal quadratic misses one of the 63 nonflat labels. Its correlation on 30 variables is $2^{24}+61\cdot2^{12}=17{,}027{,}072$. The same pair of slope maps solves all 45 choices of two distinct intrinsic exponents on independent directions. Allowing an exchange of the anchors and one Frobenius conjugate covers every two-direction, three-exponent profile as well. [Witnesses and rank certificates](../experiments/results/cnf-palette-paired-field/build.json) · [Earlier one-direction result and objective](one-direction-field-closure.md)

The result extends to any number of one-sided data pairs when the nonzero intrinsic coefficient columns have rank at least two and at most one field-linear dependency. A change of coordinates then gives a sufficient bound of **nine total pairs for an arbitrary six-selector field refinement**, down from eleven. All these claims concern maximum quadratic correlation in the verified field family.

## Why fixing two slopes suffices

Write $P(t)$ for the vector of field coefficients on the marked sides. Its intrinsic part is $\sum_e v_e t^e$ at exponents $6,10,12,18,20,24,34,36,40,48$. Subtract its binary-linear part with the adjustable marked-side slope. A term of the form $tM(t)$ with binary-linear $M$ contributes a free selector quadratic after multiplication by any opposite slope and division by $t$. Both changes are accounted for when the witness is lifted.

Choose two independent coefficient columns $u,v$. Fix the correction on the marked sides to
$$A(t)=u t^{32}+v(t^4+c t^8+t^{16}),\qquad c\in\{\alpha,\alpha^2\},$$
where $\alpha$ is the polynomial-basis generator of $K=\mathbb F_{64}$ with $\alpha^6=\alpha+1$. The first choice $c=\alpha$ suffices for all independent two-exponent profiles. For a fixed $A$, the unknown opposite slopes $C_i(t)$ and selector quadratic enter the sign word **linearly**. If $b_j(t)$ is bit $j$ of $t$, the 36 columns for direction $i$ are
$$b_j(t)\operatorname{Tr}\big(\alpha^l (P_i(t)+A_i(t))/t\big),\qquad 0\le j,l<6.$$
Their values at zero are zero. Add the 21 nonconstant selector monomials of degree at most two and subtract the phase constant before elimination. A successful membership test constructs the physical slopes in their assigned slots. This enforces independence of the two data pairs directly. [Production constructor](../experiments/cnf_palette_six_field_syndromes.py)

Let $U$ be the 58-dimensional clean sign space at zero constant, enlarged by all dirty-slope columns $\operatorname{Tr}(P_i C_i/t)$. Every possible sign correction lies in $U$, since a product of two adjustable slopes is clean. For a chosen pair of anchors the displayed matrix spans a subspace of $U$. Equality of the two binary ranks certifies attainment for **every** target in $U$. This includes the target left by any admissible minimum-weight error and the higher-degree phase left after freezing another pair. A six-bit constant-free sign table has 63 free bits. [Clean dimension and trace-product construction](minimum-field-products.md)

## Finite certificate

For two independent columns an invertible field change of basis sends them to the two coordinate units. The dual change on the opposite slopes preserves their dot product. This removes arbitrary field scalars and data-coordinate mixing without lookup. For three nonzero columns of rank two in increasing exponent order, either the first two are independent and the third is $(a,b)\ne(0,0)$ in their basis, or the second is a nonzero multiple of the first and the third completes the basis. These alternatives give $4{,}095+63=4{,}158$ profiles per support. The verifier constructs both spaces from polynomial arithmetic independently of the production logarithm tables. It compares binary ranks for every profile and independently checks the target dimension from the relative-trace proportionality criterion. [Replay](../experiments/measure_cnf_palette_paired_field.py)

| Dimension of $U$ | Two-exponent profiles | Three-exponent profiles |
|---:|---:|---:|
| 58 | 10 | 41,580 |
| 60 | 11 | 103,950 |
| 61 | 11 | 103,950 |
| 62 | 0 | 210 |
| 63 | 13 | 249,270 |
| **Total** | **45** | **498,960** |

For triples, **498,393** profiles reached full rank on the first attempt, **534** on the second, **23** on the third, **one** on the fourth and **nine** on the fifth. The constructor tries the two anchor orders for each $c$, then moves to the next independent pair of columns. A particular target may be accepted earlier. The offline replay used 499,624 template-rank tests including the 45 pairs. The two dirty-column tables each contain 23,040 words, and the weighted slope table contains 6,912. A live fit reads its coefficient vectors and retains at most 63 independent binary rows. At marked width $r$, each specialization processes $21+36r$ columns. Ten intrinsic exponents give at most $4\binom{10}{2}=180$ specializations even for larger data widths. Parsing and lifting still scale with the input and witness sizes. The offline census is unnecessary at runtime.

A single anchor order really can fail even on a cubic target. For $P_0=t^6+t^{34}$, $P_1=t^{24}+t^{34}$ and phase $\operatorname{Tr}(58t^{21})$, the first matrix has rank 62. The label mask 16126703418760335894 has zero parity on all 93 columns and odd parity on the desired perfect fit. Exchanging the same anchors produces a verified perfect fit. The preserved mask can be checked without trusting a failed search.

## From two directions to nine total pairs

1. **One-sided data with at most one dependency.** Extend two pivot coefficient columns to a field basis for the column span. In the corresponding marked data coordinates the remaining basis columns have zero projection on the first two axes. At most one nonbasis column remains, so the two-axis projection is one of the certified two- or three-exponent profiles. Use its successful anchors in the full column space. Varying just those two opposite coordinates now generates the complete clean space and their dirty syndromes. Varying any other opposite coordinate adds its original dirty column plus a clean word. Together the columns generate all of $U$. The constructor tries actual input columns, so its successful anchors lift even when the nonbasis column also touches the other axes.
2. **Freezing occupied planes.** First find any solution of the five syndrome equations for a minimum error set. Freeze its slopes on both sides of each two-sided pair, including the actual product in the remaining phase. The chosen opposite slopes on the one-sided axes demonstrate reachability of the remaining syndrome. Whenever the one-sided construction spans its full $U$, it supplies the remaining witness with no spare.
3. **Choosing the physical coordinates.** The ten post-section binary defect coefficients span the same field space as the ten intrinsic Fourier columns. Indeed, if the intrinsic columns vanish on some field-functional projection, the projected function has the form $L(t)+t M(t)$ for binary-linear $L,M$. Its polar against label 1 vanishes by the section condition, giving $M(x)=x M(1)$. The function is then binary-linear, so every remaining binary defect on that projection vanishes. The converse follows by linear interpolation. The new chart interpolates the intrinsic vectors using the recovered field operators. Symplectic elimination chooses nonorthogonal pairs of preferred columns before introducing partners outside their span. For preferred dimension $k$ and polar rank $2h$, it occupies $p=k-h$ pairs. Of these, $h$ are two-sided planes and $k-2h$ contain the remaining one-sided directions. The original columns chosen for the $h$ planes project to zero on those remaining directions. Thus they have at most $10-2h$ nonzero exponent columns and dimension $k-2h$, giving at most $10-k$ dependencies. [Chart recovery and pivot order](../experiments/cnf_palette_hidden_six_field.py)
4. **Counting slots.** For nine available pairs, $p\le7$ leaves two clean pairs. If $p=8$, a one-sided span can use the earlier one-spare construction. The mixed cases have $k=9$ or 10 and at least six radical directions, hence at most one dependency there. If $p=9$, the alternatives are $(k,h)=(9,0)$ or $(10,1)$. Both leave at least eight radical directions with at most one dependency. The two-axis certificate therefore covers the entire nine-pair range. At ten occupied pairs the span is wholly one-sided of rank ten, so the first step applies even when all ten pairs are occupied. With eight pairs, the only geometry outside this argument is $k=8,h=0$ with ten nonzero intrinsic columns, giving two dependencies. For $p=7$ and mixed data there is a spare and at least four one-sided directions, as used below. The nine-pair bound is sufficient. Its necessity remains open.

One spare also works directly in an existing chart with mixed data and at least two one-sided axes. On those axes a shear $P_i\gets P_i+d P_j$, $C_j\gets C_j+d C_i$ preserves the total product and can give $P_i$ zero exponent-20 coefficient. Choose an already-zero coefficient if present. Freeze every other pair as above and use the earlier arbitrary-target construction on $i$ and the spare. The same shear takes the slopes back. The ledger contains 126-bit full-rank examples, one wholly one-sided and one requiring a nontrivial shear, with all 64 signs checked. A separate 114-bit Vandermonde fixture has nine one-sided pairs and a dependency involving every one of its ten columns. Its perfect witness took 847,056 logical operations including the independent sign check.

## Recovery cost and the remaining gap

| Withheld-coordinate source | Result | End-to-end logical work |
|---|---|---:|
| 30 bits, dense, $t^{12}X_0+t^{24}X_1$ | One miss | 4,590,807 |
| 42 bits, permuted, same intrinsic instance | One miss | 2,601,244 |
| 54 bits, dense, same intrinsic instance | One miss | 8,157,249 |
| 66 bits, dense, same intrinsic instance | One miss | 12,791,808 |
| 42 bits, dense, one occupied hyperbolic plane and two one-sided axes | Perfect | 10,087,746 |
| 102 bits, permuted, two occupied hyperbolic planes and six one-sided axes | Perfect | 18,305,665 |
| 114 bits, permuted, one occupied hyperbolic plane and eight one-sided axes | Perfect | 22,396,041 |

The 42-, 54- and 66-bit versions of the first instance add unused dimensions before mixing. The two largest mixed-plane fixtures increase the essential dimension. Each successful physical run starts with cubic coefficients, recovers its chart, lifts a quadratic and checks all signed slice correlations in the original coordinates. With the same 24-million-operation allowance, the direct mixed-slope scan exhausted its budget on the named and dense 30-bit cases and the permuted 42-bit case. The dense 114-bit source reached a request for 500,004 storage words during acquisition, above the 500,000-word allowance. On supplied charts, 127 additive updates were checked at depths 7 and 126 independently of interface width. Moving from two marked axes to 32 enlarged the score message from 62 to 962 bits. Full slope witnesses agreed with the two independent score decoders on each root.

The four-exponent follow-up finds genuine cubic exclusions for the native templates and recovers all profiles on exactly two projective lines by changing the selector scale. A separate construction on three one-sided or four arbitrary pairs closes the eight-pair case for every coefficient geometry. The two-pair question remains open for four columns on three or four projective lines. [Follow-up proof and measurements](conditional-field-slopes.md)

Run `python3 -m experiments.measure_cnf_palette_paired_field /tmp/paired-field.json` from the repository root to reproduce the ledger.
