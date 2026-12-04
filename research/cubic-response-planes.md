# Recovering a group when no block identifies it alone

The conditional model counter recovered the hidden groups and returned exact counts on all 88 new two-relation cases under the 4,096-state cap. The previous short-relation route finished 48. In the largest case the input consisted of 1,024 shuffled cubic blocks on 3,006 physical coordinates. The new route recovered 32 groups, derived the two equations connecting them, and counted in 516 states. Each block supplied three affine factor masks and a target. Both the generating memberships and the crossing equations were withheld. [Matched measurements](../experiments/results/cnf-cubic-response-planes/build.json) · [Earlier single-relation construction](cubic-short-relations.md)

## What survives a change of basis

Let $K$ be the space of dependencies among all the factor rows after conditioning and removing dependencies within a block. Write a basis of $K$ as matrix rows. For each block $i$, form the span $S_i$ of its matrix columns in the dual space $K^*$. A dependency touches $i$ exactly when some vector in $S_i$ evaluates to one on it. Replacing the dependency basis applies the same invertible map to every $S_i$. Replacing a block's local basis preserves its span. Invertibly relabeling physical coordinates preserves the dependencies.

The counter first tries to group each block by the unique smallest observed subspace it contains under inclusion. Two different minimal choices make this proposal ambiguous. A second rule joins blocks sharing any two-dimensional subspace (a plane). A binary block of rank at most three contains at most seven planes. Indexing the planes gives the connected components directly. The counter prices candidate partitions from the ranks of the actual physical masks and uses the existing signed-sum algorithm to evaluate an accepted partition. [Implementation](../experiments/cnf_cubic_block_counts.py) · [Interface certificates and count formula](cubic-block-interfaces.md)

**All-size construction.** In each of $g$ groups of $L$ blocks, give the first factor of every block one common XOR check and the second factors a separate XOR check. Use the third factors for $q$ independent crossing equations. Each third factor participates in at most one equation in the fixtures. In dependency coordinates the first two checks give the group a private plane $E_g$. Every response space in the group contains $E_g$ and has at most one extra direction, drawn from the common crossing space. Different groups share at most one dimension. Consequently the plane rule joins precisely the intended groups. The argument also covers any arrangement in which shared planes connect each group and intersections across groups have dimension at most one.

When every block takes part in one of two crossings, the observed spaces in a group are $E_g+\langle t_1\rangle$ and $E_g+\langle t_2\rangle$. Neither is contained in the other. Their intersection identifies the group even though $E_g$ is absent from the observed list. At 32 groups, containment alone proposed 64 groups. Plane intersection recovered all 32. Each group has two internal checks and takes four local counting states. The interface therefore costs $2^q(1+4g)$ states, with polynomial work per state. One fixed rule covers growing $g$ and $L$ for fixed $q$.

## Charging discovery and verification

A cheap certificate can eliminate the earlier physical pair-XOR search. Collect the dual vectors that appear in at least four distinct block spaces. If they span $K^*$, every nonzero dependency evaluates to one on at least one of them. It must therefore touch at least four blocks. Gaussian elimination verifies this condition. It skipped all **25,686,528** global pair probes at 1,024 blocks. Local plane enumeration still performs up to 21 pair comparisons per rank-three block.

The recorded wide run took 0.58 s from masks to count, versus 0.57 s with just the memberships supplied. The short-relation route spent 5.46 s and declined at its $2^{66}$ estimate. Each route peaked at 9.37 MB of traced Python allocations. A standalone pass computing the response spaces and their plane components took 0.30 s. Independently checking the returned memberships, crossing equations and cut rank took 0.42 s. These two timings include their own linear algebra and are separate from the end-to-end times. Storage includes the elimination data, up to three dependency columns per block, and at most seven indexed planes per block.

The reference computes signed local syndrome tables, enforces both internal checks and combines groups by XOR convolution. Serial and balanced compositions agree. At 32 groups the outer composition depths are 31 and 5 for either crossing rank. Fourteen tiny inputs were also exhausted over physical assignments. The new default reproduced 308 earlier counts and recovered the four earlier single-line families within the supplied-group state costs. [Reproduction driver](../experiments/measure_cnf_cubic_response_planes.py) · [Independent subspace and budget tests](../solver/test_cnf_cubic_block_counts.py)

## Where joining every plane loses the partition

On a $g$-by-4 grid, cell $(i,j)$ has response space $\langle u,e_i,t_j\rangle$, with all $1+g+4$ directions independent. Two cells in the same row share $\langle u,e_i\rangle$ and two in the same column share $\langle u,t_j\rangle$. Every observed space is minimal. Containment gives only singletons, while joining every shared plane gives the entire connected grid. Supplying the rows leaves five crossing checks and one internal check per row.

| Rows | Default counting estimate | Counting states with rows supplied |
|---:|---:|---:|
| 4 | 512 | 288 |
| 8 | 8,192 | 544 |
| 16 | 2,097,152 | 1,056 |
| 32 | 137,438,953,472 | 2,080 |

The default declined both tested affine sides at 8, 16 and 32 rows. Selecting disjoint sets of blocks incident to individual planes is the next test. Here each complete row and each complete column is already visible as one such set. The outstanding cost is selecting a covering partition before the counting budget is spent. The results characterize these recognizers on supplied cubic blocks. Acquiring the blocks from a general predicate and extending coverage to arbitrary SAT remain separate questions. [Today's external review and input-model boundary](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

```sh
python3 -m experiments.measure_cnf_cubic_response_planes /tmp/cubic-response-planes.json
python3 -m unittest solver.test_cnf_cubic_block_counts
```
