# Packing r triangles into one demand-type conflict graph

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce from the repository root (about 8 s):

```sh
python3 -m experiments.claude_odd_cycle_packing
```

## Construction

Start from `matching_copy(seed, 3)` and look at the group of twins 1–10.

* A port's **demand type** is the signed set of twins it forces.
* Two types **conflict** if one forces some twin $y$ true and the other forces
  it false.

The group has many pure-positive types and four pure-negative types: the full
$N_0=\{-1,\dots,-10\}$, carried by ten ports, and three half supports.

`odd_cycle_copy(seed, r)` generalizes `triangle_copy`. For $k=1,\dots,r$ it
takes a distinct full-negative port, choosing the largest labels first, and
reverses its demand on twin $u_k$. That port's type becomes

$$C_k=\{+u_k\}\cup\{-j : j\neq u_k\}.$$

Here $u_1=1$, so $r=1$ reproduces `triangle_copy` clause for clause
(asserted for both seeds). For $k\ge2$, $u_k$ lies in the support of the
$k$-th pure-negative type $Y_k$ and differs from earlier choices. The run
uses $u=(1,6,7,2)$.

**Triangle $k$** is $C_k - X_k - Y_k$:
* $Y_k\ni -u_k$, which conflicts with $C_k$ through twin $u_k$;
* $X_k$ is a pure-positive type containing some $+j$ with $j\neq u_k$, which
  conflicts with $C_k$, and meeting the support of $Y_k$, which conflicts
  with $Y_k$.

The four pure-negative types allow four vertex-disjoint triangles of
this form. This construction therefore stops at $r=4$ in one 10-twin group.
Other triangle shapes, such as triangles among mixed types, are not used
here.

**Connections between triangles.** Pure-positive types conflict with the negative types of other
triangles, and the $C_k$ conflict with each other ($+u_k$ against $-u_k$).
Deleting each conflict edge in turn preserved connectivity in every guarded
input. These graphs have zero cut edges.

## Theorem

The minimum number of demand types whose removal makes the conflict graph
bipartite is exactly $r$.

* **At least $r$.** The $r$ triangles are vertex-disjoint, and each needs a
  deleted vertex.
* **At most $r$.** Delete $C_1,\dots,C_r$. Every remaining type is
  pure-signed, and two types of the same sign cannot conflict, because a
  conflict needs $+y$ in one and $-y$ in the other. The sign classes are
  therefore a bipartition.

Under signed relabelling a twin's sign may flip, so "pure-signed" is
relabelled consistently. The graph is isomorphic, and the statement
transfers.

## Verification

The conflict graph is recovered from the CNF's binary clauses alone, using
the literal-based group detector of
[`claude_selector_conflicts`](claude-selector-conflicts.md). The runs cover
$r=1..4$, the SAT seed `[]` and the UNSAT cube, and presentations None,
42913 and 7, which are signed relabellings: 24 inputs.

* **Exhaustive deletion.** Every set of $r-1$ types leaves an odd cycle.
  Deletion is monotone, so smaller sets fail too. Some set of $r$ types
  works.
* **Packing certificate.** Search finds $r$ vertex-disjoint triangles.
* **Verdict.** Z3 decides each input.

| r | types | conflicts | triangles | subsets tested | min deletion | minimum sets | = the $r$ mixed types | verdict (SAT / UNSAT seed) |
|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 19 | 70 | 40 | 20 | **1** | 1 | yes | SAT / UNSAT |
| 2 | 20 | 87 | 82 | 211 | **2** | 1 | yes | SAT / UNSAT |
| 3 | 21 | 106 | 155 | 1,562 | **3** | 1 | yes | SAT / UNSAT |
| 4 | 22 | 125 | 231 | 9,109 | **4** | 1 | yes | SAT / UNSAT |

The table shows each row once. All three presentations and both seeds give
identical numbers, and the reversals keep both verdicts. The minimum
transversal is **unique** in every case. After enumerating the minimum
sets from the recovered graph, the verifier translates the planted mixed
types through the signed renaming. They equal the unique minimum set in
all 24 inputs.

[Recorded guarded runs](../experiments/results/cnf-one-type-repair/guarded-packing.json) and a [separate unbounded chain construction with actual cut edges](one-type-conflict-repair.md#where-the-rule-stops) give complementary controls.

## Consequence for the router

Setting aside one offending demand type per triangle restores the bipartite
structure that the center rules need. A family with $r$ disjoint odd cycles
forces at least $r$ set-aside types, and here exactly $r$ suffice.
Branching or guessing over the set-aside types costs $2^r$ cases if each
removed type is resolved by a split. Covering a growing $r$ with a fixed
budget therefore needs a different idea than exhaustive splitting, for
example handling each mixed type by its own center or bound. This
construction reaches $r=4$ in one 10-twin group. A growing family needs
more pure-negative types, from more twins or more holes, or triangles
spread over several groups.
