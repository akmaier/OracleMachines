# A single guarded group with odd cycle transversal exactly r, for every r

Claude Code constructed the family in this note. The verification also checks uniqueness, recovery of the complementary assignments under signed renaming, and a seed for which one of those assignments is absent. [Experiment](../experiments/claude_growing_guarded_packing.py) · [Recorded source hashes, triangle witnesses and results](../experiments/results/cnf-growing-guarded-packing/summary.json)

## Construction

Fix a positive integer $r$ and put $t=2r+2$. Start from the width-three guarded construction `matching_copy(seed, holes=r, twins=t)`. We first use either the empty SAT seed or the UNSAT cube on three variables. The first private group has $t$ bits. A port's demand type is the set of signed values it requires on these bits. Two types conflict exactly when their requirements disagree on at least one bit.

There are $t+r$ positive and $t+r$ negative connector occurrences for the first group before damage. On the positive side, a different connector loses one link for each of the $t$ bits, producing all $t$ positive types that omit exactly one bit. The other $r$ positive connectors receive distinct cyclic half-supports of size $r+1$. On the negative side, $r$ connectors receive the complementary half-supports and $t$ remain full. Ordinary seed and lock occurrences keep their full supports. Thus the group contains the full positive type $P_0$ and its complement $N_0$ for both seeds considered here. The cube also contributes four full-negative seed occurrences. [Guard generator](../experiments/measure_cnf_two_centers.py)

Choose $r$ distinct full-negative connector ports, taking the largest labels first. Reverse the demand on bit $u_k$ at port $k$ from negative to positive and require all other bits negative, giving the mixed type $C_k$. Choose $u_1=1$ and let $Y_1=N_0$. For $k=2,\ldots,r$, let $Y_k$ be a different half-negative type and choose a previously unused $u_k$ in its support. Each half-support has $r+1$ bits, so a fresh choice always exists. At least $t-r=r+2$ full-negative connector ports remain. The positive occurrences are untouched.

Choose distinct $x_k\ne u_k$ and let $X_k$ be the positive type omitting only $x_k$. There are $t$ choices before exclusions. The three types $C_k,X_k,Y_k$ conflict pairwise. The edge $C_kY_k$ is witnessed by $u_k$. The almost-full $X_k$ retains some bit other than $u_k$ and meets every half-support, witnessing the other two edges. Different triples have disjoint vertices. In the fixed seed families there are $5r+4$ distinct types after the edit, and the original CNF size is $O(r^2)$ in literal occurrences.

The two original verdicts hold for every $r$. Set the two connector hubs oppositely to satisfy each connector through a hub port. Independent locks can be satisfied and every chosen ordinary seed port still requires all copies of its seed literal. Conversely, every model enables at least one such ordinary port per seed table. Reading one copy per variable then satisfies the seed. [Selector construction and lifting argument](selector-projection.md)

## Minimum deletion and uniqueness

For every $r\ge1$, deleting the mixed types makes the group's conflict graph bipartite because all remaining types have a consistent sign on their shore. The $r$ vertex-disjoint triangles force at least $r$ deletions. The minimum, also called the odd cycle transversal number, is therefore exactly $r$. This lower bound applies to rules that remove types to make the conflict graph bipartite. An assignment branch or another representation can resolve multiple conflicts at once.

**The minimum set is unique for every $r\ge2$.** At least one of the $t$ almost-full positives survives a budget of $r$ deletions. Every such positive is adjacent to every mixed type, and the mixed types form a clique. Two surviving mixed types would form a triangle with that positive. If exactly one mixed type $C_k$ survives, the other $r-1$ mixed types already used all but one deletion. Both $N_0$ and some half-negative type are adjacent to $C_k$. For $k\ge2$ use $Y_k$. For $k=1$, the complement of the second cyclic positive half-support contains bit 1. Both negative neighbors are adjacent to every almost-full positive, so deleting just one further vertex cannot break all remaining triangles. Every minimum set must therefore delete all mixed types.

At $r=1$, the sole half-negative support omits bit 1. The only negative neighbor of $C_1$ is $N_0$. Removing $N_0$ lets $C_1$ join the negative shore. Removing $C_1$ also works. Any other single deletion leaves both types and at least one of their common almost-full positive neighbors. There are exactly two minima.

## Recovering the complementary pair

The experiment finds private groups from the longer-clause variable scopes and binary implications, builds each graph in the original input coordinates, and selects the sole nonbipartite group. In this group it collects all observed full demand types and looks up the signed complement of each. It uses no renaming key to perform this search.

For the empty and cube seeds, $\{P_0,N_0\}$ is the unique such pair for every $r$. The only other full types are the $C_k$, with one positive bit each. Their complements have $t-1$ positive bits and one negative, which is absent because $t\ge4$. Each partial pure type agrees with one member of the pair, whereas a mixed type agrees with neither. This identifies the $r$ exceptions without guessing a deletion set. Only after discovery does the checker use the generator's signed permutation to verify the planted witnesses. In a group with $T$ explicit types of width at most $t$, hashing the full types and their complements costs $O(Tt)$ expected literal operations after acquisition. Computing the conflict graph and checking its certificates incur separate costs.

The full-pair premise depends on the seed. With the single-clause seed $(-1\lor-2\lor-3)$, the first group has no full-positive seed or lock occurrence. All its positive connectors are already partial. At $r=2$ both presentations retained the packing and the SAT verdict but had zero observed complementary full pairs. Finding the templates in the first two families establishes a recognition result. Using them to decide previously unresolved original CNFs requires a checked SAT route.

## Original-clause verification

| $r$ | Private bits | Source clauses (SAT / UNSAT) | Types | Conflicts | Minimum deletions |
|---:|---:|---:|---:|---:|---:|
| 4 | 10 | 5,448 / 8,426 | 24 | 149 | 4 |
| 8 | 18 | 17,032 / 26,058 | 44 | 517 | 8 |
| 16 | 34 | 59,400 / 90,314 | 84 | 1,925 | 16 |

Each entry was checked in the canonical presentation and the held-out signed renaming 20261206. The checker verifies the disjoint triangles, the residual coloring, the adjacency conditions used in the uniqueness proof, and the source verdict. All twelve graphs in the table are connected and have zero cut edges. For $r=4$ the exhaustive check tested 12,951 subsets per input. The $r=8$ and $r=16$ minima follow from the checked lower and upper certificates. Additional exhaustive controls cover $r=1,2,3$ on both seeds and presentations.

Reproduce with `python3 -m experiments.claude_growing_guarded_packing`. In the JSON, each triangle is represented by three signed source port literals. Each literal identifies one of the three distinct demand types in the original normalized CNF.
