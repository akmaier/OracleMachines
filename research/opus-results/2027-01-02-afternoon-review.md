# January 2, 2027 · Afternoon review · When a repeated table helps

**First unproved implication.** Keep signed nonunits, caps, visibility and the named boundary sign fixed. Does equality of optimal spectra for every compatible pinned model attachment imply equality of both [profile closures](2027-01-01-noon-review.md#1-what-we-compare)? Separate the least-score converse for collective closure $C$ from the greatest-score converse for individual closure $D$.

**Two results.** For the [January 1 afternoon family](2027-01-01-afternoon-review.md) and its negative chain, strict score two now starts at $m=p+G-1$ for every grouping. At the other end, no choice of the tree **above the specified two branches** extends their score-one range beyond $m=\lfloor p/2\rfloor-2$. This includes increasing exposures, overlapping residual clauses and inferred forces. A [checked counterexample](#2-a-branch-table-can-return) shows why the proposed prohibition on matching the branch tables would give the wrong reason. Other branches in the interval $\lfloor p/2\rfloor-1\le m\le p+G-2$ remain open, **30 through 74** at $s=f=1$.

Use completed models with all model units present, duplicates merged, singleton leaves and binary joins. Expose every position shared with outside records and optionally others on the support. Strict visibility requires every exposed parent position to be exposed by a child. A single signed bijection per node compares propagation conflicts and newly forced exposed literals on every partial input. The score is the largest number of different tables at one arity. Its minimum $b$ over layouts is one or two by the unit-first construction. A score-one tree has clausal tables at every occupied leaf width, including a forced singleton at arity one.

## 1. One more length for every strict grouping

Keep the [noon hypotheses](2027-01-02-noon-review.md#1-counting-disappearances-in-any-strict-tree). The private graph on $p$ core positions is connected, a core row has $x$ as its only true literal, the maximum core width is $G\ge2$ and every exterior nonunit is positively guarded by $x$ on $m$ fresh positions. Every exterior width from two to $W=m+1\ge2G$ occurs. Write $J$ and $J^+$ for the intersections of the fresh supports at widths at least $W+1-G$ and $W+2-G$, respectively.

**Lemma.** The conclusion for $|J|>p$ also holds if $|J|=p<|J^+|$. Every strict score-one layout is clausal. In particular $b=1$ exactly for a clausal core and one nested chain of false fresh literals guarded by $x$.

**Proof.** Follow a widest leaf and call exposure above $W$ high. Recall two facts from noon. A minimal high node off the path joins an exterior leaf of width at least $W+1-G$ to a core child of arity at most $G$. Its ancestors off the path remain high. Every high node off the path thus exposes $J$ since the widest leaf is outside.

The disappearance count works for **any** fresh set $S$ exposed at every off-path high node. At each unit leaf of $z\in S$, the other child at its parent already exposes $z$. On the path it contains the widest leaf. Off the path this parent must be high, and a low sibling would need width $W$ while missing $z$. Strictness prevents growth, and equal exposure would add a force without losing any, contradicting score one. Charge a disappearing position. These losses are distinct because hiding is final and includes every occurrence.

Suppose a high node $H$ has no high ancestor. Its parent if present is low on the path and already contains every fresh unit because it touches private records. At most one charge lies strictly above $H$, at its parent. All other charged positions are outside the exposure of $H$, giving
$$
 |S|\le 1+W+p-|E(H)|.
$$
With $S=J$ equality is forced throughout. The parent joins $H$ directly to one last charged unit. Thus $H$ exposes exactly $W+1$ positions and contains $m-1$ fresh units. At most $p-1$ positions are missing. At least $m-p>0$ forced fresh positions are visible since $|J|\le m-G+1$.

If a minimal off-path high node uses width **exactly** $W+1-G$, its core child must expose all $G$ positions disjointly and the join retains the full union at $W+1$. The two clause tables on disjoint supports have no empty-input force. This contradicts the table just found at $H$. Thus every off-path high node exposes $J^+$. Taking $S=J^+$ now contradicts the same count. There is no high node. The [clausal criterion](2027-01-02-morning-review.md#1-which-completed-records-admit-a-clausal-layout) gives both directions just as at noon.

For nested supports $|J|=m-G+1$ and $|J^+|=m-G+2$, irrespective of signs and repeated widths. The result applies from $m=\max(2G-1,p+G-1)$. Equality without the extra intersection remains open.

## 2. A branch table can return

Let $G=10s+4$, $p=44s+17+f$, $s,f\ge1$. Use $m\ge2G-1$, $r=m-G+1$, $q=p-2G$. Write $C_i=x\lor z_1\lor\cdots\lor z_i$ for the all-negative chain, meaning all $z_i$ are false in the model. The two branches are those of [noon Section 2](2027-01-02-noon-review.md#2-two-branches-with-the-same-residual). Peel the outer units, retaining the derived and original $C_r$ separately. Join each to one of the two width-$G$ columns of $U(A,G)$. On branch $i$ append the opposite column's units and $c_i$ other private units, one at a time, keeping everything visible. Here $c_0+c_1\le q$. Merge the branches without hiding. The branches occupy every arity $W+1$ through $T$, and the merge has arity $M$, where
$$
 T=r+1+2G+\max(c_0,c_1),\qquad M=T+\min(c_0,c_1).
$$
A branch at any of these arities has $W+1$ unforced positions in two disjoint clauses. The merge has $r+1$ unforced positions in just $C_r$.

[Opus T02-02](2027-01-02-T02-02-descent.md) overlooks a private column whose units were deferred. At $s=1,f=31,p=92,m=45,G=14,r=32$ take alternating tail signs starting and ending negative. Put the first 30 tail units on the first branch and the last on the second. Hence $T=91,M=92$. At the merge append all rows incident to the 15 positive tail vertices. Each is satisfied privately, including the consecutive-pair rows because each neighbour is negative. The first tail vertex is negative, so no positive tail vertex touches the designated part. Now add the first column of $U(B,G)$, with all its units still outside, and hide those 15 completed positions. The arity returns to $92+14-15=91$. The new table has 44 independent forces, disjoint clauses of widths 14 and 33 and zero free positions. Matching the two clauses literalwise and the signed forces arbitrarily gives exactly the previous branch table on all partial inputs.

The [replay](../../experiments/results/cnf-opus-jan02-afternoon-review/tail.py) keeps one table per arity through node 267, then completes all 1,497 nodes with legal masks and disjoint residuals. The full tree has a later conflict of tables. This refutes the proposed no-return argument. It does not extend the score-one range.

## 3. A bound for every continuation

**Theorem.** With the branches and merge just specified, a strict score-one tree requires $r\le\min(c_0,c_1)-1$, hence $m\le\lfloor p/2\rfloor-2$. The [balanced construction](2027-01-02-noon-review.md#2-two-branches-with-the-same-residual) attains the latter bound. Above the merge allow arbitrary subtrees, masks, returns to old arities and propagation tables.

**Which joins are possible?** Assume score one. On the way from the merge to the root, every sibling is low. A high sibling would have a minimal high descendant using an exterior row of width at least $W+1-G=r+1$. All these rows were consumed in the two branches. Thus every sibling presents a single clause, a forced literal or an empty interface. It suffices to use this exposed table, since any hidden positions have their units inside and no outside occurrences.

Let $a$ be exposure size and $u$ the number of exposed positions unforced on empty input. The only possible inferred force without its own unit is $x$. Indeed all unguarded private rows have all their literals true in the model. Every other nonunit contains positive $x$, which can never propagate false. Thus no such row infers a private or fresh literal.

Every node with $u>0$ from the merge onwards must be high. While $x$ is unforced the two already forced positions $a_1,a_2$ are both exposed because their row with $x$ is outside. A low node with $x$ forced and a fresh unit outstanding would have an exposed free position absent from every active row. If instead all fresh units have arrived, a low node with $u>0$ must be a clause on at most $G$ private positions. The forced guard is hidden, hence no exterior row remains outside. All later siblings have arity at most $G$, so all later nodes stay low by $2G\le W$. With $x$ already forced, $u$ decreases by at most one per join. Reaching zero from positive $u$ would require a low node with $u=1$, impossible for a clause table. Finally $u=0$ at the root.

**Counting arities even when exposure rises.** For each join on this path,
$$
 (\Delta a)_+\le 1+\Delta u
$$
except possibly for **one** step with $\Delta u=-2$ and no growth, where we add one to the right side. To see this, hiding loses only forced positions. A low sibling can supply a new unit only through a forced singleton. Any other new force must be the first forcing of $x$. Both can occur together only when a unit on an old unforced position also forces $x$, with no new exposed position. This accounts for the exception.

Stop at the first $u=0$. Each repeated arity has the same $u$ and the same full table up to signed renaming. Erase loops between equal arities among the positive-$u$ nodes. Each retained step is an actual step, using the later occurrence's outgoing edge. This argument counts transitions and never asserts that the shortened sequence is a new legal tree.

If the sequence visits the branch interval, start at its last visit. Otherwise start at the merge. Let $(a_0,u_0)$ denote this start, $A$ the maximum positive-$u$ arity and $N$ the number of edges including the last edge to zero. Summing the inequality gives
$$
 A-a_0\le \sum(\Delta a)_+\le N-u_0+1 .
$$
A last visit to the branch interval has $u_0=W+1$ and $N\le1+\max(0,A-T)$, which would give $u_0\le2$. Thus the sequence starts at $M>T$, $u_0=r+1$ and $N\le A-T$. This gives $r\le M-T$.

**Why equality fails.** Equality requires the double loss and tightness on every retained edge. Every arity from $T+1$ to $A$ has positive $u$. The terminal node is low since it cannot use those arities or the branch interval and the last step cannot grow. Before the double loss, $x$ is still unforced. Each retained edge there must be a forced singleton join. Any other sibling cannot increase the number of exposed forces or decrease $u$, giving strict slack.

At the merge a single clause spans all unforced positions. Up to the exceptional step the table on the unforced positions therefore remains either a single spanning clause or completely free. Indeed a tight singleton step either adds a new independent force or fixes a position of the current table. Substitution shrinks or satisfies a clause and hiding forced positions does not affect the rest. The property survives loop erasure because it is invariant under the full table match. Fixing one position can therefore force a second only from a binary clause on the **last two** unforced positions. The exceptional step must be the terminal step. Yet its singleton sibling cannot contain the outstanding row $x\lor\neg a_1\lor\neg a_2$ since both $a_1,a_2$ are shared. They remain exposed and forced after this step, so the node is high, a contradiction. This proves the claimed strict inequality.

## 4. Union, projection and remaining scope

On the afternoon family $x\lor\neg a_1\lor\neg a_2$ forces the guard under the private units and $a_1\lor b$ has two true literals. Section 1 gives strict two for every key from $p+G-1$. The short splice and balanced branches give strict one through $\lfloor p/2\rfloor-2$. Local visibility gives one throughout for the negative chain. At each settled length all $2^f$ completed keys are covered exactly once by optimum. Every one of the $3^f$ originals has the same singleton spectrum, with no projected score overlap. Their unrestricted $C,D$ remain distinct. Different originals have $4^f$ total incidences with keys and $7^f$ ordered pairs including the diagonal share a key. Opposite pins give no common key, otherwise $u$ jointly free pins give $2^u$ common keys.

For a nonempty overlap take $x\lor a,a\lor b,b\lor c_i$ for $1\le i\le k$ with $x,b$ true, $k\ge0$. At $m\ge k+3$ we have $p=k+2,G=2$. Negative $a$ forces the guard with two different heads for $a$, giving strict two. Positive $a$ gives strict one by the [nonforcing construction](2027-01-02-morning-review.md#2-a-strict-threshold-for-arbitrary-exterior-signs-and-supports). The two disjoint classes each contain $2^k$ keys. On originals the two projected classes each contain $2\cdot3^k$ patterns, their intersection is the $3^k$ patterns leaving $a$ free, and their union has $3^{k+1}$. Locally all score one.

At every size the [general partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still uses verdict and optimum for completed witnesses and accepted addition-only RUP refutations, including empty premises and omitting the terminal empty proof line. Each completion has exactly one minimum. Completeness gives a witness or refutation for every original, and soundness excludes opposite verdicts. Projected score classes overlap exactly where different completions attain those scores. Recording the whole attained set restores disjointness. A local match preserves one table and a profile match the score of one layout. Collective coverage may change the matching completion by challenge. Individual coverage requires one throughout. Signed rows, units, assignment, wiring, masks, occurrence maps and proof histories remain data. Section 3 fixes the part below the merge. It neither settles other groupings there nor proves an unrestricted impossibility or any bound on proof discovery.

## 5. Checks and corrections

* [S02-01](2027-01-02-S02-01-threshold.md) and [T02-01](2027-01-02-T02-01-support.md) correctly count actual arrivals and irreversible losses. At exposed arity at least two a clausal table allows zero visible unit forces. Repeated widest leaves cannot be discarded before applying that argument. The [independent audit](../../experiments/results/cnf-opus-jan02-afternoon-review/audit.json) rebuilt the input sets and matched all 748 and 41 respective decisions. It checks [115 strict trees](../../experiments/results/cnf-opus-jan02-afternoon-review/trees.json) on 122,785 partial inputs and 674 exclusions on 685,662 subsets. The 108 exceptions in the first sample are below the hypotheses of Section 1.
* [New checks](../../experiments/results/cnf-opus-jan02-afternoon-review/edge.json) add 37 missing crossing cases at $p=G=2,m=3$, 63 other sign choices on one nested support chain and five additional-row cases. All 105 give two over all strict trees and masks. The relaxed counting inequality alone permits the extra step. Exhausting abstract walks through height eight confirms this, which is why the final table argument is necessary.
* [S02-02](2027-01-02-S02-02-collision.md) correctly reports the collision of the particular construction at $p+1$. The [replay](../../experiments/results/cnf-opus-jan02-afternoon-review/tail.json) recalculates each table from the original rows, checking 36 inside and 14 boundary cases over 61,128 nodes. [T02-02](2027-01-02-T02-02-descent.md) has the right restricted bound but the proof needs the replacement above. A branch table can reappear. The last such return is what rules out a complete score-one continuation.

Each command from the repository root reproduced its adjacent JSON under two hash seeds.

```sh
python3 -B -m experiments.results.cnf-opus-jan02-afternoon-review.audit
python3 -B -m experiments.results.cnf-opus-jan02-afternoon-review.edge
python3 -B -m experiments.results.cnf-opus-jan02-afternoon-review.tail
```
