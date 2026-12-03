# How many hidden counters does a four-symbol relation need?

For the complete four-symbol SAT scope relations below, a single algorithm determines the minimum number of independent counts, including the best choice of output. At four inputs, 40,000 of the 65,536 named Boolean corrections require exactly two counts. Under all symbol and shore renamings these 40,000 tables describe 11 distinct types. The five-input edit that defeated the single-counter solver now has a two-counter description. Adding a second edit to the same Boolean correction raises the minimum to three.

The minimum grows without bound. A cycle on $k+1$ shores requires $k$ separate counts whenever $k\ge6$. With the cyclic binding supplied, the same relation has a fixed composition rule with at most 16 states, independent of $k$. This separates a limitation of counting from the number of strategies needed to decide the family.

## What we classified

A scope contains one of four symbols on each of $n=k+1$ shores and forbids giving every selected symbol the same color. In hidden two-bit coordinates $(a_i,u_i)$, the listed scopes have $\bigoplus_i a_i=0$ and $\bigoplus_i u_i=f(a)$. The upper bits $a$ run over the even parity plane. The common decoder tries the three candidate upper-bit partitions of a temporary output and certifies the complete list of $4^k$ scopes. For nonlinear $f$ these partitions are unique up to relabeling the two blocks. An affine correction already has a single-count description. [Source of the four-symbol model and independent background check](pequalnp-watch.md#3-december-2026-noon--recovering-a-counting-rule-under-unknown-names) · [Proof of the partition property](hidden-weight-sets.md)

Omit any one shore, split the $k$ remaining coordinates into nonempty groups and count the ones in each after orienting their upper bits. An arbitrary Boolean function of these counts specifies the low correction, up to affine terms absorbed by the four-symbol bindings. A counter here means the Hamming weight of one disjoint group with unit coefficients. The decision question asks whether some binding, output, grouping and table exist. Input names, output and group sizes are all withheld. Classical Boolean symmetry detection also uses pairwise cofactor comparisons. Our comparisons allow an affine discrepancy and include the temporary output as a vertex of the same parity plane. [Zhang et al., *Generalized Symmetries in Boolean Functions*](https://people.eecs.berkeley.edu/~alanmi/publications/2004/iwls04_symm.pdf)

## One partition gives the minimum for every possible output

For each pair $i,j$ consider the difference

$$D_{ij}(a)=f(a)\oplus f(a\oplus e_i\oplus e_j).$$

Join the pair if this difference is constant on either of the two diagonals $a_i\oplus a_j=q$. Each toggle stays on the even plane, so this test is independent of which bit was initially written as the parity of the others. Looking only at the half with $a_i=0$ counts every toggled pair once.

**Why it works.** Suppose the chosen diagonal is $q$ and its difference is $d$. Take center bits satisfying $c_i\oplus c_j=1\oplus q$ and slope bits satisfying $b_i\oplus b_j=d$. In coordinates $a\oplus c$, swapping $i,j$ acts on precisely that diagonal. Adding $b\cdot a$ cancels the discrepancy there, and everywhere else the swap acts as the identity. Conversely, invariance after any such binding implies the tested constant difference.

In each connected component choose a spanning tree and satisfy its edge conditions successively from a root. Both the center and the slope can be chosen this way, including when either diagonal works. The translated plane can have odd parity at this intermediate step. Ordinary swaps preserve either parity plane. The tree-edge transpositions generate all permutations of the component. Thus every pair in the component is compatible and the components are disjoint cliques. Comparing each new shore with just one representative of each existing component recovers them.

After omitting shore $j$, the admissible groupings are **exactly the refinements of the surviving components**. For sufficiency, adjust only $c_j$ to make the translation even, and discard the slope on $j$. Neither operation changes invariance under swaps of surviving pairs. Every input pattern sharing the group counts is reachable by such swaps. Its correction therefore depends only on these counts. For necessity, any two members of a proposed group admit the signed swap, hence belong to the same component. In particular, with $r$ components the minimum is $r-1$ if the omitted shore was a singleton and $r$ otherwise. To minimize over all outputs, omit any singleton if one exists.

Discovery costs $O(k^2 2^k)$ indexed operations on the supplied quotient. After common acquisition, the implemented route builds a grid for at most two groups and checks the value at every quotient entry. If the counts have group sizes $s,t$, the grid contains $G=(s+1)(t+1)$ reachable cells. For each of three colors the evaluator propagates two bitsets on this grid, one per low parity. Selecting an upper one shifts the bit index by one or by $s+1$ according to its group. The final masks impose the grid correction and the required upper parity. This costs $O(k\lceil G/64\rceil)$ logical word operations with $O(\lceil G/64\rceil)$ working words. The public signed route retains the source, binding and checked-model machinery. Partial signed queries can still run the shared exact search. [Recognizer and evaluator](../experiments/cnf_palette_block_counts.py)

## How much information one scheme can carry

At known input size $k$, put $M=(\lfloor k/2\rfloor+1)(\lceil k/2\rceil+1)$. Two balanced groups with known names already yield $2^M$ distinct relations, since every weight cell occurs. A single equivalence class under arbitrary renaming and reordering contains at most $24^{k+1}(k+1)!$ of them. Conversely, choosing a size for the first group and a grid specifies a type up to those relabelings. Thus for the number $T$ of types representable with at most two counts,

$$ M-\log_2(24^{k+1}(k+1)!)\ \le\ \log_2 T\ \le\ M+\log_2 k . $$

The worst-case information in the type grows as $(1/4+o(1))k^2$ bits. The [single-count type](hidden-weight-sets.md) needs only about $k$ bits. Both families have a uniform recognizer, while the data required to select the specialization grow at different rates.

The same partition algorithm accepts any number of groups. A universal grid evaluator for this family could always assign each surviving input its own counter, producing a $2^k$-cell Boolean table. The two-counter SAT route tests whether at most a quadratic number of cells suffices. Common acquisition still reads a listed source of $4^k$ rows and takes $O(k^2 4^k)$ indexed operations. These bounds describe this source representation and the cost of the resulting evaluator on complete color queries.

## An explicit obstruction and how to avoid it

Let $f(a)=\bigoplus_i a_i a_{i+1}$ around a cycle on all $n=k+1$ shores. More generally, let $A$ be the adjacency matrix of a simple graph and sum the products along its edges over $\mathrm{GF}(2)$. On a fixed pair diagonal, $D_{ij}$ is a constant plus the inner product of $(a_l)_{l\ne i,j}$ with $(A_{il}\oplus A_{jl})_{l\ne i,j}$. The other bits have fixed parity and are otherwise free. This difference is constant exactly when those two neighborhoods agree everywhere or differ everywhere outside the pair. A cycle on $n\ge7$ has a distinguishing neighbor for every pair. At most four other vertices appear in the union of the two neighborhoods, leaving at least one of the $n-2$ outside vertices on which they agree. All components are therefore singletons, and every output leaves $k$ required counters.

This behavior is also typical for a uniformly sampled named Boolean correction. For one diagonal, the $2^{k-2}$ disjoint toggled pairs give independent unbiased differences. The probability of a constant is $2^{1-2^{k-2}}$. Taking a union bound over both diagonals and all pairs gives

$$\Pr[\text{any compatible pair}]\le \binom{k+1}{2} 2^{\,2-2^{k-2}}.$$

Already at six inputs at least 99.87% of the named tables require six counts. The estimate applies to uniform truth tables on the even plane.

Restricting to quadratics gives a different distribution. On six free upper bits we checked all 32,768 possible sets of pair coefficients, using an isolated temporary output as a basis. For every set the graph criterion and the full Boolean swap test agreed on every pair. Exactly 10,800 quadratic parts require all six counters, while 464 fit in one or two. Adding any affine part preserves the partition. This gives a concrete test population for a quadratic solver.

For a constructive alternative on the cycle, summarize a nonempty consecutive segment by its first and last upper bits $p,s$, their segment's upper parity $h$, and the XOR $z$ of its low bits and its internal edge products. Concatenate a segment $(q,t,j,v)$ on the right to obtain $(p,t,h\oplus j,z\oplus v\oplus sq)$. Closing the cycle requires $h=0$ and $z=ps$. These four bits give at most 16 states. Complete-color queries propagate subsets of those 16 states for each color. The experiment compared chain and balanced evaluations on identical allowed-symbol sets, with direct enumeration through six inputs. At 256 inputs the two depths were 256 and 9, with the same peak of 16 reachable states. This diagnostic receives the order and symbol binding. Recovering a cheap alternative from raw input is the next question.

## Exhaustive census and signed SAT measurements

The independent census enumerates every omitted shore, group partition, upper translation and grid on up to four input bits. It constructs all table values as the span of disjoint weight-cell indicators and accounts for the arbitrary affine low term. Verification compared the complete set of admissible role and partition choices for every Boolean table. For each affine class it also checked the production descriptor whenever the minimum was at most two. Separate orbit enumeration used all even translations, adjacent shore transpositions and affine low terms to count inequivalent types.

| Minimum counters at four inputs | Named Boolean corrections | Inequivalent types |
|---|---:|---:|
| 1 | 3,648 | 6 |
| 2 | 40,000 | 11 |
| 3 | 15,360 | 2 |
| 4 | 6,528 | 2 |

Of 96 shuffled scope lists at three through six inputs, 32 recovered a single counter and 28 recovered two. Every accepted descriptor regenerated every row. The other 36 either needed more counters or failed the shared four-symbol form. With the Boolean quotient supplied, the tests reached 14 inputs and 16,384 entries.

With four inputs and quotient entries 1 and 3 flipped in the weights-0-and-3 profile, every two-counter description must omit the first former input. It is the only singleton among the five shores. Increasing to five inputs while keeping those two edits yields four shore groups, three of them singletons. Any output leaves at least three input groups. The scope ledger records the selected output and recovered groups in the planted coordinates only after discovery.

All three routes received the same raw CNFs, pins and per-request caps of 24,000,000 operations and 500,000 words. All 810 signed answers agreed with Z3, and all 600 positive models per route satisfied every original clause and pin. The table includes setup and 90 checked queries per case.

| Input and correction | Explicit operations | Single-counter route | Two-counter route |
|---|---:|---:|---:|
| Five, previous asymmetric edit | 17,027,159 | 17,608,068 | 5,920,098 |
| Five, two-group grid | 15,863,664 | 16,444,493 | 5,684,295 |
| Five, second edit requires three counts | 16,403,978 | 16,985,847 | 16,983,839 |
| Five, single-counter overlap | 16,722,586 | 5,841,557 | 5,840,691 |

On the previous asymmetric edit, explicit factors took 14,344 words and the recovered factors took 52. The complete retained profiles including the source took 49,616 and 35,324 words respectively. Setup increased from 510,648 to 1,090,845 operations. On six-input raw CNF with 12,400 clauses, all routes requested 1,656,320 words in the common decoder and exceeded the budget. The six-input scope and larger quotient results start after that decoding step. [Deterministic ledger](../experiments/results/cnf-palette-block-counts/build.json) · [Six-run timing samples](../experiments/results/cnf-palette-block-counts/timings.json)

From the repository root, run `python3 -m experiments.measure_cnf_palette_block_counts /tmp/block-counts.json` to reproduce the census, controls and operation counts. Add `--timings` for wall-clock comparisons. [Current investigation priorities](structural-reuse-priorities.md)
