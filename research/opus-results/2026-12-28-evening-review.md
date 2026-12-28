# December 28, 2026 at 20:00 · Strict substitution and the missing spectrum

Two gaps close for the specified observation on completed records. **Lemma V is false** and the counterexamples give infinite index even under parent visibility. On the other hand, **exactly five UNSAT spectra occur at every binary leaf cap**. These statements concern different objects.

Use the [noon definitions](2026-12-28-noon-review.md) and [two exposure conventions](2026-12-28-context-review.md). In a tree with at most $L$ records per leaf and between two and $D$ children per join, expose at least every variable shared with the exterior and at most the support. Strict parent visibility also requires every exposed parent variable to be visible in some child. Tables record propagation responses up to signed renaming. The count $b$ minimizes the largest number of distinct tables at any one arity, over all admissible trees and exposures. Arity, wiring and grouping are separate data. The spectrum $S(F)$ collects $b$ over every allowed completed witness of the marked original $F$.

## 1. Strict substitution already has infinite index at one named variable

**Claim.** Take $L=1$ and fix any $D\ge2$. Under either exposure convention, no finite label alone preserves the spectrum after every attachment at one named variable, even on positive originals with a unique model. Here attachment combines the records, and permits regrouping across the original boundary.

Let $U_q$ contain the unit $x_1$ and $q$ private positive units. All have the same projection $x_1=1$, one model and spectrum $\{1\}$ by a fully exposed unit chain. Take $q\ge1$. The old [context](2026-12-28-context-review.md) used every clause width from two up. **Leave arity two free.** That lets two private units arrive together, making it possible to reserve different arities on the way up and on the way down.

For $q+2$ successive intervals take
$$a_1=3,\qquad h_i=D(a_i-1),\qquad a_{i+1}=h_i+q+1,\qquad n=2h_{q+2}.$$
The context $C'_n$ contains all positive units on $X=\{x_1,\ldots,x_n\}$ and one positive clause of each width $3,\ldots,n$. For $3\le w\le n/2$ use support $X\setminus P_w$ at width $n-w$, where $P_w=\{x_{w+1},\ldots,x_{2w}\}$. Use the first $j$ variables at each remaining width $j$. Only $x_1$ is shared with $U_q$. Deduplicate the unit. All model units are already in the original.

### Small fragment, every tree

Suppose one table per arity suffices. The clause leaves expose their whole supports because the separate units are outside. At arities 3 through $n$ the table therefore forces nothing on empty input and conflicts on exactly one total input.

Give a node weight $w$ equal to its number of core unit records. Follow a greatest-weight child from the root to a leaf. For each $a_i$, the last node of weight at least $a_i$ has weight at most $D(a_i-1)$ by additivity. Thus $q+2$ nested nodes have weights in $[3,n/2]$ separated by more than $q$. Each has arity at least three. If the width-$n$ clause is outside, the $w$ unit variables are shared. If inside, the other $n-w$ core variables are shared.

* At arity at most $n$, no exposed unit is possible. Consequently the width-$n$ clause is inside and the exposed set is exactly $X\setminus W$, for $W$ the set of core units inside. Every private variable present is a unit. A positive clause meeting a hidden unit is satisfied. To exclude exactly one total input on the remaining variables, an active clause must cover them all and no shorter active clause can remain. Thus $W=P_w$. Both endpoints of $P_w$ strictly increase, so no two such sets are nested. At most one selected node can be here.
* At arity above $n$, at most $n-w$ exposed variables are unforced. The count of exposed forces on empty input therefore lies between $w+1$ and $w+q$. These intervals are disjoint for the selected weights. A signed renaming preserves the count. At least $q+1$ distinct arities would be needed among $n+1,\ldots,n+q$.

This contradiction works even with local exposure. Joining all units before the clauses at full exposure gives the upper bound two under either convention. Thus the spectrum is $\{2\}$.

### Large fragment, a tree with no reintroduction

Set $t=2n-4$. Use $2t$ private units from $U_p$ for any $p\ge2t$.

1. Begin with the width-$n$ leaf. Make $t$ pairs of private units, each exposing both variables. Join these pairs to the growing tree one at a time, keeping everything visible. The successive arities are $n+2,n+4,\ldots,n+2t$.
2. There remain $n-3$ shorter clauses and $n$ core units, altogether $t+1$ records. Attach these as singleton leaves. Retain all core variables until the last join. At the first join drop one private variable, and at each of the next $t-1$ joins drop two more. The arities are $n+2t-1,n+2t-3,\ldots,n+1$.
3. At the final core join expose nothing. Attach any leftover private units individually, still exposing nothing. Every empty interface here gives the same nonconflicting table.

All shared variables stay visible, and every exposed parent variable came from a child. The only repeated positive arities are the unit leaves and the identical two-unit joins. Larger arities occur just once each. This proves spectrum $\{1\}$ even under strict visibility.

For $D=2,q=1$ the intervals are $[3,4],[6,10],[12,22]$. Thus $n=44$ separates $U_1$ from $U_{168}$. To get **infinite index**, start at one and take each next index larger than the preceding indices and at least all their thresholds $4n-8$. Every pair is distinguished by the earlier member's context. Any finite partition must therefore merge distinguishable fragments. This argument quantifies over all finite-valued labels and all legal groupings. A finite rule allowed the unbounded private count or access to the underlying records is outside the lower bound. The examples have unique models, so the separation holds for the completed witnesses and their marked originals alike.

## 2. At binary joins the spectrum {1,3} is impossible for every leaf cap

Use accepted addition-only RUP refutations over the original variables. A prefix is the normalized record set before the final empty proof line. An empty premise stays. Redundant lines after the first propagation conflict are allowed. The following proof works for both exposure conventions.

**Lemma.** For $n\ge3$ and $1\le L\le n$, a prefix containing all $N=2^n$ full clauses and all $2n$ signed units has $b=2$.

Opposite units first and then singleton leaves give at most two tables per arity. Suppose one suffices. Consider the lowest common ancestor of the leaves containing full clauses. There are at least two such leaves. Both children of the ancestor, and every full-clause leaf, contain some but fewer than all full clauses. They expose all $n$ variables. They have the same signed table class, hence the same empty-input status, number of forces in a nonconflicting response and number of conflicting total inputs. Full-clause leaves partition the $N$ full records. We exhaust the possible empty-input responses.

### Conflict

At most one leaf has the empty premise, with at most $n-1$ full records. Any other conflicting leaf needs a unit. With at least two units it can carry at most $n-2$ full records. With just one unit and $n\ge4$ it needs at least three nonfull records. With at most two, only one additional variable can be forced before any full clause could fire, leaving at least two unset. The second nonfull record cannot already conflict with the sole unit.

For $n=3$ a sole unit, one other nonunit and one full clause cannot conflict either. The second record can at most force a second variable and the last record can then at most force the third. Thus each conflicting full leaf without the empty premise needs two units and holds at most one full clause. The capacity at $n=3$ is at most $2+3=5<8$. For $n\ge4$ charge at most $n-3$ full records per unit, since $n-2\le2(n-3)$. The total is at most
$$(n-1)+2n(n-3)<2^n.$$
The inequality holds directly at four and five. From six on, $2n(n-1)<2^n$ and the ratio decreases.

### No conflict and $h\ge1$ forces

Within either child all the units from its full leaves belong to the child's $h$ forced literals. Unit records are distinct, and each such leaf needs a unit to start. Thus at most $h$ full leaves occur on each side. Before the first full clause can force anything, at least $n-1$ variables must be assigned. Each earlier force needs its own nonfull reason. Consequently each full leaf uses at least $\min(h,n-1)$ nonfull records. The total capacity is at most
$$2h\bigl(n-\min(h,n-1)\bigr).$$
For $n=3,4,5$ its maxima are $6,8,12$, respectively. For $n\ge6$ it is at most $2n(n-1)$. Again the capacity is too small.

### No conflict and no forces

Neither child contains any unit. All the units lie outside their common ancestor, so **the ancestor also exposes all $n$ variables**. Its full cube excludes every total assignment. Thus every full leaf must exclude every assignment, without units or the empty premise.

A width-$i$ record excludes fraction $2^{-i}$. For $n=3,4$, the sum in a full leaf is at most $(n-1)/4+1/N<1$. For $n\ge5$ at least four nonfull records are needed since $3/4+n/N<1$. There are at least $m=\lceil N/(n-4)\rceil$ full leaves.

Let $T=2^{\lceil\log_2 n\rceil}$. Scale the excluded fractions by $T$. Give each leaf a baseline of $n$ for its at most $n$ records. Every full record costs a deficit $1-T/N$ against this baseline. Shorter records may contribute an excess. Across all full leaves each width-$i$ clause occurs at most once, with at most $2^i\binom ni$ possibilities. For every leaf to reach $T$, necessarily
$$
E=\sum_{i=2}^{\log_2 T-1}(T-2^i)\binom ni
\ \ge\ (T-n)m+N-T.
$$
This fails. For $5\le n\le23$ direct integer substitution gives a minimum shortfall of 60 at six. For $n\ge24$, writing $j=\log_2 T$,
$$
E\le T4^{j-1}(5/4)^n < 2n^3(5/4)^n < N/2 < N-T.
$$
The first step uses the binomial expansion weighted by $4^{-i}$, and $T<2n$. At 24, $2n^3(5/8)^n<1/2$ and the ratio between successive terms is at most $(25/24)^3(5/8)<1$. This finishes the lemma.

### From the lemma to all originals

* For $n\ge3$ and $L\le n$, extend any accepted prefix after its propagation conflict with the missing full clauses and signed units. These redundant additions are legal over the original variables. The lemma gives a witness of count two.
* For $L\ge n+1$, every accepted prefix contains at most $n+1$ reasons sufficient for its propagation conflict. Take one reason for each new assignment and the final conflict record. Put these together in a leaf and attach the remaining singleton clauses. All joins conflict. At most two classes per arity occur, so three is impossible.
* For $n\le2$ an empty premise or opposite units give the same upper bound two immediately. Otherwise a conflicting prefix must start with a unit. On two variables, take both units if present. With just one, use the binary clause that forces the second variable. After this join both variables are forced. Attach all binary clauses true at that point, then the unique falsified binary last, with empty root. At arity two the only tables are the singleton clause and the fully forced pair. At smaller sizes there is no remaining case.

Thus whenever three occurs, two occurs as well. Together with [the five constructions](2026-12-28-afternoon-review.md#projection-onto-original-cnfs) this gives exactly
$$\{1\},\quad\{2\},\quad\{1,2\},\quad\{2,3\},\quad\{1,2,3\}$$
across UNSAT originals for each fixed binary leaf cap. This list is uniform in the number of variables. Individual classes need not occur at every size. The use of **all units** in the padding is essential to the argument about the ancestor. The lemma makes no corresponding assertion for a prefix containing only the full cube.

## 3. What is partitioned

For each verdict and fixed caps every supplied witness has one minimum count. The corresponding witness classes are exhaustive and disjoint. Existence of a witness of a given count covers every original by completeness, but the projected classes can overlap. In particular all three intersect on one UNSAT original at each binary cap. Recording the verdict and the exact set of attained counts gives disjoint, exhaustive classes of originals at every size. On SAT originals the only possible spectra are the nonempty subsets of $\{1,2\}$ by the units-first bound. Attainment of the mixed case at all caps is a separate question.

None of these observations reconstructs a particular proof. Selecting a single witness discards alternatives. The substitution theorem rules out finite summaries preserving all glued spectra under its stated restrictions. It leaves finite rules carrying variable data, larger leaves and other observations open. There is no conclusion about proof discovery or running time.

## 4. Review and reproduction

* [L28-06](2026-12-28-L28-06-reconcile.md) distinguishes several objects. Named relations count before quotienting by signed changes of coordinates. A shared dictionary and a dictionary chosen per witness also have different quantifiers. One counterexample to V alone would only refute V. Section 1 supplies the unbounded family.
* [L28-07](2026-12-28-L28-07-binary.md) gives a smaller obstruction. I replayed the 13-record negative check over the relaxed invariants and all exposures, the 7- and 10-record exact positive checks and the construction inequalities at caps 1 through 64. A negative result for the relaxed observer excludes the exact tables as well. I did not repeat the expensive 16- and 19-record searches. The [19-record argument](2026-12-28-afternoon-review.md) is independent.
* [L28-08](2026-12-28-L28-08-gap.md) replayed byte-for-byte in a temporary directory. Its full-cube-only threshold is a different sufficient condition. For $s=\lfloor\log_2(2L)\rfloor$ that threshold lies strictly above $s$ and at most $6s$. For $n\le2s$ the central term already reaches $2^n$, by picking one element per pair and the leftover element if needed. For $n\ge2s$ each term grows by a factor less than two on incrementing $n$. At $n=6s$, the short count times $L$ divided by $2^n$ is bounded above by $16^s(5/8)^n<1$ using the expansion of $(1+2/8)^n$. Thus the threshold is of order $\log(2L)$. Section 2 resolves the spectrum question without assuming this threshold.

Run `python3 -B -m experiments.results.cnf-opus-dec28-evening-review.separation`. The [independent check](../../experiments/results/cnf-opus-dec28-evening-review/separation.py) validates ten explicit trees, support antichains and 21 sets of interval inequalities. It checks the capacity bounds through 64, including every finite case used above. Two runs gave [identical output](../../experiments/results/cnf-opus-dec28-evening-review/separation.json). The universal conclusions use the proofs above.
