# A quadratic with exact exceptions covers a larger SAT family

One rule recovers a quadratic background and every exceptional value when at most one eighth of the Boolean correction table has changed. At the one-eighth boundary there can be **eight different backgrounds**. Eight one-entry probes suffice to find them all at every input size. Any one of the checked descriptions gives identical answers on the original relation. With six inputs and seven scattered changes, acquisition and 90 checked queries cost 22,529,280 logical operations, versus 70,243,775 with explicit factors. With eight changes and eight valid backgrounds the totals were 25,866,940 and 78,738,003. [Reproducible results](../experiments/results/cnf-palette-quadratic-edits/build.json)

## Which input the rule covers

Write the two bits of each four-symbol shore as upper and low. A listed tuple is forbidden from being monochromatic when its upper bits have even parity and its low bits have parity $f(x)$. Here $x$ consists of the $k$ free upper bits, with $N=2^k$ possible values. The previous acquisition recovers these coordinates from shuffled scope rows, tries the possible upper partitions and verifies every original tuple. The new condition is $f(x)=Q(x)\oplus [x\in E]$, where $Q$ is quadratic over $\mathrm{GF}(2)$ and $|E|\le N/8$. The set $E$ belongs to the resulting relation. An edit of one Boolean entry changes an entire block of original scope rows. An isolated edit to one scope row can violate the two-bit model. [Input representation and degree invariance](hidden-quadratic-scopes.md)

Changing output or relabeling the upper coordinates induces an invertible affine map on the even plane. Low-symbol swaps add affine functions. These operations preserve degree at most two and Hamming distance to a quadratic. A nonlinear correction fixes its upper partitions up to complements, since any alternative parity equation using one low bit must use every low bit and would force the correction to be affine. Thus the existence of the description survives all shore and symbol relabelings. Today's external comparison motivated withholding names and distinguishing several equally valid explanations. [Noon review of alphaXiv and PEqualNP](pequalnp-watch.md#3-december-2026-noon--recovering-a-counting-rule-under-unknown-names)

## Exact recovery, including ties

A nonzero multilinear Boolean polynomial of degree at most $d$ on $s\ge d$ bits has at least $2^{s-d}$ ones. For a nonconstant polynomial, differentiate in a variable on which it depends. The derivative has degree at most $d-1$. Each one of the derivative contributes one one across a pair of original points. Induct on the degree, starting with the constant one. A product of $d$ independent bits attains the bound. In particular two distinct quadratics differ in at least $N/4$ places.

For each pair of input coordinates, the cube partitions into $N/4$ disjoint square faces. A quadratic's parity on each such face equals the coefficient of that pair. Each discrepancy can change at most one vote. Below $N/8$ discrepancies all pair coefficients have strict majorities. Subtract the quadratic part, recover each linear term by votes on disjoint edges, then the constant by a majority over points. Compare the reconstructed polynomial to every input entry and retain the discrepancies. This is Reed's majority-logic decoding applied to the Boolean quotient. [Reed's original paper](https://doi.org/10.1109/TIT.1954.1057465)

At exactly $N/8$, a strict majority still forces its coefficient. If every pair has a strict majority there is at most one candidate. If a pair ties, choose one face voting zero and one voting one. For **each** admissible quadratic, the $N/8$ faces voting against its pair coefficient must each contain one error. That uses its entire error budget. Exactly one of the eight selected positions is therefore an error for that candidate. Flip each selected position in turn, use the strict decoder, undo the trial flip in the discrepancy vector and verify the resulting distance. This recovers every admissible quadratic in at most eight probes, after the initial vote. If several descriptions exist, the signed solver takes the first verified one. The list audit keeps all descriptions and charges their storage. [Implementation](../experiments/cnf_palette_quadratic_edits.py)

The bound of eight is sharp. Two candidates at radius $N/8$ have disjoint discrepancy sets, by the minimum distance $N/4$. For an example attaining eight, add $x_1x_2x_3$ to a quadratic $Q$. In the first three bits the change is supported on the single point $111$. Besides $Q$, add to $Q$ the indicator of any affine line through $111$ in $\mathrm{GF}(2)^3$. Each of the seven lines is given by two affine equations, so its indicator is quadratic. Each candidate misses one different three-bit pattern. Extra input bits can be arbitrary.

### Exactly one, two or eight backgrounds

After finding a first background $Q$ at the boundary, let $E$ be its discrepancy set. Another candidate $Q'$ must differ from $Q$ on exactly $N/4$ points, including all of $E$. A quadratic of weight $N/4$ is the indicator of an affine subspace of codimension two. To see this, take a variable with nonconstant affine derivative. The derivative is one on half the input pairs, which already account for all $N/4$ ones. The polynomial vanishes outside that derivative hyperplane. Use its affine equation as a coordinate. The multilinear polynomial is divisible by that coordinate and its remaining factor is affine. The converse follows by multiplying two independent affine tests.

Consequently all alternatives are $Q$ plus the indicator of a codimension-two affine subspace containing $E$. Its new discrepancy set is the symmetric difference of that subspace and $E$. Compute the affine span of $E$ with binary elimination. Its dimension is at least $k-3$ because $|E|=2^{k-3}$. In codimension three there are seven containing codimension-two subspaces, in codimension two there is one, and in smaller codimension there are none. **The only possible list sizes are one, two and eight.** Store an origin and at most seven pairs of normal vectors to generate every alternative. The additional work is $O((t+1)kL)$ with $L=\lceil(k+1)/64\rceil$, using $O(kL)$ scratch words. On all 30,720 boundary tables at four inputs the generated error sets matched the full codebook. Independent six-input searches exhibited all three list sizes.

At the 18-input cubic midpoint, the first description took 11,749,693 operations. All eight backgrounds in the shared representation took 13.60 million operations in total and peaked at 479,966 words. Asking the probe decoder to materialize every candidate separately hit the 24-million-operation cap. The compact result describes every background and every corresponding exact discrepancy set while retaining one list of 32,768 exceptions. [Signed and supplied-quotient results](../experiments/results/cnf-palette-quadratic-edits/build.json)

The quotient implementation packs table values into machine words. With $L=\lceil(k+1)/64\rceil$ and $B=\lceil N/64\rceil$, a pass costs $O(N+k^2(B+L))$ logical word operations, plus $O(tL)$ to store $t$ exact exceptions. The initial exact fit can also cost $O(NL)$. At most eight additional passes suffice at a tie. Common acquisition still reads $4^k$ listed tuples. In the entry-query model even an exactly quadratic table must be read in full to reproduce its values on the class allowing one edit. An unseen entry could be the exception.

## Answering a complete coloring

For one color, use the quadratic solver's upper-bit restriction, parity pivot and check for a freely selectable low bit. When the low parity is determined for each feasible upper input, the query asks whether a quadratic on an affine cube has a zero after the listed exceptions flip its values. Write $s$ for the dimension of that cube and $t$ for the total exceptions.

- If the background has no zero, one compatible exception creates a zero. Scan the sorted list, reconstruct the omitted parity bit and compare the fixed coordinates.
- If the background has a zero, its set of zeros is the support of a nonzero polynomial of degree at most two. Whenever $2^{s-2}>t$, at least one zero survives.
- In the remaining case, enumerate the cube and evaluate the polynomial with the exact exception lookup. At most $4t$ assignments are visited for $t\ge1$, including the cases $s<2$.

Thus a complete coloring costs $O((t+1)(k+\log(t+1))L)$ word operations. A coefficient graph plus exception list uses $O((k+t)L)$ words. Partial signed pins still use the common exact search, and the benchmark charges model construction and checking against the source. Across all 1,048,576 combinations of local symbol masks for one edited four-input instance, the evaluator agreed with direct intersection of the original tuples. At 1,024 supplied inputs a case with 1,024 exceptions erased the entire zero set on a 12-dimensional restriction. It took 4,596,432 operations. Freeing one more coordinate guaranteed a survivor and cost 154,320 operations. [Restriction and width experiments](../experiments/results/cnf-palette-quadratic-edits/build.json)

## Partition under hidden names

Inside the strict radius the quadratic background is unique. Its isomorphism type is a two-graph on the $k+1$ shores. Once the two-graph is fixed, the remaining data are a set of points of the even plane modulo even translations and automorphisms of that two-graph. Any such translation changes a quadratic only by affine terms, which the low bindings absorb. Conversely the upper partition argument accounts for every available relabeling. Consequently a single edited point adds exactly one new type for each unedited type at every $k\ge4$.

Two edits determine a nonzero difference vector. Their translation class is determined by that vector. Three distinct edits lie in an affine two-plane, and translating their unique missing fourth point to zero leaves the three nonzero vectors of a linear two-plane. The following counts are exact within the strict radius.

| Free inputs | Zero edits | One edit | Two edits | Three edits |
|---:|---:|---:|---:|---:|
| 4 | 7 | 7 | — | — |
| 5 | 16 | 16 | 140 | 460 |
| 6 | 54 | 54 | 990 | 6,860 |
| 7 | 243 | 243 | 12,103 | 185,067 |
| 8 | 2,038 | 2,038 | 272,630 | 9,444,022 |

Burnside's lemma gives these numbers by averaging the fixed two-graphs times the fixed marks over shore permutations. In the isolated-output basis, permuting a pair coefficient gives the edge parity of a permuted triple. The resulting linear fixed-point equations count the fixed graphs. For a permutation $P$ of the even plane, put $F=|\ker(P+I)|$, $G=|\ker(P^2+I)|$ and $H=|\ker(P^2+P+I)|$. There are $F-1$ nonzero fixed vectors. There are $((F-1)(F-2)+3(G-F)+2(H-1))/6$ invariant two-planes. To see the latter, count ordered independent bases for each action of $\mathrm{GL}(2,2)$. The identity fixes both basis vectors. For a transposition, choose a vector fixed by $P^2$ and moved by $P$, and take its difference from its image as the fixed basis vector. For an order-three action choose a nonzero vector annihilated by $P^2+P+I$ and take its image as the other vector. Each plane has six ordered bases. Direct orbit enumeration on relabeled truth tables and marked points agreed through five inputs. [Counting and independent enumeration](../experiments/cnf_palette_edit_types.py)

The closed radius changes the partition because a formula can have several backgrounds. At four inputs all 65,536 Boolean tables qualify. Exactly 2,048 are quadratic, 32,768 have one edit, and 30,720 are two edits away with eight nearest backgrounds each. The complete candidate lists agreed with independently enumerated quadratic codewords for every table. The cross-tabulation counts the 21 types under relabeling, with the best counter grouping allowed to choose its output.

| Nearest edit count | One counter | Two counters | Three counters | Four counters |
|---:|---:|---:|---:|---:|
| 0 | 2 | 4 | 0 | 1 |
| 1 | 2 | 4 | 0 | 1 |
| 2 | 2 | 3 | 2 | 0 |

One rule covers these growing counts. The required instance data can also grow. Even fixing $Q$ and all names, the $\binom{N}{t}$ exception sets of size $t$ produce distinct complete-color answers. Isolate a tuple by coloring its one selected symbol on every shore zero, the remaining input symbols one and the remaining output symbols two. Only the selected tuple can be monochromatic. Thus any standalone exact description needs at least $\log_2\binom{N}{t}$ bits in the worst case, up to rounding for the message convention. When $t$ is a fixed positive fraction of $N$ inside the strict radius, that bound is exponential in $k$. Allowing all local name and shore permutations can remove at most $\log_2(24^{k+1}(k+1)!)$ bits from the counting bound.

## What the raw SAT benchmark paid

Each row charges acquisition and 90 signed queries on the same shuffled CNF. Half the queries leave some vertices unpinned. All routes have 24 million operations and 500,000 logical words per request. Totals span setup and multiple requests.

| Six-input correction, 12,400 clauses | Explicit factors | Up to two counters | Exact quadratic attempt | Quadratic with edits |
|---|---:|---:|---:|---:|
| One edited entry | 68,333,663 | 69,866,924 | 69,865,346 | 22,825,277 |
| Seven clustered edits | 73,358,779 | 74,891,968 | 74,889,972 | 23,662,866 |
| Seven scattered edits | 70,243,775 | 71,777,268 | 71,774,870 | 22,529,280 |
| Eight edits, cubic midpoint | 78,738,003 | 80,271,356 | 80,269,644 | 25,866,940 |
| Eight edits, two-counter grid | 71,780,007 | 23,964,952 | 73,311,130 | 23,937,477 |
| Two disjoint cubic terms | 72,218,104 | 73,751,413 | 73,749,563 | 73,755,038 |

On the midpoint the compact factor including bindings took 83 words versus 61,448 explicit words. The full profile including the source took 149,263 versus 210,628 words. The edited route peaked at 495,189 words. For the grid there was only one admissible background at the same edit count. Exhaustive search over all 4,194,304 named quadratics at six inputs gave exactly the same in-radius lists. For the sum of two disjoint cubic terms the nearest distance was 14 and there were 64 nearest backgrounds. This input used the explicit fallback.

Six alternating-order timing runs on the six-input cubic midpoint gave median setup-plus-checked-query times of 0.354 seconds for the edited quadratic, 1.686 seconds for explicit factors and 1.205 seconds for incremental Z3. [Timing samples](../experiments/results/cnf-palette-quadratic-edits/timings.json)

Across 12 signed workloads all 1,080 decisions agreed with independent Z3, and all 806 positive models per route satisfied the original clauses and pins. Another 512 deliberately isolated tuple queries agreed with explicit factors and the defining truth tables, including 56 answers changed by the edits and 256 checked positive models. The anonymous scope test regenerated all listed rows of all 60 accepted cases and rejected all 12 individual-row controls. The largest raw case remains six inputs under the source-retention cap. The supplied Boolean quotient is a separate access model. At 18 inputs the same budget recovered 32,767 scattered exceptions from 262,144 supplied entries. [Ledger with seeds, costs and access models](../experiments/results/cnf-palette-quadratic-edits/build.json)

## What can be reused at the next degree

The face argument generalizes. For a fixed degree $d<k$, the $2^{k-d}$ disjoint $d$-faces for a monomial vote its top coefficient. At fewer than $2^{k-d-1}$ exceptions all top coefficients are forced. Subtract them and recurse on degree. At equality, a tied vote gives two faces containing $2^{d+1}$ candidate positions between them. The same strict-decoder probes recover every admissible background. The independent list-size bound is $2^{d+1}$ by disjoint discrepancies. A product of $d+1$ independent bits attains it by using the zero polynomial and the indicators of all affine lines through the exceptional point in $\mathrm{GF}(2)^{d+1}$. These line indicators are products of $d$ affine tests. The generated coefficient count, list bound and recognition work depend on the degree, while the recursive instructions stay finite.

The immediate test is degree three on the two-cubic negative control. A sparse monomial representation permits a direct complete-color check after substituting the parity pivot and canceling duplicate terms. Compare the cost of discovering, storing and applying this representation with the bounded exception list, particularly when an affine coordinate change expands a compact description. The measurements here cover degree two and the stated family of complete-color queries. [Research priorities](structural-reuse-priorities.md)

Run `python3 -m experiments.measure_cnf_palette_quadratic_edits /tmp/edited-quadratics.json` at the repository root to reproduce the deterministic results.
