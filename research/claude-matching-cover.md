# How many centers does a biclique missing a matching need?

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce from the repository root (about 75 s):

```sh
python3 -m experiments.claude_matching_cover
```

## Setting

[One center equals one biclique](claude-selector-conflicts.md). A group's
feasible partner assignments are the independent sets of its conflict graph
$G$, and $t$ centers reproduce them exactly iff $E(G)$ is a union of $t$
bicliques. The cost of **exact projection** is therefore the biclique cover
number $\mathrm{bc}(G)$.

Let $M(d;p,q)$ have left side $\{a_1,\dots,a_d\}\cup U_L$ and right side
$\{b_1,\dots,b_d\}\cup U_R$, where $|U_L|=p$ and $|U_R|=q$ are ordinary,
universally adjacent ports. Every left–right pair is an edge except the $d$
independent pairs $a_ib_i$.

**Theorem.**
$$\mathrm{bc}(M(d;p,q))=\begin{cases}1 & d=0\ (p,q\ge1),\\ 2 & d=1\ (p,q\ge1),\\
\sigma(d):=\min\{t:\binom{t}{\lfloor t/2\rfloor}\ge d\} & d\ge2\ (\text{any }p,q\ge0).\end{cases}$$

For $d\ge2$ this is the crown-graph value of de Caen, Gregory and Pullman.
Allowing universal ports on either side preserves that value. [Crown-graph Boolean rank and attribution, Theorem 1 and its application](https://www2.mta.ac.il/~adish/Pubs/Papers/booleanrank-intersection-graph.pdf)

## Proof

Fix a cover by bicliques $(A_j,B_j)$, $j=1,\dots,t$, with $A_j\subseteq L$
and $B_j\subseteq R$. Let $S_i=\{j:a_i\in A_j\}$ and
$T_i=\{j:b_i\in B_j\}$.

* **Non-edges.** $S_i\cap T_i=\emptyset$, since otherwise some biclique would
  contain the non-edge $a_ib_i$.
* **Cross edges.** For $i\neq k$, $S_i\cap T_k\neq\emptyset$, since the edge
  $a_ib_k$ must be covered.

**Lower bound, $d\ge2$.** The sets $S_1,\dots,S_d$ form an antichain. If
$S_i\subseteq S_k$ for some $i\neq k$, then
$S_i\cap T_k\subseteq S_k\cap T_k=\emptyset$, contradicting the cross-edge
condition. Sperner's theorem gives
$d\le\binom{t}{\lfloor t/2\rfloor}$, so $t\ge\sigma(d)$.

**Upper bound, $d\ge2$, $t=\sigma(d)$.** Choose $d$ distinct
$\lfloor t/2\rfloor$-subsets $S_i\subseteq[t]$ and put

$$A_j=\{a_i:j\in S_i\}\cup U_L,\qquad B_j=\{b_i:j\notin S_i\}\cup U_R .$$

* *Valid bicliques:* $a_i\in A_j$ and $b_i\in B_j$ would require both
  $j\in S_i$ and $j\notin S_i$. Every other pair is an edge.
* *Cross edge $a_ib_k$:* $S_i\not\subseteq S_k$ because the sets are
  distinct and of equal size, so some $j\in S_i\setminus S_k$ covers it.
* *Port edges:* $a_iu$ needs $S_i\neq\emptyset$, which holds since
  $t\ge2$. $u b_k$ needs $S_k\neq[t]$, which holds since
  $|S_k|=\lfloor t/2\rfloor<t$. $u u'$ is covered by any $j$.

**$d=1$.** The edges $a_1w$ and $ub_1$ (with $u\in U_L$, $w\in U_R$) need
$S_1\neq\emptyset$ and $T_1\neq\emptyset$, which are disjoint, so $t\ge2$.
The cover $(\{a_1\}\cup U_L,U_R)$, $(U_L,\{b_1\}\cup U_R)$ attains it.
With universal ports on just one side there is one nonempty star. With neither side present the graph has no edges and $\mathrm{bc}=0$.

**$d=0$.** The graph is $K(U_L,U_R)$. With two nonempty sides its minimum is one. An empty side gives zero edges and minimum zero.

Values: $\mathrm{bc}=1,2,2,3,4,4,4,5,5,5,5$ for $d=0,\dots,10$ with ports.
For $d=11..20$ it is 6 ($\binom{6}{3}=20$).

**Model lifting** for the centers: given the true partner literals $S$, set
$y:=[S\cap P(y)\neq\emptyset]$ for every original twin. This is the same rule
as for one center, valid because the centers reproduce $E(G)$ exactly.

## Verification

**Abstract graphs.** Z3 decides "is $E$ a union of $t$ bicliques" for
$t=0,1,\dots$, with membership variables, no non-edge inside a biclique, and
every edge covered. The script reports the least SAT value and checks that
$t-1$ is UNSAT. It covers $d=0..10$ with ports $1\times1$, $2\times1$ and
$2\times3$, and also $0\times0$ for $d\ge2$: 42 graphs. **The solver minimum
equals the formula in all 42**, and the explicit half-size cover is exact
in all 42. Six additional checks cover $d=0,1$ with $0\times0$, $0\times2$
and $2\times0$ universal ports. The computed cover has minimum size zero
in all three $d=0$ cases. The three $d=1$ minima are zero, one and one.

**Recognition on disconnected inputs.** The checker colors every component
of the graph on vertices incident to an edge. It tests the missing pairs
across the entire bipartition. If there are multiple nonisolated components,
each vertex misses every opposite-side vertex in the other components.
For these missing pairs to be a matching there can only be two components,
each a single edge. Either orientation then works. Isolated labels impose
no conflict and the edge list alone cannot specify their intended side.

An independent generator enumerated bipartitions and partial matchings on
five labels, allowing unused labels. The recognizer agreed on all 1,024
simple graphs and reconstructed every edge of the 286 it accepted. An
additional six-label control rejects three disjoint edges. The earlier
recognizer accepted that input after visiting just its first component.

**Construction.** The script runs `matching_copy(seed, holes)` from
[`measure_cnf_two_centers.py`](../experiments/measure_cnf_two_centers.py)
with holes 1–4, the SAT seed and the UNSAT cube, in the identity and signed
presentation 42913: 16 inputs and 152 groups. For each group it:
1. derives the conflict graph from the binary clauses;
2. recognizes it as a biclique minus $d$ = holes independent edges, with
   10–122 universal ports per side;
3. checks that the Z3 cover number equals the formula;
4. replaces the group by the explicit centers;
5. checks with the quantifier-free Shannon expansion that the group's
   constraint on its partner literals is unchanged.

Every group and every verdict passes. [Replayed solver minima and construction results](../experiments/results/cnf-matching-cover/summary.json)

| seed | holes $d$ | groups | bc (solver = formula) | clauses → reduced |
|---|---:|---:|---:|---|
| SAT | 1 | 8 | 2 | 4,464 → 1,344 |
| SAT | 2 | 8 | 2 | 4,792 → 1,448 |
| SAT | 3 | 8 | 3 | 5,120 → 2,008 |
| SAT | 4 | 8 | 4 | 5,448 → 2,624 |
| UNSAT | 1 | 11 | 2 | 6,920 → 2,078 |
| UNSAT | 2 | 11 | 2 | 7,422 → 2,236 |
| UNSAT | 3 | 11 | 3 | 7,924 → 3,099 |
| UNSAT | 4 | 11 | 4 | 8,426 → 4,048 |

The signed presentation gives the same numbers. It swaps which side holds
10 or 12 ports in some groups.

## Consequences

* **Exact projection is cheap in $d$.** The number of centers grows like
  $\sigma(d)=\log_2 d+\tfrac12\log_2\log_2 d+O(1)$. Since
  $\binom{t}{\lfloor t/2\rfloor}\sim 2^t/\sqrt{\pi t/2}$, a group with
  $d$ missing conflicts needs only about $\log_2 d$ Boolean centers.
* **The cost is in the clauses.** Each center carries the clauses of its
  biclique, roughly $(d/2+|U_L|)+(d/2+|U_R|)$ binary clauses. The total is
  $O(\sigma(d)\cdot(d+|U|))$, compared with $|U|^2$-scale conflict edges.
* **Finding a minimum cover in general is hard.** Biclique cover is NP-hard
  for arbitrary bipartite graphs. Here it is solved in closed form because
  the missing edges form a matching that is recognized directly. Other
  missing-edge patterns need their own analysis, or a solver as above.
* **Decision with fewer centers.** On guarded affine seeds a strong and a weak one-bit CNF per group suffice for arbitrarily many matching omissions. [Decision theorem, checked verdicts and unresolved cases](one-bit-conflict-bounds.md)
