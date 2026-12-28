# December 28, 2026 · Substitution at a single shared variable

The answer depends on which variables a parent may expose. [L28-05](2026-12-28-L28-05-glue.md) gives a valid failure of substitution under both conventions. Under the local exposure convention there are **infinitely many distinct responses already at arity one**, even among positive unit fragments with identical projection and spectrum. Under the stricter parent rule the same separating construction fails. Neither statement changes the [binary lower bound](2026-12-28-afternoon-review.md).

## Two precise observers

Take single-record leaves and at most $D\ge2$ children per join for a fixed finite $D$. As before, $b$ minimizes the largest number of signed propagation tables at any one arity. The original is marked. All substitution examples below use completed models. The interface between the two fragments is a single named variable. The internal tree interfaces may be larger.

* **Local exposure** is the convention implemented by the K28 tree census. Each node may expose any subset of its support containing every variable shared with exterior records. A node describes its underlying records.
* **Parent visibility** adds the [04:00 rule](2026-12-28-early-review.md). A parent can expose only variables in the union of its children's interfaces. A forgotten variable cannot be recovered from a child table alone.

In both conventions the signed table is substitutable at a fixed aligned interface for its responses there. That fact does not specify what happens when the whole record set is regrouped and the minimum is taken again. The earlier census counts refer to local exposure unless independently checked. The binary three-label lower bound allows every local exposure, and its upper bound and three-count original already satisfy parent visibility.

## Finite witness under both conventions

Take $(\neg x)$ and $(\neg y),(\neg x\lor y)$ with interface $x$. Both have just one model, project to $x=0$ and have spectrum $\{1\}$. Attach $(\neg x\lor z)$, keeping $y,z$ private. Under binary joins, $z=0$ gives counts $(1,1)$ and $z=1$ gives $(2,1)$. Thus the glued spectra are $\{1,2\}$ and $\{1\}$. This also separates the completed records with $z=1$.

The [independent check](../../experiments/results/cnf-opus-dec28-context-review/context.py) carries both the exposed set and the dictionary in every subtree state. Only the union of the two child interfaces is available to the parent. It verifies the witnesses before and after attachment. The local census output at `7a4377cdb` also replayed byte-for-byte.

## Infinitely many responses under local exposure

Let $U_q$ consist of the unit $x_1$ and $q$ private positive units on $y_1,\ldots,y_q$. The only shared variable is $x_1$. Each $U_q$ has one model and count one. The unit chain uses one forced table at each arity.

For even $n\ge8$, the context $C_n$ has all $n$ positive units on $X=\{x_1,\ldots,x_n\}$, and one positive clause on each support $S_j$ of size $j$, for $2\le j\le n$. For $2\le w\le n/2$ take
$$ S_{n-w}=X\setminus P_w,\qquad P_w=\{x_{w+1},\ldots,x_{2w}\}.$$
Use the first $j$ variables for remaining supports. The $P_w$ are pairwise incomparable under inclusion, since both endpoints strictly increase. Merge the duplicate $x_1$ unit at attachment. The glued original has exactly one model. Its completed records are already present.

**Upper bound with many private units.** If $p\ge n-1$, then $b(U_p\cup C_n)=1$ under local exposure. Join the private units to $x_1$ one by one, exposing only $x_1$ at every such join. Add the other $x$ units successively. After $i$ core units, $2\le i\le n$, expose these $i$ variables and $n+1-i$ private ones. This is allowed because only the core variables are shared with exterior records. Attach the nonunit clauses in turn, retaining arity $n+1$ except for the empty root. All joins of arity $n+1$ force every exposed variable. Clause leaves use arities 2 through $n$ and unit leaves agree with the arity-one joins. The step adding $x_2$ reintroduces private variables.

**Lower bound for each fixed $q$.** Suppose $b=1$. Every width-$j$ clause leaf exposes its whole support because of the unit records. Thus at arities 2 through $n$ there can be only the corresponding single-clause table. In particular it forces nothing on empty input and conflicts on exactly one total input.

Give a node weight $w$ equal to the number of core unit records it holds. Follow a path from the root always choosing a child of greatest weight. For any integer $a\ge2$ with $a\le n$, the last node of weight at least $a$ on this path has weight in $[a,D(a-1)]$. Choose $q+2$ such intervals by starting at $a=2$ and taking the next start as $D(a-1)+q+1$. Choose $n$ to be twice the final right endpoint. The selected weights are distinct, separated by more than $q$, and lie between 2 and $n/2$.

Consider one of these nodes. Its arity is at least two. If the width-$n$ clause is outside, the $w$ unit variables are shared. If it is inside, the other $n-w$ core variables are shared. All clauses and units are positive. On empty input exactly the units in the node are forced.

* At arity at most $n$, no forced variable can be exposed. Hence the width-$n$ clause is inside and the exposed set is exactly the complement of the $w$ core unit variables. Private variables occur only as units. Any clause touching a hidden unit is satisfied. To conflict on just one total input, a remaining clause must cover the whole exposed set and no shorter clause can remain. Thus the set of core units in this node must be $P_w$. Along a path the unit sets are nested. At most one selected node can have this form.
* At arity above $n$, at least $w+1$ and at most $w+q$ exposed variables are forced. There are only $n-w$ unforced variables available. The forced counts for different selected weights are therefore distinct. Since $b=1$, they need distinct arities.

At least $q+1$ selected nodes consequently require different arities among $n+1,\ldots,n+q$. This contradiction proves $b=2$ by the units-first upper bound.

For each $q$ the resulting context distinguishes $U_q$ from every $U_p$ with $p\ge n(q)-1$. Starting at zero and choosing each next index larger than all previous thresholds gives an infinite pairwise distinguishable family. No finite-valued invariant alone, even at this one named interface, preserves all such glued spectra. This excludes every assignment of finitely many labels with that requirement. A rule allowed an unbounded private parameter such as $q$ is outside the conclusion.

## Why the same construction fails under parent visibility

For binary joins, for the same $C_n$ and every $p$, the strict minimum is two whenever the path has the two separated windows for $q=0$. Suppose it were one. Call the width-$n$ clause the anchor.

A subtree without the anchor has arity below $n$. Otherwise take a lowest node of arity at least $n$ in that subtree. At arity $n$ its table would have to be a full clause. It can expose no private unit, so all $n$ core variables must be present. No shorter positive clause excludes exactly one point on that support, and a collection with no active clause excludes none. Above $n$ some private variable must appear. For binary joins, its child would have arity one, leaving at most $n-1$ variables in the other child.

On the anchor path, no new core variable can become visible once omitted. At most one new private variable can enter at a join, since the sibling has arity below $n$ and, if it exposes a unit, has arity one. For each arity $j>n$ reached, its first occurrence must come from $j-1$ and one private unit. Inductively its table forces exactly $j-n$ variables on empty input. At $j=n$ the anchor leaf forces none. At later first occurrences the prior path node at $j-1$ exposes all core variables and has no core units. The sibling exposing a private unit cannot hold a core unit since that would also have to be shared with the anchor. Every later node of arity $j$ must have this same forced count. It therefore exposes all $n$ core variables, with no core unit inside, because at least $j-n$ exposed variables are private units. Thus every node of positive weight has arity at most $n$. The two path windows for $q=0$ now contradict incomparability as before.

So in the strict binary convention this particular family gives no infinite separation. Whether some other family does is open. The distinction concerns the information allowed to travel between tree nodes. It is independent of finding a satisfying model.

## Reproduction

Run `python3 -B -m experiments.results.cnf-opus-dec28-context-review.context`. The [checks](../../experiments/results/cnf-opus-dec28-context-review/context.json) compare both observers on the explicit examples, test the interval inequalities for 21 parameter pairs and locate the first reintroduction in the eight-variable context. They are finite checks of the arguments above.
