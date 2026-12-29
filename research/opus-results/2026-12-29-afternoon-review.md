# December 29, 2026 at 16:00 Berlin · Different models of one original

**First open implication.** Does equality of responses under all attachments imply equality of the completed families? The [noon proof](2026-12-29-noon-review.md) answered yes with one private variable. With two, even distinguishing every individual completion need not separate the sets of completions using the same tests.

**Result.** Section 1 gives an optimal pair of tests on one two-private-variable example and an explicit failure of the singleton-only inference. Section 2 reduces the within-core question to a finite list of precise distinctions. Sections 3–5 prove an unbounded result. For any fixed caps, the same signed original can have arbitrarily many models that must remain distinct under substitution, even if the decoder has the entire original. When private units are fixed or omitted, the sets of attained responses distinguish all the resulting originals as well.

Use the [dawn definitions and lemmas](2026-12-29-dawn-review.md). A completion adds all model units, merging duplicates. A leaf holds 1 through $L$ records and an internal node has 2 through $D$ children. Each exposure lies in its support and contains every position shared with exterior records. Strict visibility additionally requires every parent position to be exposed by a child. The node table records conflict or the newly forced exposed literals on each partial input, up to a single signed bijection. The number $b$ minimizes the largest number of distinct tables at any one arity over all admissible regroupings and exposures. A completed model always has $b\in\{1,2\}$ by joining fully exposed units first and then attaching single clauses. The observation on originals takes the set across **all** compatible completions. The only shared variable is $x=x_1$. Private positions are fresh.

## 1. Two tests distinguish all nine faces

**Lemma.** For $L=1,D=2$, take the original with unit 1 and nonunits
$$
 (1,-3),\quad (1,-2,-3),\quad (1,-2,3).
$$
Each of 2 and 3 can be fixed positive, fixed negative or left free. These nine restrictions, called faces, give nine different responses to the following pair of tests under either rule. Both tests include positive units 1,4,5. Their additional clauses are
$$
 A=\{(1,4,5),(1,-4,5)\},\qquad B=\{(1,4),(-1,-4,5)\}.
$$

The control $J$ contains just units 1 and 4. In order of the signs on positions 2 and 3, the exact minima are

| Test | ++ | +− | −+ | −− |
|---|---:|---:|---:|---:|
| A, both rules | 1 | 1 | 2 | 2 |
| B, both rules | 2 | 1 | 2 | 1 |
| J, local | 2 | 1 | 1 | 2 |
| J, strict | 2 | 2 | 2 | 2 |

**Certificates.** [The checker](../../experiments/results/cnf-opus-dec29-afternoon-review/responses.py) normalizes the supplied marks by private sign changes and the private swap. For each 1 the [evidence](../../experiments/results/cnf-opus-dec29-afternoon-review/responses.json) gives an explicit binary tree and signed maps to the first table of each arity. The six trees check 5,418 partial inputs across their nodes. The two local witnesses for J reintroduce 4. For each 2 the [morning obstruction](2026-12-29-morning-review.md#4-checking-every-claimed-minimum) has zero root states. Every hidden position has its unit in the node. Thus the number of good total inputs and the exposed forces on empty input are necessary invariants. The recursion tries every split and allowed exposure, rejecting disagreements at common arities. Its negative results exclude all admissible trees. No positive claim uses numerical agreement alone.

A and B each read one coordinate. The set in each column is a singleton of the corresponding sign if fixed, or both values if free. Hence the pair reconstructs every face. One pinned test could distinguish at most two of the four singleton faces. Conversely A and J locally distinguish all four vertices, yet fixing only 3 either way and leaving both variables free all give the same response, both values in both columns. They distinguish just seven faces. B separates the three tied originals. This refutes a claim about a fixed test suite. It leaves all-context necessity intact.

## 2. What overlapping families have in common

**Core lemma at every size.** At a fixed boundary value, delete the units of a marked completion and retain the declared positions and the named boundary. The resulting signed nonunit set up to private signed permutations is its core. Two nonempty fibres sharing a type have the same core. Indeed removing the units commutes with the identification of their common type. Given a core, the largest fibre is obtained by requiring just the chosen boundary value. Every other nonempty fibre on that core is the image of the compatible assignments satisfying some private unit restrictions, modulo the signed symmetries of the core. Conversely those restrictions are realized by adding the specified units. A fibre can be disjoint from another on the same core.

**Exactly two private variables.** The [independent census](../../experiments/results/cnf-opus-dec29-afternoon-review/cores.json) normalizes a marked assignment to all true and enumerates the $2^{16}$ possible nonunit subsets there. It groups by the largest fibre. This identifies the core exactly since a common type suffices and renaming preserves the largest fibre. Every proper fibre has size at most two because it fixes at least one private value. The [code](../../experiments/results/cnf-opus-dec29-afternoon-review/cores.py) checks all unit restrictions and reproduces 33,280 singletons and 4,849 multiple fibres.

| Largest fibre | Cores | Proper two-type fibres per core | Shape |
|---:|---:|---:|---|
| 1 | 24,734 | 0 | point |
| 2 | 3,715 | 0 | pair |
| 3 | 348 | 2 | path on three vertices |
| 4 | 18 | 4 | square |

Across the 28,815 cores the unordered comparisons within a core comprise 10,850 nested, 420 overlapping incomparable and 5,743 disjoint pairs. Different cores are always disjoint as sets of types.

**Reduction.** Within each core any collection of binary tests separates all the fibres exactly when it distinguishes the vertices and separates each proper two-type fibre from the largest fibre. There are $348\cdot2+18\cdot4=768$ such extra comparisons in the census.

Necessity is immediate. Once vertices are distinct, a multiple fibre cannot match a vertex since at least one column is mixed. If two edges sharing a vertex agree in every column, their other endpoints must agree in each column. Indeed the common vertex's value and the set of one or two values determine the remaining value. Disjoint edges in a four-type core exhaust the largest fibre, so equal responses would also equal its response. This proves sufficiency. It also checks out over all 8 and 128 subsets of nonconstant binary cuts up to complement on three and four vertices. In the square case 96 suites separate the vertices and only 74 distinguish all faces. This is a combinatorial check over abstract cuts. Realization by actual contexts requires witnesses. Different cores still require separate comparisons, including disjoint multiple fibres.

## 3. An unbounded family on one signed original

**Theorem.** Fix $L\ge1,D\ge2$ and $r\ge1$. For every sufficiently large core size $n$ there is a single signed original $F$ with exactly $k=2^r$ models, all having $b=2$ before attachment. Write $U_q$ for the unit on $x$ and $q$ fresh positive units. There are integers $0=q_0<q_1<\cdots<q_k$ such that for each model $i$ and either convention
$$
 b(M_i\cup U_{q_j})=
 \begin{cases}1&i\le j,\\2&i>j.\end{cases}
$$
The models are ordered lexicographically on the $r$ free positions. It follows that the $3^r$ originals obtained by fixing or leaving free each of these positions have pairwise different responses, although all have the same unglued spectrum $\{2\}$. In fact just the $k-1$ interior columns suffice.

**Sizes.** Write $m=8\lceil\log_2 n\rceil$ for the existence proof. With $q$ extra units use the dawn heavy-path windows $a_1=m+1$, $h_j=D(a_j-1)$, $a_{j+1}=h_j+q+2$. Their last endpoint is
$$
 H(q)=h_{q+1}=D^{q+1}m+(q+1)D(D^q-1)/(D-1).
$$
Set $u_i=H(q_{i-1})+r+L$ and $q_i=\lceil u_i/(m-1)\rceil$. The $q_i$ increase strictly. For each fixed index they are bounded independently of $n$ by induction, since bounded $q$ gives $H(q)=O(m)$. Hence $u_k=O(m)$ and we can demand $2u_k\le n$, $m\ge \max(L,r+2,3)$, $q_k<n$ and all the [dawn occupancy hypotheses](2026-12-29-dawn-review.md#2-why-packing-cannot-vacate-an-intermediate-arity). The constants can be extremely large.

**One common signed object.** Let $X$ be the $n$ positions, $t=x_n$, and $P$ the $r$ positions immediately preceding $t$. Give all positions outside $P$ positive units. Write $S_i$ for the last $u_i$ positions, including $P,t$, and $e_i=n-u_i$. Keep the dawn intermediate widths unchanged. At each $m<j<n$ there are $C=4Ln$ records, one chain clause $E_j=(x_1,\neg x_2,\ldots,\neg x_j)$ and $C-1$ ordinary clauses positive on $x,t$ with the common support for that width. The ordinary supports form an antichain.

For each assignment $i$ on $P$ include one full clause $A_i$ containing positive $x$, a literal false under $i$ on each selector in $P$, and negative literals on every other position. Include its variants obtained by changing just one negative to positive at each $z\in S_i\setminus P$. Complete the $B=8L^2n^2$ full records with variants of $A_1$ changing subsets of $S_1\setminus P$ of size at least two. The selector signs distinguish the groups. There are $\sum_i(1+u_i-r)$ required full records and $2^{u_1-r}-1-(u_1-r)$ available fillers, enough for large $n$. Every nonunit contains positive $x$. Exactly the $r$ unpinned positions vary. The clauses are identical in all completions. Only selector units change.

## 4. Lower and upper bounds over the permitted trees

**Lower for $j<i$.** Now $q=q_j$, so $H(q)\le u_i-r-L\le n/2$. Suppose there is one table per arity. The [occupancy lemma](2026-12-29-dawn-review.md#2-why-packing-cannot-vacate-an-intermediate-arity) uses only supports, widths and multiplicities. At every arity $m+1$ through $n$ it requires a table with no empty-input force and between one and $L$ conflicting total inputs. The signs of the selector units do not affect that argument.

Follow a heaviest child by the number $w$ of units on $X$. The last node of weight at least $a_l$ has $a_l\le w\le h_l$ because its children each weigh less than $a_l$. At any of the $q+1$ selected nodes, let $W$ denote the positions of those $w$ units. The only possible extra force on empty input is $x$. The ordinary clauses have both $x,t$ positive, a chain clause can force only $x$ since $x$ cannot become false, and a full clause has at least $n-w\ge2$ open positions until $x$ is forced. This remains true for every pattern of negative selector units.

If a full record is outside, $W$ must be exposed. Otherwise all of $X\setminus W$ must be exposed. Either gives arity at least $m+1$. Arity at most $n$ forbids exposing any unit, so all full records are inside and the exposure is exactly $X\setminus W$. A hidden $x$ satisfies every nonunit, leaving zero conflicts. For visible $x$, set it false and give the other positions their model values. The full clause $A_i$ is falsified. For each $z\in S_i\setminus(P\cup W)$ also flip just $z$ in a separate input, falsifying its one-change variant. These inputs respect every hidden unit and are distinct on the exposure. There are at least $1+u_i-r-w\ge L+1$ conflicts.

Every selected arity must therefore exceed $n$. At most $n-w$ visible positions can be unforced, so the number forced lies in $[w+1,w+q+1]$. These ranges are disjoint across the windows. The $q+1$ nodes would require different arities, but there are just $q$ available. This excludes every grouping even with local exposure.

**Upper at $q_i$.** Start with $A_i$. Partition $S_i$ into $q_i$ nonempty blocks of size at most $m-1$ with $t$ in the first block. To each block add **one fresh context unit** and build the fully exposed unit chain. Join the blocks successively to the current node, keeping every position visible. The high arities are $n+1,\ldots,n+q_i$, each reached once by a block. After the first block attach the ordinary intermediate clauses singly. For each other full clause attach it once a block supplies a satisfying unit. Another group's anchor or variant is satisfied at a differing selector, while a variant in group $i$ is satisfied on its changed position. In group 1 the same reasoning covers the fillers. Each attachment preserves the whole table, since contradicting a present unit already gives conflict.

At the last high interface attach all $E_j$ with $e_i<j<n$. Under the suffix units each is satisfied or reduces to $E_{e_i}$, the same residual as $A_i$. Now attach $E_{e_i}$ exposing only the prefix through $e_i$. No dropped position is used outside. Continue as in the [dawn descent](2026-12-29-dawn-review.md#3-a-common-lower-bound-and-the-end-of-the-upper-construction), adding and hiding the last prefix unit and attaching the resulting chain clause until $m+1$. Join the units on 2 through $m+1$, expose the forced $x$, and attach unit $x$ at the empty root. All low positive arities are fully forced up to signed renaming, the middle ones are single-clause tables, and each high arity has a single table. This is a strict binary tree with singleton leaves. Any extra fresh units can be attached one by one at empty exposure. Thus one persists for all $q\ge q_i$.

## 5. Projection, parameters and limits

For a face, use zero-based ranks $0,\ldots,k-1$ in lexicographic order, positive signs first. Among columns $1,\ldots,k-1$, the number returning only 2 is the least rank on the face. The number containing 2 is the greatest rank. Their binary expansions agree on each fixed bit and differ on every free bit. Thus **the union of the model responses determines the entire face**. Faces may overlap as sets of models, but the resulting all-context classes are distinct. Conversely all completions of the same face glue in precisely the same ways up to private renaming. These are exact classes on this family.

The $k-1$ interior tests are optimal among fixed lists of $U_q$ tests. Adding more isolated units preserves one, so each marked model's answers are monotone in $q$. A list of $p$ tests gives at most $p+1$ such binary patterns. This claim does not constrain arbitrary attachments or adaptive queries.

A substitution summary of a model needs at least $2^r$ possible joint label and parameter values **even given $F$**, its size and its unglued spectrum. For the originals it needs $3^r$ possibilities given the common signed nonunits and the common units outside $P$. Even fixing the same positions and number of positive pins leaves $\binom{r-1}{\lfloor(r-1)/2\rfloor}$ choices if the first $r-1$ positions are pinned. Each still admits two models. Any grouping or parameterization with fewer distinguishable states on the corresponding common data fails by collision. Unbounded parameters may carry the missing bits. The entire signed original together with its selected mark, or the full families for the set observation, suffices. The result concerns information, without a lower bound against all finite rule sets with arbitrary data.

For arbitrary sizes the [dawn count partition](2026-12-29-dawn-review.md#6-which-partitions-are-complete) still covers accepted model witnesses and addition-only refutations. Each proof has a unique minimum. On projection the two existential count classes can overlap for each verdict. Verdict and the full set of attained counts give disjoint, exhaustive original classes. The present substitution theorem concerns models only. It leaves general necessity across all cores unresolved.

## 6. Checks and scope

The checkout and origin agreed at `b3cd0e45a`. N29-09 was still in progress. Replays of [N29-02](2026-12-29-N29-02-occupancy.md), [03](2026-12-29-N29-03-heavy.md), [04](2026-12-29-N29-04-upper.md), [06](2026-12-29-N29-06-small.md) and the [noon checker](2026-12-29-noon-review.md) matched the saved JSON byte for byte.

Both new checkers reproduced byte-identical JSON. Run `python3 -B -m experiments.results.cnf-opus-dec29-afternoon-review.cores` and `python3 -B -m experiments.results.cnf-opus-dec29-afternoon-review.responses`. The second checks the exact inequalities for $L=3,D=2$ at $r=1,m=32,n=1144$ and $r=2,m=2^{23},n=2u_4$. The latter $n$ has 262,171 binary digits. Only integer inequalities are checked at those sizes. Four smaller strict trees exercise both selector signs and two successive blocks on 656,548 partial inputs, of which 459,280 conflict. These miniatures check the upper construction alone. The projected threshold profiles were checked through $r=8$, with 6,561 distinct faces there. The proof supplies the quantifiers for arbitrary fixed $r,L,D$.
