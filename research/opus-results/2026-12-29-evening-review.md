# December 29, 2026 at 20:00 Berlin · Two private variables on separate spokes

**First open implication.** Does equality of the sets of minimum table counts under every attachment force equality of completed record families? The [noon result](2026-12-29-noon-review.md) proved this with at most one private variable. Here we allow exactly two private variables, with at most one binary clause per spoke to the shared variable. Arbitrary units and unused positions are allowed. The contexts have no size or shape restriction.

**Result.** With singleton leaves and binary joins, the answer is yes under strict visibility on this domain. Six tests distinguish all 15 nonempty families at one boundary value. Both signs together give exactly **45 classes on 555 satisfiable originals**. Under local exposure seven tests give **43 to 45 classes**. One comparison up to sign remains. A separate lemma applies to every completed model at arbitrary size and grouping caps.

## 1. When the identities of optional coordinates can be omitted

Use the [dawn definitions](2026-12-29-dawn-review.md). A model completion adds all its unit records and merges duplicates. Partition the records among leaves of size 1 through $L$. Internal nodes have 2 through $D$ children. A node with support $V$ exposes a set $E$ between the set $S$ of variables shared with the exterior and $V$. Strict visibility also requires $E$ to be contained in the union of child exposures at each internal node. The table gives conflict or all newly forced exposed literals under unit propagation on the underlying records for every partial input. Compare tables by a single signed bijection. The minimum over trees and exposures of the largest number of distinct tables at one arity is $b$. For models $1\le b\le2$ by the fully exposed units-first construction.

**Lemma.** On any fixed grouping of a completed model, record just the exposure size $k$ at each node, retaining the underlying records. Every node's signed table class is determined. At leaves and under the local convention the allowable range is $|S|\le k\le |V|$. At a strict join with child supports $V_i$ and sizes $k_i$ it is exactly
$$
 |S|\le k\le |V|-\sum_i(|V_i|-k_i).
$$
All size assignments obeying these ranges lift simultaneously. The attainable collections of table classes at each arity, including their joint occurrences across arities, are therefore unchanged.

*Proof.* Every variable in $V\setminus S$ has its unit in this node, since an exterior unit would make it shared. Let $F$ be the variables forced on empty input. Thus $V\setminus S\subseteq F$. An input disagreeing with a forced value causes conflict. Consistent assignments on forced coordinates merely remove those pins from the list of newly forced literals. Indeed, closing the empty input first gives the same unit-propagation outcome as closing with those consistent pins already present. The response on $V\setminus F$ therefore does not depend on which optional coordinates were exposed. Keep $S$ fixed and match the exposed optional coordinates in any order, flipping signs to match their forced values. This carries the entire table across. Precisely $|F|-|V|+k$ positions are forced on empty input.

At a join each child omission is absent from every sibling and from the exterior. The omitted sets are disjoint, and the union of exposures contains $S$ and has the displayed upper size. Starting at the leaves, choose any permitted number of coordinates in this union containing $S$. Local joins may instead choose anywhere in $V$. Choices below a node impose no further restrictions above it. This proves both the lift and its converse. Taking all groupings preserves the claim. It applies separately to every compatible completed model after gluing, hence also to their union on originals. $\square$

The retained data include the records, tree, incidence with the exterior and forced values. The lemma does not identify tables across different pieces merely because arities agree. It also does not preserve a prescribed naming of optional coordinates in some stronger observation.

**Refutation control.** The premises $(1),(2,3),(4),(-4)$ admit the one-line RUP refutation by the empty clause. Group the first two premises against the last two. The first pair can expose just 1 or just 2 even strictly, using fully exposed leaves and empty root. The first choice forces its coordinate on empty input, the second leaves it free. The same size rule for the table therefore fails on supplied refutations. This example concerns a node and makes no claim that the minima differ.

## 2. A complete strict classification on two spokes

Take declared variables $x=1,y=2,z=3$. For each of $xy,xz$ allow no clause or one of four signed binary clauses. No other nonunits occur. Each coordinate can have no unit or either signed unit. At fixed boundary value, normalize all model units positive and orient the context by the same flip of $x$. For $v=y,z$ the letters are $U$ (no edge), $B=(x,v)$, $I=(x,-v)$ and $P=(-x,v)$. A two-letter word describes **different** spokes, modulo swapping $y,z$. In the noon example both clauses used the **same** private position.

Each model determines exactly one such word. The only possible multiple family for one spoke is $T=\{B,I\}$. In fact if the boundary literal is true either value of an unpinned endpoint works, and otherwise only the value making its private literal true works. Inconsistent units or demands can give the empty family. The two endpoints vary independently conditional on $x$. Thus a nonempty family is the product of two letters from $U,B,I,P,T$ modulo swapping, merging repeated words. Every pair occurs by pinning $x$ and fixing the endpoints as needed. The 15 sets in the table are distinct.

The entries below are sets of minima, with `*` denoting $\{1,2\}$. Strict columns run from S0 to S5 and local from L0 to L6. Each test includes the units on 1 and every position from 4 through $n$, plus the [listed context clauses](../../experiments/results/cnf-opus-dec29-evening-review/spokes.py). This includes isolated positions. Signed copies test the opposite boundary value.

| Family | Words | Strict | Local |
|---|---|---|---|
| BB | BB | `211112` | `2212222` |
| BI | BI | `121121` | `1221212` |
| BP | BP | `111111` | `1212222` |
| BT | BB, BI | `**11**` | `*2**2*2` |
| II | II | `122121` | `1121211` |
| IP | IP | `121111` | `1221212` |
| IT | BI, II | `12*121` | `1*2121*` |
| PP | PP | `111211` | `1211222` |
| PT | BP, IP | `1*1111` | `12**2*2` |
| TT | BB, BI, II | `***1**` | `****2**` |
| UB | UB | `212222` | `1211212` |
| UI | UI | `122221` | `1111211` |
| UP | UP | `112221` | `1111212` |
| UT | UB, UI | `**222*` | `1*1121*` |
| UU | UU | `112222` | `1111111` |

**Proof of necessity and sufficiency.** The six strict columns distinguish every row, and a pinned incompatible boundary gives the empty response. Each test with all its units is an original having a single model. Thus equality on all contexts implies equality of the two families, one at each boundary sign. Conversely, every model after gluing is a compatible pair and every compatible pair glues. Private signed renaming fixing $x$ carries the records, all regroupings and the tables along. Union over the context models proves sufficiency at every context size under either rule, by the [pinning lemma](2026-12-29-morning-review.md). This argument uses the full set in each column, even when individual model counts coincide.

**Projection.** The $3^3 5^2=675$ labelled originals give 1,024 original/model pairs. Exactly 120 have no model. Of the 555 others, 322, 153, 64 and 16 realize respectively one, two, three and four distinct signed words, retaining the sign of $x$. So projection of individual words covers all 555 but overlaps on **233**. Pairing the two full families instead yields a disjoint cover with 45 realized pairs, explicitly counted in [the histogram](../../experiments/results/cnf-opus-dec29-evening-review/counts.json). The 120 incompatible originals have the all-empty model response. This count excludes them from the SAT domain and says nothing about identifying their refutations.

**Local limit.** Only $BI$ versus $IP$ ties in these seven columns. In the two-sign histogram the only possible mergers are the two sign copies with the other boundary empty. By flipping $x$ in every context either both mergers hold or neither does. Thus the exact local number is **43 or 45**. Even the [noon test K](2026-12-29-noon-review.md) gives one on both of these new words. The two checked trees each use a local reappearance of a coordinate and pass 1,915 partial inputs. Under strict visibility S4 separates these words. Nothing here resolves all contexts for the local pair or all 38,129 nonempty families of the unrestricted [two-private-variable census](2026-12-29-afternoon-review.md).

## 3. What the checks prove

* **Upper certificates.** The [74 trees](../../experiments/results/cnf-opus-dec29-evening-review/trees.json) number their unit leaves 1 through $n$, then the nonempty spokes in order, then the context clauses. A triple gives left child, right child and the exposure digits. The afternoon checker verifies coverage, interfaces, strict visibility where required and every signed table comparison on 69,706 partial inputs.
* **Lower certificates.** The other 56 cells admit no one-table tree even with a relaxed comparison. For each nonempty subset of records keep its exposure size and the set of arity/signature pairs attained below it. A singleton nonunit exposes its whole support because its units lie outside. Every lower check also has a visible unit leaf. Their signatures are mandatory. Combine every unordered split and all legal sizes, rejecting contradictory signatures at one arity. Section 1 shows that every true one-table tree survives. In every lower cell the final set is empty. The two-table upper bound then gives equality.
* **Signature.** Use the number of nonconflicting total inputs, the number forced on empty input, and the sorted list, over both signs of every initially free coordinate, of how many *additional* positions a single pin forces, recording conflict separately. Hidden coordinates already have their units, so good total inputs correspond bijectively to satisfying assignments on the piece's support. All initially free positions are visible. A signed bijection preserves the list. Only S3 on $UP$ and $PP$ needed this third check beyond the earlier two statistics. A simple control is $\{(1,2),(1,2,3)\}$ versus $\{(1,2,3),(1,2,-3)\}$. Total inputs and empty responses agree. Pinning $-1$ forces 2 only in the first. The signature is used only as a necessary condition.
* **Independent controls.** All 255 nonempty pieces of a signed eight-record model give 45 further comparisons at equal size (909 partial inputs). The refutation control passes the repository checker. I replayed [Opus N29-09](2026-12-29-N29-09-biip.md) at `9cc7b4de6`, including the 240 controls, the 23-node tree and the obstruction for K. Its result, the noon comparison and the afternoon counts and responses reproduced byte for byte. The exploratory random context search is outside this verification.

Run `python3 -B -m experiments.results.cnf-opus-dec29-evening-review.spokes` from the repository root and compare stdout with `counts.json` in the same directory. The supplied records and grouping comparisons concern completed proofs only. They imply no bound on proof discovery.

## 4. A whole family of tests cannot separate the remaining 79 nested pairs

**Width bound.** Under local exposure at any fixed $L\ge1,D\ge2$, take an arbitrary completed model with maximum clause width $w\ge2$. Adding $q\ge w-1$ fresh isolated unit records always gives $b=1$. The original need not have a common literal. A record set consisting of units alone already gives one.

*Proof.* Take one original unit and join the fresh units to it successively, exposing only that original position at every join. No fresh position is shared outside. At the second original unit expose the whole accumulated support, including the previously hidden positions. Its size is $q+2>w$. Add the remaining original units singly, fully exposed. Now attach the original nonunits singly, keeping the full support. The arity-one tables are all forced. At arities 2 through $w$ only singleton clauses occur, one signed table class per width. Above $w$ all exposed variables have their units, and every consistent input extends to the given model. These are fully forced tables. This binary tree with singleton leaves proves the claim at all caps. The last join may expose nothing. $\square$

The reappearance is essential. For $L=1,D=2$, S0 on $UB$ is one positive binary clause with both units and an isolated unit on the other private position. It has $w=2,q=1$ but strict minimum two. In the local case the bound applies separately to every compatible completion. Beyond the bound any nonempty family in the pinned slice gives $\{1\}$, while incompatibility still gives the empty response.

**Independent check of [N29-13](2026-12-29-N29-13-fibres.md).** At a fixed positive boundary, every nonunit of a four-type family must contain positive 1. Otherwise some assignment to 2 and 3 would falsify it. This leaves eight possible clauses. The [checker](../../experiments/results/cnf-opus-dec29-evening-review/squares.py) lists the 256 subsets, quotients by swapping the two private variables after each sign choice and recovers 18 four-type families on 72 distinct vertices. Each has four singleton faces, four two-element faces and the full set. There are 16 strict inclusions per family.

I reconstructed all 146 claimed separations from the submitted index triples. It suffices to check 88 distinct type/context cells for the constant smaller sides and the single added types recorded as witnesses. The submitted module evaluates 94 because it also considers other added vertices. For each new or old separation, the smaller side has one value and some added vertex has the opposite value. The larger side therefore has both. A different value on just one member of a mixed smaller side would prove nothing.

The [afternoon contexts](2026-12-29-afternoon-review.md) give 63 more. With positive units on 1, 4 and 5, use $D=\{(1,4,5),(1,-4,5)\}$ and $E=\{(1,4),(-1,-4,5)\}$. In that order they add 59 and 4 witnesses.

| Sizes | Total | Opus | Added | Remaining |
|---|---:|---:|---:|---:|
| 1 inside 2 | 144 | 70 | 26 | 48 |
| 1 inside 4 | 72 | 44 | 20 | 8 |
| 2 inside 4 | 72 | 32 | 17 | 23 |
| All | 288 | 146 | 63 | 79 |

The [269 retained cells](../../experiments/results/cnf-opus-dec29-evening-review/square-trees.json) include all vertices with zero and one added isolated unit. They give 71 explicit trees over 103,823 partial inputs and 198 lower checks over 209,050 nonempty subsets. A null tree requires an empty root in the lower check. Separately, the width construction at two added units replays on 82,584 inputs. The first number of isolated units giving one is 0 for one vertex, 1 for 17 and 2 for 54. An additional isolated unit can always be joined at empty exposure, so this covers every integer $q\ge0$. Every one of the [79 remaining pairs](../../experiments/results/cnf-opus-dec29-evening-review/squares.json) agrees at zero and one, hence agrees for **all** isolated-unit tests. The eight remaining singleton versus full comparisons all belong to squares 5 and 8 (zero-based). General contexts with nonunit records remain open.

Run `python3 -B -m experiments.results.cnf-opus-dec29-evening-review.squares` and compare stdout with `squares.json`. Each index triple gives the square, smaller face and larger face in N29-13 order. The results in this section concern local exposure.
