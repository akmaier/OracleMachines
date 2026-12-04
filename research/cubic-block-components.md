# Recovering independent groups of cubic blocks

The three archived matching cases that exceeded the 4,096-state cap now take **27 states each**. They contain 13 coupled pairs among 32, 64 or 128 supplied cubic blocks. The counter gets their shuffled factor masks and the fixed physical bits. It discovers all 13 pairs, spends two states per pair and handles the independent singletons in one additional state. The previous whole-system counter needed 8,192 states on each identical input. [Implementation](../experiments/cnf_cubic_block_counts.py) · [Archived misses and new measurements](../experiments/results/cnf-cubic-block-components/build.json)

## Which partition can be recovered?

After substituting the fixed bits, discard impossible block indicators, fold constants into the output bit, and choose a basis for each remaining block's parity equations. A partition of the active blocks is **independent** if their grouped row spaces form a direct sum. This is equivalent to saying that every choice of one attainable syndrome per group can occur jointly. Offsets determine the triggering syndrome within each block. The partition concerns the full linear information available to those blocks.

There is a unique finest such partition, and Gaussian elimination recovers it in polynomial time.

1. Select a basis from the list of all local rows. For every other row, express it uniquely as an XOR of selected basis rows.
2. Join the block containing that row to the blocks owning its selected summands. Take connected components, keeping the rows of each individual block together.
3. Each component's rows lie in the span of the basis rows it owns, so different components have independent spans. Conversely, each dependent row and the basis rows in its expansion form a minimal linear dependence. Splitting that relation between independent groups would require a proper nonempty part to sum to zero. Minimality forbids this. Every edge used by the construction is therefore forced in any valid partition.

The proof applies after any invertible binary relabeling, permutation of blocks or change of basis inside a block. It also detects a relation of the form $p_1+\cdots+p_t=0$ across $t\ge3$ groups whose pairwise intersections are all zero. Direct tests compared the returned groups with **every possible Cartesian cut** of the actually observed syndromes on 250 small random inputs, including impossible and constant blocks. [Independent partition and budget tests](../solver/test_cnf_cubic_block_counts.py)

## Counting and charging the work

For group $G$, let $r_G$ be its rank, $h_G$ its sum of local dimensions minus $r_G$, and $B_G$ its even-minus-odd count on its attainable syndromes. The previous character, image and shared-parity methods compute $B_G$. Independence makes the global bias the product of those signed integers. If $f$ physical variables are free, $r=\sum r_G$, and the constant output bit is $c$, the exact number of satisfying completions is

$$
2^{f-r}\,\frac{2^r-(-1)^c\prod_G B_G}{2}.
$$

Ignoring the shared-parity shortcut, group enumeration takes at most $\sum_G 2^{\min(r_G,h_G)}$ states. With $g$ groups and maximum local exponent $w$, this is at most $g2^w$. The state budget applies to the **sum**. The planner also retains the old global route whenever its state estimate is cheaper or tied. A budget miss is reported before any enumeration. Independent singleton blocks can all use one zero-character state. The work within that state still grows with their number.

With $D$ local basis rows, elimination retains physical row masks and provenance vectors of up to $D$ bits. There are $D-r$ dependent rows, each with at most $r$ basis summands. Partition discovery walks their set bits and joins the owner blocks using a disjoint-set forest. The group plans repeat elimination on their own rows. Each visited state scans its group's active indicators. Final recombination takes one signed multiplication per additional group, on integers with at most $r+1$ bits for the accumulated bias. No exhaustive table of physical completions or advice about group membership is used.

## One new pin can merge many groups

The panel starts with $g$ pairs of cubic blocks. Each pair shares one parity after its first physical pin. A further physical coordinate represents the XOR of one private direction in each of $t$ pairs. The **same recipe and the same initial pins** are queried before and after assigning this coordinate to zero or one. Physical mixing, local equation changes, affine targets and shuffled block order obscure group membership. The returned partition is checked against the full withheld list of original block identities at every query.

| 128 pairs on 768 physical bits | Finest partition | States needed | Count at cap 4,096 |
|---|---|---:|---|
| Before the additional pin | 128 pairs | 256 | Exact |
| Pin joins 2 pairs | 1 group of 4 blocks, 126 pairs | 260 | Exact |
| Pin joins 10 pairs | 1 group of 20 blocks, 118 pairs | 2,284 | Exact |
| Pin joins 11 pairs | 1 group of 22 blocks, 117 pairs | 4,330 | Over cap |
| Pin joins all 128 pairs | 1 group of 256 blocks | $2^{129}$ | Over cap |

Across **216 queries on 72 recipes**, the algorithm identified every planted partition and returned 168 exact counts under the cap. The previous global scheme returned 48 on the same inputs and cap. The separate reference enumerates 32 assignments inside each planted pair. It carries two signed totals indexed by the parity entering the extra pin, and composes them by XOR convolution. A serial fold and a balanced fold agree on every query. At 128 pairs their depths are 127 and 7 with the same two-entry interface. This reference also checks the cases that exceed the counter's cap. Its input includes the planted grouping and the crossing relation.

On six small queries we additionally checked every physical completion and gave the ordinary polynomial entry only the expanded cubic, with the block recipe withheld. It returned the same counts, visiting 512 or 1,024 states. The supplied recipe needed four or eight. The 768-bit experiment starts with the block masks. The timings and separate Python allocation measurements include restriction, elimination, discovery, planning, counting and recombination, and exclude fixture construction and the independent reference. [Reproduction driver](../experiments/measure_cnf_cubic_block_components.py) · [Per-query results and matched profiles](../experiments/results/cnf-cubic-block-components/build.json)

With 10 pairs and a pin linking two pairs, both routes finished. Grouping took 0.18 ms and 16,124 traced bytes, against 2.07 ms and 27,480 bytes for global counting. With 128 pairs and a pin linking two, grouping returned the exact count in 15.45 ms and 413,168 bytes. The global planner reported its over-cap estimate in 13.63 ms and 865,944 bytes. These are individual local runs. [Matched profiles](../experiments/results/cnf-cubic-block-components/build.json)

**Next conjecture.** A single cross-group equation can destroy every nontrivial direct sum while adding only one bit to the reference computation. Test whether a useful cut with a one-bit interface can be recovered from the final restricted masks alone. Check it by rank, charge the search, and compare with the current direct-sum counter and with the supplied-group reference. The #P-hardness of unrestricted conditioned counting still applies. [Hardness reduction](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

```sh
python3 -m experiments.measure_cnf_cubic_block_components /tmp/cubic-components.json
python3 -m unittest solver.test_cnf_cubic_block_counts
```
