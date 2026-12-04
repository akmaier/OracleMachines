# When one shared parity suffices for exact completion counts

One reusable rule counts satisfying completions in two branches when a single binary parity accounts for all dependence between the surviving cubic blocks. The rule discovers that parity from the factor masks after the physical input bits have been fixed. In the largest test, 128 blocks on 384 input bits had 127 independent relations after conditioning. The recovered separator was a parity of 83 physical bits. Summing its two branches gave the exact count across $2^{257}$ possible completions. [Implementation](../experiments/cnf_cubic_block_counts.py) · [Measurements and exact integers](../experiments/results/cnf-cubic-block-counts/build.json)

## What the counter receives

A block is the indicator that up to three specified binary parities take their required values. The output is the XOR of all block indicators and an optional constant. The same mask-and-syndrome representation is emitted by the [two-product recognizer](two-hidden-cubic-products.md). The counter accepts shared, duplicate, contradictory and empty equations. It also accepts a square-free polynomial of degree at most three in the physical coordinates through `count_anf`. This entry restricts and cancels monomials, then uses their ordinary product representation. Costs can differ considerably between descriptions of the same predicate.

Substitute the fixed bits and reduce each block's augmented linear system. Remove impossible indicators and fold constant indicators into the output bit. Let $d_i$ be the remaining rank of block $i$, $D=\sum_i d_i$, $r$ the joint rank of the free-coordinate masks and $h=D-r$. With $f$ free physical bits, each attainable joint syndrome occurs $2^{f-r}$ times. Inside each block exactly one local syndrome triggers its indicator. The parameter $h$ counts linear relations between local coordinates after all within-block relations have been removed.

## Why two branches can handle growing rank

Suppose a nonzero parity $p$ belongs to the row spaces of $t$ blocks. On fixing $p$ to either side, the joint image dimension drops from $r$ to $r-1$. Each of these $t$ blocks loses one local dimension, and the other projections retain their dimensions. The joint image lies inside the product of the local images. Thus $r-1\le D-t$, or $t\le h+1$. **Equality certifies independence on both slices** because the affine joint image and its containing product have the same dimension. A rank-three block offers only seven nonzero candidate parities. Enumerating their physical masks and multiplicities finds every candidate for equality in at most seven occurrences per block. Invertible changes of coordinates preserve the criterion.

Compute the difference between the even- and odd-output counts on each slice. A local block of size $S$ contributes $S-2$ if its single triggering syndrome survives and $S$ if it is excluded. On an incident block $S=2^{d_i-1}$, and the combination of local equations yielding $p$ gives its required value. On every other block $S=2^{d_i}$. Multiply these differences inside each slice, add the two results, and apply the constant bit and physical multiplicity. Finding the hidden parity and reducing the equations are charged once per query. The two branches share the resulting description.

## The general bound

There is a second exact route when a single separator does not suffice. Let $L$ be the attainable linear image in $D$ local bits. Its indicator equals $2^{-h}$ times the sum of the $2^h$ binary characters orthogonal to $L$. For one block with required syndrome $b$, the character sum of its signed indicator at frequency $a$ is $2^{d_i}[a=0]-2(-1)^{a\cdot b}$. For each joint character, multiply the local sums and average over characters to obtain the output bias on $L$. Alternatively enumerate the $2^r$ attainable syndromes directly. Selecting the smaller route takes $2^{\min(h,r)}$ states. Gray order generates successive states with one XOR and polynomial storage.

For $m$ active blocks each enumerated state uses $O(m)$ block operations. With $n$ physical bits, elimination uses at most $O(D\min(D,n))$ row XORs on masks or provenance vectors of up to $\max(n,D)$ bits. Building the image basis or its relations also takes polynomial work. The character sum uses signed integers of $O(D+h+1)$ bits, and the physical answer uses at most $f+1$ bits. The optional state cap is applied after preprocessing and separator discovery. A capped query reports the required enumeration size without starting it. Exact counting on unrestricted families of these conditioned predicates is already #P-hard, even with the recipe supplied. [Independent-set reduction and exhaustive graph controls](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

## Measurements and exclusions

Each fixture starts with independent triples. Some first-factor coordinates are XORed with an anchor in another block, then the original coordinates of those factors are pinned. In a star they share one anchor. In a matching each pair has its own anchor. Invertible shears mix the free input coordinates. We also permute physical labels, reorder blocks and factors, and change affine offsets. The counter gets the resulting masks and pins. The generating anchors are withheld. An independent reference sums over the single anchor per star or per pair and multiplies the differences across independent components.

| Same 128 blocks and state cap of 4,096 | Coupling rank | States needed by rank alone | States visited by the counter |
|---|---:|---:|---:|
| One shared parity | 12 | 4,096 | 2 |
| Twelve separate shared parities | 12 | 4,096 | 4,096 |
| One shared parity | 13 | 8,192 | 2 |
| Thirteen separate shared parities | 13 | 8,192 | 0, over cap |
| One shared parity | 127 | $2^{127}$ | 2 |

Across seven block counts from 2 to 128, the counter completed all 43 star fixtures and 18 of 21 matching controls. The rank-only baseline completed 35 of the 43 stars. Three matching fixtures with 13 independent pair relations exceeded the cap. The reference construction counts these by handling each pair separately, so these misses identify an implementation opportunity. A further 1,000 random queries with overlapping and possibly dependent masks agreed with exhaustive physical counting and with the ordinary polynomial entry. They exercised all three routes. [Reproduction driver](../experiments/measure_cnf_cubic_block_counts.py) · [Tests including all partial assignments of small fixtures](../solver/test_cnf_cubic_block_counts.py)

On the four-block, two-pin star, both the new route and the rank-only baseline received the same recipe. The two-branch version took 26 μs against 18 μs for the four-character baseline. Searching for the separator cost more than it saved on this small input. Physical enumeration on the same recipe took 1.4 ms for 1,024 labels. Starting from the expanded 123-term polynomial also took 1,024 states. On the six-bit, two-block input with both products withheld, cold factor recovery followed by counting used 20 ms and about 2 MB of traced Python allocations. Counting directly from the same 12-term polynomial took 42 μs and 32 states. The recovered products also passed the existing witness check. The 384-bit supplied-recipe query took 2.2 ms and 298,064 traced bytes. Timings are individual local runs. Allocation peaks come from separate replays and exclude input construction. [Machine results](../experiments/results/cnf-cubic-block-counts/build.json)

These are exact counts for a single Boolean predicate. The 128-block benchmark supplies the product description. Discovering and certifying the corresponding complete predicate from an arbitrary input encoding has its own cost. The next test is to recover independent components of the relation space after recoding and count each separately. The matching controls give a known answer at every size and a case where one global separator fails.

```sh
python3 -m experiments.measure_cnf_cubic_block_counts /tmp/cubic-counts.json
python3 -m unittest solver.test_cnf_cubic_block_counts
```
