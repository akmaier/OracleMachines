# January 1, 2027 · Afternoon review · How many different widths must one test use?

**First unproved implication.** For fixed signed nonunits, caps, visibility rule and boundary sign, does equality of optimal model spectra against every compatible pinned model attachment imply equality of both [profile closures](2027-01-01-noon-review.md#1-what-we-compare)?

**Lemma.** Let $s\ge1$, $G=10s+4$, $n=44s+18+f$, $f\ge1$. There is a connected signed core on $n$ positions with $3^f$ original pin patterns, all different under each unrestricted closure. They all give the same spectrum $\{1\}$ against every compatible attachment with at most $s$ distinct clause widths above $G$. No restriction is needed on smaller widths, maximum width, number of rows of each width, number of tests or number of fresh variables.

The core is fixed **before** the test is chosen. Only the layout changes. For every $n\ge106$ take $s=\lfloor(n-18)/88\rfloor$. Then $f\ge(n-18)/2$. For this family a successful suite of optimal-score tests would need a single attachment with at least $s+1$ distinct widths above $G$, even if the suite is adaptive. This strengthens the [noon bound](2027-01-01-noon-review.md) in a different direction. In particular for $s\ge3$ the **unmodified** [morning test](2027-01-01-morning-review.md#3-the-attachment-and-its-two-readings) distinguishes the whole profile unions and returns the same optimum throughout. Its nonunits use only three widths.

## 1. Observation and core

A completion merges all model units with the original, dropping duplicates. Retain the original roles, pins, assignment and wiring as separate data. Each tree node exposes at least the positions shared outside. In strict mode a parent can expose only positions exposed by its children. The table gives propagation conflicts and new exposed forces on all partial inputs, up to a single signed bijection per node. A profile remembers the tree, exposed arities and table classes. The score $b$ minimizes the largest number of classes at any arity. We construct a binary tree with singleton leaves, full exposure below an empty root interface. It works for every positive leaf cap and every join cap at least two under either rule.

Pin $x,b$ positive. Use the other $n-2$ positions as path vertices $a_1,\ldots,a_{n-2}$. Include
$$
 (x\lor a_i),\qquad (x\lor\neg a_i\lor\neg a_{i+1}),\qquad (a_1\lor b)
$$
at all valid indices. Designate the first $44s+16$ path positions as two lists $A,B$ of $G$ pairs each and a reserve $Z$ of $2s$ pairs, all disjoint. Pin every designated position positive. The final $f$ vertices may be pinned either way or left free independently.

For each $r=5s+4,\ldots,G$ include the following pairs of all-positive clauses. Write $P_{i,k}$ for coordinate $k=1,2$ of pair $i$ of list $P$.

* $U(P,r)$ for $P=A,B$ has the two clauses on the first $r$ entries of each column of $P$.
* $V(P,r,z)$ replaces the last entry in each clause by the corresponding coordinate of pair $z$. Include every $z$ in $B$ for $P=A$ and every $z$ in $A$ or $Z$ for $P=B$.

These rows are distinct. Each clause contains at least two coordinates of its own column and at most one foreign coordinate. The extra rows need not be irredundant. They are part of the normalized records. All $2^f$ free assignments are valid. The core is connected via the path rows and uses $O(n+s^2)$ records.

## 2. Selecting an arity and every intermediate step

Let $F$ be the set of occupied exterior widths greater than $G$, with $|F|\le s$. They are the only widths above $G$ at which a singleton clause can collide with an internal table.

**Sparse start.** There is an allowed $r$ such that $h=2r>G$, $2h\notin F$ and
$$
 8|F\cap[h,h+\ell-1]|\le\ell\quad\text{for every integer }\ell\ge1.
$$
Indeed, take the leftmost remaining bad even candidate $h$ and an interval witnessing its failure. If it contains $m$ obstacles its length is at most $8m-1$, so it covers at most $4m$ even candidates. Remove all bad starts it covers and repeat. These intervals are disjoint, excluding at most $4s$ choices in total. At most $s$ further candidates have $2h\in F$. There are $5s+1$ choices. In particular $h,h+1,h+2$ are clear.

**Recursive grouping.** Fix $P$. Start with $U(P,r)$ or $V(P,r,z)$ as the two base clauses. Append a consecutive list of $j$ fresh pairs of positive units from the opposite list or reserve as allowed for $P$, disjoint from the base. Suppose $1\le j\le r$ and $h+2j\notin F$. Use only arities outside $F$ above the leaves. The resulting table has the two disjoint base clauses and $2j$ independent units. Every intermediate join also has two disjoint width-$r$ clauses and independent units.

For $j=1$ join the two leaves, then append the two unit leaves singly. For $j\ge2$ choose $1\le i<j$ with both $h+2i,h+2(j-i)$ clear. Among the $j-1$ splits at most $2\lfloor(2j+1)/8\rfloor<j-1$ are barred. Recursively build the first $i$ pairs on the given base. Build the suffix on $V(P,r,z')$ with $z'$ the last pair of the prefix. At the join its two extra clauses have support already present in the prefix and are satisfied by the units of $z'$. On every partial input disagreeing units cause conflict, and otherwise propagating those units first removes both rows. Only the suffix units are new. Every split uses a distinct cut between consecutive pairs. Thus no extra clause is spent twice. This argument controls every intermediate arity. Merely checking the last arity of a chain would leave its earlier collisions unchecked.

## 3. Crossing the two lists and passing the remaining obstacles

Use $U(A,r)$ with the first $r$ pairs of $B$ as units on the left. Use $U(B,r)$ with the first $r$ pairs of $A$ as units on the right. Both reach $2h$ by Section 2. The corresponding supports coincide. They need no common choice of split or common variable map.

Grow the right side with all remaining units except the reserve, one at a time. When the next arity $w$ is barred, take the least $j\ge1$ with $h+2j$ and $w-1+2j$ both clear. Such a $j\le2s<r$ exists. At most $\lfloor(4s+1)/8\rfloor+s<2s$ candidates are excluded. Join the next $j$ reserve pairs in one subtree by Section 2, using $V(B,r,z)$ based on the last pair of the first $r$ pairs of $A$ for the first jump, then the last reserve pair used so far. The two base rows are satisfied on the right and add no support. The resulting arity is $w-1+2j$.

**Reserve bound.** Let $m$ count obstacles strictly between $w-1$ and the landing arity. It includes $w$. Minimality gives
$$
 j-1\le\lfloor(2j+1)/8\rfloor + m-1,
$$
since earlier landing sites can hit at most $m-1$ obstacles other than $w$. Thus $j\le2m$. The passed intervals are disjoint, so $2s$ reserve pairs suffice. Each extra base again uses a fresh cut in the concatenation of the $r$ pairs of $A$ and the used reserve. The exterior has at least $\max F-1$ private positions when $F$ is nonempty. These are all available as ordinary unit increments, so the right side can pass the last obstacle before exhausting its ordinary units. Append all leftover units, including unused reserve units.

Append each unused $U(B,w)$ with $w<r$ to the left, clause by clause. Each is satisfied by its unit there. Append all other unused rows to the right. The right side contains the entire support and all units except the first $r$ pairs of $B$. Each longer $B$ column has a position beyond $r$. Each auxiliary row based on $B$ has an $A$ or reserve unit and each one based on $A$ has an $A$ unit. The path rows have $x$ or $b$, and each exterior row has its satisfying unit. Thus these joins leave the full tables unchanged.

Finally join left and right with empty exposure. All nonroot internal nodes have the same normal form at a given arity, two disjoint width-$r$ clauses plus one independent signed unit for every remaining exposed position. Match clause coordinates and signed units separately. The leaf widths avoid these arities, singleton clauses match at each width, and the root is the only nullary node. This proves $b=1$ against **all** the stated attachments without needing to exclude any other grouping.

## 4. Distinctions, unions and overlaps

Use $P_t(K)$ for profiles of completion $t$ after attachment $K$ and $P_E(K)$ for their union over $E$. Use **unrestricted** $K$ in
$$
 C(E)=\{t:\forall K,\ P_t(K)\subseteq P_E(K)\},\qquad
 D(E)=\{t:\exists u\in E,\ \forall K,\ P_u(K)\subseteq P_t(K)\}.
$$
The former allows the matching member to change across profiles. In the latter a single member works throughout. Matching a profile transports its layout score. By applying inclusion at the appropriate endpoint, equality of $C$ preserves the least optimum and equality of $D$ the greatest.

The [noon distinguishing tree](2027-01-01-noon-review.md#3-connected-cores-at-every-size) still works because all added rows have width at least four. Pair each $(x\lor a_i)$ with its incident unit. Start with the $x$ unit and pair 1, add $(a_1\lor b)$ and the $b$ unit, then each successive pair followed by the preceding triple. Place all wider rows last. By the morning placement theorem, a matching diagnostic profile must preserve the $x$ unit and $x$ presence. A nonincident unit in any pair would require an extra shared coordinate, and the two possible signs give two versus one successful total inputs. The unique binary row without $x$ forces the first vertex. At its join the wrong vertex would expose three shared private positions instead of two. Each subsequent triple must use vertices already chosen, since a new one would be shared with its outside unit and unforced where the source forces every position. Only the next path vertex supplies an unused internal edge. This excludes every different assignment simultaneously, with arbitrary reshuffling of all records. Consequently either closure restricted to these types recovers $E$ itself.

For these originals the $2^f$ completion keys partition the assignments. Each has an exclusive diagnostic profile. Other profiles may overlap. The $3^f$ originals have $4^f$ incidences with completed keys. Opposite pins give disjoint sets, otherwise the intersection contains $2^u$ keys for $u$ jointly free coordinates. This gives $7^f$ intersecting ordered pairs, including the diagonal. Keys differing in $d$ places coexist on $2^{f-d}$ originals. All these originals have identical optimal responses on the restricted tests. No encoding obtained solely from those responses can recover the profile unions, even with arbitrary adaptive choices.

At every size the [coarser classification](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still partitions completed models and accepted addition-only RUP refutations by verdict and optimum. Keep empty premises and omit the terminal empty proof line. Projection to originals covers all CNFs and overlaps exactly at multiple attained scores. Verdict and the full nonempty score set partition originals. This classification needs no new proof discovery. A finite rule may retain the variable rows, maps, assignments, masks and refutation histories. The necessity implication for unrestricted exterior width sets, the corresponding refutation question and a general impossibility result remain open.

## 5. Checks and scope of the review

[Widths](../../experiments/results/cnf-opus-jan01-afternoon-review/widths.py) checks 231,406 finite obstacle sets at $s=1,2,3$, including values near a billion, independently rebuilding the reachable intermediate sizes from the proposed splits. [Trees](../../experiments/results/cnf-opus-jan01-afternoon-review/trees.py) constructs 56 strict layouts with three free bits, both exterior boundary signs and all smaller widths. The checker verifies each record exactly once and recomputes the signed normal forms at 262,312 nodes. It only discards a row when an actual unit there satisfies it and verifies that no support is lost. For $s=4$ and $F=\{58,97,98,99\}$ the construction avoids the internal size 58 and passes from 96 to 100. The overlap check covers all ordered pairs of 27 patterns and of eight keys. The general claims use the proofs above.

No new Opus submission was present through `e7ddc85fe`. K01-01 was still marked in progress. The [L01-01 probe audit](2027-01-01-L01-01-probes.md) reproduced byte for byte. The [external review](../pequalnp-watch.md) records the tests drawn from the sources. Reproduce the new checks at the repository root and compare the standard output to the [saved files](../../experiments/results/cnf-opus-jan01-afternoon-review/).

~~~sh
python3 -B -m experiments.results.cnf-opus-jan01-afternoon-review.widths
python3 -B -m experiments.results.cnf-opus-jan01-afternoon-review.trees
~~~
