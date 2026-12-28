# December 29, 2026 at 00:00 · How much private data must a substitution type retain?

**First open implication.** Does a finite label suffice for substitution once it can also use the number of private variables? [L28-15](2026-12-28-L28-15-count.md) found a pair where the count alone fails. That leaves any larger finite label possible. [L28-14](2026-12-28-L28-14-pairs.md) explains why simply allowing a pair of records in a leaf breaks the earlier proof.

**Answer.** For any fixed fan-in cap $D\ge2$ and either leaf cap $L=1,2$, no finite label suffices even with the private-variable, clause and literal counts together. The conclusion holds under both exposure conventions. The proof supplies arbitrarily large pairwise distinguishable families *within a common size*. The examples are large, explicitly marked originals with a single known model. They do not address time bounds or finding proofs.

## 1. The observation

Use the [evening definitions](2026-12-28-evening-review.md). In a tree of completed records each variable shared with an exterior record must be exposed. A local interface may expose more of the support. Under strict visibility a parent must also receive each such variable from a child. At a node of given arity the table gives conflict or all newly forced exposed literals on each partial assignment, modulo signed bijection. Minimize the maximum number of distinct tables at any one arity over all admissible groupings and exposures. Call this $b$. On originals take the set $S$ of values over completed witnesses of the given verdict.

The fragments below share one named variable $x_1$ with a context. Deduplicate identical units. After gluing, allow full regrouping of the combined records. The test contexts $U_q$ consist of $x_1$ and $q$ private positive units on fresh variables. We use only identity wiring. Failure on this subset implies failure for the observer allowing every signed wiring.

## 2. Matched families

Write $n=Rm$, with $R\ge4$, $m\ge2$ and $2^m\ge64n^2$. The fragment $F_m$ on $X=\{x_1,\ldots,x_n\}$ includes every positive unit. Its only model is all true. Add $c_j$ clauses of each width $m+1\le j\le n$. Every one contains positive $x_1$. Their sets of falsifying assignments are pairwise disjoint.

Here is an explicit choice of multiplicities. Put $A=2n$. For $m<j\le n-3$ put $c_j=A2^{j-m-1}$. Write $B=\sum c_j$ and $J=\sum j c_j$ over just these widths. Set
$$
c_{n-2}=2^{n-7}-(n-1)B+J,\quad
c_{n-1}=2^{n-5}+(n-2)B-J,\quad
c_n=2^{n-2}.
$$

* Each $c_j$ exceeds the sum of all earlier counts by at least $A$. For the initial geometric sequence this is exact. For the last three use $nB<2^{n-8}$, since $B<2n\,2^{n-3-m}$. In particular $c_{n-2}>2^{n-8}$, $2^{n-5}\le c_{n-1}<2^{n-5}+2^{n-8}$. The assumptions imply $n\ge32$.
* For every $m$, total clauses and total literal occurrences including units are respectively
$$
n+2^{n-7}+2^{n-5}+2^{n-2},\qquad
n+(n-2)2^{n-7}+(n-1)2^{n-5}+n2^{n-2}.
$$
The adjustments cancel both $B$ and $J$.
* Use all full clauses falsified at the points with $x_1=0,x_2=1$. At smaller widths use clauses falsified by disjoint prefixes of lengths $j$ starting with $00$, so these clauses contain both $x_1$ and $x_2$ positively. There is room. The initial geometric sequence consumes at most $n^2/2^m\le1/64$ of the cube. Widths $n-2,n-1$ consume at most $1/32$ and $1/16+1/128$. The sum is below $1/4$. In increasing depth order, at depth $j$ choose any $c_j$ still-free prefixes within $00$. Earlier occupied sets are unions of depth-$j$ prefixes, so the mass bound suffices at each step.

## 3. Why two-record packing still leaves every large arity occupied

**Lemma.** In any one-table-per-arity tree for $F_m\cup U_q$ with $0\le q<n$, each arity from $m+1$ to $n$ has a leaf consisting only of nonunit clauses.

Call such a leaf pure. At most $n+q$ nonunit clauses are lost from pure leaves by packing with units. Consequently the remaining counts are positive and still strictly exceed the sums of all smaller remaining counts. All variables of a pure leaf are exposed since their units lie outside.

A pure table determines the multiset of its one or two widths. Its smallest nontrivial partial input has size $j-1$ for shortest width $j$. Fewer assignments can neither conflict nor start propagation. Falsify all but one literal of a shortest clause to get a response. On total inputs its conflicting fraction is the sum of $2^{-w}$ over its widths $w$, by disjointness. Subtract $2^{-j}$. What remains is zero or the contribution of the other record. These are signed-table invariants.

Make one vertex per remaining width, with a simple edge for each distinct two-width pattern. Count a singleton pattern or a repeated-width pair as a separate mark on its vertex. A connected component with fewer patterns than vertices would be an unmarked tree, since a connected graph on $s$ vertices already has at least $s-1$ edges. In that case the two colours of the tree have equal total remaining multiplicities. Every leaf in this component contributes one to each colour. This contradicts the strict dominance of the largest width present. Thus at least $n-m$ different patterns occur. Their arities lie in $[m+1,n]$. With one table per arity all these arities are occupied, proving the lemma.

In particular their tables force nothing on empty input and have conflicting fraction positive and at most $2^{-m}<1/4$. This argument allows arbitrary support overlap, signed wiring, mixed leaves and all legal groupings within the stated family.

## 4. Lower bound with few additional units

Let $a_1=m+1$, $h_i=D(a_i-1)$ and $a_{i+1}=h_i+q+1$. Suppose $h_{q+1}\le n/2$. Then $S(F_m\cup U_q)=\{2\}$ even under local exposure.

Suppose one table per arity suffices. Give a node weight $w$ equal to its number of core unit records. On a heaviest-child path, the last weight at least $a_i$ belongs to $[a_i,h_i]$. Leaves have weight at most two. This gives $q+1$ nested nodes of weights between $m+1$ and $n/2$, separated by more than $q$.

On empty input the only forces in such a node are units present. Every shorter nonunit clause is satisfied by a present $x_1$ or $x_2$ unit, or retains both literals. A full clause retains at least $n-w\ge2$ variables unless satisfied. If any full clause is outside, the $w$ core units are exposed. If all are inside, the other $n-w$ core variables are exposed. Thus the arity is at least $m+1$.

* At arity at most $n$ no unit can be exposed by the lemma. All full clauses are inside and the exposed set is exactly the complement in $X$ of the core units inside. Every private variable present is a unit. If $x_1$ is hidden, its positive unit satisfies all clauses, giving zero conflicts. Otherwise at least a quarter of total exposed inputs conflict. Set $x_1=0,x_2=1$, with the second condition automatic if $x_2$ is hidden. For every such assignment the hidden unit values complete a point excluded by an internal full clause. Both alternatives contradict the pure table.
* Above $n$, at most $n-w$ exposed variables are unforced. Hence the number of exposed forces lies between $w+1$ and $w+q$. Distinct selected nodes must use distinct arities since these forced counts cannot agree. Only $q$ arities are available.

This is impossible. A fully exposed unit chain followed by the remaining singleton clauses gives at most two tables per arity, also under strict visibility. This proves equality.

## 5. Upper bound with more units

For $p=2(R-1)$, $S(F_m\cup U_p)=\{1\}$ under strict visibility, hence also locally.

Start with a full clause. Join $R-1$ pairs of private units successively, retaining everything. The successive arities are $n+2,n+4,\ldots,n+p$. Divide the core units into $R$ blocks of size $m$, with $x_1$ in the first block. Build each block by fully exposed binary unit joins. All tables there are fully forced, including the private pairs, with arities at most $m$.

Attach the first block and drop one private variable. With this same interface, attach every remaining nonunit clause individually. All these joins have precisely the same table. The unit $x_1$ satisfies every clause, and a partial input contradicting a unit conflicts. Otherwise the only new forces are the remaining visible units. Attach blocks two through $R-1$, dropping two more private variables each time. The descending arities are $n+p-1,n+p-3,\ldots,n+1$. Attach the final block at the empty root. All core variables stay exposed along the main path until that root. No hidden variable returns. The nonunit leaves use only the clause table at each width above $m$ through $n$.

## 6. Quantifiers and limits

Given any target $k$, choose $R_1=2D$ and $R_{i+1}=4D^{2R_i-1}$ up to $R_k$. Take a common sufficiently large multiple $n$ of these integers, so $m_i=n/R_i$ satisfies $2^{m_i}\ge64n^2$ and $m_i\ge2R_k$. Such multiples exist for fixed $k$. The lower bound with $q=0$ gives every fragment spectrum $\{2\}$ before any attachment. They also have identical projection, model count, interface size, private count, clause count and total literal count.

For $i<j$ use $q=2(R_i-1)$. The upper construction gives count one for $F_{m_i}$. For $F_{m_j}$,
$$
h_{q+1}\le D^{q+1}\left(m_j+\frac{q}{D-1}\right)
\le 2D^{q+1}m_j \le n/2.
$$
The lower bound gives count two. Thus $k$ different labels are necessary even with all those common side data. The quantifiers are for every $k$ there exists a common size, possibly very large. No single finite size contains infinitely many fragments. The example $D=2,n=32768,m=8192,64$ also works directly with six added units. Its second cutoff gives last endpoint 8948, below 16384. This explicit example uses the interval check directly, without the stronger sufficient condition $m_i\ge2R_k$.

The lower bound concerns finite summaries used *alone with the specified data* after regrouping. It leaves the width histogram, other unbounded parameters and larger leaf caps open. If a parameter can encode the entire normalized marked object and its interface, isomorphism already suffices with one generic rule. A universal impossibility claim allowing arbitrary information in parameters would be false.

## 7. A shorter full-cube argument with no required unit coverage

**Lemma.** For $n\ge3$, $L\le n$ and binary joins, any normalized completed prefix containing all $2^n$ full clauses has $b\ge2$, irrespective of which unit records it contains. The conclusion concerns the normalized prefix. An arbitrary collection of full clauses alone need not be an accepted refutation.

Suppose $b=1$. At the lowest common ancestor of the full leaves, both children and every full leaf expose all $n$ variables, since some full clause is outside. If the empty-input table conflicts or forces any literals, the first two [evening capacity arguments](2026-12-28-evening-review.md#2-at-binary-joins-the-spectrum-13-is-impossible-for-every-leaf-cap) apply unchanged. They use only the upper bound of $2n$ distinct units. A unit itself is one nonfull record.

Otherwise take the child holding at least $2^{n-1}$ full clauses. Its $t$ leaves that hold full clauses have neither units nor an empty premise. On a fully exposed record set with shortest width $w$, the least size of an input giving conflict or any new force is $w-1$. At that size the active inputs are exactly the partial assignments falsifying $w-1$ literals of a width-$w$ clause. With $w=n$ each full leaf excludes at most $n$ total inputs, whereas the child excludes at least $2^{n-1}>n$. Thus $2\le w<n$.

The child and each of the $t$ leaves have the same $w$ and the same number of active inputs at this size, by signed table equivalence. In actual coordinates each leaf's set of these inputs is contained in the child's, since the width-$w$ clauses persist. Equal cardinality implies the very same set, even though table equality permits different signed renamings.

Fix $w-2$ literals from one shortest clause. Draw a graph on the signed literals completing this fixed set to a shortest clause in any of the $t$ leaves, with an edge for each completing pair. It is simple because records are distinct. At each vertex, falsifying that literal and the fixed set is an active input. It must be active in every leaf. Each leaf therefore contributes an incident edge, so every vertex has degree at least $t$. A nonempty simple graph of minimum degree $t$ has at least $t(t+1)/2$ edges. These are distinct nonfull records among the $t$ leaves. This leaves room for at most
$$tn-t(t+1)/2\le n(n-1)/2 < 2^{n-1}$$
full clauses, a contradiction. The last inequality holds at three and persists because the ratio for successive $n$ is $(n+1)/(2(n-1))\le1$.

Thus a single opposite pair along with the cube is sufficient to realize two after any accepted propagation conflict. This closes the missing cases of [L28-16](2026-12-28-L28-16-units.md) without a numerical threshold. The [five binary UNSAT spectra](2026-12-28-evening-review.md) are unchanged.

## 8. Which unbounded information is sufficient?

For each interface assignment record the **set** of normalized completed record sets up to signed renaming of private variables fixing the interface pointwise. Here forget original-versus-completing unit roles only *after* forming each completion. Equal families suffice for equal glued spectra at every cap. Given a compatible pair of completed models in one gluing, choose the matching completion in the other family. Extend its private renaming by the identity on the context. The combined records, interfaces and admissible trees then correspond. The reverse inclusion is symmetric. Multiplicities do not enter a set of attainable counts. This argument does not preserve marked proof identity.

The originals $(x_1),(\neg x_1\lor x_2)$ and the same two clauses plus $(x_2)$ have different record counts. Their sole model is $(1,1)$, giving exactly the same completed set. They agree after every attachment. Thus contextual equivalence is strictly coarser than private isomorphism of originals. In the 68 originals of [L28-10](2026-12-28-L28-10-ctx.md), there are 37 private isomorphism classes but only 26 completion families. The 16 distinct responses on the sampled contexts and this upper bound place the exact number of contextual classes **between 16 and 26** for that sample under local binary singleton exposure.

## 9. Coverage, verification and remaining questions

At fixed caps each supplied proof or completed model has a unique minimum $b$ and verdict. The classes are disjoint and exhaustive at every size. Completeness of the formats means the existential projections cover every original. They overlap, including a triple intersection on UNSAT originals for each binary cap. The verdict and exact set of attained counts restore a disjoint partition of originals, while selecting one witness discards alternatives. The new examples each have only one model. Hence their separation holds for both these completed records and their marked originals. It adds no new mixed-model attainment claim.

* [09](2026-12-28-L28-09-sat.md) confirmed 11,541 signed orbits of three-variable originals through seven clauses. I independently counted these orbits from all-true presentations and replayed the seven-full-clause exception. I did not repeat every per-model table check. The mixed case at general caps remains open.
* [10](2026-12-28-L28-10-ctx.md), [12](2026-12-28-L28-12-strict.md), [14](2026-12-28-L28-14-pairs.md) and [15](2026-12-28-L28-15-count.md) replayed byte-for-byte. The finite context census cannot establish strictness relative to isomorphism. If composing contexts gives an inconsistent inner glue, its spectrum is empty regardless of attachment, which handles that case in the congruence argument.
* [11](2026-12-28-L28-11-context.md) reproduced the supports, interval bounds and the single reintroduction in the old tree. [16](2026-12-28-L28-16-units.md) reproduced the six three-variable unit cases and numerical range. The longer negative searches were not repeated. The arguments above supply uniform checks.
* [13](2026-12-28-L28-13-audit.md) reproduced before correction. Its proposed counterexample has three nonfull records, one unit and two binaries. The corrected audit derives the counts from record widths. Two runs agree and the other output fields are unchanged.

Run `python3 -B -m experiments.results.cnf-opus-dec29-midnight-review.counts`. The [independent checks](../../experiments/results/cnf-opus-dec29-midnight-review/counts.py) include 7,890 small leaf sets, incidence examples, weighted width counts and the equal-size pair. The [output](../../experiments/results/cnf-opus-dec29-midnight-review/counts.json) repeated exactly. Large multiplicities were evaluated as integers, without expanding an exponential record set. The universal claims are written proofs.
