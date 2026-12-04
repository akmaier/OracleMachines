# Finding hidden groups from relations on three blocks

The conditional model counter now solves all 60 paired and three-block controls within the existing 4,096-state enumeration budget. Pairwise discovery solved 42. The 18 recovered queries use supplied cubic factor masks with the group labels and crossing equations withheld. All 216 earlier queries also retain their exact counts within budget. [Earlier controls](cubic-block-interfaces.md) · [Measurements](../experiments/results/cnf-cubic-short-relations/build.json)

## What three blocks reveal

Inside a typical missed group, three blocks contain the physical parities $a$, $b$ and $a+b$. The blocks have trivial pairwise intersections. Together their three parities sum to zero. To find such groups, first join blocks sharing a nonzero parity. For each distinct pair of indexed parities, look up their XOR and join the groups contributing to a zero-sum triple.

The index can omit directions private to a block. Let $U_i$ be block $i$'s row space and $K$ the kernel of the sum map from the direct sum of the $U_i$ to physical parities. The projection of $K$ onto block $i$ equals $U_i\cap\sum_{j\ne i}U_j$. A projected relation expresses its local parity using other blocks, and every such expression gives a relation. Projecting a basis of $K$ therefore retains every parity that could participate. Each block contributes at most seven nonzero values. With $P$ distinct values the scan probes $P(P-1)/2$ pairs, retaining the index and component labels without storing the pair sums. Packed-mask arithmetic also depends on physical width. [Implementation](../experiments/cnf_cubic_block_counts.py)

Suppose the original group spaces are independent and relations on two or three blocks connect every group internally. If every nonzero combination of imposed crossing equations touches at least four groups, projection onto any three original groups remains surjective. Thus every internal short relation survives and a short relation cannot connect different groups. The recovered memberships hold at every size and under arbitrary invertible physical relabeling and local rebasing.

| 128 groups of three blocks | Pairwise state estimate | New counting states | Pair probes before counting |
|---|---:|---:|---:|
| One full-support crossing equation | $2^{129}$ | 514 | 204,480 |
| Two independent full-support equations | $2^{130}$ | 1,028 | 662,976 |

With one crossing, discovery and counting took 86 ms locally, versus 62 ms with memberships supplied. With two crossings the corresponding times were 134 and 62 ms. Peak traced Python allocations were below 1.7 MB for these runs. The state cap covers counting. The probe counts and timings expose the additional cost of finding the groups.

## When a crossing looks internal

We tested 32 controls with one crossing over every group and a second over just three or four. A four-group crossing preserved the intended partition. A three-group crossing merged those three groups into one, leaving one crossing equation to price. At 128 groups the merged plan cost 534 states and the supplied original partition cost 1,028. Both returned the same independently computed count on all four affine sides. Recovering a valid counting partition can be cheaper than reproducing the generator's exact memberships. The signed reference checks serial and balanced composition, and eight small cases were also exhausted in physical coordinates. [Generator and independent checks](../experiments/measure_cnf_cubic_short_relations.py) · [Regression tests](../solver/test_cnf_cubic_block_counts.py)

## A fixed support bound can miss every group

Give each of $g$ groups $L$ cubic blocks. Their first factors have exactly one relation, the XOR of all $L$. Give each block two private factors, then impose one equation on a private factor of one block in every group. A nonzero internal relation occupies at least $L$ blocks. A relation involving the external equation still has a private direction in each of the $g$ groups. Both bounds are attained, so the minimum support is exactly $\min(g,L)$. Taking $g,L>k$ defeats every discovery rule restricted to joining blocks through relations on at most $k$ blocks. This obstruction applies to that representation of evidence.

The **same inputs** admit a uniform polynomial recognition rule. Express a basis of all dependencies as a matrix with one column per factor position. The column span of an untouched block is the line for its group's internal dependency. The block touched by the crossing spans that line and one common crossing direction. For $g,L\ge2$, precisely one line exposed by an untouched block lies in each block's span. This recovers all memberships from the final masks. A change of dependency basis acts invertibly on all the spans, and local rebasing preserves each span. The experiment implements this rule separately and passes its recovered partition to the counter.

At $g=L=4,8,16,32$ the rule gave exact counts in 18, 34, 66 and 130 states. On the largest input, with 1,024 blocks and 3,039 physical coordinates, the short-relation route priced counting at $2^{33}$ states. Finding the group lines took 0.30 s locally before counting. One fixed recognition and counting scheme thus covers this growing family even though its shortest relation grows without bound. Recovery from bare polynomial coefficients and groups with multiple internal dependencies remain open.

```sh
python3 -m experiments.measure_cnf_cubic_short_relations /tmp/cubic-short-relations.json
python3 -m unittest solver.test_cnf_cubic_block_counts
```
