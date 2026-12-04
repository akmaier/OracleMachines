# Recovering a crossing parity from the final block masks

The counter recovered all **48 previously over-budget counts** on the 216-query direct-sum panel. We first applied every pin, adjusted the affine targets, removed the pinned coordinates, and passed only the resulting block masks and targets. The solver received neither the original groups nor the crossing equation. When one equation connects all 128 pairs, it now visits **514 states**. The previous direct-sum rule priced the same query at $2^{129}$ states. [Original panel](cubic-block-components.md) · [Implementation](../experiments/cnf_cubic_block_counts.py) · [Exact counts and certificates](../experiments/results/cnf-cubic-block-interfaces/build.json)

## What survives after the pin

Every active block is an indicator of at most three affine equations. Enumerate the at most seven nonzero linear parities in its row space. Join blocks that contain an equal physical parity and take connected components. This gives candidate groups even when the finest independent partition contains just one component. The construction is invariant under invertible changes of physical coordinates and under rebasing the equations within a block.

Here is an all-size sufficient condition. Suppose the overlap graph within each intended group is connected before the crossing equations are imposed. Suppose also that every nonzero combination of the new equations, expressed on the product of those independent group images, involves at least three groups. Then all projections onto one or two groups are still surjective. No pair of previously independent groups gains a common nonzero parity, and existing within-group intersections survive. The overlap graph therefore recovers precisely the groups. One crossing equation touching three or more independent pairs has this property. The two-equation controls use two independent private directions per group, so all three nonzero combinations have full group support.

## Certifying and using the interface

For group $G$ take an independent basis of its physical masks and denote its rank by $r_G$. Let $r$ be the joint rank and $q=\sum_G r_G-r$. Elimination on the concatenated local bases gives exactly $q$ independent crossing equations. Each certificate lists the original block indices of every group and a physical parity from each group for every equation. Those parities XOR to zero. A verifier checks local span membership, independence of the equations in the product space, and the rank difference $q$. Together these checks establish that all crossing constraints are present.

For any cut into sides $A,B$, XOR the physical fragments on side $A$ for each certificate equation. These parities span the intersection of the two side spans. Every common parity has a representation on each side, whose difference is a crossing relation. We independently compared this recovered rank to $r_A+r_B-r$ on a cut splitting the participating groups. The one-equation examples measured width one, and the two-equation controls measured width two. The quantity $q$ prices the full partition. A particular cut can have smaller width.

Let $S_G(a)$ be the signed sum over the attainable local syndromes $z$, with sign $(-1)^{f_G(z)+a\cdot z}$. Average over all XOR combinations $c$ of the crossing equations. The global even-minus-odd count on the attainable image is

$$
B=2^{-q}\sum_c\prod_G S_G(c_G).
$$

For a compatible tuple of syndromes the averaged character is one. On an incompatible tuple two opposite contributions cancel. With $f$ free physical bits and output constant $b$, the physical model count is $2^{f-r}(2^r-(-1)^b B)/2$. The same character, image and shared-parity methods used in the previous counter evaluate the local signed sums with the extra sign. Tests checked every local frequency against direct enumeration on examples for all three methods. [Local signed-sum and exact budget tests](../solver/test_cnf_cubic_block_counts.py)

For local enumeration costs $s_G$ the implementation charges **$2^q(1+\sum_G s_G)$ states**, including the outer channels and every repeated local evaluation. It keeps a previously available route if that route uses fewer states or ties. At $g$ pairs with one internal relation per pair, $s_G=2$, giving $2(1+2g)$ states for one crossing equation and $4(1+2g)$ for two. The description of the rule is fixed. The number of groups and applications can grow. With 128 pairs these costs are 514 and 1,028.

Acquisition includes enumerating local spans, building the overlap graph, performing both local and joint eliminations and pricing the competing plans. Storing the certificate takes at most $qg$ physical masks. Channels are generated in Gray order. Local states and outer products are streamed with polynomial working space, including the elimination data, equation masks and signed integer accumulators. Each channel multiplies one local result per group. The implementation charges preprocessing even for a query that exceeds its enumeration cap.

## Measurements and the remaining gap

| Input, with the factor masks supplied | Direct-sum scheme | With group discovery | With group memberships supplied |
|---|---:|---:|---:|
| 216 archived queries, counts within 4,096 states | 168 | 216 | 216 |
| 30 new paired-block controls, one or two crossing equations | 12 | 30 | 30 |
| 30 new three-block controls, one or two crossing equations | 12 | 12 | 30 |

On the archived panel the new route was selected 80 times. The independent reference also computes every count directly from the generating groups and compares serial and balanced composition. At 128 groups it keeps two or four signed totals at depths 127 and 7 respectively. The same-cap supplied-membership counter gets only the group indices as extra input and derives its own equations. [Generator, reference and rank checks](../experiments/measure_cnf_cubic_block_interfaces.py)

On the eight-pair, one-equation case all three counters finished. The direct-sum route took 0.55 ms, discovered groups took 0.25 ms, and supplying the partition took 0.22 ms. With 128 pairs and one equation, the latter two returned exact counts in 25.11 ms and 24.50 ms. The direct-sum route reported an over-budget estimate in 14.41 ms. Peak traced allocations were 817,692 bytes on each wide run. The profiles cover planning and counting from identical final masks. Fixture construction and independent checking run separately. [Local timings and allocation measurements](../experiments/results/cnf-cubic-block-interfaces/build.json)

The three-block controls expose the recognition gap. Inside each group the three blocks carry directions $a$, $b$ and $a+b$ respectively, with two private directions per block. Every pair of block spaces intersects trivially, even though the three blocks have a joint relation. With crossings touching at least three groups, overlap discovery sees only singletons. At 128 groups and one crossing equation it falls back to $2^{129}$ states. Giving it the group memberships yields the correct count in 514 states.

Six small controls were also checked by exhaustive physical enumeration and from the expanded polynomial with all factor masks withheld. The polynomial entry required 8,192 or 16,384 states. It matched the counts at that larger limit and declined at 4,096. The wide results concern supplied affine blocks. The earlier independent-set reduction establishes #P-hardness for arbitrary restrictions. [Input-model comparison](../experiments/results/cnf-cubic-block-interfaces/build.json) · [Counting reduction](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

**Next test.** Search for relations on three block spaces by indexing nonzero local parities and looking up the XOR of two. Test whether this recovers the missed groups when every external relation has support at least four. A crossing equation on exactly three groups provides a control in which joining every detected triple can merge genuine groups. Measure discovery cost and charge all candidate joins before selecting a counting route.

```sh
python3 -m experiments.measure_cnf_cubic_block_interfaces /tmp/cubic-interfaces.json
python3 -m unittest solver.test_cnf_cubic_block_counts
```
