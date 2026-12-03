# One slope rule covers every three-term refinement on one GF(64) direction

Two field pairs suffice to attain the optimum for all **476,280 normalized three-term refinements** on one data direction. The construction generates the slopes from one seed. The exhaustive calculation covers 6,427 orbits under changes of field coordinates. The same seed also covers the 2,846 earlier pure, monomial and binomial cases. [Reproducible census, comparison and physical witnesses](../experiments/results/cnf-palette-three-term-field/build.json)

| Nonzero normalized cubic phase | Exactly zero misses | Exactly one | Exactly two |
|---|---:|---:|---:|
| Three intrinsic terms | 328,545 | 108,045 | 39,690 |
| Zero to three intrinsic terms | 330,032 | 108,768 | 40,326 |

The input is the structured cubic objective $\operatorname{Tr}(t\sum_i X_iY_i+P(t)L(X,Y))+g(t)$ with six field-selector bits, at least two field data pairs, one field-linear data functional $L$, and any binary cubic selector phase $g$. Here “three-term” counts the nonzero coefficients among exponents $6,10,12,18,20,24,34,36,40,48$. Free linear slopes, selector quadratics and terms $t$ times a binary-linear map can also be present. The optimum is the best quadratic correlation with this cubic. With $r$ pairs and $m$ missed nonflat labels its value is $2^{12r}+(63-2m)2^{6r}$ in the essential variables. The earlier rank bound rules out a better correlation from a different quadratic. [Source model, section and global bound](joint-six-selector-slopes.md)

## How one witness covers an orbit

Choose the affected coordinate as $X_0$ and fix the first slope of the clean pair to $t^4$. For a candidate first slope $B$ of the affected pair, the sign equations become linear in two unknown binary-linear slopes $C,D$ and a free selector quadratic $q$. The resulting sign word is

$$g(t)+q(t)+\operatorname{Tr}\big((P(t)+B(t))C(t)/t+t^3D(t)\big),\qquad t\ne0.$$

The constant in $q$ matches the flat label. The words contributed by $q$ and $t^3D$ span the 39-dimensional common space vanishing at zero. Modulo this space, a cubic phase is determined by its coefficient $\gamma$ at exponent 21. If $\gamma=0$, setting $C=0$ gives a perfect fit for any $P$. Otherwise rescale the label by $\rho$ with $\rho^{21}=\gamma$, and rescale $P$ to put its leading intrinsic coefficient at one. This reduces the target to $\operatorname{Tr}(t^{21})$. The existing five-bit syndrome test gives the least possible number of misses and lists all eligible error sets of that size. [Derivations of the common space and syndrome](joint-six-selector-slopes.md)

Write $p$ for the least supported exponent. All transformations below preserve the normalized phase. Let $\omega$ be the polynomial-basis generator and $u=\omega^{3h}$, so $u^{21}=1$. Apply $j$ Frobenius squarings to the coefficients of $P$, denoted by $P^{[j]}$, then use
$$P'(y)=u^{-p}P^{[j]}(uy),\qquad y=t^{2^j}/u.$$
The log ratio at another exponent $d$ changes from $v_d$ to $2^jv_d+3h(d-p)\pmod {63}$. The 126 choices $0\le j<6,\;0\le h<21$ form a group action. Choose the lexicographically least ratio tuple as representative. For empty support take $p=0$. Given a witness in the original chart, its image has
$$B'(y)=u^{-p}B^{[j]}(uy),\qquad C'(y)=u^{p-1}C^{[j]}(uy),\qquad D'(y)=u^3D^{[j]}(uy).$$
The field trace is invariant under squaring. Substitution therefore permutes all error labels by the displayed map, and composition with its inverse preserves the degree of $q$.

In the representative chart, start with the single seed
$$B_0(t)=t^8+2t^{16}+3t^{32}.$$
For $k=0,1$ and $i=0,\ldots,6$, use coefficient $c_d^{2^k}\omega^{3i(d-p)}$ at $d=8,16,32$, where $(c_8,c_{16},c_{32})=(1,2,3)$. Invert the chosen chart transformation to put this first slope on the source. Solve for $C,D,q$ on the actual source and check every physical sign. The prescription has 14 choices. The last successful first hit in the census was choice 13. The pure and two-term paths of the earlier experiment remain replayable with their original three choices. [Construction and chart transport](../experiments/cnf_palette_six_field_syndromes.py)

**Exhaustion.** There are $\binom{10}{3}63^2$ normalized triples. The verifier partitions each support into disjoint group orbits until its set of unassigned tuples is empty. On each representative it constructs the syndrome image independently, using polynomial-basis multiplication and the 36 elementary binary-coordinate maps on the opposite slope. It computes the syndrome distance by trying error weights zero through two. It checks the degree of the returned selector correction and evaluates the resulting data equations on all 64 labels. There were 6,584 representatives including smaller supports. The audit repeated the full solve and sign check in a second original chart for each of the 6,572 nonsingleton orbits. The transformation identity gives the witness for every other member. [Independent verifier](../experiments/measure_cnf_palette_three_term_field.py)

**Boundary of the previous rule.** For $P(t)=t^6+8t^{36}+58t^{48}$ the three previously sufficient unit-coefficient seeds fail on the zero-error target after each of the 21 scalings. Frobenius fixes their unit coefficients. The ledger records all 63 nonzero elimination remainders. A fourth unit seed $t^8+t^{16}+t^{32}$ works on this example, as does the new weighted rule. The obstruction applies specifically to the former three seeds and the prescribed clean slope.

## A direct construction beyond three terms

There is a larger family for which no template search is necessary. Write $a_{20}$ for the coefficient of $t^{20}$ in $P$. **Whenever $a_{20}\ne0$, two total pairs attain perfect alignment for every selector cubic and every setting of the other nine intrinsic coefficients.** This includes $63/64$ of all $64^{10}$ coefficient vectors in a fixed marked chart, and 84 of the 210 four-term supports. Those fractions describe the parameter space. A workload can have a different distribution.

Set $B=0$ after removing free linear terms and restrict the opposite slope to $C(t)=c\,t^2$. The new phase term is $\operatorname{Tr}(c\,tP(t))$. Each intrinsic exponent is even with binary weight two, so incrementing it produces a cubic exponent. Among these exponents only $20+1=21$ hits the missing cubic orbit $\{21,42\}$. The change to its coefficient is the relative trace $\operatorname{Tr}_{64/4}(c\,a_{20})$. Multiplication by $a_{20}$ is invertible and this trace maps onto $\mathbb F_4$. Choose $c$ to cancel $\gamma$. The entire remaining cubic belongs to the common space of the other pair with first slope $t^4$ and the free selector quadratic. The argument also covers free $t$ times linear terms because their additional contributions have degree at most two.

The implementation solves just six unknown bits for $c$ along with the common space on dense supports in this class. All 63 nonzero values of $a_{20}$ were exercised with independently generated remaining coefficients and the four phase classes. Tests checked the shape $C=c\,t^2$ and the returned signs. On a densely mixed **30-bit source with all ten exponents**, source recognition, construction and verification used **4,606,358** logical operations.

## Cost with supplied and hidden coordinates

On the same 6,584 canonical inputs, direct enumeration visits the triples of polynomial-basis coefficients in numeric order starting at $(0,0,0)$. Both solvers use the same normalized source, target enumeration, opposite-slope elimination, work budget and independent final sign check. The generated rule used **2,108,672,840** logical operations in aggregate, compared with **4,819,709,516** for direct enumeration. Direct enumeration was cheaper on **4,706** representatives. Larger searches account for the difference in total work. The maxima were 13 and 128 probes respectively. The generated rule used at most 1,243,686 operations and 10,488 logical words on any supplied representative, including the final check. These totals count each representative once. The ledger accounts separately for the offline orbit census.

| Physical source | Rule | Probes | Total logical work | Misses |
|---|---|---:|---:|---:|
| 30-bit dense, earlier counterexample | Generated | 4 | 4,966,248 | 0 |
| Same source | Direct enumeration | 4 | 4,960,948 | 0 |
| 30-bit permuted | Generated | 1 | 2,277,667 | 0 |
| Same source | Direct enumeration | 2 | 2,348,473 | 0 |
| 30-bit named, $t^{18}+39t^{40}+45t^{48}$ | Generated | 1 | 2,273,596 | 0 |
| Same source | Direct enumeration | 127 | 12,227,810 | 0 |
| 42-bit dense, three terms | Generated | 1 | 10,109,081 | 1 |
| 54-bit dense, three terms | Generated | 1 | 20,002,670 | 2 |

The physical compiler starts from the polynomial coefficients, recovers the selectors and the field coordinates, reconstructs the quadratic in the physical variables, and checks its signed sums there. The matched 30-bit dense runs charged 3,286,454 operations for acquisition and selector recognition and 638,514 for final verification. The supplied-coordinate census establishes existence throughout the stated family. The physical timings measure recognition on the listed inputs. Dense 66-bit recognition remains open at the current cap.

## Consequences for composition

On a fixed support with $k$ of the five syndrome-active exponents, the exact detachable score message for arbitrary additive updates on one marked direction needs $2+6k$ bits. The two phase bits and $k$ field coefficients suffice. The cancellation continuations in the earlier lower bound distinguish every message, now with just two pairs for all supports of size three. Among the 120 three-element supports, respectively 10, 50, 50 and 10 have $k=0,1,2,3$. Thus a common solver has four message widths ranging from two to twenty bits. With unrestricted support and two **unaffected** pairs, the sharper factorization below gives $30r+2$ bits for $r$ shared marked directions. At $r=64$, the verifier recovered the same score on 127 leaves at depths 7 and 126 with 1,922 summary bits. [Sharp factor-count theorem](minimum-field-products.md) · [Continuation model and distinguishability proof](joint-six-selector-slopes.md#exact-state-cost-when-data-directions-are-shared)

The subsequent prescribed-slope construction closes every support on one direction, and a separate census verifies all the outstanding four-term orbits. [Proof and new boundary](one-direction-field-closure.md) Both the exhaustive orbit count and the uniform rule here concern a specified field family of objectives used in the SAT structure analysis.

Reproduce the full ledger from the repository root with `python3 -m experiments.measure_cnf_palette_three_term_field /tmp/three-term-field.json`.
