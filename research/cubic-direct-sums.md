# Unboundedly many affine prototypes from one SAT explanation rule

**For every positive integer $m$, one local construction generates all $11{,}264^m$ nearest quadratic explanations of an explicit cubic on $7m$ bits. Generating them by affine images of prototype error sets requires exactly $m+1$ prototypes.** Thus the number of types grows without bound in the affine representation, even though a fixed instruction suffices to compose the explanations. This settles the previous direct-sum conjecture for this family of four-symbol SAT corrections. The classification concerns nearest quadratic explanations of the relation. Deciding general CNF satisfiability is a separate problem. [Previous two prototypes](cubic-symmetry-orbits.md) · [Integer proof certificate](../experiments/results/cnf-palette-cubic-sums/walsh-certificate.json)

The local Boolean cubic $G$ has monomial masks $(21,37,41,38,26,67)$, with bit zero indexing the first variable. All arithmetic inside the polynomials is binary. Take $m$ independent copies on disjoint blocks and XOR their outputs. The construction also allows an arbitrary common quadratic background, invertibly mixed coordinates, and unused input variables. For $k\ge7m$ independent physical bits, the minimum number of truth-table discrepancies is
$$d_m=2^{k-7m}(128^m-48^m)/2.$$
Choose one nearest background in each block, XOR those backgrounds and restore the common physical correction. This describes *every* optimum, including when a candidate quadratic is allowed edges between any two blocks.

| Copies | Essential variables | Minimum errors on the essential cube | Named nearest quadratics | Necessary affine prototypes |
|---:|---:|---:|---:|---:|
| 1 | 7 | 40 | 11,264 | 2 |
| 2 | 14 | 7,040 | 126,877,696 | 3 |
| 3 | 21 | 993,280 | 1,429,150,367,744 | 4 |
| 4 | 28 | 131,563,520 | 16,097,949,742,268,416 | 5 |

## Why an edge between blocks strictly worsens the optimum

For a Boolean function $H$ write $M(H)=\max_{q:\deg q\le2}|\sum_y(-1)^{H(y)+q(y)}|$. The constant in $q$ chooses the sign, so minimum Hamming distance is $(2^{\dim y}-M(H))/2$. For the chosen $G$, $M(G)=48$. We prove the stronger identity $M(G(x)+H(y))=48M(H)$ for **every** Boolean partner $H$ on independent coordinates. Every maximizing quadratic splits across that cut.

For each local quadratic $p$, define
$$W_p(t)=\sum_x(-1)^{G(x)+p(x)+t\cdot x}.$$
The certificate expresses this whole vector as a positive rational combination of quadratic signs,
$$W_p(t)=\sum_i w_i(-1)^{a_i(t)},\qquad w_i>0,\quad \sum_i w_i\le48,\quad \deg a_i\le2.$$
It also ensures that among these phases there is one reference phase and seven others whose differences from it are affine with linearly independent slopes. Constants can have either sign.

A general joint quadratic has the form $p(x)+q(y)+x^T B y$. Sum over $x$ first. The remaining correlation is
$$\sum_i w_i\sum_y(-1)^{H(y)+q(y)+a_i(By)}.$$
Each inner sum has absolute value at most $M(H)$ because composing a quadratic with a linear map preserves its degree bound. This proves the upper bound. Independent positive optima attain it.

For strictness, suppose $B\ne0$ and equality holds. Each positive-weight term must itself attain the maximum with the same sign. At least one of the seven independent affine differences is nonconstant on the image of $B$. Two optimal quadratics for $H$ would then differ by a nonconstant affine function. This is impossible. To see it, orient both optimizers to positive correlation and call their affine difference $h$. The signed error of the first optimizer sums to zero on $h=1$. On that nonempty set the signed function is nonzero, so some Fourier coefficient is nonzero. Choose the sign of its affine character to make the coefficient positive. Flipping the error sign on the intersection of $h=1$ with the negative half of this character increases correlation. The added Boolean polynomial is a product of two affine bits and is quadratic. This contradicts optimality. [Earlier affine-difference lemma](hidden-cubic-scopes.md#which-types-share-a-scheme)

Induction gives the stated distance and forces separability across every block. The independent positive orientations remove the constant-complement ambiguity between blocks, so local counts multiply. Applying the same argument with a constant partner handles unused coordinates. Invertible coordinate changes are bijections on both the truth cube and its quadratic candidates. Adding a common quadratic translates the set of candidates.

### What the computer proves

There are 21 homogeneous pair coefficients on seven variables. Translating $x$ changes seven independent pair coefficients. After quotienting by this action and absorbing the affine terms, 16,384 representatives remain. Eight verified linear maps from the previous study preserve the cubic part modulo quadratics. On the quotient they act by affine maps of the pair coefficients. Partitioning all 16,384 values gives ten orbits, of sizes 48, 16, 240, 80, 480, 40, 120, 1,920, 5,760 and 7,680 in increasing order of their stored representative codes. Orbit *coverage* suffices here.

For each of those ten representatives the checker recomputes all 128 Walsh values and compares each one with the weighted sum of 136 stored quadratic signs after clearing a positive denominator. It checks every weight and the eight protected affine phases. The denominators use 105–116 bits. Changing input coordinates, translating the input and adding an affine function transform the Walsh vector by an invertible affine frequency substitution and multiplication by a common affine sign. Both the expansion and the independent slope differences therefore transfer to every covered local quadratic. Eight orbits have mass strictly less than 48. Searching the affine signs in the remaining two recovers exactly the old 88 translation seeds, independently checked against fresh enumeration. The checker uses integer arithmetic and the Python standard library. The numerical optimizer is only used to discover candidate witnesses. [Checker](../experiments/cnf_palette_cubic_phase_certificate.py) · [Offline search and rational reconstruction](../experiments/find_cnf_cubic_phase_certificate.py)

The standalone audit reconstructs the quadratic quotient independently. It permutes whole error truth tables and reduces their pair coefficients after each of 131,072 support moves. It then verifies all 1,280 rational identities using direct character sums. Each atom code stores seven linear bits followed by the 21 pair bits in lexicographic order, with the constant sign in bit 28. The two checkers agreed on every orbit size. [Independent verifier](../experiments/audit_cnf_cubic_sum_certificate.py) · [Audit output](../experiments/results/cnf-palette-cubic-sums/audit.json)

### An independent check by cross-term rank

For one or two cross bits, take the signed sum on each fiber of one block's coupling map. The signs of the at most four sums can be chosen by a local quadratic. The sum of their absolute values is therefore at most the local optimum. Equality with a nonzero coupling would require several distinct affine partners to be optimal. If only one fiber sum is nonzero, varying an affine sign on its label gives distinct affine partners on the first block instead. The affine-difference lemma rules out both possibilities.

For higher cross rank $h$, Walsh orthogonality and Cauchy–Schwarz bound the squared correlation by $E_1(h)E_2(h)/2^h$, where $E_i(h)$ bounds the sum of squared Walsh coefficients on any affine frequency $h$-flat of block $i$. Fourier inversion of the squared spectrum expresses that sum as $2^h$ times a signed sum of derivative correlations on the orthogonal subspace. At a shift with polar rank $R$, a quadratic derivative has absolute correlation at most $128/2^{R/2}$, including all possible local quadratic corrections. The ranks $0,2,4,6$ occur at $1,1,30,96$ shifts respectively. Taking the largest $2^{7-h}$ caps gives one-block bounds $5,120,6,144,8,192,12,288,16,384$ for $h=3$ through 7. Each yields strict inequality for two blocks. For repeated blocks the derivative caps multiply. Project a flat onto one factor and bound its parallel fibers on the other. Maximizing over the ways the codimensions add gives an integer recurrence. This independent bound proves separation through four copies. At five it leaves cross rank three unresolved. The Walsh certificate covers that case and every larger size. [Rank bounds and implementation](../experiments/cnf_palette_cubic_sums.py)

## Counting inequivalent explanations

The signed spectra of the two one-block optimal types have value 48 at frequency zero. Type A has precisely two nonzero frequencies of magnitude 32. Type B has maximum nonzero magnitude 16. The sign of a separable error is the product of its block signs, and its Fourier coefficients factor too. A coefficient of magnitude $32\cdot48^{m-1}$ must use exactly one magnitude-32 frequency and zero frequencies everywhere else. For $j$ type-A blocks its multiplicity is exactly $2j$, an invariant even under affine maps mixing all the blocks. Distinct $j$ require different prototypes. Conversely, permutations of the blocks and the verified local affine generators reach every combination having a given $j$. Its orbit contains $\binom mj 6144^j5120^{m-j}$ named explanations. For two copies we also checked the product spectra directly on all 16,384 physical points. [Orbit evidence](../experiments/results/cnf-palette-cubic-sums/build.json)

Depth and interface size can be varied separately for a fixed choice of explanation. Once its local errors are evaluated, a grouped XOR tree passes one bit per edge at either chain depth $m-1$ or balanced depth $\lceil\log_2 m\rceil$. A cut that exposes the first bit of every block has exactly $2^m$ distinguishable residual functions. The derivative in that bit varies with the other six bits. For two different left assignments, toggling between two suffixes with opposite derivative in a differing block distinguishes the residuals. The verifier reproduced the counts 4, 16 and 256 for two, four and eight blocks. These are costs for a specified cut of the fixed explanation.

## Finding the blocks and paying for reuse

The recognizer receives the cubic tensor with physical variable names or even the generating linear coordinates scrambled. It solves the linear equations $T(Px,y,z)=T(x,Py,z)$ for the center of the alternating third derivative. For this single block the solution space consists of scalar matrices. For a direct sum of essential copies, a central map has no off-diagonal block since the contraction kernel on each summand is zero. Its restrictions are scalar. The binary center is thus a product of $m$ copies of the field with two elements. A basis of its idempotents separates all components by repeated image/kernel splits. A local tensor isomorphism test then checks every recovered block against the donor. Inverting the combined basis maps the generated error sets back to physical coordinates. Interpolating the difference from the original cubic through weight two produces the named quadratic. Center-based multilinear decomposition is established work. [Huang, Lu, Ye and Zhang, Theorem 1.2](https://arxiv.org/abs/2110.07915) · [Recovery and lifting implementation](../experiments/cnf_palette_cubic_sums.py)

The 66,181-byte proof cost **4,628,983 logical operations and 171,945 peak words** to load, check and extract the 88 donor seeds. Fresh local nearest search alone cost 20,974,500 operations. Both begin with the donor law. Finding the proof offline solved ten linear programs and reconstructed their solutions exactly. One separate discovery run took 66.25 seconds and peaked at about 1.45 GB, beyond the online storage cap. Two independent runs reproduced the saved certificate byte for byte. [Offline resource measurement](../experiments/results/cnf-palette-cubic-sums/discovery-resources.json)

| Target with withheld blocks | Acquire cubic law | Recover blocks | Recovery peak words | Check one named lift against original source |
|---|---:|---:|---:|---:|
| 14 inputs, mixed truth table | 211,440 | 883,489 | 112,266 | 81,908 |
| 21 inputs, mixed polynomial | 107,397 | 4,525,462 | 110,430 | 358,090 |
| 28 inputs, mixed polynomial | 255,424 | 23,506,556 | 142,502 | 1,032,518 |
| 35 inputs, shuffled polynomial | 19,392 | 3,223,536 | 187,551 | 2,359,140 |

On the 14-input table, factoring the donor polynomial, loading and verifying its certificate, acquiring the target law, recovering its blocks, lifting the first requested quadratic and checking its identity together cost at most 5,924,593 operations. This uses the largest of the ten measured lift costs as an upper bound and includes the donor setup on first use.

Each row used the same 24-million-operation and 500,000-word caps per operation. The identity check compares the generated error with the source at all inputs of weight at most three. This determines equality of two degree-at-most-three Boolean polynomials on the whole cube. We also checked up to ten distinct physical lifts pointwise on each full cube in the cases through 16 inputs. Dense mixing at 35 inputs reached the work limit during recognition. A cross-block perturbation on 14 inputs declined. Direct nearest enumeration exceeded the allowance on all these seven-bit-block products. At the raw SAT entry point, a 12,400-clause disjoint-triples control agreed with Z3 on 90 pin queries and returned 72 checked models. Recovering two smaller blocks from its compiled law generated exactly the same 64 named explanations in 5,336 setup operations, compared with 328,753 for direct nearest search. These explanation costs are additional to SAT compilation and answering pins. The 14-variable and larger results begin with supplied tables or polynomials. [Complete costs, inputs and controls](../experiments/results/cnf-palette-cubic-sums/build.json)

## Next question

Which other cubics admit a separation certificate? To search for a counterexample to universal multiplicativity, test a pair in which neither member has a certificate. On an even number $r$ of bits, suppose the sign Walsh transform of a cubic $f$ equals $2^{r/2}(-1)^g$ for a cubic $g$. The joint candidate with cross term $x\cdot y$ then has correlation $2^{3r/2}$ by direct summation. A certified $M(f)M(g)$ below this value would establish an advantage from coupling. Failure to find a certificate or such a witness leaves the new case open.

## Reproduction

The measurements use the ordinary repository environment with Z3. Rediscovering the certificate also requires NumPy and SciPy. LP implementations may choose different valid rational witnesses.

~~~sh
python3 -m unittest solver.test_cnf_palette_cubic_sums
python3 -m experiments.measure_cnf_palette_cubic_sums /tmp/cubic-sums.json
cmp /tmp/cubic-sums.json experiments/results/cnf-palette-cubic-sums/build.json
python3 -m experiments.audit_cnf_cubic_sum_certificate experiments/results/cnf-palette-cubic-sums/walsh-certificate.json /tmp/cubic-audit.json
cmp /tmp/cubic-audit.json experiments/results/cnf-palette-cubic-sums/audit.json
OPENBLAS_NUM_THREADS=1 python3 -m experiments.find_cnf_cubic_phase_certificate /tmp/cubic-walsh.json
cmp /tmp/cubic-walsh.json experiments/results/cnf-palette-cubic-sums/walsh-certificate.json
~~~
