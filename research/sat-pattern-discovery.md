# Discovery and exact coverage of arbitrary CNF

Direction set by the user on 8 November 2026: prioritize discovering SAT patterns
and a valid partition covering the entire problem. Continue improving known
families as supporting work. This is a research plan, not an achieved efficient
partition or a new tractability theorem.

## Finite schemes on growing inputs

The current research question concerns the power and cost of a finite collection of uniform schemes that can compose or invoke themselves. The signed-rectangle census partitions inputs by capacity and records the solver that provided each decision. A two- versus three-color construction tests the same structural representation across unbounded sizes. [Partition, proof and next experiment](finite-sat-schemes.md).

## Recover coordinates when the signed demands change

Partial variable correspondence lets a checked matrix transfer beyond its original labels. One changed marker in every row leaves a forced column for each replacement. Several missing columns require evidence from incident binary exclusions, and clause order then affects the search cost. When every name is fresh, the widths and clause counts identify the correct family on all 72 archived presentations. Within-demand degree profiles also separate two families when their raw counts are matched. A single index of signed binary partners now supports both column discovery and verification on all 36 shuffled formulas within the two-million-operation limit. The same source index now supports competing pair and triple occupancies. [Renaming baseline](renamed-coordinates.md) · [Family retrieval](fully-renamed-retrieval.md) · [Shuffled certificates](exclusion-stars.md).

## Count disjoint row pairs when a group can split

If each column admits at most two rows, every column saved requires one disjoint pair. Counting a pair once across all its supporting columns gives an upper bound on the possible saving. Assigning the pairs back to distinct physical columns and checking the signed exclusions produces a model. This resolves twelve older shuffled cases on which the connected-component bound was too loose. [One-clause edits, costs and limits](slack-row-matching.md).

## Check two physical columns before sharing a binary proof

Two exceptional components can offer many columns that forbid the same choices for the remaining groups. A mask records which physical partners each left column can actually use. Combining a surviving pair with a checked binary model resolves all 24 preceding two-exception stops, including cases with 4,096 possible column pairs. [Reduction, comparison and independent replay](paired-component-columns.md).

## Fix one column and reuse its effect on the remaining groups

When exactly one group has a wider domain, or one isolated row carries cross-column restrictions, fixing its column leaves binary choices for the other constrained groups. Different columns can forbid exactly the same choices. Exhaustion of these residual problems closes all eighteen previous tight-capacity stops under the original limits. [Exact conditions, controls and resource costs](conditioned-component-columns.md).

## Project signed exclusions onto two eligible columns

At tight capacity, a nontrivial component with two eligible columns contributes one Boolean choice. Signed exclusions and physical-column collisions give clauses of width at most two. This yields twelve more decisions on the 96 shuffled component cases and decides all twelve new shared-column chains. A three-column exception and a single isolated row with signed links give independently checked cases for the next reduction. [Coverage, hypotheses and replay](component-column-choices.md).

## Count components before searching column assignments

Rows from different components of the union of permitted pairs require different columns. Too many components certify UNSAT. Equality forces each component into one column and gives a bipartite matching problem when no cross-column exclusions remain. Testing signed links on these assignments closes the twelve previous stops. Two live choices per conflicting component and repeated permissions with slack form the next measured boundaries. [Component bound, matching and replay](sharing-rank.md).

## Share an anchor across larger groups

Each extra row in a column can point to the group's least row. This represents a sharing group using one vertex per permitted pair across the column, including pairs that occur in many groups. The solver recovered all six archived four-row placements and checked seven-row sharing under the same budgets. The new open cases isolate two remaining costs, constructing a graph with repeated permissions on the same few rows and placing singletons after groups are fixed. [Reduction, one-clause edits and replay](anchored-sharing.md).

## Count the columns saved by pairs and triples

With two columns that admit overlapping triples, a valid placement can require using just a pair from one triangle. Expanding each triple into two compatible copies lets the existing clique search count both saved columns. The checker verifies 48/54 shuffled 70-row inputs and retains all 168 earlier outcomes. The six open inputs have generator witnesses using four rows in one column. [Weighted bounds and source replay](weighted-sharing.md).

## Check an exclusion against every pair using either endpoint

When each column's permission graph is triangle-free, a sharing option uses
two rows and one column. Enforcing row, column, and signed-link conflicts on
these options bounds how many rows can share. A 66-row example needs seven
shares. One exclusion rules out four combinations and leaves six. Removing
it yields a verified seven-share model. Check externally learned coordinates
on the entire new source to distinguish structural reuse from reuse of a verdict.
[Exact bounds and source-checked transfer](pair-options.md).

## Reuse the exclusions after a row permutation

On the 64-row two/four-choice case, two cells in one demand occupy each
other's columns. A swap repairs the coordinates using the exclusions already
bound. A new family gives different owners access to one common physical
column. Projecting that competition alongside signed conflicts distinguishes
a neutral deletion from a one-clause SAT repair.
[Raw-source comparisons and models](row-repair.md).

## Compare unequal private palettes through their actual choices

A connected group can contain owners with different sets of available colors.
A group for one color contains only owners that have that choice, and its
exclusion mask records the actual signed conflicts. Packing these groups gives
an exact sharing limit. On the 66-row staggered ring, deleting one exclusion
preserves the contradiction while deleting another yields a checked model.
The two inputs have identical dimensions and clause counts. Reusing the same
row-pair address table across columns makes checking both inputs affordable.
[Measurements, signed controls and remaining cases](exclusion-slots.md).

## Recover a column partition despite misleading exclusions

Two disjoint samples suffice on all eight archived 64-row linked formulas.
A row-disjoint forest proposes the columns, and the second sample corrects
misplaced cells by counting neighboring column labels. Only the signed
matrix goes to the full-source checker. The 66-row controls expose the next
cost gap. Grouped exclusions give a cheap way to locate successive columns,
while other orders leave less work for checking. Compare the same sources
with supplied coordinates before changing the recognition rule again.
[Signed controls, costs and remaining gaps](column-ballots.md).

## Factor signed disagreements within a common palette

A local permutation can invalidate an ordinary matching while leaving a small
set of owners to condition. Four separated swaps reuse one color-subset table
on the 48-row contradiction. A ring of ten swaps instead exposes small groups
of owners that can use each color. The portfolio verifies both the 56-row
ring contradiction and its single-clause repair. The eight fresh 64-row
inputs exceed the raw-input budget. Test cheaper coordinate proposals that
tolerate cross-column links, then measure what transfers to unequal palettes.
[Signed controls, ablations and remaining work](resource-backdoors.md).

## Recover candidate columns from sampled exclusions

A sampled matrix can expose pair matching, independent private optima and
overlapping row supports to the same full-source verifier. The combined
portfolio checks 15 more archived cases and 21 of 36 fresh controls. Two
orders of the same 66-row repaired formula differ by 308,834 operations,
enough to put one inside the limit. Reduce the cost of checking demand rows
and probe the distinct structural boundary with two misaligned edges in one
connected component. [Sampled permissions and clause-order controls](sampled-permissions.md).

## Reuse resource matching after a local choice is fixed

Counting unshared pairs resolves the two-wheel obstruction. Fixing one owner
can also turn inconsistent color correspondences into an ordinary matching
on the remaining choices. The two reductions check all 80 fresh signed
controls. Test the structural boundary with two misaligned edges in one
connected group. In parallel with that research direction, the nearest of
the 17 inherited budget stops needs 11,540 fewer operations during
discovery and checking. [Coverage and next experiments](pair-deficits.md).

## Count the spare places required by linked groups

Checked reductions to 2-SAT and finite-domain choices resolve tight linked
packings with as many as 16 groups. All four archived cross-column cases and
83 of 84 new controls verify. In the remaining new case each of two odd wheels
needs at least one unshared pair, while the formula allows only one in total.
Test whether adding independent minimum costs certifies the contradiction and
still yields a checked model after deleting one exclusion.
[Reduction results and one-spare-place controls](linked-columns.md).

## Preserve one exclusion between otherwise separable columns

The shared-row solver distinguishes both 56-row crossed matching formulas
and verifies 62 of 74 fresh controls. Four of the new controls differ from
a checked SAT formula by one intercolumn exclusion. Direct enumeration shows
that two additions block the only compatible pairing and two permit it.
Test whether retaining the two named cell choices suffices to decide all
four within the shared budget. [Signed controls and gap analysis](shared-row-boundary.md).

## Distinguish crossed matching permissions at the same row degrees

The source-position experiment verifies all five archived dense deficits and
19 of 30 fresh controls. Nine of the eleven fresh stops pass source
verification at a larger budget. In the remaining two, equal degrees
hide whether two exceptional columns support disjoint pairs of rows. Test a
four-row boundary relation against the crossed shortage and its one-exclusion
repair, charging discovery and source verification. [Benchmark and gap
analysis](incident-positions.md).

## Select the signed clauses needed by a dense shortage certificate

The narrow-separator experiment closes all nine archived sparse cases and
checks 54 new signed controls, bringing coverage to 1,312 of 1,317. All five
open inputs are dense shortages. The two nearest to the work limit use fewer
than half the source clauses in their certificates. Test whether demand and
exclusion membership can be checked more cheaply, charging the index and
verifying each required clause against the raw source. [Sparse decisions
and remaining dense gaps](metered-separators.md).

## Select narrow separator tables for the remaining sparse inputs

A triangular index closes the six historical dense cases, including both
fifteen-cycle inputs. Nine historical sparse cases still stop. In a separate
source-only test the existing choice separator procedure checks six. The
Boolean procedure checks all nine, including the three choice misses with
separators of width at most four. The next coverage step is to meter these
reductions under the active portfolio limits and independently check the
resulting assignments or empty tables. Five further open shortages appear
on larger dense controls. [Costs, controls and diagnostic](triangular-exclusions.md).

## Bind repeated exclusions more cheaply on large signed formulas

Exclusion bridges and two-edge cuts reveal enough structure to close all
nine archived chains and all 90 fresh tree and cycle controls. Fifteen older
inputs remain open. Two contain fifteen disjoint four-cycles. Their optimal
packing is known, but constructing and verifying the answers takes 2.85
million and 2.48 million logical operations. Test whether the repeated
exclusion structure can be indexed and checked within the existing
two-million limit. [Results and profiles](bridge-messages.md).

## Compose conditional capacities across a small interface

A cover discovered from signed clauses closes all three linked-group
cases on three 13-cycles and scales to four groups. Joining four
independent exclusion components by three new exclusions exposes the
next gap. With the connector rows supplied, two local states recover
the exact 49-place bound for 50 demands. Discover these interfaces and
reuse conditional packings across them. [Proof and controls](contact-neighborhoods.md).

## Discover a small cover when three contact groups are linked

Solving a smaller Boolean problem recovers both sides on all ten archived
multi-partner stops. Disconnected contact permissions also admit one
residual per component. Three permitted pairs can connect three groups
without allowing any mixed placement of more than two contacts. Find
and verify the few residuals covering these mixed and pure placements.
[Side reduction, controls and remaining gaps](contact-side-sat.md).

## Recover several permitted pairs across the same column

A pivot recovers both archived two-pair repairs. Isolated pairs can reuse
a path packing, and shared endpoints admit several opposite contacts in
one placement. Complete bipartite subgraphs of the permission graph
extend this calculation to permitted squares. Ten fresh stops isolate
the cost of recovering the sides when each contact has multiple opposite
partners. [Coverage, costs and the smaller side-assignment problem](matching-crossings.md).

## Recover two contact sets from their permitted pairs

An intact crossing forces one side to omit all its contacts. A single
permitted cross pair adds one placement to check. This closes the three
four-contact cases on two 15-cycles and extends the same rule to wider
and unequal contact sets. [Proof and signed controls](crossing-contacts.md).

## Condition a private column on three contacts

Removing up to three rows can expose paths and cycles throughout a column.
Trying their possible occupancies gives an exact maximum and closes all
nine three-contact stops. The largest consecutive-contact pair seats
13 rows, and removing one exclusion raises that to 14. Complete cross
exclusions between larger sets of contacts suggest an alternative with
only two cases. [Capacity proof, repairs and limits](contact-cutsets.md).

## Recover an odd cycle through two contact vertices

Two chains of opposite length parity between the same branch vertices
can reveal an odd cycle. Removing the two contacts leaves enough room
to attain its original capacity. All three two-13-cycle cases now have
checked answers. With three contact vertices the price of avoiding them
depends on their positions around the cycle.
[Source discovery, capacity bounds and matched repairs](two-contact-cycles.md).

## Discover where an odd cycle meets the remaining exclusions

An odd cycle can attain its maximum occupancy while avoiding any one
specified vertex. When every edge leaving the cycle touches that vertex,
the solver can reuse the independent cycle bound and rotate a model to
respect the original clauses. This brings all three 11-cycle bridge
cases within budget and extends to chains and multiple exclusions at one
vertex. Two distinct attachment vertices on each of two 13-cycles still
exceed storage. [Discovery rule and comparisons](cycle-attachments.md).

## Factor odd cycles within a private column

A simple odd cycle bounds how many rows a column can seat. Checking its
edges lets the verifier use that bound alongside ordinary exclusive groups
in the same proof. This closes the six mixed five-cycle inputs and the
six-pentagon deficit. Joining two 11-cycles by one exclusion still sends
discovery beyond the storage limit.
[Proof, repairs and inherited results](private-cycle-bounds.md).

## Bound the occupancy of a private column

When rows can share in only one column and its forbidden-pair graph is
bipartite, matching gives both a maximum occupancy and a checkable upper
bound. Disjoint supports let those optima add. This closes both open
11-pair cases. A single five-cycle still forces the solver to enumerate
compatible groups across the entire column.
[Matching bound, one-clause repairs and the odd-cycle gap](private-column-packing.md).

## Split on three or more rows sharing a column

Fix each large sharing group, then reuse the pair-to-column matching for
the remaining rows. The residual slack covers both singletons and empty
columns. This closes all eight inherited triangle cases that exceeded the
prior budget. Private columns with 11 independent forbidden pairs still
exceed storage when the solver lists their compatible groups.
[Occupancy split, checked bounds and controls](triple-occupancy.md).

## Match one singleton in a general sharing graph

A virtual partner identifies the unmatched row. Real pairs retain their
column assignments across branch choices. A learned shortage can refute
all pairings if too many rows must remain unmatched outside its column
pool. This closes the four open two-chord cases and all 28 new controls.
The next gap is a true three-row sharing permission in one column.
[Joint repairs, resource pools and odd components](singleton-partner-tree.md).

## Split on whether a chord is used

When the odd cycle has one chord, omitting it leaves the cycle rule.
Taking it fixes two demands on one column and leaves two paths of opposite
parity. The singleton lies on the odd path. A Hall witness applies to both
branches wherever its pairs remain selected. The six open one-chord
encodings now have checked answers. The next coverage test is two chords
whose choices affect each other.
[Partition, independent replay and controls](singleton-chord.md).

## Rotate a singleton around an odd cycle

Removing any vertex of an odd cycle leaves a unique pairing. Moving the
singleton two vertices at a time changes one pair and visits every vertex.
The solver keeps the remaining resource matches and checks which singleton
positions each Hall shortage covers. A second bound counts the resources
available to the whole cycle and selected forced pairs. These rules close
the three open odd cycles and all 20 new chord-free controls. One chord
can introduce another pairing after the singleton is removed.
[Rotation, source checking and controls](singleton-cycle.md).

## Locate one singleton in a forest of paths

One demand below double occupancy, paths of possible partners admit an
exact split. Every odd path needs a singleton and only one singleton is
available. Its removal must leave two even subpaths. Each eligible choice
therefore forces the pairs that must occupy distinct resources. The solver
preserves assignments for unchanged pairs and can use one Hall shortage to
rule out several positions. All three larger inherited slack paths close.
An added edge turns the odd path into a cycle, where every vertex becomes
a possible singleton.
[Singleton rule and boundary controls](singleton-paths.md).

## Find a shortage shared by every partner choice

Under forced double occupancy, each demand must use a resource on which
it has a possible partner. Mutually incompatible demands need different
resources. A strict shortage in the union of their domains closes all
partner choices at once. This replaces the 1,024-leaf proof on the
ten-cycle pool and decides all 20 unequal-domain and crossing controls
within budget. A two-coloring recovers independent sets that greedy coloring
split on five signed relabelings. In the remaining one-slack paths, exactly
one demand must occupy its resource alone. Choosing that singleton is the
next test.
[Proof, repairs and measured limits](demand-resource-hall.md).

## Branch on every remaining partner of a saturated demand

For any triangle-free, doubly occupied rectangle, a chosen demand must
take one of its live partners. Extend the resource matching after each
choice. A stranded demand or a set of selected pairs with too few
resources closes that branch. Recording every choice and leaf gives a
refutation that can be checked directly against the signed source.
This closes all 16 inherited chord and coupled-cycle misses. A pool of
ten cycles creates 1,024 repetitions of a shortage involving the same
ten demands, making a single resource bound the next target.
[Branch coverage, matching updates and measurements](partner-search.md).

## Match the two pairings of a residual even cycle

After forced partners have been removed at double occupancy, a single simple
even cycle has exactly two perfect pairings. Each gives a bipartite matching
problem with the same forced pairs. Both branches can start from one matching
of those pairs and move them between resources during augmentation. All six
open inherited cycle controls close. A chord introduces a third pairing in
the new controls, and a second cycle introduces four combinations. The larger
examples of each still reach the storage limit.
[Proof, reuse comparison and controls](alternating-cycle.md).

## Force partners before assigning saturated resources

When each resource can hold at most two demands and there are exactly two
demands per resource, every model induces a perfect pairing of demands.
A demand with a unique available partner fixes one pair while preserving
every resource on which that pair can occur. Repeating the rule and
matching the forced pairs to resources closes the eight open bridge cases.
The signed source checker also detects a stranded demand or a set of forced
pairs with too few supporting resources. An even cycle can leave two
alternative pairings after the other demands have been paired.
[Proof, control edits and measurements](forced-partners.md).

## Choose a solver within each independent sharing component

The global savings are the sum of the local optima, even when different
components require different methods. A matching, a two-branch matching
and a frontier table can be used in the same rectangle. Each retained
local optimum has both a packing and a checked upper bound. This closes
all four inherited two-overlap misses and all eight new controls mixing
the three methods. Eight cases remain open after a single sharing option
connects the small components to a dense one.
[Criterion, validation and remaining cases](component-matching.md).

## One competing demand pair gives two matching problems

If removing one pair type leaves all remaining types disjoint, every feasible
packing either omits that pair or omits all its rivals. Both alternatives
reduce to bipartite matching and share the matching of unaffected pairs.
All twelve inherited overlap cases close, up from four. The checker verifies
both shortage bounds against the same signed source. Four new inputs with
two independent overlaps still exhaust the frontier-table storage budget.
[Proof, independent branch replay and remaining controls](pair-resource-split.md).

## Matching disjoint demand pairs to resources

When each demand has at most one possible sharing partner across all
resources, the largest savings equal a bipartite matching size. Both
previously open dense cases close. On twenty fresh cases with a shortage
of shared resources or just enough capacity, source-only decisions rise
from four to sixteen. Allowing one demand to have two partners gives a
counterexample to using the reduction unconditionally.
[Proof and measured boundary](pair-resource-matching.md).

## Remembering only demands shared across a resource boundary

After each resource, keep the occupied demands that could share a later
resource. Prefixes agreeing on them admit the same remaining group choices.
This closes the five-block SAT chain and both six-block chains. On the ten
linked chains, build work including checking falls from 3,070,438 to
1,660,567 logical operations. Four fresh cases distinguish the cost of
carrying many shared demands from the cost of listing compatible groups
on a single resource.
[Recurrence, checked controls and next reduction](resource-frontier.md).

## Exact savings from independent demand–resource components

A permitted group of k demands sharing one resource saves k − 1 slots.
Group choices interact only when they use the same demand or resource.
Their maximum savings add across disconnected components, and unused
resources can serve the remaining demands singly. This closes all six
resource-conflict and all six triple-occupancy cases left by the star rule.
All ten independent-block controls close, along with seven of ten linked
chains. Three chains exceed the storage limit during discovery.
[Proof, verification and remaining cases](resource-components.md).

## A matching handles any number of star resources

When all pairs permitted on each resource have a common demand, two
disjoint demand pairs must use distinct resources. The union of the pair
graphs therefore gives an exact polynomial matching criterion. This closes
all five preceding misses and decides all 12 new star controls. Six
controls outside the family show why the resource labels matter. All six
have a perfect demand matching, but only three are satisfiable. Allowing
arbitrary bipartite pair graphs on individual resources already encodes
three-dimensional matching. [Criterion, proof and costs](star-resources.md).

## Two exceptional resources can share a residual matching proof

When two choices remain in each demand after peeling ordinary columns,
orient exclusion components into two resources and join their compatible
demand sets. Shared demands count once. The uncovered demands determine
how many ordinary double uses are necessary. This closes the five earlier
misses, bringing the mixed panel to **24/24**. It decides **12/12** further
two-resource controls, including cases where both exceptional resources and
an ordinary pair need the same demand. Independent cold replay verifies
all 255 decisions across 270 inputs. Five of six new three-resource controls
remain open. [Recognition, recomposition and measured costs](joint-resource-occupancies.md).

## One arbitrary resource closes the five prior misses and contains CLIQUE

After peeling the regular resource components, the remaining choice in
each demand identifies one exceptional resource even when its exclusion
graph is disconnected. Conditioning on compatible occupants reduces every
branch to ordinary matching. Models and complete covers of refuted branches
can be checked on the source. The earlier signed panel reaches **24/24**,
and a new interaction panel reaches **19/24** from **6/24**. The five open
mixtures all have two exceptional resources. A polynomial reduction from
CLIQUE proves NP-completeness on rectangles with even one arbitrary resource
and all others intact. [Proof, costs and counterexamples](exceptional-resource.md).

## Signed resources with one missing exclusion each

A current-source procedure recovers compatible demand pairs directly from
the binary exclusions. It constructs a model from disjoint pairs or supplies
a checkable upper bound on how many pairs can share resources. This closes
the 12-by-11 SAT and 13-by-11 UNSAT controls and yields **19/24** verified
decisions on new edits, up from **4/24**. Five cases remain open where several
allowed pairs occur in one resource. All 199 decisions from the
fixed, paired and fresh panels replayed with matching and discovery disabled.
[Recognition, proof, costs and unresolved cases](rectangle-matching.md).

## Complete decisions on the fixed corpus and the preceding structural gap

The combined portfolio has checked decisions for **112 SAT and 59 UNSAT
inputs out of 171**. Eleven of the 13 earlier misses already had supporting
evidence on the external panel. Two further inputs admit signed renamings
of archived capacity cores. Across the full corpus the catalog returns 29
exact hits and two transfers. Every returned model or core passes full
source verification on the query.

The newly recognized rectangular subclass has a direct decision rule.
Variable-disjoint signed demands form rows. Exact binary exclusions partition
their literals into resource cliques, one choice per row in every clique.
A diagonal assignment suffices when there are at least as many resources
as demands. One excess demand yields a capacity refutation. A fixed policy
that tries this rule before depth-limited binary search independently
decides **162 of 171**, including all 13 previous misses. No source labels
or archived proofs enter that policy.

The source search also classified all twelve remaining cut cells on e013 and
e015 as SAT using three representative models. A paired synthetic control
now isolates the next recognition gap. Removing one exclusion from a signed
12-by-11 rectangle makes it satisfiable. The known constructive witness
checks, but the source-only procedures still miss it.
[Recognition, overlaps, representative costs and edited controls](signed-proof-transfer.md).

## Earlier whole-input coverage after resuming checked cells

Six new models and nine new refutations bring the fixed corpus to **158 of
171 decided**, with **13 open**. A fresh cut of up to six variables followed by unit
propagation, pure-literal elimination and independent component search
recovers all 15. Applying the same cut and search depth directly to the
unsimplified source recovers ten. The five additional models cover four
90-variable inputs and a single 72-literal clause.

Previously certified cells can also reduce the work needed for a decision.
On 14 saved cuts, resuming the missing cells takes 101 cell probes and
3,104,068 additional work units. Searching all cells that survived neutral propagation again
takes 285 probes and 6,150,026 additional units. Both routes
establish the same nine decisions. Cold verification rebuilds the saved
table and checks the combined cover against the source.

E015's three remaining fresh-cut cells and e013's nine fall into one and two
equivalence classes respectively. The audit checked the action of every
candidate variable permutation on every signed source clause. Solving a
representative and checking a transported proof are the next obligations.
[Experiment and controls](four-branch-separator-projection.md#resuming-verified-cells-and-factoring-the-remaining-clauses).

## Earlier whole-input decisions from neutral cuts and original-clause search

At that checkpoint the portfolio had **101 SAT, 42 UNSAT and 28 open inputs**. Ten
new original-source models and five complete refutations establish 143 of
171 decisions. They come from running complementary bounded procedures on
29 of the 43 former misses. E005 and e027 both have checked models.

Short clauses from the four-branch elimination history can be reused on the
original input under their selector assignments. Across the 29 cuts, unit
propagation on these clauses refutes 1,083 of 1,856 cells. The history-based
search decides eight inputs. The same eight are decidable on the same cuts
without the propagation table, at a higher total discovery cost. Fresh
source-only controls decide 14 across their union. One additional
refutation, renamed-e029, uses the history-selected cut. The cost comparison
and independently replayable partial refutations are in the
[neutral-cut experiment](four-branch-separator-projection.md#reusing-neutral-clauses-on-the-original-input).

## Earlier evidence on streaming neutral memberships

One more original variable can now be eliminated on **27 of 29** fixed
four-branch residuals. Renamed-e007 was the additional case. Streaming
neutral memberships and compiling the bitmap exclusions separately in each
selector world keep construction and verification under 200,000 logical
storage units. All 26 earlier certificates recur byte for byte. The
checkpoint adds one 6,502-byte certificate.

On all 27 successes the cold checker also counts the parent pairs and
neutral memberships that survive each restriction of the next original
variable. Ordinary signed-clause calculations agree. Two fixed cuts remain
blocked, e005 on work and e027 on storage. The 171-input portfolio has
91 SAT decisions, 37 UNSAT decisions and 43 unresolved inputs.
[Exact reconstruction, controls and remaining interaction](four-branch-separator-projection.md#joining-only-pivot-parents).

## Previous evidence on same-sign parent containment

Eight more of the 29 historical residuals admit one exact elimination step.
Allowing a witness two tail literals shorter recovers all four predicted
pair stops. Allowing a same-sign parent of any shorter width recovers e008,
e011, e030 and edit-e007 as well. A policy that keeps the one-deletion rule
when the inherited prefix has already spent half its work allowance
retains every earlier success. It constructs and cold-checks **26 of 29**
under the original limits. The policy was developed on this panel.

Three cuts remain. For e005 and e027, including neutral witnesses of
width four brings an offline pair count below the gate. E027 also needs a
smaller certificate representation. On renamed-e007, reading the input
history alone exceeds storage before the proposed parent filter can help.
Whole-input coverage remains 128 of 171.
[Evidence, controls and costs](four-branch-separator-projection.md#same-sign-parent-containment-at-the-fixed-cuts).

## Previous evidence on reusing shorter clauses in each selector branch

At the next original pivot on 29 fixed residuals, reading previously
certified clause additions directly extends 12 prefixes with a streaming
bitmap writer. Removing branch memberships implied by a same-sign parent
one literal shorter raises this to **18**, including every one of the nine
extensions of the previous method. Both constructors use the same limits.
Independent source reconstruction agrees with the streamed clause and
branch memberships on all 29 inputs. Every completed certificate passes
cold replay. The gain concerns one more exact elimination step. Whole-input
coverage remains 128 of 171.

Of the eleven residuals still blocked, six exhaust storage and five exceed
65,536 pairs. An offline test of witnesses up to two literals shorter gets
four of the five pair stops below the threshold. With arbitrary shorter
same-sign witnesses, e005 and e027 still exceed it.
[Measurements, counterexamples and proof](four-branch-separator-projection.md#streaming-the-history-and-suppressing-shorter-parent-implications).

## Previous evidence on excluding groups of resolution parents

Neutral clauses of width at most three exclude whole groups of resolvents
in the branches where they apply. On e009, an exact relation for the seventh
original pivot keeps 57,183 of 154,407 compatible parent pairs. It supports
both restrictions at the next original variable. Independent ordinary
resolution and minimization agree on all 8,184 seventh-stage rows.
Across the 29 historical four-branch stops, the same method extends nine
prefixes with up to two words per parent, compared with two using one word.
Eleven other cuts exhaust storage on input admission. Seven of these have
a packed input small enough to justify testing a streaming reader.
The portfolio still decides 128 of 171 whole inputs.
[Proof, costs and unresolved cases](four-branch-separator-projection.md#whole-groups-of-parent-pairs-at-the-seventh-pivot).

## Previous evidence on bounded construction of the sixth e009 projection

The constructor and cold checker reproduce both compact four-branch snapshots
within 200,000 logical storage units and two million work units. The next
original pivot (10) has 154,407 branch-compatible pairs. Of these, 68,900
are tautological and existing neutral clauses cover all branch memberships
of a further 63,650. Only 21,857 pairs have any membership left to resolve.
A full seventh snapshot would take the history to 219,373 units. Inheriting
neutral rows and replacing 5,126 masks reconstructs the same relation in
191,670 units offline. Discovering the surviving pairs and those edits within
budget is the next gap. The experiment extends the bounded prefix on one instance. Whole-input coverage is still 128 of 171.
[Construction, independent controls and remaining interaction](four-branch-separator-projection.md#bounded-sixth-projection-and-the-seventh-pivot).

## Previous evidence: branch-specific clause implication

Two selectors extend the fixed-variable prefix on 13 of 29 eligible panel
inputs. The whole-input portfolio still decides 128 of 171. On e009, one
clause can imply another in some selector branches only. Removing exactly
the covered memberships yields a checked compact projection through the
original sixth variable. That offline construction exceeds the space budget.
[Measured coverage and exact recomposition](four-branch-separator-projection.md).

## Previous evidence: shared conditioned clause projections

A clause can apply to either selector branch or to both. Intersecting the
parents' branch masks resolves a shared pair once and excludes incompatible
parents. The checker reconstructs each branch separately. On the fixed-order
panel, conditioning certifies a strict superset of the control's eliminated
variables on 21 of 29 eligible inputs. Eleven reach the four-variable target.
Whole-input coverage stays at 91 SAT, 37 UNSAT and 43 unknown.
[Experiment and five-variable boundary](conditioned-separator-projection.md).

## Previous evidence: changing which variables a prefix eliminates

Looking ahead eight variables gives a deeper checked clause prefix in 21 of
29 eligible unresolved cases. None of the 21 contains every variable already
eliminated by its fixed-order control. Eleven of the 21 also have a smaller
active clause payload. Raw-source replay preserves 91 SAT and 37 UNSAT
decisions on 171 inputs. All 43 previously unresolved inputs remain open.
On e009, fixing the four pivots rules out all 24 local permutations under
the tested clause budgets. The smallest canonical fourth output across those
orders occupies 289,371 units. The next comparison should hold the eliminated set
fixed and test conditioning with shared branch-independent factors.
[Exact recomposition and experiment](local-separator-orders.md).

## Previous evidence: streaming a reduced separator within its budget

On e009 the solver now builds and verifies the reduced separator directly.
Eleven short neutral clauses justify discarding redundant resolvents during
generation. The exact message occupies 135,302 units. Prior payloads, the
message, and charged workspace together peak at **198,135 of 200,000 units**
during construction and replay. One more bucket is certified. Across 171
inputs the routes each decide 128 and leave 43 unresolved.

At the next pivot, 49,538 of 80,352 pairs are tautological. The 30,814 surviving
pairs fit the pair cap. Even with free sharing of all neutral clauses, 1,468
distinct new resolvents already need 17,826 units against 17,818 available.
This lower bound concerns the current order and short-witness rule.

**Next experiment.** Test a different local order before the 135,302-unit
message and recheck all affected scopes, ownership and projections. The
alternative for the fixed order needs a more compact description of the novel
resolvents. Compare both acquisition and replay costs. Resume
`experiments/results/cnf-stream-interaction/checkpoint.json`.
[Measurements and exact recomposition](streamed-separator-subsumption.md).

## Previous evidence: counting the clauses a separator actually retains

Seven of the nine external targets pass their first storage check when the
solver counts the distinct clauses it retains. They gain ten checked separator
messages in total. Six then exceed the pair and cumulative work limits, and e029
hits actual storage two messages later. The first exact output already exceeds
the allowance for e007 by 94,680 units and for e009 by 2,124. The recent
choice-plus-mixed comparison still covers 88/110 inputs, leaving
22 unresolved external cases. All 128 prior decisions on the 158-input panel
reproduce. Five of nine additional signed renamings also gain messages.

For e009 the first 246 deletion witnesses clear the storage limit. A full
scan using retained subclauses of length at most three identifies 1,585
redundant clauses. The equivalent message then fits by 17,818 units, before
witness costs. The current verifier expects the full projection and the audit
materializes it.
**Next experiment.** Construct and check that smaller relation with bounded
working space, charge witness storage or recomputation, and continue e009.
The longer prefixes raised mean discovery time from 16.02 to 18.81 seconds on
167 inputs. The six later pair/work stops and seven external ordering stops
remain targets. Resume `experiments/results/cnf-storage-subsumption/checkpoint.json`.
[Experiment and case measurements](actual-separator-storage.md).

## Previous evidence: exact lazy proposals and the remaining storage gap

[Lazy separator proposals](lazy-separator-proposals.md) count exact clause
proposal sizes from live-row intersections before constructing forbidden tuples.
All **158 certificates, old diagnostics, results/models and checking counts stay
identical** under the same caps and virtual conversion debits. Coverage remains
**128/158**; the recent choice-plus-mixed union remains **88/110**.

Materialized constructor conversion units fall **2,562,725 → 3,118 (99.878%)**,
but discovery improves only **14.67922 → 14.40642 s (1.86%)** in two paired trials.
Unresolved prefixes are slightly slower (**4.81767 → 4.88013 s**). Storage and
verification work are unchanged; no substantial general speedup or new coverage
is claimed. All **2,808 full / 17 focused tests pass**. Independent audits retain
4,008 CNFs and add 16,384 synthetic exact-summary cases / 49,152 budget checks;
four cold replays and all 261 prior manifests remain verified.

**Next:** of the **22 unresolved external cases**, seven stop in ordering and
fifteen hit clause-storage reservations plus oversized tables. None is blocked
by conversion at its current stop. Nine have no additional clause pair/work
failure: **e006, e007, e008, e009, e011, e021, e022, e029, e030**. Test bounded
exact projection with actual retained-clause accounting on these exposed cases,
charging redundancy checks and all failed attempts. Then address ordering and
pair/work failures. Overall there are eight mixed ordering stops, including one
control. Cross-edit reuse, accumulated preprocessing/storage and unrestricted
SAT remain open. Resume `experiments/results/cnf-lazy-separator/checkpoint.json`,
key `lazy_separator`; see `remaining-admissions.json` for the first-stop audit.

## Previous evidence: mixed messages expand exact structural coverage

[Mixed separator messages](mixed-separator-messages.md) compose exact clauses
and truth tables in one checked plan, with bounded table-to-CNF conversion.
The comparison now measures an actual clause-first/table-fallback baseline,
including attempted unknown prefixes, against per-bucket representation selection.

Coverage is **91/142 → 112/142**: **21 mixed-only answers, no lost answer on this
panel, 30 unresolved**. All sixteen fresh mixtures close (**10 SAT, 6 UNSAT**),
versus none from sequential whole-source attempts. All six external table
regressions and eleven earlier clause-only controls remain answered. A previously
unresolved 24-variable random 3-CNF control also closes.

Four retained external cases gain exact mixed explanations: **e000, e001, e025,
e026**, comprising **two SATLIB originals and two derived controls**. Earlier
runs already had checked SAT witnesses for these; these are structural gains in
this comparison, not first historical verdicts. Keeping choices alongside mixed
messages raises the recent old-panel union **84/110 → 88/110**, reducing its
unresolved external set **26 → 22**. Broader historical results remain preserved.

Mixed discovery/checking costs **14.13801/5.61156 s**, versus
**19.84706/7.81694 s** sequentially; gzip bytes fall **2,705,024 → 649,150**.
The caps and answer sets differ. On the 91 shared answers, discovery is slightly
slower (**2.71700 → 2.83007 s**). Most proposed conversions are unused: construction
reserves **2,391,213 units**, but accepted-certificate replay uses only **3,118**.
This is a work-count diagnosis, not a promised timing improvement.

**Next:** delay blocking-clause construction until a clause proposal is selected,
while preserving exact cross-format interfaces and all new/old regression cases.
Charge selection and conversion overhead, then address the **22 unresolved external
interactions** and **eight ordering stops**. A smaller conversion bill alone does
not cover those cases. Cross-edit reuse, accumulated preprocessing/storage and
efficient unrestricted SAT remain open.

All **2,791 full and 20 focused tests pass**. Independent audits reproduce **4,008
CNFs, 39,260 projections, 52,820 prefixes and 8,016 budget checks**, including
11,973 interfaces in each cross-format direction. Four cold replays disable
constructors and selection. Validation preserves **260 manifests, 87,108 artifact
entries, 1,404 prior scientific sources, 96 proof blocks and three publication
snapshots**. Resume `experiments/results/cnf-mixed-separator/checkpoint.json`,
key `mixed_separator`.

## Previous evidence: exact clause messages expose representation tradeoffs

[Clause separator messages](clause-separator-messages.md) reuse the earlier exact
existential-resolution identity inside the full-Boolean separator plan. Both
routes use the same checked source graph and elimination orders. CNF messages
avoid enumerating large truth tables when the projected clause set stays compact;
all opposing pairs and neutral clauses are independently checked.

On **126 inputs**, tables answer **80**, clauses **85**, with **91 in their
observed union**: **74 shared, 11 clause-only, 6 table-only, 35 unresolved**.
Fresh designed controls improve **4/16 → 13/16**, including three additional
wide-clause refutations and successful separators of size 47. All six table-only
cases are on the exposed external panel, with separator sizes only 9–15. Small
separators do not prevent clause growth; wide ones can have compact messages.
On the old 110 inputs,
retaining choices and both Boolean routes still gives **84/110**; the earlier
26 joint failures remain unresolved. No new external or historical portfolio
coverage is claimed.

Clause discovery/checking cost **4.08163/1.14481 s**, versus
**14.91948/6.35921 s** for tables; gzip bytes fall from **2,121,083 to 585,129**.
Budgets and answer sets differ. On the 74 shared answers, discovery falls from
**0.68299 to 0.40970 s** and checking from **0.25600 to 0.13044 s**. Unknown
prefixes still dominate clause work and storage. Its 41 stops are **18 pair,
15 message-reservation and 8 ordering** limits.

**Next:** mix exact clause/table messages under a charged conversion policy,
retaining all six external table answers and the wide clause-only controls.
Investigate redundancy only with its recognition and checking cost included;
earlier subsumption experiments did not establish a general gain. Ordering,
cross-edit reuse, cumulative preprocessing and efficient unrestricted SAT remain
open. Increasing every limit is not the next step.

All **2,771 full and 16 focused tests pass**. The **4,008-CNF** audit reproduces
**19,630 projections, 26,410 prefixes and 8,016 budget checks**; four cold replays
disable constructors. Validation preserves **259 prior manifests, 86,581 artifact
entries, 1,400 scientific sources, all 96 proof blocks and three publication
snapshots**. Resume `experiments/results/cnf-clause-separator/checkpoint.json`,
key `clause_separator`. No new theorem or unrestricted complexity bound is claimed.

## Previous evidence: full Boolean semantics with explicit width limits

[Full-Boolean separators](full-boolean-separators.md) give every valid CNF a
uniform clause-factor description and exact finite elimination scheme. Every
clause is assigned to a checked bag; positive interactions retain full Boolean
semantics. This removes the source-grammar restriction, but ordering and table
limits still stop bounded runs. Complete representation is not an efficient
solution of every resulting class.

On the 110-input comparison, the choice route answers **58/110**, Boolean
separators **76/110**, and their observed union **84/110**: **50 shared**,
**26 Boolean-only**, **8 choice-only**, **26 jointly unresolved**. The union is a
comparison, not a measured dispatcher. Boolean tables close all eight previously
unsupported ternary controls and add six answers on the exposed external panel.
The five earlier cyclic-choice cases remain choice-only. On sixteen fresh
constructed controls, coverage is **4 choice / 13 Boolean / 16 union**; three
trivially satisfiable wide clauses exceed Boolean limits. Old portfolio answers
and all prior results remain intact; these are not new historical union claims.

The Boolean route costs **13.65116 s discovery + 5.84142 s extra checking**,
with **6.02679 s cold worker replay** and **1,880,780 gzip bytes**. Its 34 unknown
attempts consume **11.26805 s** of discovery and **46,362,786 of 50,815,508**
compact JSON bytes. The stops are **4 total-state, 22 per-bag and 8 ordering**
limits; none rejects valid clause syntax. Width is representation-dependent,
not a certificate that a formula is hard.

**Next:** choose compact representations before expanding tables, using the
observed eight choice-only cases and 26 joint failures. Measure dispatch and
stopping costs, preserve early refutations, and investigate exact reductions or
reuse of completed interface messages. Avoid paying repeatedly for large prefixes
that hit predictable limits. Efficient unrestricted expansion remains open.

All **2,755 full and 16 focused tests pass**. Independent audits reproduce
**4,008 small CNFs, 19,630 message projections, 26,410 prefixes and 8,016 budget
checks**. Four cold replays disable constructors. Validation preserves **258
prior manifests, 86,118 artifact entries, 1,396 scientific sources and 95 earlier
proof blocks**. Resume `experiments/results/cnf-boolean-separator/checkpoint.json`,
key `boolean_separator`.

## Previous evidence: exact separators explain the cyclic cases

[Choice separator messages](choice-separator-messages.md) retain cycles inside
elimination bags and certify their complete interface relations. All **five
retained nonclique cases** now have structural certificates: four exposed SATLIB
originals and one derived signed permutation. Their earlier SAT witnesses remain
valid; this adds structural explanations, not new historical portfolio answers.
Observed separator sizes are **6–9**, with **15,042–141,654** reserved bag
assignments per case. The exposed pilot informed the fixed resource limits.

On **16 fresh generated controls**, checked coverage grows **3/16 → 12/16**
(nine separator-only, three shared, four unresolved). On the preceding 40
constructed controls it grows **32/40 → 36/40**, adding four K5 refutations.
Across all 94 inputs: **36 → 54** checked answers with no old-route-only result.
These are route comparisons on designed/exposed inputs, not a representative
external SAT survey or a universal superset under arbitrary resource caps.

Remaining failures are explicit: **26 external inputs have unclassified clauses**,
**six exceed the per-bag limit**, and **eight constructed inputs have unsupported
ternary clauses**. Specialized capacity proofs remain preferable for the dense
clique cases. Next: test source-bound separator tables beyond signed-choice
syntax, preserving full Boolean semantics and charging the resulting width.
Higher-arity exclusions preserve the current normalization; arbitrary positive
interactions need a separate proof or Boolean domains. Reuse across edits and
efficient unrestricted SAT remain open.

The new route costs **1.56959 s discovery + 0.76843 s extra checking**, with
**0.79480 s process-cold worker replay** across all 94 cases. Gzip certificates
occupy **111,578 bytes**. These buy more answers than the forest route and are
not a speedup claim; verification also enumerates omitted separator tuples.
All **2,739 full and 16 focused tests pass**. Independent audits reproduce
**3,880 small CNFs, 24,576 message projections and 32,768 prefix verdicts**.
Validation preserves **257 prior manifests, 85,720 artifact entries, 1,392
scientific sources and 94 earlier proof blocks**. Resume
`experiments/results/cnf-choice-separator/checkpoint.json`, key `choice_separator`.

## Previous evidence: exact choices through cyclic interfaces

[Conditioned choice forests](conditioned-choice-forests.md) add an exact signed-choice
route that preserves individual conflicts instead of collapsing connected
nonclique groups into one resource. One representative per demand suffices for
satisfiability; after conditioning at most two demands, exact tree tables compose
the remaining choices. A positive branch certifies SAT, while UNSAT requires all
branches. Incomplete prefixes remain unknown.

On **40 frozen constructed inputs**, the old matching proposal answers **4/40**,
forest-only tables **20/40**, and conditioning up to two demands **32/40**
(**19 SAT / 13 UNSAT**). There are **28 cutset-only**, **4 shared** and **8 jointly
unresolved** constructed cases. The retained six-variable nonclique path also
closes. These are designed controls, not representative external coverage.
On **all 37 earlier external cases**, the new route adds **no answers**; the old
proposal's one answer and all earlier portfolio results remain intact.

The five retained nonclique external cases have 30 demands and 60 links each.
Exhausting every cut of size at most two still leaves minimum cycle rank **21–22**.
The gap is substantial cyclic interaction, not a missing one/two-demand cut.
Next: check complete separator relations for small groups that retain internal
cycles, with certified edge coverage/running intersection and explicit table
width. Do not assume small separators or raise budgets without measuring them.

All **2,723 full and 15 focused tests pass**. Independent audits reproduce
**3,880 small CNFs** and **12,288 prefixes across 4,096 conflict patterns**.
Six process-cold replays disable constructors. Validation preserves **256 prior
manifests, 85,223 artifact entries, 1,388 scientific sources and 93 earlier proof
blocks**. Resume `experiments/results/cnf-choice-forest/checkpoint.json`, key
`choice_forest`. The new route takes **0.09637 s discovery + 0.01129 s extra
checking** on the complete 78-input panel; cold worker replay takes **0.01798 s**.
Persistence, process startup, memory and prior acquisition are reported separately.
This is broader certified structure in the experiment, not an unrestricted SAT
solver or a replacement for the previous portfolio.

## Previous evidence: cheaper current-answer checking

[Answer-certificate projection](answer-certificate-projection.md) separates
current-answer checking from the complete retained knowledge archive. All sixteen
reused targets keep their five SAT and eleven UNSAT answers. Their replay cost
falls **4.77053 → 2.59003 seconds (-45.71%)**;
matched gzip answer data falls **4,964,077 → 2,740,517 bytes**.
Preparing the projected sidecars costs **9.79502 seconds**, roughly
**five repeated replays** under this measured accounting. The original archive
remains intact, so total retained storage grows; search/acquisition are unchanged.

All **2,708 full and 11 focused tests pass**. Independent truth and reverse
ancestry checks reproduce **7,760 projections on 3,880 small formulas**.
Four fresh workers replay the fixed certificates with search, transport and
projection disabled. Validation preserves **255 prior manifests, 85,130 artifact
entries, 1,384 scientific sources and all 92 earlier proof blocks**.
Resume `experiments/results/cnf-answer-certificate/checkpoint.json`, key
`answer_certificate`. No new answers or arbitrary-CNF class are claimed.

**Next:** reduce the cost of the still-retained archive and its use in expansion;
investigate alternative supports after premise deletion and admission that
preserves coverage. Broader distributions, structural recognition, preprocessing
and unrestricted SAT expansion remain open.

## Previous evidence: frozen external reuse transfer

[Frozen external transfer](frozen-external-reuse-transfer.md) evaluates eight new
SATLIB originals and sixteen fixed related edits, including every parent outcome.
At the unchanged 8,000-context target cap, fresh search checks **9/16**
answers and reuse checks **16/16**. There are **7 reuse-only**,
**0 fresh-only**, **9 shared** and **0 jointly unresolved**
targets. **4 reuse-only answers come from SAT parents**, showing useful
retained consequences without inheriting a parent model. These are related edits
from the same size/distribution groups used in development, not a representative
external SAT survey.

Mean target workflow costs are **62.71 s fresh** and
**116.00 s reused**. New parent acquisition costs
**79.67 s**, bringing parent-plus-reuse to
**195.67 s** before download, target preparation and
independent audits. Coverage and cost must be assessed together; no universal
speedup or efficient unrestricted class follows.

All **2,697 full and eight focused tests pass**. Independent truth checks reproduce
**15,520 outcomes on 7,760 small edited targets**.
All five measured workflows, proofs and counters reproduce. Three fresh workers
replay target-only certificates with discovery and transport disabled. Validation
preserves **254 prior manifests, 84,935 artifact entries, 1,381 scientific sources**
and all **92** previous proof blocks. Resume
`experiments/results/cnf-reuse-transfer/checkpoint.json`, key `reuse_transfer`.

**Next:** explain the observed coverage differences and retained-proof cost;
seek compact supports or a justified admission/dispatch policy before raising
budgets again. Broader distributions, alternative derivations after deleted
premises, structural recognition and unrestricted expansion remain open.

The [28 November external review](pequalnp-watch.md#28-november-2026-proof-compaction-reuse-guards-and-bounded-obstructions)
adds a checked counterexample separating SAT-preserving transformations from
reusable consequences, plus a two-sample obstruction proof for monotone sample
fitting (6,654 finite specifications checked). These restrict proposed reuse
extensions; they do not classify additional arbitrary CNFs. The next measured
step is a smaller answer certificate with the complete knowledge archive
preserved, keeping construction, persistence and cold replay costs explicit.

## Previous evidence: frozen expansion budgets and reuse value

[Frozen expansion budgets](reuse-expansion-budget.md) compare the unchanged
watched learner with all surviving knowledge at 2,000 and 8,000 contexts, plus
fresh search at the same 8,000-context cap. The panel remains sixteen exposed
edits of eight refuted parents. All runs start from empty search state.

Checked coverage is **3/16 → 16/16** with reuse,
versus **9/16** for fresh search at 8,000 contexts.
There are **13 additional reuse answers**, **7 reuse-only** and
**0 fresh-only** answers at the larger cap. The historical union covers
**16/16**, leaving **0 unresolved**; it is not a measured combined dispatcher.
All completed answers are checked UNSAT refutations. Earlier complete answers
and all earlier derivation prefixes are preserved.

A separate proof census finds all sixteen inputs connected. Their final
refutations reach **43,740/59,480** retained derivation occurrences
and **98.14–100.00%** of original clauses, spanning every source
variable. These are stored proof dependencies, not minimal supports or a proof
that every retained ancestor must be active in search.

Mean complete seconds are **71.89307** for small reuse,
**68.52685** for larger fresh search and
**110.25145** for larger reuse. Larger reuse costs
**+53.35%** relative to small reuse and
**+60.89%** relative to equal-cap fresh search.
Proof, acquisition, transport and replay remain charged. These are different
search workloads on exposed inputs, not a uniform speedup or fresh transfer claim.

All **2,689 full and 10 focused tests pass**. Reproduced independent truth checks
cover **47,328 outcomes on 7,888 edited small targets**, including **31,552**
budget-prefix checks. Three fresh workers replay target-only certificates with
search and transport disabled. Validation preserves 253 prior manifests,
84,766 artifact entries, 1,377 scientific sources and all 92 prior proof blocks.
Resume `experiments/results/cnf-reuse-expansion/checkpoint.json`, key
`reuse_expansion`.

**Next priorities:** fresh frozen external transfer, diagnosis of the seven
fresh-search misses, cheaper retained proofs and alternative
supports after premise deletion. Efficient recognition, preprocessing and
unrestricted SAT expansion remain open; no new tractable class is claimed.

## Previous evidence: watched propagation preserves full-reuse traces

[Watched propagation with full reuse](watched-propagation-and-full-reuse.md)
keeps all surviving learned clauses active. Two watches replace partial-assignment
occurrence updates, complete-model counts skip values equal to the proposal, and
known list-length charges are accumulated in bulk. Validating the smallest actual
unit/conflict candidate preserves the previous propagation order.

All sixteen exposed edited targets reproduce **byte-identical certificates and identical search
diagnostics**, including all **30,395 contexts** and **3/16 checked refutations**.
There are **no lost answers or new answers**; **13 remain unresolved**. The old
128-clause policy and its two lost answers remain preserved as a separate result.

Across two alternating pairs, mean complete cost changes **173.19065
→ 72.28360 seconds (-58.26%)**. Proof JSON remains
**110,545,079 bytes**, with **4,114,583 combined gzip bytes**.
Every retained clause and derivation stays available. Acquisition and proof costs
remain charged; original acquisition is additional. This is a measured processing
change on exposed inputs, not new external coverage or a new tractable class.

All **2,679 full and 20 focused tests pass**. Reproduced independent truth checks
cover **27,414 exact proof/diagnostic comparisons** and **1,024 composed traces**
after edits. Fresh-worker target-only replay disables search and reproduces
answers and checker counters. Validation preserves 252 prior manifests, 84,641
artifacts, 1,372 scientific sources and 91 prior proofs. Resume
`experiments/results/cnf-watched-learning/checkpoint.json`, key `watched_learning`.

**Next priorities:** use a separately frozen budget to investigate the thirteen
remaining edited targets; test fresh external transfer; reduce proof retention
costs; and find alternative supports after premise deletion. Efficient structural
recognition, preprocessing and unrestricted SAT expansion remain open.

## Previous evidence: bounded active knowledge and explicit coverage tradeoffs

[Bounded active knowledge](bounded-active-knowledge.md) admits at most 128 distinct
non-source learned clauses, ranked by shorter width and then recency. Every
surviving derivation remains checked and persisted; inactive proof ancestors
are available for exact substitution without entering the propagation input.
This preserves the target model set for every admission subset.

On the same sixteen exposed edited targets at 2,000 contexts, full admission
certifies **3/16** and bounded admission **1/16**.
There are **0 new answers and 2 baseline answers lost** by the
bounded policy. The historical union certifies **3/16**, leaving
**13 unresolved**. The union preserves earlier answers and is not
a measured combined dispatcher. The bounded policy is not a replacement for full admission: it produces no new
answer here and loses two earlier ones. This is exposed-policy development, not
fresh external transfer or a new tractable SAT class.

Initial imported clauses fall **59,480 → 2,048**.
Mean complete measured cost falls **172.53374 → 60.19492
seconds (-65.11%)**. Assignment occurrence updates change
**319,681,345 → 43,207,707**.
Proof JSON changes **110,545,079 → 111,384,453 bytes**;
two reload/check rounds change **8.44631 → 8.56907 seconds**.
Those rounds parse fresh objects in the same worker; a separate fresh-worker
validation reproduces all target answers and checking counters without search.
Retained-proof reads, checks and writes are charged; old acquisition is additional. The
128 cap does not limit newly learned clauses or general expansion.

All **2,659 full and 19 focused tests pass**. Reproduced small-case checks cover
13,624 edited targets and 40,872 complete model-set comparisons at admission
budgets 0, 1 and 128. Validation preserves 251 manifests, 84,515 artifacts,
1,367 scientific sources and 90 prior proofs; five scientific files and one
proof are added. Resume `experiments/results/cnf-admitted-learning/checkpoint.json`,
key `admitted_learning`.

**Largest remaining gaps:** the 13 unresolved edited targets; cheaper
propagation with broader clause access or admission informed by proof use; fresh
frozen external transfer; retained-proof cost; and alternative supports after
source deletions. The active import cap
preserves exactness, but does not bound unrestricted SAT complexity.

## Previous evidence: selective knowledge survives edits, with costly expansion

[Selective learned knowledge after edits](selective-learned-knowledge.md) replaces
whole-collection rejection with a dependency filter. Every old derivation is
checked; records with missing source premises or rejected ancestors are dropped,
while independent records survive. Fresh augmented search substitutes those
records back into a certificate checked against the edited target alone.
Survival is exact for recorded proof paths, not every semantic consequence.

All **32** controlled edits defeat the old whole-collection guard. The filter
retains nonempty knowledge on **32/32**, keeping **89,746/102,954
derivation occurrences (87.17%)** across related targets. All transported
results remain unknown. On sixteen edits of previously refuted parents, a frozen
2,000-context expansion budget improves certified answers **0/16 → 3/16**,
leaving **13 unresolved**. These are controlled edits of exposed parents,
not new external transfer. Prior SAT-parent deletions are excluded from this
comparison because old models already provide cheap answers there.

Mean charged cost rises **25.37461 → 173.46278 seconds
(+583.61%)**. Proof JSON grows **21,961,855 → 110,545,079
bytes**; two cold replays rise **1.64005 → 8.64779 seconds**.
Historical parent acquisition is additional. This expands guarded reuse and
certified coverage at substantial cost; it does not make expansion cheaper.

All **2,640 full and 22 focused tests pass**. A reproduced truth audit checks
13,624 edited small formulas; independent transitive support sets agree with
all filter decisions. Validation preserves 250 prior manifests, 84,291 artifacts,
1,362 scientific sources and 89 earlier proofs; five source files and one proof
are added. Previous panels and cumulative records remain separate. Resume
`experiments/results/cnf-selective-learning/checkpoint.json`, key
`selective_learning`.

**Largest remaining gaps:** the 13 capped edited targets; economical selection
and propagation of surviving knowledge; alternative supports for rejected
consequences; and new frozen external transfer. Whole-collection guard failure
no longer forces total knowledge loss, but efficient preprocessing and
unrestricted SAT expansion remain open.

## Previous evidence: checked learning closes the eleven larger-input gaps

[Checked conflict learning and guarded negative knowledge](checked-conflict-learning.md)
closes **all eleven larger-input gaps: 5/16 → 16/16**, with eight checked SAT
models and eight checked resolution refutations. All eight originals and eight
related controls finish below 20,000 contexts; the largest uses 15,900. This is
standard first-UIP learning, backjumping, activity and phase saving on an exposed
panel, not an isolated ablation, new external transfer or new tractability theorem.
Production defaults remain unchanged.

Each learned exclusion has a separately checked resolution derivation. Its
forbidden partial assignment can overlap other exclusions; conjunction preserves
exactly the source models. The run retains **51,477 clauses**, uses learned
clauses for **78,745 propagations**, and makes **6,481 nonchronological jumps**.
Guarded transport reuses all sixteen knowledge sets after shared-variable clause
additions without search: eight retain UNSAT authority, eight remain unknown.
Deleting a required source premise is rejected in every case; SAT authority is
never inherited from the old source. Whole-collection premise guards cover
90.23–100% of source clauses despite median learned width 14. Retaining valid
subsets after premise deletion remains open.

Contexts fall **236,197 → 111,957**, but mean complete cost rises **47.52141 →
287.12925 seconds (+504.21%)** across two alternating pairs. Assignment occurrence
updates grow almost eightfold. Proof JSON grows **20,023 → 93,048,057 bytes**;
combined gzip grows **922 → 2,879,747 bytes**, and two cold checks grow **0.05644 →
6.22661 seconds**. The learner completes more answers and retains negative
knowledge for SAT outcomes. This is a coverage gain with a substantial cost,
not an equal-work speedup.

All **2,618 full and 26 focused tests pass**. Reproduced truth tables check 8,882
queries and 1,911 learned clauses against source models; 853 bounded results
remain unknown. Validation preserves 249 prior manifests, 84,115 artifact entries,
1,357 scientific sources and 88 earlier proofs; five scientific files and one
proof are added. Earlier completed panels retain their separate denominators.
Resume `experiments/results/cnf-resolution-learning/checkpoint.json`, key
`resolution_learning`.

**Largest remaining gaps:** new frozen transfer after this policy change;
cheaper propagation and retention of only necessary derivations; useful source
edits over which checked premise guards survive; and efficient recognition,
source-dependent preprocessing and unrestricted expansion. Finite panel closure
and compact learned clauses do not bound acquisition, source support or general
SAT cost.

## Previous evidence: smaller proofs and explicit larger-input limits

[Implicit proof contexts and larger transfer](linear-unit-proofs-and-larger-transfer.md)
keeps the unit search fixed and removes explicit flip/keep keys from its
refutations. A preorder checker reconstructs contexts with an undo trail and
validates every source deduction, complete split and expected subtree.

On the exposed 36-input panel, all answers and **58,118 search contexts** are
identical. Combined gzip falls **1,754,249 → 830,927 bytes (52.63%)**; maximum
observed RSS falls 29.38%. Mean complete time improves **12.73310 → 12.48055
seconds (1.98%)**, with all four paired signs favorable. Packing increases
acquisition cost; cheaper checking, storage and replay compensate. This is a
representation improvement, not a new SAT algorithm.

Fresh selection and policy hashes were frozen before acquiring **eight new
125/150-variable originals plus eight related controls**. Both formats certify
**3/8 originals and 2/8 controls**, all SAT. Eleven inputs hit the 20,000-context
cap; no complete refutation is obtained, so packing is not exercised there.
The unchanged portfolio answers none. Z3 supplies source-checked models for
all eight SAT inputs and trusted reference UNSAT for the other eight. The
structural union is **5/16**, with **three known-SAT and eight reference-UNSAT
gaps**, all connected. This small sample is not representative.

All **2,592 full and 20 focused tests pass**. A reproduced 8,882-query truth
audit includes 2,709 rejected truncated refutations. Validation preserves 248
prior manifests, 83,640 artifact entries, 1,351 scientific sources and 87 earlier
proofs; one representation-equivalence proof is added. Previous 36/36, external
37/37, constructed 32/32 and synthetic 182/182 panels remain separate. Resume
`experiments/results/cnf-linear-unit-proof/checkpoint.json`, key `linear_unit_proof`.

**Largest remaining gaps:** the eleven larger-input residuals; reusable negative
consequences across related contexts and edits; and efficient recognition,
source-dependent preprocessing and unrestricted expansion. The new format
removes redundant context storage, but does not yet reuse logical subproofs.

## Previous evidence: unit closure closes the fourteen retained gaps

[Unit propagation inside repair partitions](unit-closed-repair-partitions.md)
closes **all fourteen retained combined-portfolio misses** on the exposed panel:
**22/36 → 36/36**, with 18 checked SAT models and 18 checked global UNSAT proofs.
The repair/export kernel itself grows **18/36 → 36/36**. All 24 originals and
12 related controls finish below 20,000 entered contexts; the largest uses 7,687.
This is retuning on known inputs, not new transfer or a new tractable class.

Ordinary unit propagation now uses both flip and keep commitments. One occurrence
index, partial-assignment counts and full-proposal counts share an undo trail.
Source-clause unit deductions compose exactly with disjoint first-flip branches.
The complete root proof is recorded during acquisition and independently checked;
partial searches remain unknown. Production defaults stay unchanged.

Panel contexts fall **446,191 → 58,118**, but complete measured cost rises
**11.80695 → 12.69544 seconds (+7.53%)**, with all four paired signs slower.
Combined gzip grows **739,687 → 1,754,206 bytes** and two cold checks
**0.78142 → 1.44612 seconds**. Eighteen additional answers include twelve extra
global refutations; this is a coverage gain, not an equal-work speedup.

All **2,572 full and 20 focused tests pass**. Reproduced truth tables check 8,882
queries, including all two-variable CNFs, bounded three-variable CNFs and 128
fresh sparse signed edited sources. Validation preserves 247 prior manifests,
83,273 artifact entries, 1,346 scientific sources and 86 old proofs; one new
composition proof is added. Older external 37/37, constructed 32/32 and synthetic
182/182 unions remain separate. Resume
`experiments/results/cnf-unit-partition/checkpoint.json`, key `unit_partition`.

**Largest remaining gaps:** new frozen, larger external transfer; smaller and
cheaper negative proofs with guarded reuse across contexts/edits; and efficient
recognition, source-dependent preprocessing and unrestricted expansion. This
finite completion neither proves low interaction width nor efficient SAT for
all classes.

## Previous evidence: transfer limits and six exported root refutations

[Frozen external transfer and root exclusions](boundary-transfer-and-root-exclusions.md)
expose the limit of the preceding constructed-panel success. On **24 new SATLIB
originals plus 12 derived controls**, both unchanged repair policies certify
**8/24 originals and 4/12 controls**, with no gained or lost SAT answer. Selection,
indices and policy were frozen before acquiring the new contents; this remains
a nonrepresentative, size-limited sample.

Mean complete cost changes **11.06400 → 10.96200 seconds (−0.92%)**, with mixed
paired signs: no reliable transfer speedup. Combined compressed evidence grows
**2,027 → 478,862 bytes** and two cold replays **0.09521 → 0.61522 seconds**.
Reduced search work is largely offset by conditional-proof costs.

A separate additive exporter recovers **six checked global root refutations**
that the repair wrapper discarded: four originals and two controls. Fresh
acquisition plus recording replay stays within the same 20,000 total states.
The repair kernel then certifies **12 SAT + 6 UNSAT**, leaving 18 unknown. These
six negatives overlap the older portfolio; the combined union stays **22/36**.
Only a checked full-support root refutation grants global UNSAT authority.

The unchanged portfolio certifies 9 SAT + 10 UNSAT. A fresh Z3 reference returns
18 SAT + 18 UNSAT; its SAT models are source-checked, but its UNSAT outputs are
trusted audit results, not project refutations. Combining the portfolio and
repair kernels leaves **14 cases: six reference-SAT and eight reference-UNSAT**.
All are connected. Attempted repair regions span **83–100 of 100 variables** or
**69–72 of 75**; these are observed widths, not minimum-width proofs.

All **2,552 full and six focused tests pass**. The exporter agrees with truth
tables on all 512 two-variable CNFs (95 SAT, 417 UNSAT). Validation reproduces
all paired outcomes/counters/replays and all exports, preserves 246 prior
manifests, 82,741 artifact entries, 1,341 old scientific sources and 86 proofs,
and rechecks the old external union. Old external 37/37, constructed 32/32 and
synthetic 182/182 results remain separate. Resume
`experiments/results/cnf-boundary-transfer/checkpoint.json`, key `boundary_transfer`.

**Largest remaining gaps:** analyze the retained six SAT and eight UNSAT misses;
reduce wide interactions; reuse or compress conditional negative evidence; and
export completed refutations without duplicate acquisition. Retuning must be
followed by new frozen transfer inputs. Efficient recognition, preprocessing and
unrestricted expansion bounds remain open.

## Previous evidence: proof-guided repair completes the exposed panel

[Proof-guided boundary repair](proof-guided-boundary-repair.md) closes the three
retained misses: **29/32 → 32/32** checked models on the exposed constructed
repair panel, at the unchanged **20,000 total states per input**. All 29 earlier
models survive unchanged. This is an exploratory kernel result; the external
37/37 and synthetic 182/182 unions remain separate and unchanged. No production
default changes or fresh transfer claims.

A freshly acquired near-model supplies an outside assignment. Exact conditioning
keeps every induced constraint; independently checked local refutations identify
outside variables to free. Prefix flip/keep commitments are released. Source
occurrences and projections are reused across rounds, while local search is
rebuilt and charged. Local UNSAT excludes only its outside context; SAT requires
a complete original-source model check.

The 10,000-state prefix and all subsequent rounds share the 20,000-state cap.
IDs 24, 25 and 29 finish in **10,468, 10,011 and 15,731 states**. Their successful
free sets have **77, 8 and 78 of 80 variables**. Eleven local exclusions guide
fourteen rounds. Near-model acquisition is charged, and broad interactions
remain in two cases; these widths are not proved minimal.

Mean complete measured cost falls **2.64746 → 2.18151 seconds (17.60%)**, with all
four paired signs favorable. States fall **118,552 → 94,762**. Checking and replay
increase; combined compressed model/discovery evidence grows **6,685 → 22,531
bytes**. A retained small-cap restart regression prevents a dominance claim.

All **2,546 full and 18 focused tests pass**. Truth tables validate **8,402**
conditional queries (1,033 SAT and 7,369 excluded), with 6,704 incremental/direct
checks and a reproduced audit. Validation preserves 245 prior manifests, 82,407
artifact entries, 1,336 old scientific sources and 85 old proof blocks, and
rechecks the old external union. Resume
`experiments/results/cnf-boundary-repair/checkpoint.json`, key `boundary_repair`.

**Largest remaining gaps:** freeze unseen external sources for transfer; measure
the fixed policy against the full portfolio and a fresh solver; explain the
77/80 and 78/80 residual coupling; and reuse negative evidence across contexts
and edits. Efficient recognition, preprocessing, compact proofs and unrestricted
expansion remain open. Complete finite coverage and exact conditioning do not
supply a polynomial solution of every CNF class.

## Previous evidence: disjoint repair closes seven retained misses

[Disjoint repair partitions](disjoint-repair-partitions.md) close **seven of the
ten** retained repair misses at the unchanged 20,000-state cap: **22/32 → 29/32**
on the already exposed constructed panel, with no lost SAT result. This is a
repair-kernel comparison, not fresh external coverage or full-portfolio status.
The old external 37/37 and synthetic 182/182 unions remain separate and unchanged.

Each state records flipped variables and variables fixed at their seed values.
A false clause branches on its first flipped available variable, keeping earlier
candidates unflipped. These child solution sets form an exact disjoint partition.
Occurrence lists and untouched satisfaction counts are shared across DFS states;
independent checkers verify full models or complete source-bound exclusion trees.
Budget exhaustion remains unknown. No production default changes.

Mean complete kernel cost falls **4.05347 → 2.56805 s (36.65%)**, with all four
paired signs favorable. Explored states fall 274,481 → 118,552. Storage grows
because seven more complete witnesses are retained: gzip 4,184 → 5,547 bytes.
A six-variable counterexample takes **9 states previously versus 13 now**, so
there is no universal ordering or fixed-budget dominance claim.

The prior radius-25 exclusion shrinks **35,065 → 4,307 states** and **272,571 →
56,512 gzip bytes**. A checked distance-26 model reconfirms the same minimum
repair distance. The new proof fits the 20,000-state cap; the old diagnosis and
its larger allowance remain preserved.

All **2,528 full and 23 focused tests pass**. Truth tables validate **25,534 ball
queries over 5,108 inputs**. Validation
reproduces all eight comparisons, checks 244 prior manifests and 82,078 artifact
entries, preserves 1,331 old scientific sources and 84 old proof blocks, and
rechecks the external 37/37 union. Resume
`experiments/results/cnf-partition-repair/checkpoint.json`, key `partition_repair`.

**Largest remaining gaps:** constructed IDs **24, 25 and 29** still exhaust the
fixed cap. All have eighty variables; rejected near-models with **one, one and
five false clauses** and their exact contexts are retained. Investigate small
conditional interfaces and guarded reuse of the remaining interactions before
raising budgets. Full-portfolio status of these three is unmeasured; freeze
unseen external inputs before transfer claims. General efficient recognition,
compact negative proof reuse and unrestricted expansion bounds remain open.

## Previous evidence: exact repair completes the exposed external panel

[Exact bounded repair](hamming-repair.md) closes `uf50-01000.cnf`, the last
unresolved input on the **already exposed** external panel: **24/25 → 25/25
originals**, with **12/12 derived controls** unchanged. The earlier synthetic
182/182 union remains separate. This is finite panel completion, not a new
tractable class or a representative external coverage estimate.

A clause-derived seed and a freshly built occurrence index support exact search
over flip sets. A false clause requires another flip; disjoint false-clause
supports give checked lower bounds. Memoized masks share convergent states.
The fixed 20,000-state gate finds a fully checked model in **12,669 states**.
Budget exhaustion remains unknown, and production defaults are unchanged.

A separate checked exclusion DAG rules out **all assignments within 25 flips**
of the retained seed; a distance-26 model proves the **minimum repair distance
is 26**. This explains why local repairs were difficult despite only 26 initially
false clauses. The larger diagnostic budget and its storage/checking costs are
recorded separately. Ball exclusion is not global UNSAT unless its radius spans
the full source support.

Mean measured complete cost is **23.43449 → 23.30960 s (−0.53%)**, with mixed
paired signs (+2.50%, −0.75%, −1.94%, −1.78%): no reliable speedup is claimed.
Discovery gets more expensive; replacing the incomplete proof by a 1,237-byte
model makes checking and replay cheaper. Gzip proofs fall 419,973 → 402,186 bytes.

Truth tables validate **25,629 ball queries over 5,108 inputs**, including all
228 retained SAT domain misses and fresh signed/edited mixtures. Explicit search
solving those small misses does not improve their structural classification.
All **2,505 full and 20 focused tests pass**. The evidence preserves 243 prior
manifests, 81,700 artifact entries, 1,326
scientific sources and all 83 earlier proof blocks; one exact-coverage proof is
added. Resume `experiments/results/cnf-hamming-repair/checkpoint.json`, key
`hamming_repair`.

A separately frozen repair-only probe on 32 new constructed planted-SAT sources
finds **22 models and 10 budget-exhausted cases** at the unchanged cap. These ten
sources are retained for the next structural investigation; they are not claimed
to be unresolved by the full portfolio. Five capped searches reach one false
clause, which supplies no certificate. This is not fresh external evidence.

**Largest remaining gaps:** analyze those ten fixed-policy repair failures;
freeze unseen external encodings at the fixed policy;
reduce coupled interactions through better seeds, small interfaces and richer
nonclique descriptions; and obtain economical, reusable negative evidence.
General recognition, edit invalidation, compact acquisition and unrestricted
SAT expansion bounds remain open. Removing this panel's final unresolved input
does not remove those obligations.

## Previous evidence: checked choices complete the derived controls

[Checked signed-choice witnesses](signed-choice-witnesses.md) close the edited
`hole10` with a complete SAT assignment. On the **already exposed** external
panel, original coverage stays **24/25**, and derived controls rise **11/12 →
12/12**. No old verdict is lost. This is an exploratory follow-up, not a fresh
external holdout; the prior synthetic 182/182 union remains separate.

The proposer extracts signed, variable-disjoint choices, groups binary conflicts
by connected component, and reuses the existing matching helper to construct an
assignment. A component need not be a clique: capacity one is conservative and
can miss SAT models. Matching success is only a proposal; **every original clause
is checked**. Failed matching or a rejected assignment grants no UNSAT authority.
The new edit has nonclique components and ten unclassified clauses, yet the
complete witness satisfies all 560 source clauses. Source checks, not structure
labels, authorize it.

Mean measured complete cost falls **25.55132 → 23.38105 s (8.49%)**, with all four
paired signs favorable. Discovery, verification, persistence and warm/two cold
replays are charged; compressed proofs shrink **445,436 → 419,935 bytes**.
There is no general fallback solver, so this is not complete solving cost or a
fresh-CDCL comparison. The optional gate leaves production defaults unchanged.

**Largest remaining external gap:** `uf50-01000.cnf`. Both choice attempts produce
the same rejected assignment, violating **26 of 218 clauses**; fifteen selected
ternary demands leave 203 clauses outside the proposed structure. The rejected
assignments and violated-clause indices are retained for bounded repair or
conditioning research, without assuming those repairs will be cheap.

**General recognition gap:** the first extraction separates six strict choice
instances, five fully represented nonclique instances and 26 partial structures.
These are policy-dependent categories, not canonical semantic classes. The truth
audit finds all 1,700 witnesses sound across 5,457 small/adversarial inputs, but
only 19/247 satisfiable domain restrictions and 5/47 SAT fresh controls receive a
witness. All 228 missed SAT domain inputs and fresh counterexamples are retained;
these are gate-only misses. Nonclique compatibility, overlapping demand selection
and remaining clauses need richer representations or explicit search.

All **2,485 full and 18 focused tests pass**. The validator reproduces all eight
runs and cold checks while preserving 242 prior manifests, 81,349 artifact entries,
1,321 scientific sources and 83 proof blocks. Resume
`experiments/results/cnf-choice-witness/checkpoint.json`, key `choice_witness`.
Prioritize the surviving clause interactions and retained recognition failures,
then freeze unseen external encodings before broader transfer claims. Unrestricted
SAT acquisition/expansion bounds remain open.

## Previous evidence: checked capacity cores close five external originals

[Clause-derived capacity cores](capacity-core-certificates.md) close all five
previously unresolved pigeonhole originals and their signed renaming. On the
**already exposed** external panel, coverage rises **19/25 → 24/25 originals**
and **10/12 → 11/12 derived controls**, with no lost result. This follow-up is
motivated by the prior gap; it is not fresh holdout or representative coverage.
The earlier synthetic 182/182 union remains separate and unchanged.

A checked inconsistent subset supplies whole-source UNSAT authority: selected
source clauses have disjoint literal sets, their literals are partitioned into
groups with checked pairwise exclusions, and demand exceeds capacity. Greedy
selection and a clique partition propose the structure; an alternating reachable
subset can isolate local deficiency. The checker verifies source containment,
disjointness, every exclusion and strict deficiency without discovery. Reuse
under additions or edits requires fresh current-source support checks. A matching
or failed recognition does not prove SAT. The remainder is unrestricted.

In four new paired runs, complete measured cost falls **35.06016 → 25.69409 s
(26.71%)**, with all paired signs favorable. Discovery, internal/explicit checking,
persistence and warm/two cold replays are charged. Compressed proofs shrink
**562,876 → 445,179 bytes**. There is no fallback solver and two inputs remain
unanswered, so this is not complete solving cost or a fresh-CDCL comparison.
The gate is optional; production defaults stay unchanged.

**Remaining external gap:** `uf50-01000.cnf` is the one unresolved original;
the edited `hole10` control also remains open. Inspect their coupled interaction
and possible checked SAT reconstruction. **Recognition gap:** independent truth
tables certify all 1,260 emitted refutations across 5,462 small/adversarial inputs,
but greedy search misses thirty UNSAT domain restrictions and two UNSAT mixtures.
Their exact sources are retained; these are gate-only misses, not claims that
the full pipeline leaves them unanswered. Better bounded demand selection or checked core
reuse through edits should target these counterexamples, followed by unseen
encodings. No general renaming invariance or compact-core guarantee is proved.

All **2,467 full and 20 focused tests pass**. The new counting proof preserves all
82 earlier proof blocks; all 241 preceding manifests, 80,996 artifact entries and
1,316 scientific sources are unchanged. The validator reproduces certificates,
counters and warm/cold checks for all eight runs. Resume
`experiments/results/cnf-capacity-core/checkpoint.json`, key `capacity_core`.
Broader auxiliary/non-clique encodings, economical recognition, validated context
reuse and unrestricted expansion bounds remain open.

## Previous evidence: frozen external coverage and capacity gaps

[Frozen external SATLIB audit](external-cutset-audit.md) separates the prior
synthetic completion from external transfer. On **25 original public inputs**,
unchanged cutset expansion raises certified coverage **17/25 → 19/25**, closing
`flat30-10.cnf` and `flat30-100.cnf`. Twelve related renaming/edit controls remain
**10/12**. No baseline result is lost. Selection and policies were frozen before
evaluation; labels are audit-only. The earlier 182/182 union is unchanged.

The full measured structural-discovery workflow costs **35.17482 s versus
15.70674 s (+123.95%)**, with all four paired signs unfavorable. This includes
new-input preparation, initial discovery, checking, persistence and warm/cold
replay. There is no fallback in this comparison, so unresolved inputs stay open;
this is not total time to answer every query or a speedup over fresh solving.
Compressed evidence grows **431,796→562,509 bytes**. Defaults remain unchanged.

**Largest new coverage gap: compact capacity/injectivity structure.** Five of the
six unresolved originals are pigeonhole inputs; the sixth is `uf50-01000.cnf`.
A renamed and an edited pigeonhole control also remain open. Investigate a
CNF-derived matching/Hall-style deficiency certificate, with recognition from
clauses rather than labels and explicit tests of mixtures/edits. This is a next
hypothesis, not an implemented authority or a general SAT claim.

**Cheaper admission is supporting work.** Of 185 checked width-four obstructions,
184 have a single excluded assignment; all fifteen budget-open factors have the
same simple single-clause shape. Direct width reasoning could avoid generic
consequence enumeration, while heterogeneous exact factors could avoid requiring
every relation to have a width-four cover. Neither alone establishes a root
verdict or measured saving. **Validated source/context reuse** remains the larger
workflow cost target: acquisition/internal checks cost 15.75755 s and two cold
passes 9.95976 s. Preserve exact bindings and invalidation when sharing them.

The 35 retained frontier attempts include three unmaterialized-width rejections;
128 cofactor programs contain 13 SAT, 47 UNSAT and **68 unresolved branches**.
The independent admission audit reparses all 37 raw files, rejects 148 malformed
variants and checks all six signed bijections. All prior evidence and 82 proof
blocks are preserved. All **2,447 full and 16 focused tests pass**; manuscript
checks are recorded in `checks.json`.
Resume `experiments/results/cnf-external-cutsets/checkpoint.json`, key
`external_cutsets`. Keep original, derived and prior-panel denominators separate;
this convenience sample is not representative external coverage.

## Previous evidence: conditioned factors close the retained panel

[Checked factor conditioning](factor-conditioning.md) supplies original-source
SAT witnesses for **both remaining roots**. The independently rechecked union
covers **182/182 queries on the existing synthetic panel**, preserving all 180
prior authorities. This is finite-panel completion, not arbitrary SAT or external
coverage. One internal frontier remains unresolved beneath an already-SAT root.

Exact local covers are shared across a complete Boolean partition on at most four
graph-degree-selected variables. Prefix work is charged once and all branches
share the original remaining projection allowance. Every source, cover, branch
and old root context is checked; models lift through all earlier reductions and
conditioning edges and must satisfy the original root. SAT needs one valid branch;
UNSAT requires every branch refuted. The adapter grants new root SAT authority
only from a complete source witness.

The 48 retained cut-four branches contain **6 SAT, 17 UNSAT and 25 unresolved**.
Two-variable conditioning closes one root; four closes both. The maximum was
selected after the retained screen and is explicitly exploratory. All modes pay
for all three frontiers, including the still-open third. Complete incremental cost
is **1.39737 s**, versus **0.59316 s** for width-ten continuation: **135.58% more**,
with all eight paired signs unfavorable. Compressed new evidence grows
730→15,980 bytes. This stage includes full old-context validation/root transport;
it is not a new full-pipeline or fresh-solving comparison. Defaults stay unchanged.

**Next coverage target: generalization and economical cutset recognition.** Freeze
new graph structures and external CNFs before tuning; measure overlap, remaining
interaction and whether small useful cutsets can be found cheaply. The old panel
has reached its coverage ceiling; broader nonconstant transfer remains weak.
**Next cost targets:** selective/adaptive branch expansion and validated source
contexts, charging construction, invalidation and all required UNSAT obligations.
No saving from those policies has yet been measured.

The independent semantic audit checks **632 inputs, 2,486 branches and 18,230
cofactor assignments**, with direct truth-table agreement and discovery-disabled
cold replay. Prior evidence and 81 proof blocks are preserved; development
failures are retained. All **2,431 full and 16 focused tests pass**; manuscript
checks are recorded in `checks.json`.
Resume `experiments/results/cnf-factor-conditioning/checkpoint.json`, key
`factor_conditioning`; the new `coverage-union.json` identifies every authority.

## Previous evidence: exact local covers leave global interaction

[Exact factor clause-width classification](factor-clause-width.md) identifies the
remaining obstruction more precisely. All **244 active factors** have exact
same-variable clause covers of width at most four. Among the seventeen dense
projected relations, one needs width two, four need width three, and **twelve
provably require width four**. The negative certificates supply local model
completions, not a solver-time lower bound; auxiliaries and external context are
outside this representation restriction.

The exact covers reduce frontier primal edges **130→116, 232→203, 217→201** and
permit four more width-nine eliminations, but **no new leaf or root verdict**.
The next greedy widths are eleven, ten and ten. The incremental stage costs
**11.95% more than width-ten continuation**, with all eight signs unfavorable,
and its compressed evidence grows 730→5,438 bytes. This is a three-frontier stage
comparison, not a new full-pipeline benchmark; structural coverage remains
**180/182**, and production defaults stay unchanged.

**Next coverage target: global interaction after exact local decomposition.**
Investigate a separator or conditioning step on the coupled factor graph, with
all branch obligations and source/model recomposition checked. Additional
clause-width enumeration on these unchanged factors cannot improve their already
complete covers. These current-order widths are not optimal-decomposition lower
bounds. Contextual or auxiliary representations remain separate possibilities.
**Next cost target:** validated source/intermediate reuse, still supported by the
previous full-pipeline profile's 5,449 normalizations and 6,127 restrictions.

The independent exhaustive audit checks all **65,536 four-variable relations**:
43,146 width-three covers and 22,390 obstructions. This partitions explicit local
tables; constructing those tables from arbitrary succinct CNFs and solving their
global conjunction remain separate obligations. All **2,415 full and 14 focused
tests pass**. Prior evidence and 80 proof blocks remain unchanged; unsuccessful
static/dynamic factorization screens are retained. Resume
`experiments/results/cnf-factor-refinement/checkpoint.json`, key
`factor_clause_width`.

## Previous evidence: verified reuse without coverage loss

[Verified operator reuse](verified-operator-reuse.md) reduces complete cost
**10.37% versus unchanged checking**, with all five paired signs favorable.
Within-query reuse saves **6.91%**; sharing across a pass saves another **3.72%**.
All certificates and fallback evidence remain identical, preserving **180/182**
structural verdicts. The pipeline remains **38.78% more costly than fresh** on
this unchanged synthetic panel; production defaults stay unchanged. The uncached
new checker regresses 0.63% on average with mixed signs.

Every occurrence still checks source binding, complete incident factors, encoding,
coordinate mapping, verdict and source witness. An empty bounded bank skips only
a local row loop whose complete immutable input/pivot/output/choice description
has already passed that loop. Each warm/cold phase starts empty. One cold pass
avoids **39.51% of verification table probes**, retaining 1,325 keys accounting
for 1,797,404 key/value bytes, excluding dictionary infrastructure. This realizes
the earlier reuse opportunity; its work fraction is not a runtime fraction.

**Next coverage target:** the two coupled-factor roots `d-d-d-j06` and `d-d-k09`.
The three retained width-ten frontiers and failed width-ten diagnostic remain
unchanged. Investigate exact factor recognition, separators or conditioning with
recomposition. **Next cost target:** validated source/intermediate contexts.
Discovery/internal checking (**4.50848 s**) and cold replay (**3.81622 s**) still
dominate. A separate instrumented replay invokes normalization 5,449 times and
restriction 6,127 times; its overlapping profiled times are diagnostic, not
measured potential savings. Charge binding, construction and invalidation.

Broader transfer remains a major gap: only **six nonconstant operator occurrences
(144 probes)** match an earlier owner with a different stored family label after
excluding repeated sources. These are generator/frontier labels, not disjoint
semantic SAT classes; most gains are repeated checking within the retained panel.
There is no new coverage, whole-residual sharing or unrestricted-SAT result.
An independent audit checks 1,303 partial programs and rejects 6,515 mutations.
Prior evidence and 79 proof blocks are preserved; the initial failed test fixture
and its correction are retained. Resume
`experiments/results/cnf-verified-operators/checkpoint.json`, key
`verified_operators`. All **2,401 full and 33 focused tests pass**.

## Previous evidence: selective width and repeated verification

[Selective width expansion](selective-width-discovery.md) raises structural
coverage **177/182 to 180/182** after two checked pair rounds, with no feedback
verdict lost. It closes three previously exposed SAT roots; the 18 new unique
controls and four repeats were already covered. Complete cost rises **2.78%
versus feedback** and **54.91% versus fresh**; defaults stay unchanged. One-round
widening adds the same three roots but loses four feedback verdicts. Prefix reuse
avoids 104 repeated projections but is **0.055% slower than restart on average**,
with three favorable and three unfavorable pairs. Full checking offsets the
avoided projection work; there is no reliable runtime win or new nonconstant
merging across leaves.

**Next cost target: reuse verified exact operators within a checking pass.**
Discovery including internal checks (**5.15454 s**) and cold replay (**4.17227 s**)
remain the largest phases. A separate census finds **39.51% of bucket-verification
table probes** repeat exact local operators; within-query repetition accounts for
14.71%. Among distinct normalized sources, cross-source matches account for
15.90% of their probes. These are potential work savings, not runtime savings or
proof of transfer across categories. Charge first-use checking, exact occurrence
bindings, key construction, lookup, memory and invalidation before adopting reuse.

**Next coverage target: the coupled factor frontier.** Two SAT roots remain,
with three width-ten boundaries in the current factorization/order. A separately
checked width-ten continuation certifies none and stops at widths eleven/twelve.
These are not lower bounds on optimal decompositions. Investigate factor
recognition, separators or conditioning with exact recomposition; blind uniform
width growth has no new verdict in this screen. Broader external coverage,
recognition across categories and efficient unrestricted SAT remain open.

All **2,385 full and 30 focused tests pass**. The initial concurrent suite's
existing 100 ms resource-test timeout is retained; that test and the full suite
pass in isolation without changed deadlines or assertions. All 236 previous
manifests, 60,847 artifact entries, 1,294 scientific sources and 78 proof blocks
are preserved. Resume
`experiments/results/cnf-selective-width-buckets/checkpoint.json`, key
`selective_width_buckets`.

## Previous evidence: bounded feedback and the width-nine frontier

[Bounded checked pair feedback](pair-feedback-discovery.md) raises structural
coverage **151/160 to 155/160**, versus **152/160** from a single batch with the
same maximum pair budget. It certifies three exposed SAT roots and one new UNSAT
root, with no baseline losses. Complete cost rises **3.38% versus current**,
**2.70% versus the larger batch**, and **34.72% versus fresh**, with all four
paired signs unfavorable. Defaults stay unchanged. Fewer pairs than the larger
control do not offset extra preparation and checking; no new nonconstant
cross-leaf sharing is demonstrated.

Five unique SAT roots remain, with six width-nine leaves. A third pair batch adds
81 clauses but certifies none; repeated width-eight preparation also certifies
none. Width-nine buckets certify three diagnostic leaves, **already available
after one pair batch**. Next compare selective width-nine elimination after
one-round closure with a two-round control, including full root transport and
complete costs. These leaf screens add no measured root verdicts. All 356 single
assumptions were probed; one failure remains, so the earlier zero-failure claim
does not apply to the changed frontier.

Discovery including internal checking (**3.81341 s**) and cold replay
(**3.31908 s**) remain the largest phases. Reusing validated intermediate maps
within checking is a concrete cost target; its avoidable fraction remains
unmeasured. All **2,368 full and 30 focused tests pass**; prior results and 77
proof blocks are preserved. Resume
`experiments/results/cnf-pair-feedback-buckets/checkpoint.json`. Efficient
arbitrary-SAT coverage, broader transfer and external validation remain open.

## Previous evidence: paired constraints and source-bound prefix reuse

[Checked pair consequences](joint-probe-discovery.md) increase structural coverage
**124/138 to 131/138**, closing two exposed unique roots (SAT and UNSAT) plus a
repeat, and raising new unique coverage **15/24 to 19/24**. Width nine stays at
124/138. Shared prefixes avoid **6,935 state rebuilds** and about **42% of pair
occurrence visits**; pooled local evidence is **27.93% smaller** than explicit
prefix duplication. The complete cost is **11.62% below width nine**, but only
0.98% below base and 0.72% below pair restart with **mixed paired signs**. It remains
29.85% above fresh. No reliable baseline/restart runtime win or new nonconstant
cross-leaf sharing is established; defaults stay unchanged.

Seven unique roots remain, all with SAT labels. Their eight width-9–11 final
leaves have no ordinary binary/forced structure and no failure in **606 complete
single probes**. A separate next-pair diagnostic produces **177 new clauses** and
three checked SAT leaf terminals, excluded from measured root coverage. **Next:
bounded checked clause feedback versus a larger one-shot pair allowance**, with
exact changing-source bindings and whole-root transport. Discovery including
internal checks (**2.86258 s**) and cold replay (**2.62962 s**) dominate; validated
source/intermediate reuse and repeated terminal checking remain the cost targets.
Unrestricted efficient coverage and recomposition remain open. All **2,355 full
and 55 focused tests pass**, and prior evidence/proofs are preserved. Resume
`experiments/results/cnf-joint-probe-buckets/checkpoint.json`.

## Previous evidence: selective continuation and exhausted single probes

[Selective capped-probe continuation](selective-probe-discovery.md) raises
structural coverage **97/110 to 105/110**, versus **103/110** with uniform doubling.
It closes all four exposed frontier misses, raises new unique coverage **17/24 to
20/24**, and loses no baseline verdict. Complete cost is **13.28% below base** and
**2.61% below uniform doubling**, but **31.61% above fresh**. Defaults stay unchanged.
The narrower cursor reuse avoids 710 repeated probes and 20 index builds but is
**0.63% slower than selective restart in all five pairs**; retain that negative
result. No new nonconstant residual sharing is observed.

Four unique roots plus one repeat remain. Their seven width-9–12 leaves have no
unit, disconnected component, binary conflict, forcing or alias; **598 complete
single-literal probes find no failure**. Next investigate stronger joint binary
consequences in this residual pipeline, comparing charged acquisition and exact
recomposition with bounded width/ordering or conditioning controls. More of the
same single-literal probing has no opportunity on these unchanged leaves.
Cold replay (**1.73346 s**) and discovery including internal checking
(**1.59018 s**) remain the largest costs: reuse validated normalization/intermediate
state within one replay. Efficient arbitrary-SAT coverage remains open.
All **2,338 full and 62 focused tests pass**; prior evidence and proofs are
preserved. Resume `experiments/results/cnf-selective-probes/checkpoint.json`.

## Previous evidence: relations exposed by probe consequences

[Checked post-probe substitutions](probe-relation-discovery.md) close the last
exposed root at width eight: previous coverage **47/48 to 48/48**, and **76/76**
with 24 new unique controls and four repeats. The new controls are already covered
by the baseline. Complete cost is **6.70% below a width-nine control**, but **1.69%
above probe-only on average**, with mixed paired signs, and **1.66 times fresh**.
Defaults stay unchanged; there is no new nonconstant sharing result.

A separately frozen larger-input census exposes **four unresolved roots out of
six**, at 32–48 variables. Four of eight unknown leaves have thirteen source-checked
failed assumptions after reaching the 128-probe allowance; none has another
signed-equivalence block. **Next coverage target: selective continuation of capped
probes**, charging discovery and exact index lifetime, against a larger-allowance
control. The leaves without failed assumptions remain controls. Discovery and
cold replay dominate total cost; exact reuse of validated normalization remains
its leading target. This synthetic census is separate from matched gains.
All **2,323 full and 47 focused tests pass**; previous evidence is preserved.
Resume `experiments/results/cnf-probe-relations/checkpoint.json`, including
`probe_relations.frontier`. Efficient arbitrary-SAT classification remains open.

## Previous evidence: full-CNF probes with a shared occurrence index

[Checked failed-assumption closure](probe-bucket-discovery.md) certifies **19/20**
exposed misses and raises new unique-panel coverage **23/24 to 24/24**, with all
four repeats covered and no losses: **47/48** queries avoid fallback. Complete
cost falls **37.23%** versus repeated binary forcing. Indexed propagation saves
**12.89%** versus full scans; that comparison includes both traversal and index
reuse. The pipeline remains **1.67 times fresh**, so defaults stay unchanged.
The fallback already decides all queries; synthetic coverage is not arbitrary
SAT coverage. Foldable wide controls are retained with their limitation.

One SAT root remains, with two width-nine leaves and no failed assumptions in
68 untruncated diagnostic probes. One newly exposed signed-equivalence block
merges two variables. **Next coverage target: compose relation substitution after
probe consequences**, checked against bounded ordering/width controls and fresh
nonfolding mixtures. Discovery and cold replay now dominate cost; normalization
and repeated certificate reconstruction are the leading reuse targets. Full
reasoning and evidence: [probe discovery record](probe-bucket-discovery.md).
Resume `experiments/results/cnf-probe-buckets/checkpoint.json`.
All **2,312 full and 36 focused tests pass**; prior results remain preserved.

## Previous evidence: repeated forcing and the wide-clause gap

[Bounded repeated forcing](iterated-forcing-discovery.md) certifies **6/24**
exposed misses (three SAT, three UNSAT), while new unique coverage stays **22/24**
and repeats **3/4**, without observed losses. Total cost falls **18.23%** against
the single pass; all six paired runs improve. It still costs **2.56 times fresh**.
Bucket nodes fall 186 to 175; path evidence grows, but later solving and cold
checking shrink. No production default or unrestricted-SAT bound changes.

The 20 remaining unique roots have 30 wide unknown nodes and no remaining binary
forcing. A separate checked full-CNF probe profile finds failed assumptions in
**30/30** nodes: 207 failed literals from 1,022 probes, with both signs failing in
six leaves. These are diagnostic leaf results, not new root certificates.
**Next: bounded full-CNF failed-literal closure**, charging misses, proof
construction and replay before claiming a gain. More binary-only rounds have
little evidence: the eight-round cap was never hit.
Resume `experiments/results/cnf-iterated-forcing/checkpoint.json`.
All **2,300 full and 34 focused tests pass**; previous results remain preserved.

## Previous evidence: one-way forcing and its evidence-sharing limit

[Checked one-way binary forcing](forcing-bucket-discovery.md) certifies **7/27**
exposed misses (five SAT, two UNSAT) and raises new unique-panel coverage
**17/24 to 20/24**. All four repeats remain covered, with no observed losses;
the fallback already decides all 55 queries. Separate paths lower complete cost
**12.41%** versus the preceding relation policy in the same wrapper. Sharing
support edges cuts checks **38%**, but has only a 0.11% mean time difference with
mixed paired signs, and grows compact forcing payload **13.18%**. It is not a
supported runtime/compression win. Both remain about **2.88 times fresh**.

The 24 remaining unique sources have 43 wide nodes. A separate profile finds new
forcing paths in **13/43** after the first pass's unit consequences, giving 58
forced literals and six leaf conflicts after propagation. No measured traversal
cap was exhausted. **Next: bounded repeated unit/binary forcing**, with progress
and exact transport for each round; diagnostic leaves are not new root verdicts.
Resume `experiments/results/cnf-forcing-buckets/checkpoint.json`.
All **2,288 full and 30 focused tests pass**; prior artifacts and 71 proofs are
preserved. Efficient unrestricted coverage remains open.

## Previous evidence: binary conflicts and signed quotient transport

[Checked binary relations](relation-bucket-discovery.md) certify **2/21** exposed
misses, one SAT and one UNSAT. New unique-panel coverage remains **16/24**, with
all four repeats covered; the fallback already supplies every answer. Binary
conflict checking reduces total cost 5.34% versus units, and one signed SCC
substitution per edge saves another 5.53%: **10.57% overall**. The pipeline still
costs **3.09 times fresh solving**; defaults stay unchanged. Smaller quotients do
not demonstrate broader nonconstant sharing on this panel.

Twenty-seven unique remaining sources have fifty wide unresolved nodes. Only
one more equivalence block remains, but a separately checked diagnostic finds
one-way forcing paths in **32/50** leaves, giving 91 forced literals and five
conflicts after propagation. **Next: checked one-way binary forcing**, with
source-bound paths and incoming witness transport. These leaf diagnostics are
not new root coverage. Resume
`experiments/results/cnf-relation-buckets/checkpoint.json`.
All **2,276 full and 26 focused tests pass**; previous artifacts and 70 proofs
are preserved. General compact classification remains open.

## Previous evidence: closure after conditioning and exact residual reuse

[Per-cofactor unit closure](closed-bucket-discovery.md) certifies **6/20** exposed
misses and increases new unique-panel coverage **12/24 to 17/24**. The fallback
already supplies all 48 answers. Separate incoming unit assignments let distinct
raw cofactors share the same normalized residual without corrupting witnesses.
Sharing cuts bucket calls **250 to 219** and complete time **4.22%** against an
otherwise identical tree; closure plus sharing improves **9.17%** over the
wrapped root-only policy. It still costs **3.34 times fresh solving**; no defaults
change. Cold checking remains the largest phase.

Twenty-one unique roots retain 45 unknown nodes at widths nine through eleven.
A source-bound diagnostic finds no units or disconnected components, but three
binary implication contradictions and fifteen checked equivalence blocks.
**Next: binary implication/equivalence closure before buckets**, with separate
witness transport and exact quotient reuse. Diagnostic leaf evidence is not new
root coverage. Resume `experiments/results/cnf-closed-buckets/checkpoint.json`.
All **2,266 full and 24 focused tests pass**; prior artifacts and 69 proofs remain
unchanged. Restricted coverage is not an efficient partition of arbitrary SAT.

## Previous evidence: exact symbolic clause folding

[Complementary-clause preprocessing](symbolic-bucket-preprocessing.md) uses the
exact identity `(C or x) and (C or not x) = C`, with independent checks of active
parents and equal remainders. It closes **2/12** exposed misses. New unique-panel
coverage increases **11/24 to 13/24 with units and 14/24 with folding**; the
fallback already decides every query. Arbitrary resolvents cannot replace their
parents, and that counterexample is retained.

The unit-only arm cuts full cost 11.54% versus the wrapped baseline. Folding
adds coverage but costs 2.95% more than units, and fresh solving remains much
cheaper. Smaller literal counts can expose more conditioned core work; a compact
residual is not an efficient classification theorem.

Twenty unique sources remain, with 74 unresolved depth-zero cofactors. A separate
unit diagnostic finds forced literals in 55 and contradictions in 28, without
claiming new root verdicts. Next incorporate checked unit closure after
conditioning, retaining exact witness transport and shared residual identities.
Resume `experiments/results/cnf-symbolic-buckets/checkpoint.json`.
All **2,258 full tests and 24 focused tests pass**; previous proofs are unchanged.

## Previous evidence: conditioned access to bounded bucket relations

[Two levels of exact conditioning](conditioned-bucket-discovery.md) resolve
**6/10** preceding acquisition misses and raise frozen unique-panel coverage from
**11/24 to 16/24**. A SAT cofactor supplies a lifted source witness; UNSAT needs
both exact cofactors. Unknown branches are not refutations. Memo identity is the
full normalized residual plus remaining depth under one fixed policy.

The DAG uses 149 states versus 158 for the tree and costs 3.43% less on the
matched panel, but remains **4.59 times as costly as fresh solving**. Only three
complete guarded-twin cases share internal states. All 38 answers were already
available through the fallback. These are acquisition-family improvements, not
new answers or a general compact partition.

Twelve unique sources remain, with 41 unknown depth-zero leaves at width nine or
ten. Next test exact small-factor combinations before spending more conditioning
levels; complementary clause pairs suggest a symbolic way to expose repeated
cofactors. Edited guards and random cores must keep unsuccessful recognition
visible. Resume `experiments/results/cnf-conditioned-buckets/checkpoint.json`.

All **2,250 full tests and 24 focused tests pass**; earlier results and all 67
previous proof blocks remain unchanged.

## Previous evidence: compressed non-affine bucket relations

[Checked semantic support removal](semantic-bucket-support.md) deletes a boundary
coordinate only when its two cofactors agree. It reduces 352 elimination steps to
287 and retained output rows 3,389 to 2,194. Witness choices keep the full original
boundary: the result of eliminating `x` from `x = y` is independent of `y`, but
reconstructing `x` still depends on it.

Raw and compressed bucket methods cover the same **2/6 exposed misses and 18/24
new unique synthetic constructions**. Four exact repeats are separate. The
existing fallback already decides all 34 queries. The shared method costs
**0.27445 s versus 0.18233 s fresh**, despite smaller proof tables; cache storage
and full verification remain charged. No default changes.

All ten remaining misses exceed the bag-width cap before any projection starts.
Next investigate exact small factor combinations or conditioning before full
bucket formation, preserving these initial-width obstructions. Semantic support
is only discovered on tables that can first be constructed; no unrestricted
small-width or polynomial acquisition guarantee follows. Resume
`experiments/results/cnf-semantic-buckets/checkpoint.json`.

Most removed coordinates belong to constant results (306/328); only 22 are
removed from nonconstant relations. All **2,242 tests and 21 focused tests pass**.

## Previous evidence: exact affine image on leftover-clause support

[Checked boundary completion](affine-boundary-completion.md) enumerates one
representative per distinct boundary assignment, reusing full affine solutions
with the same visible restriction. Independence and spanning of the projected
basis are both checked. Nonzero but dependent projections are a preserved control;
dropping only zero projections is insufficient.

Direct family coverage on 24 unique frozen synthetic constructions improves
**14/24 to 18/24**, while all inputs already have a verdict from the existing
fallback. The earlier five feedback gaps were affine-covered before this change.
Four exact repeated queries are a separate reuse stratum. Across six process
orders, boundary acquisition with fallback costs **0.09216 s versus 0.11470 s**
for the current solver, with every cold/warm check charged. A separate JSON proof
authority carries boundary exhaustion; native certificates remain unchanged.

Six distinct random-three-CNF cases have no recognized parity blocks and remain
outside this acquisition family. Next seek non-affine boundary relations or
certified hidden structure, preserving these misses and all preparation costs.
Image rank can still grow with input size; unrestricted polynomial SAT does not
follow. Resume `experiments/results/cnf-affine-boundary/checkpoint.json`.

All **2,234 full tests and 37 focused tests pass**; prior artifacts and all 65
earlier proof blocks remain unchanged.

## Previous evidence: exact residual sharing under deeper conditioning

[Two additional conditioning levels](feedback-cofactor-dag.md) certify 5/6 exposed
fresh UNSAT gaps and 6/10 UNSAT cases in a second frozen panel, versus 2/10 with
the original leaf rule. Three full-cube inputs are analytic controls, two exactly
duplicating prior normalized sources. Excluding all three, second-panel coverage
rises **2/7 to 4/7**. Inputs remain unlabelled to discovery; all open outcomes use
the same existing fallback, which decides every case correctly.

Recognition shares exactly equal normalized residuals at equal remaining depth
within an immutable-policy call. Both partition children are checked; an open
child never certifies SAT or UNSAT. A restricted full-cube recurrence demonstrates
one state per level instead of a binary tree, while parity and bridge cases retain
unresolved interactions. Memoization cuts calls 170 → 147 and certificate bytes
14.67%, saving 4.86% complete time against the same conditioning tree. Native
graphs are identical and process RSS does not improve. The memoized online workflow still costs 24.85 times fresh solving on this
small panel.

Next investigate non-unit parity/boundary relations, including the existing exact
affine recognizers, before repeatedly increasing depth. Retain the five current
UNSAT gaps, explicit duplicate/control strata and full discovery costs. Resume
`experiments/results/cnf-feedback-cofactor-dag/checkpoint.json`, key
`feedback_cofactor_dag.remaining`. All 2,226 tests pass; no unrestricted coverage
or polynomial construction result follows.

## Previous evidence: feedback transfer from fresh CNFs, with explicit gaps

[Direct source-feedback compilation](fresh-seed-feedback.md) needs no historical
B13 templates, closures or cursor histories. It checks the chain against the
supplied CNF and publishes existing source-only native records; both cold readers
pass. The unchanged discovery rule refutes 8 of 14 UNSAT inputs in a fresh frozen
36-case synthetic panel; 22 SAT inputs and six UNSAT inputs remain unresolved by
that rule. The same existing fallback correctly decides all 36. These are small
generated transfer cases, not evidence of representative or unrestricted coverage.

The six retained gaps are widths 4 and 5 clause cubes, three odd-charge parity
graphs, and a contradictory bridge between two components. These expose
interactions that unit-only feedback misses. Next investigate checked non-unit
consequences or deeper conditioning while reserving a second unexposed panel.
Keep overlapping structural descriptions, exact source binding and recomposition
costs explicit. Source-only output no longer depends on B13, but its graph may
still expand rapidly and its discovery may remain incomplete.

Full panel cost is 0.08072 s fresh, 0.12040 s using acquired feedback, and
0.44621 s with online acquisition. Raw archive bytes grow 6.40%; repeated warm
provenance checking also costs more. Profiling points to partition validation and
normalization, not only probing. Preserve the regression and fresh alternative.
All 2,218 tests pass. Resume `experiments/results/cnf-fresh-seed-feedback/checkpoint.json`
and `fresh_seed_feedback.remaining`; the old finite frontier remains empty.

## Previous evidence: the retained frontier is certified; broader discovery is open

[Repeated feedback](strengthened-cross-pivot.md) closes the final `(61,50)` case:
**246/246 retained frontier snapshots certified**, with both cold readers. The old
two-unit strengthening exposes nine additional failed sides in a new conditioning
round. Their joint contradiction is reconstructed through both exact bank levels.
The generic compiler supports repeated levels with decreasing dependency ranks.

The new rule remains incomplete even on small CNFs: it returns no-new-units for
the unsatisfiable four-variable full clause cube. This is a counterexample to that
rule's completeness, not to the whole portfolio. A bounded no-new-units outcome
is rechecked on resume because larger bounds can find more information; it is
never SAT authority. Earlier banks remain exact when final proof summaries shrink.

**Next:** freeze a fresh held-out SAT/UNSAT panel with unlabelled mixtures, edits
and growing sizes. Test discovery without old acquired histories, and compare
non-unit consequences or deeper conditioning at unresolved boundaries. The
arbitrary-seed kernel and historical-B13 native adapter must be distinguished;
general source/lemma interfaces and economical recomposition remain open.

Resume saves 29.01% when its first round already exists, but its acquisition is
additional. Default-budget native conversion is over three times fresh cost; a
larger-budget control reduces expansion but is still 10.94% slower than fresh.
All controls are preserved in `experiments/results/cnf-strengthened-cross-pivot/checkpoint.json`.
Its frontier is empty; finite workload completion is not a uniform arbitrary-SAT
construction or resource bound.

## Previous evidence: exact cross-pivot implication reuse

[Joint failed-side consequences](cross-pivot-feedback.md) now certify `(61,0)` and
`(67,0)` through original-source reconstruction and both cold readers:
**245/246 covered, one remaining**. A refutation of `B ∧ l` proves `B ⇒ ¬l`, so
implications from different pivots of the same seed can be combined without proving
their open siblings. A checked joint contradiction supplies the parent verdict.

Causal slicing retains 7/9 and 3/10 branch certificates. Compact summaries preserve
the required refutation, not every possible future implication; original histories
and full summaries remain. Cold replay is 72.00% faster with 77.35% fewer input
bytes, after 0.802 s preparation that repays after three measured replays. Native
workflow savings exclude this acquisition and old discovery. These are selected
frontier results, not evidence of a uniform arbitrary-CNF resource bound.

The remaining row `(61,50)` is unchanged. Its independently checked summary keeps
two implications, `60=false` and `73=false`, reducing 334 → 314 clauses. Next
search this strengthened bank with exact source provenance. Resume
`experiments/results/cnf-cross-pivot-feedback/checkpoint.json` and its comparison
loader. All earlier records remain; broader pattern discovery on novel cases is
still required even if every case in this finite workload becomes certified.

## Previous evidence: conditioned saturation and cross-pivot implications

[One-variable conditioning](conditioned-saturation.md) extends flat saturation on
the twelve retained fixed points. Nine now have paired branch refutations and
source-only certificates accepted by both cold readers: **243/246 covered, three
open**. Assignment partitioning is exact, while the sixteen-pivot search remains
bounded. An open branch is not SAT; one failed branch supplies only an implied unit.

The remaining cases expose the next reusable interaction. Combining failures from
different pivots yields checked augmented contradictions at `(61,0)` and `(67,0)`.
These are candidates pending original-source reconstruction, so both stay in the
frontier. At `(61,50)` two implied units shrink **334 → 314 residual clauses**.
Next compile those joint implications, then investigate the strengthened third bank.
The analysis retains their exact derivations and joint traces.

Conditioned discovery/checking costs 1.915 s versus 0.396 s flat with unequal total
search allowances. Checked resume is 5.95% slower despite avoiding 768 probes.
Native conversion saves 7.41% aggregate time and 23.74% bytes against fresh, with
four per-case regressions and additional discovery cost. These selected cases do
not establish an efficient arbitrary-CNF partition or a uniform acquisition bound.
Resume `experiments/results/cnf-conditioned-saturation/checkpoint.json` with its
comparison module's loader; all prior certificates and remaining fields are kept.

## Previous evidence: dependency closure makes native expansion cheaper

[Causal trace slicing](sliced-saturation.md) removes irrelevant unit steps before
reconstructing their source contexts. It reduces the large native graph from
5,587 to 76 records at the same shortcut budget, with both cold readers accepting
the result. Coverage remains **234/246, twelve open**. Exact seed/history checks,
bank-specific slice memoization and source-only recomposition remain mandatory.

The 98.49% runtime reduction is relative to full expansion that exhausts its
shortcut budget; an eightfold-budget control reduces that gap, and fresh solving
is still cheaper. The earlier case has a small runtime regression despite smaller
records. These controls prevent a construction gain from becoming a general SAT
claim. Next characterize shared-variable interactions and bounded conditioning
in the twelve exhausted fixed points. Resume
`experiments/results/cnf-sliced-saturation/checkpoint.json`, retaining the unchanged
frontier and all preceding certificates.

## Previous evidence: one generic rule reaches a checked propagation fixed point

[Checked failed-literal saturation](probe-saturation.md) closes `(37,39)` after
two productive rounds and fourteen new failed assumptions. Both source-only
native readers accept the certificate: **234/246 covered, twelve open**. A generic
round schema now supports exact interrupted continuation and completed-round reuse;
each productive round fixes a new seed variable or refutes. This bounds the number
of productive rounds for this rule, not the difficulty of its unresolved cells.

The twelve unchanged exhausted banks require stronger interactions or another
decomposition. A fixed point is not SAT. Seed acquisition, discovery, partition
recognition and exact recomposition remain separate obligations. Reusing the first
round avoids 270 probes but is 1.65% slower overall; native provenance reconstruction
is 67.79 times slower and stores 50.21 times more bytes than fresh solving. Both
regressions are retained. Next investigate shared-variable conditioning on the
fixed points and smaller native source contexts. Resume
`experiments/results/cnf-probe-saturation/checkpoint.json`.

## Previous evidence: the augmented contradiction now has source-only authority

[Native B13 feedback reconstruction](b13-native-feedback.md) certifies `(67,63)`
through every original-bank dependency and both independent archive readers.
Structural coverage is **233/246**, leaving **thirteen open cases**. All older
results and every field of the remaining frontier are preserved; the new
`(37,39)` closure is the next concrete interaction lead.

The coverage gain does not establish an efficient new SAT class. Fresh solving
also refutes this snapshot and is cheaper: direct reconstruction is **32.83%
slower end to end** and stores **32.49% more bytes**. Following provenance without
direct source-unit shortcuts expands to 2,507 native records. Future reuse policy
must compare native conversion and cold checking with a fresh solve, while
discovery seeks broader structural coverage. No arbitrary-CNF partition or
uniform acquisition bound follows. Resume
`experiments/results/cnf-b13-native-feedback/checkpoint.json`.

## Previous evidence: stronger checked histories expose an augmented contradiction

[Updating B13 with completed B12 histories](b13-strengthened-histories.md) yields
14 new failed assumptions across the two changed cases. `(37,39)` gains 37=false
and 61=true, shrinking to 534 residual clauses. At `(67,63)`, twelve new failures
jointly unit-refute the augmented bank in a checked 34-step trace. The next task
is source-only native reconstruction; **coverage remains 232/246** until its
archive and both cold readers pass. All earlier results and fourteen rows remain.

The same B13 schema handles longer histories with original-bank checking; no new
search-bank layer is needed. The other twelve contexts remain exactly unchanged
and are not searched again. Strengthening costs 4.37% more than old continuation
on these selected cases and increases result bytes 28.95%. This is a measured
inference gain, not a general recognition or tractability result.

Resume `experiments/results/cnf-b13-strengthened-histories/checkpoint.json` and
its `candidate_refutation_pending_native` row. All 2,161 tests pass. Check the
preserved candidate before inventing another feedback layer; unrestricted SAT
coverage and resource obligations remain open.

## Previous evidence: cheaper independent checking preserves every saved round

[Cold validation batching](b12-cold-batch.md) shares common preparation across
saved B12 snapshots while retaining every binding, cursor replay and failed-proof
check. Checking improves about **27%** and complete matched runtime **11–12%**.
There are no new implications or closed cases: coverage stays **232/246**, with
fourteen open. Memory and storage do not improve; some single-snapshot cases regress.

With reconstruction, discovery and checking each roughly a third of runtime,
return to the coverage experiment: test the previously strengthened `(37,39)` and
`(67,63)` closures against retained B13 histories. Repeating an identical exhausted
B12 bank adds no information. Stronger interactions or another decomposition are
still needed for unchanged exhausted cases, with recognition and exact composition
costs charged. Efficient arbitrary-CNF partitioning remains unestablished.

Resume `experiments/results/cnf-b12-cold-batch/checkpoint.json`, whose remaining
binding is unchanged from the parent. All 2,154 tests pass; no new native certificate
or unrestricted-SAT resource bound follows.

## Previous evidence: finishing both B12 orders adds four forced values

[Batched continuation](b12-continuation-batch.md) finds failures 32 at `(37,39)`
and 131 at `(67,63)`. Checked recomposition forces 32=false in the first case and
49=true, 131=false, 145=true in the second. Residual clauses shrink by eight and
seventeen respectively. Coverage remains **232/246** with fourteen open.

Both fixed-bank B12 orders now exhaust every case; no SAT verdict follows, and
B13 histories remain separate. Test the newly strengthened residuals next, while
avoiding identical exhausted replays. Cases without changed structure need
stronger interactions or another decomposition. Common preparation across rounds
saves 9–10% of total measured time with exactly matching snapshots; cold checking
is now about 40% of runtime. All 2,145 tests pass.

Resume `experiments/results/cnf-b12-continuation-batch/checkpoint.json`. Round
budgets, provenance, cold checking and growing retained space remain explicit;
there is no new native certificate or efficient arbitrary-CNF partition.

## Previous evidence: stronger bank loses to productive schedule continuation

[B13 expansion](b13-probe-cursor.md) preserves both B12 failure histories and
B11 continuation through separate original-bank checks and shared preparation.
It finds no new failure in 64 probes. Continuing source-order B12 instead finds
-119 and -116 at `(67,63)`, reducing its joint residual from 358 to 347 clauses.
Coverage stays **232/246**. Twelve orders are exhausted; `(37,39)` and `(67,63)`
remain unfinished. Exhaustion is not SAT.

An unstable initial timing trial is retained. Four balanced follow-up orders put
B13 total cost **7.91% above source continuation**; exact reuse saves only 1.86%
against matched fresh B13 despite avoiding 2,074 probes. Preserve productive
unfinished schedules before adding layers. Exhausted unchanged cases need a
stronger interaction or decomposition, not another identical probe pass.

Resume `experiments/results/cnf-b13-probe-cursor/checkpoint.json`. All 2,136 tests
pass. Both proof sets, failed expansion results and prior regressions remain;
there is no new native certificate or general efficient partition.

## Previous evidence: preserve both orders with cheaper independent checking

[Shared B12 preparation](shared-b12-preparation.md) removes a duplicated common
B10 preparation, retaining independent checks of every distinct upper history.
Complete measured replay time falls **39.24% / 39.65%** for source / untested-first.
All fourteen results, origins and search counters match the frozen routes.
Coverage stays **232/246**; peak memory and serialized result space are unchanged
in practical terms. All 2,127 tests pass.

Use the combined `(67,63)` closure next, comparing its expansion with continuation
of both preserved B12 orders. Their complementary implications remain available;
old open assumptions cannot be skipped permanently after strengthening. Eleven
exhausted unchanged cases still need stronger interactions or another decomposition.
Resume `experiments/results/cnf-shared-b12-preparation/checkpoint.json`; there is
no new native result, efficient arbitrary-CNF partition or unrestricted bound.

## Previous evidence: progress-guided ordering exposes a complementary implication

[B12 ordering](b12-progress-order.md) tests source order against a stable
untested-first partition on the same combined bank. At `(67,63)` they find `-68`
and `83` respectively; their union forces 68=true and 83=false, consuming both
budgets. Neither closes a case. Coverage remains **232/246**, with **14 open**.

Untested-first reaches more assumptions absent from two older completion lists,
but source order's new failure comes from an assumption previously open. This
rejects permanently skipping old assumptions after strengthening. Preserve both
orders and their checked proofs. Continued B11 also supplies an alternative proof
of the already implied value 39=true; no cheaper native proof is established yet.

Runtime is effectively tied between orders; duplicated common history makes B12
66.01% costlier than B11 continuation. Next share checked B10 preparation within
each call, keeping distinct proof checks. Resume
`experiments/results/cnf-b12-progress-order/checkpoint.json`. All 2,118 tests pass;
no general efficient partition or new native certificate follows.

## Previous evidence: a stronger bank and an older schedule remain complementary

[B11 probing](b11-probe-cursor.md) finds `-45` at `(37,39)`, while B10 continuation
finds `97,129` at `(67,63)` within the same additional-probe allowance. Combining
independently checked original-bank proofs forces four additional assignments,
but neither case closes. Coverage remains **232/246** with **14 open**.

The stronger bank exposes one new implication but misses two found farther along
the older schedule. Preserve both histories and combined closures. The next test
should use old unfinished progress as an ordering hint after strengthening, while
checking every selected assumption on the new bank. Eleven exhausted unchanged
orders still need stronger interaction or a different decomposition.

Resume `experiments/results/cnf-b11-probe-cursor/checkpoint.json`. Matched reuse
avoids 1,882 probes but saves only 2.15% total time; B11 is 8.67% slower than B10
continuation. All 2,109 tests pass. No new native certificate, general efficient
partition or arbitrary-SAT resource bound follows.

## Previous evidence: cheaper exact checking before the next feedback layer

[Shared B10 preparation](shared-b10-preparation.md) preserves every historical
result and clause origin while reducing complete replay time **39.30%**. Original
B8, comparison B8 and B9 histories keep independent proof checks and trace-bound
bindings; their identical B8 prefix is reconstructed once within a call. Cold
checking starts independently. No cross-call verified state is trusted.

Coverage stays **232/246**, with **14 open**. Continue with the stronger closures
at `(37,39)` and `(67,63)` using this preparation. The sixteen-case timing replay
includes two already certified roots; it is not a new coverage measurement.
Resume `experiments/results/cnf-shared-b10-preparation/checkpoint.json`.
All 2,100 tests pass. Peak RSS and result storage are unchanged in practical terms;
uniform efficient arbitrary-SAT coverage remains open.

## Previous evidence: combined original-bank failures close two retained cases

[Joint B10 probing](b10-probe-cursor.md) yields source-only native certificates for
`(28,18)` and `(40,0)`, checked by both cold readers. Recognition reaches **232/246**
with **14 open**. The B9 continuation comparison already refutes `(40,0)` through
feedback; `(28,18)` is the additional gain from the combined route under this
budget. The reference snapshot already knew both roots were UNSAT.

Seventeen B10 failures leave two strengthened open banks: `(37,39)` forces 112 true
and `(67,63)` forces 66 false. Probe these next, retaining three unfinished B10
orders and older histories. Eleven unchanged orders are exhausted, not SAT.
Repeated history checking now dominates cost; native reconstruction also retains
a large regression against fresh solving at `(28,18)`. The fresh baseline stops
at its 256-node cap on `(40,0)` while the new certificate completes.

Resume `experiments/results/cnf-b10-probe-cursor/checkpoint.json`, using its checked
remaining overlay. All 2,091 tests and six native archive/root audits pass.
No uniform efficient partition, arbitrary-SAT runtime or lifetime-space bound follows.

## Previous evidence: complementary bounded searches strengthen four open cells

[B9 probing and B8 continuation](b9-probe-cursor.md) find eight and ten new failed
assumptions respectively. Two are unique to the B9 pass, four to B8. Combining
their checked original-bank proofs forces **17 additional assignments** across
`(1,15)`, `(28,18)`, `(37,39)` and `(40,0)`, without a contradiction. Recognition
stays **230/246** with sixteen open. The stronger bank changes the bounded search
frontier; it does not make the older unfinished history redundant.

Probe those four changed closures next, retaining both proof sets and five
unfinished B9 orders. Eleven unchanged orders are exhausted; exhaustion is not
SAT. Reuse avoids 2,198 probes but improves matched complete time only 3.26% and
costs 7.74% more than continuing B8. A 10,429-byte overlay references the preserved
parent and both new result sets; lifetime storage still grows. Resume
`experiments/results/cnf-b9-probe-cursor/checkpoint.json`. All 2,082 tests pass;
native compilation of the new layer and unrestricted efficient coverage remain open.

## Previous evidence: cheaper source reconstruction; the frontier is unchanged

[One local checking context per event](prepared-prefix-replay.md) removes repeated
canonical-source checks across transported hints. Reconstruction improves 45.00%
and the measured full replay 23.41%, preserving every state, proof and search
counter. All sixteen saved binary prefixes were empty; profiling redirected work
to per-hint checking. Synthetic novel/repeated hints benefit, while zero/single
hints and absent local support regress. Those counterexamples remain preserved.

Recognition stays **230/246** with **16 open**. Keep changed `(28,18)`, six unfinished
orders and stronger interactions for ten exhausted banks as coverage targets.
Runtime is now split between reconstruction (36.17%), discovery (31.85%) and cold
checking (30.23%). Resume
`experiments/results/cnf-prepared-prefix-replay/checkpoint.json`; the complete
frontier and native archives are referenced unchanged. Uniform efficient coverage
and lifetime storage remain open.

## Previous evidence: cheaper independent preparation with the same discovery frontier

[Shared common-prefix checking](shared-joint-preparation.md) makes the current
sixteen-case discovery/checking replay 22.07% cheaper in complete measured time.
Each original/comparison B6 and B7 history retains its own proof and exact-binding
checks; only their identical common preparation is shared inside a call. Frozen
validation confirms every prepared bank, origin and result. Memory/state size
and sampled recognition remain unchanged at **230/246**, with **16 open**.

Source-prefix reconstruction is now the largest stage at 50.89%. Optimize that
handoff while preserving the next coverage targets: changed `(28,18)`, six unfinished
orders, and stronger interaction on ten exhausted banks. The prior native cost
regression remains preserved. Resume
`experiments/results/cnf-shared-joint-preparation/checkpoint.json`; the full frontier
and all native archives are referenced unchanged. No unrestricted bound follows.

## Previous evidence: joint-bank probes reveal another refutation

[Checked B8 probing and B9 feedback](joint-probe-cursor.md) finds 21 failed
assumptions on four changed banks. Twenty compose to refute `(28,19)`, raising
sampled recognition to **230/246** with **16 open**; both native readers accept
its source-only certificate. The remaining failure strengthens `(28,18)`.
The reference snapshot already knew the gained root was UNSAT.

Thirteen exact unchanged-bank histories reuse 1,878 completed probes. Matched
fresh search yields identical outputs; complete census time improves only 1.49%.
The gained native certificate regresses against fresh solving in time and space.
Preserve this counterexample to automatic savings from deeper proof provenance.
Next: changed `(28,18)`, six unfinished orders, and stronger interaction on ten
exhausted banks. Resume `experiments/results/cnf-joint-probe-cursor/checkpoint.json`.
No exhaustion is SAT; unrestricted coverage and lifetime-space bounds remain open.

## Previous evidence: a checked joint-bank refutation and four stronger closures

[Original-bank failure composition](joint-cursor-feedback.md) refutes `(37,40)`,
raising sampled structural recognition to 229/246 with 17 open. The reference
snapshot already knew this root was UNSAT. B7 failures alone suffice; adding B6
comparison failures improves native certificate cost rather than unique coverage.
Both independent readers accept the source-only proof. Joint direct compilation
uses 35 records versus 51 for B7-only direct and 77 for fresh solving.

Four remaining joint closures gain eight assignments: `(28,18)`, `(28,19)`,
`(40,0)` and `(67,63)`. Probe these changed residuals next, retaining exact bindings
and original reason banks. Nineteen B6 and seven B7 failure proofs remain. Repeated
preparation and source reconstruction still dominate census costs; the positive
certificate speedup excludes discovery and unresolved fallback. All 2,048 tests
pass. Resume `experiments/results/cnf-joint-cursor-feedback/checkpoint.json` and
its `remaining-closures` binding. Unrestricted coverage and lifetime space remain open.

## Previous evidence: share checked expansion; retain both failure frontiers

[Fused B7 expansion](fused-b7-expansion.md) validates once and reuses physical
clause/closure/residual state for eleven empty checked failure sets. Expansion
time falls 44.70% and complete measured time 16.97% with identical results on the
eighteen measured inputs. Independent cold checks remain. Alternate valid
closure trace orders can yield different valid outputs; the no-op path preserves
the checked existing trace.

This replays earlier expansion inputs; it adds no search or recognition. The
30 B6 failures and 15 B7 failures remain intact for combined, bank-aware reasoning,
especially the three B6-only additions at `(37,40)`. Coverage stays 228/246.
Source reconstruction now takes 52.85% of total time. All 2,039 tests pass.
Resume `experiments/results/cnf-fused-b7-expansion/checkpoint.json`, which points
to the unchanged 2,122,938-byte open export. Native B7 compilation, lifetime
storage and unrestricted-SAT bounds remain open.

## Previous evidence: B7 failure discovery and the cost of another layer

[B7 probing](b7-probe-cursor.md) composes 25 prior failures into 26 additional
assignments, then finds 15 failed assumptions in five cases. No new refutation:
recognition remains 228/246 with 18 open. The old B6 continuation also finds five
new failures; retain its 30-failure history alongside B7, including three new
B6-only failures at `(37,40)`. Proofs must retain their original bank bindings.

Exact reuse saves 1,788 probes on eleven unchanged cases, but only 1.05% of
complete measured time against matched fresh search; two repetitions do not
establish a robust total speedup. The broader B7 route costs 26.98% more than B6
continuation. Avoid empty layers and repeated preparation next. Ten B7 orders
are exhausted; the other eight retain later candidates. No exhaustion is SAT.
All 2,030 tests pass. Resume `experiments/results/cnf-b7-probe-cursor/checkpoint.json`.
Native B7 compilation, persistent compression and unrestricted bounds remain open.

## Previous evidence: cheaper cold recovery; changed banks are the next frontier

[Checked cold handoff](checked-b6-restore.md) removes duplicated preparation
between full-result validation and session construction. Complete measured time
falls 16.47%, with the same results and checking contract. No new refutation is
found: recognition stays 228/246 with 18 open. Short continuation retains 25 B6
failures across seven cases. Compose the full set and probe changed B7 banks next.

The preserved 24-failure diagnostic adds 25 assignments in seven cases but yields
no contradiction. Thirteen current literal orders are now exhausted; if feedback
leaves them unchanged, stronger interactions are required. Source reconstruction
is 55.17% of remaining measured time. All 2,021 tests pass. Resume
`experiments/results/cnf-checked-b6-restore/checkpoint.json`, using the new
`b6_checked_restore_cursor`. Older histories remain intact. Unrestricted coverage
and lifetime storage remain open.

## Previous evidence: cheaper incremental search and a larger failure frontier

[Prepared B6 sessions](prepared-b6-search.md) make the same incremental search
44.32% cheaper in complete measured time by avoiding repeated preparation.
They remain slower than one uninterrupted pass and do not improve cold recovery
or peak memory. No additional refutation is found: sampled recognition stays
228/246 with 18 open. Continuing the saved frontiers adds fifteen checked
failures, for 24 in seven cases; compose that complete set next.

The earlier nine-failure composition is preserved as a diagnostic: ten new
assignments in six cases, no contradiction. Ten current literal orders are now
exhausted. If new feedback leaves them unchanged, investigate stronger bounded
interactions instead of repeating the order. All 2,013 tests pass. Resume
`experiments/results/cnf-prepared-b6-search/checkpoint.json`, using the appended
`b6_prepared_cursor`; earlier `b6_probe_cursor` values remain unchanged.
Unrestricted coverage and lifetime space remain open.

## Previous evidence: later B6 candidates and the limit of one literal order

[B6 probing](b6-probe-cursor.md) refutes `(37,0)`, reaching 228/246 sampled
recognition with 18 open. Twelve exact B5/B6 matches reuse 1,472 completed
assumptions and match fresh extended search exactly. The remaining nine
checked failures occur in six cases; seven failures lie beyond the short
restart frontier. Compose these next. The gained formula was already UNSAT
in the reference snapshot; this expands certified structural recognition.

Six other cases exhaust the current single-literal order without a SAT
certificate. If feedback does not change their bank, investigate stronger
bounded interactions instead of repeating this order. Complete census time
barely improves and the open export grows 9.03%; repeated preparation and
duplicated provenance remain cost gaps. All 2,005 tests pass. Resume
`experiments/results/cnf-b6-probe-cursor/checkpoint.json`. A complete efficient
partition of arbitrary CNF and a lifetime storage bound remain open.

## Previous evidence: B5 failure interaction and seven stronger B6 closures

[Composing the 26 B5 failures](b5-cursor-feedback.md) refutes `(64,16)` with zero
new assumed probes. Both native readers accept its certificate, reaching
227/246 sampled recognition with 19 open. Seven open closures gain 22 assignments,
ten beyond explicit exclusion variables. The reference snapshot already knew
the gained formula was UNSAT; this expands certified structural recognition.

Next probe those seven changed banks with fresh bindings, starting with
`(37,0)` and its 16 added assignments. Twelve unchanged cases need later
candidates or stronger interaction; preserve exact-history transfer conditions.
The current failures are already incorporated, so another identical composition
adds nothing. Repeated reconstruction/checking remains 78.71% of the census.
All 1,995 tests pass. Resume
`experiments/results/cnf-b5-cursor-feedback/checkpoint.json` and its complete
`remaining-closures.json`. Unrestricted SAT and lifetime storage bounds remain open.

## Previous evidence: exact cross-layer histories and broader B5 recognition

[B5 search and cursor migration](b5-probe-cursor.md) refute five more events,
reaching 226/246 recognition with 20 unresolved. All five native roots pass both
readers; all 1,987 tests pass. The five formulas already had UNSAT reference
answers; this expands certified structural recognition. On sixteen exact
B4/B5 bank-and-closure matches, checked histories avoid 1,024 repeated probes
and exactly match a fresh search reaching the same frontier. Changed banks
start fresh; open-history entries never become proof axioms.

Next compose the 26 retained B5 failures in eight open cases, including five
later failures missed by a short restart. Twelve others need later candidates
or stronger interaction; two complete the current literal order without a SAT
certificate. Resume `experiments/results/cnf-b5-probe-cursor/checkpoint.json`.
Complete census time improves only 1.48% against the matched frontier, with
essentially unchanged peak RSS and identical retained cursor size. All previous
limitations on unrestricted coverage, recognition and lifetime storage remain.

## Previous evidence: checked B4 consequences interact in a fifth bank

[B4-failure composition](b4-cursor-feedback.md) refutes four more sampled events
without new assumed probes. All four native roots pass both readers, reaching
221/246 recognition with 25 unresolved. All four had UNSAT answers in the
reference snapshot; the gain is a new certified structural route. All 1,977
tests pass, with earlier proofs and artifacts preserved.

Nine open B5 closures gain 85 assignments, 49 beyond the 36 explicit new
exclusion variables. Next probe these stronger banks with fresh exact bindings;
old B4 candidate history cannot skip changed B5 candidates. For sixteen unchanged
cases, advance the preserved B4 frontier beyond its first 64 candidates or
investigate stronger interaction. Resume
`experiments/results/cnf-b4-cursor-feedback/checkpoint.json`.

Direct-unit certificates improve all four positive cases versus fresh solving,
but acquisition/discovery and unresolved fallback remain additional. Discovery
itself has a small timing regression; reconstruction is about 74% of its census.
Finite coverage and cheaper certificates do not give a uniform efficient
partition of all CNFs.

## Previous evidence: a fresh B4 frontier exposes consequences, not new coverage

[Fresh B4 cursors](b4-probe-cursor.md) find 69 checked failures in 13 open events.
There are no direct refutations: sampled coverage remains 217/246, with 29 open.
Changed-only search avoids 640 probes with the same observed failures, but is a
heuristic with a preserved missed-refutation counterexample. All 1,969 tests pass.
New B4 bindings prevent unsafe reuse of the older B3 completed-candidate list.

Next compose these 69 failures in the 13 affected cases through a checked new
layer. Sixteen others need later candidates or stronger interaction; control
cursors retain the tested prefix for all 29. Resume
`experiments/results/cnf-b4-probe-cursor/checkpoint.json`. Reconstruction and
provenance checking still dominate time; the full open export grows to 1,379,665
bytes and peak RSS does not improve. Complete classification and efficient
unrestricted SAT remain separate, open obligations. The daily
[external watch](pequalnp-watch.md) supplies leads without replacing this agenda.

## Previous evidence: cheaper certification for the current structural gains

[Direct unit closure](direct-unit-closure.md) replaces many expanded native
split trees with checked unit contradictions on the actual source residual.
The same eleven B4 roots need 306 records instead of 2,246; complete local
trial time falls 78.35% and encoded bytes 80.33%. Both readers accept all native
proofs; 1,961 tests pass. This changes certification cost, not the recognized
category or sampled coverage: 217/246 events are recognized and 29 remain open.

The next discovery target is still bounded probing on the 19 strengthened B4
closures, using fresh bindings. Ten unchanged cases need untried candidates or
stronger interaction. Use the new bounded unit shortcut as the measured B4
compilation baseline, retaining original fallback and all provenance checks.
One positive remains slower than fresh solving, and complete workload costs
still require acquisition and unresolved fallback. No efficient partition of
arbitrary CNF has been established. Resume
`experiments/results/cnf-direct-unit-closure/checkpoint.json`, which preserves
the previous complete open-state export through its `cursor_feedback` entry.

## Previous evidence: new probe failures interact through a checked fourth layer

[Composing the cursor failures](cursor-feedback.md) refutes 12 more events with
zero new assumed probes. Eleven distinct native roots pass both readers, bringing
sampled recognition to 217/246 with 29 unresolved. The pattern is interaction
among individually certified exclusions: B3 failures become B4 units, and their
joint propagation yields a conflict. Dependencies remain strictly decreasing
through the five proof banks; search-history claims provide no proof axioms.

Nineteen remaining closures gain 70 assignments, including 24 beyond explicit
new exclusions. Next test these stronger banks with fresh cursor bindings;
previously open B3 candidates can now fail. Ten unchanged cases need untried
candidates or stronger interaction. All earlier histories and complete new
closures are retained in `experiments/results/cnf-cursor-feedback/remaining-closures.json`.
Resume its sibling `checkpoint.json`. All 1,953 tests pass.

This is recognition coverage on exposed cases, not an efficient partition of
arbitrary CNF. Fresh solving also proves all eleven gained roots. Native complete
positive-case trials are 60.18% slower and encoded bytes 0.73% larger in aggregate,
so proof expansion remains a cost gap. Acquisition, discovery and unresolved
fallback must be included before claiming a complete workload advantage.

## Previous evidence: the untested frontier yields new reusable failures

[Persistent cursors](probe-cursor.md) match one 128-probe run while avoiding 2,624
repeated probes versus growing restarts. Candidates beyond the old prefix add
142 failures in 31 cases, including 116 in 27 unchanged cases. They add no immediate
refutation; two refutations already arise in the first prefix on changed B3
closures. Sampled coverage reaches 205/246, leaving 41 unresolved.

Next compose the 161 B3 failures retained in 31 open cases through checked
feedback. The remaining ten have no failure, and four open cases exhaust the
current single-literal order without deciding SAT. Cursors preserve actual
completed history and retry interruptions. Claimed open history is scheduling
data, not certified exhaustion; failure traces and native proofs are checked.
All 1,945 tests pass. Resume `experiments/results/cnf-probe-cursor/checkpoint.json`.
The 1.37% total saving over restart does not beat an uninterrupted single pass,
and no efficient classification of arbitrary CNF has been established.

## Previous evidence: another checked layer; untested candidates remain the frontier

[Third-layer feedback](third-feedback.md) composes the 27 saved B2 failures and
refutes two more events without new assumed probes. Both native roots pass both
readers, reaching 203/246 sampled events and leaving 43 unresolved. Both gained
roots were already UNSAT in inspected snapshots, and fresh solving also proves
them. Six open B3 closures gain 18 assignments; 37 stay unchanged.

Next preserve actual candidate history and a source-bound cursor to search beyond
the old prefix. Unresolved programs alone do not certify omitted search. A
changed bank needs explicit invalidation; the six strengthened closures can
receive a separate bounded search. Further identical propagation cannot change
these checked fixed points. Native compilation is 2.16 times fresh-solving time,
and encoded bytes grow 27.92% on the two new roots. Coverage has expanded without
a net cost advantage. All 1,935 tests pass. Resume
`experiments/results/cnf-third-feedback/checkpoint.json` and its preserved B3
closures. No efficient partition of arbitrary CNF has been established.

## Previous evidence: target changed closures without losing observed coverage

[Another bounded probe round](changed-closure-probes.md) finds eight new
refutations on the 21 changed closures. All eight native roots pass both readers;
recognition reaches 201/246, leaving 45 unresolved. All were already UNSAT in
inspected snapshots and fresh solving also proves them. This is measured
recognizer coverage, not a new tractability result.

Skipping the 32 unchanged cases avoids 2,048 probes with identical observed
outcomes. Discovery falls 11.75%, complete census time only 2.21%; checking and
prefix reconstruction remain. The skip certifies neither SAT nor search
exhaustion. A saved unresolved proof does not certify the omitted search prefix.
All 1,927 tests pass, including a counterexample to unconditional coverage
preservation for such a skip policy.

Eight open events retain 27 new failures with B2 provenance. Next compose these
without new assumptions. The other 37 require untested candidates or stronger
interaction; an exact source-bound search cursor is still missing. Native
reconstruction remains slower than fresh solving. Resume
`experiments/results/cnf-changed-closure-probes/checkpoint.json`.

## Previous evidence: cheaper certification with unchanged recognition

[Passing prepared residuals into publication](prepared-publication.md) reduces
compilation 7.43% and complete local trial time 3.72% on all fifteen latest roots,
without changing proofs or coverage. All 1,919 tests pass. The full context-reuse
variant saves more operations but adds no aggregate timing benefit over publication
reuse alone; its regression is preserved. Ordinary solving remains faster.

Recognition stays 193/246 and the 53 open cases remain bound to their old proof
layers. Next bounded search can exploit the 21 changed closures and their 120
additional assignments. Child-cofactor construction and checking remain the main
reconstruction target. Resume
`experiments/results/cnf-prepared-publication/checkpoint.json`; no new category,
coverage theorem or unrestricted-SAT guarantee is claimed.

## Previous evidence: another checked proof layer expands recognition

[Composing second-round exclusions](layered-feedback.md) closes 16 of 69
remaining events with zero new assumed probes. The 15 distinct new native roots
all pass both readers and were already UNSAT in inspected snapshots. The original
post-binary sample now has 193/246 recognized events. All 1,911 tests pass.

The 53 open events preserve both proof layers and 207 checked assignments. Of
these, 21 gain 120 assignments; 32 have unchanged closures. Next probe changed
closures with a bounded budget, while investigating untested candidates or
interaction for unchanged ones. Native compilation regresses 54.24% against
ordinary solving even though aggregate bytes fall 26.38%; profile-guided cofactor
and preparation reuse is the next cost target. Resume
`experiments/results/cnf-layered-feedback/checkpoint.json`. No unrestricted
coverage or polynomial completeness claim follows from these finite rounds.

## Previous evidence: closure reuse makes the next search round cheaper

[Bounded residual probing](closure-probes.md) refutes 47 more events using an
additional 64-assumption budget, with 41 distinct new native roots. Four were
unknown in inspected snapshots; ordinary solving also proves all 41. Recognition
reaches 177/246 post-binary events, leaving 69 unresolved. Both restart and
conditioned search find the same 47: the extra budget expands coverage, while
conditioning halves propagation visits and reduces discovery time 8.45%.

Next compose the 180 newly retained failures in 37 open events through a checked
feedback pass. Preserve their dependencies on old exclusions as a separate proof
layer. Thirty-two open events have no new failure; twenty have neither old nor
new exclusions. Those cases need different candidates or interaction, not another
unchanged pass. Native compilation remains slower than ordinary solving, though
proof bytes roughly halve. Prefix reconstruction dominates discovery's total
cost. All 1,903 tests pass; resume
`experiments/results/cnf-closure-probes/checkpoint.json`. This exposed finite
sample does not establish efficient coverage of arbitrary CNFs.

## Previous evidence: saved exclusions compose into new refutations

[One checked feedback pass](probe-feedback.md) closes 64 of 180 remaining events,
using 851 saved exclusions and zero new assumed probes. The 53 distinct gained
roots all have native proofs; six were unknown in prior inspected snapshots.
Ordinary local solving also refutes all of them. Earlier successes remain, giving
130 recognized events out of the 246-event post-binary sample. No arbitrary-CNF
coverage or whole-query speed claim follows.

The 116 open cases retain 656 source-bound assignments and complete propagation
traces, including 308 variables beyond exclusion premises. Next condition on these
checked closures before a bounded new probe search, keeping dependencies between
rounds acyclic. Ninety-six open cases retain 348 exclusions; twenty have none.
Unchanged-bank propagation is already at a checked fixed point. All 1,897 tests
pass. Resume `experiments/results/cnf-probe-feedback/checkpoint.json`, retaining
native cost regressions and the separately charged closure diagnostic.

## Previous evidence: smaller certificates make further discovery cheaper

[Compiling causal source supports](probe-support.md) keeps the same 60 recognized
roots while cutting native compilation time 73.43% and record bytes 78.93%
relative to the full compiler. All 60 cases improve and both cold readers accept
all 180 archive/root pairs. Ordinary local solving remains faster in aggregate;
the support compiler now uses fewer aggregate bytes. No coverage gain is claimed.

Exact support keys also enable cold reuse across growing supersets: a regression
adds only one wrapper for each later source while retaining the same core proof.
Recognition, source/guard checks and wrapper size remain costs. The selected
support is sufficient, not minimum. Next investigate checked feedback of the
851 exclusions across 160 unresolved events using this cheaper certification
path. The same 180 all-guard events remain unresolved. Resume
`experiments/results/cnf-probe-support/checkpoint.json`.

## Previous evidence: opposite probes improve coverage; feedback remains open

[Prioritizing the opposite of a checked failed probe](complement-probes.md)
raises source/binary/all recognition from 16/24/26 to 55/64/66 of 246 events with
the same budgets. There are 37 additional distinct native roots; two were unknown
in prior inspected snapshots, and ordinary local solving also refutes both.
All new proofs pass both cold readers. Native compilation is slower and larger
than ordinary solving on every new case, so broader recognition does not yet
provide an end-to-end expansion advantage.

The old order loses no success within a fixed clause bank in this sample, but a
retained three-probe counterexample shows that promotion can displace a decisive
probe. Adding binary guards also loses one source-bank event under the adaptive
schedule; all guards recover it. Keep these overlap and budget effects explicit.

Of 180 remaining all-guard events, 160 retain 851 exclusions, with just 14 untested
opposites. Next test checked feedback of these exclusions and economical source
support reconstruction. Twenty events have no exclusion; all 180 hit the root
budget. A larger budget, iterative closure and compact proof sharing remain
separate obligations. Resume
`experiments/results/cnf-complement-probes/checkpoint.json`.

## Previous evidence: full-clause probes reveal useful but costly exclusions

[One-pass guarded unit propagation](wide-guard-probes.md) refutes 26 previously
unresolved events, compared with 16 using source clauses and 24 adding only binary
guards. Each successful trace is bound to source-only evidence; 23 distinct roots
have native archives. All were already known to ordinary whole-query search.
Native compilation is substantially slower and larger than ordinary local proof
search, so this is certified detector coverage without a whole-query speedup.

Next reuse the saved failed probes to prioritize untested opposite assumptions:
191 of 220 remaining events have such candidates. Preserve the 1,602 checked
exclusions in unresolved cases, keep untested results unknown, and compare under
the same budget. Iterative feedback and compact native support are separate
obligations. The retained one-pass chain counterexample prevents conflating these
steps. Resume `experiments/results/cnf-wide-guard-probes/checkpoint.json`.

## Previous evidence: budget limits give way to missing wider interactions

[The fixed budget sweep](shortening-budget-frontier.md) raises recognition from
266 of 615 events at 64 roots to 318, 347 and 369 at 96, 128 and 256. Earlier
programs remain intact; the 96/128 settings fit below the older 64-root measured
cost after preparation reuse. All 67 gained local roots have native proofs and
were already found by ordinary whole-query search. Certification remains costly.

At 256 roots, 245 cases exhaust the current abstraction and only one still hits
the root limit. Checked snapshots certify 230 of those exhausted cases as UNSAT;
15 remain unknown. Wider checked guards survive in 228 cases. Next test whether
bounded propagation with their full clauses can establish useful exclusions,
retaining source provenance and native replay. Neither exhaustive binary search
nor failed model completion establishes satisfiability. The 17 exhausted cases
without wider guards remain a separate gap. Resume
`experiments/results/cnf-shortening-budget-frontier/checkpoint.json`.

## Previous evidence: identical coverage with less repeated preparation

[Immutable source preparation](shortening-prepared-source.md) preserves every
program over 615 saved events and 96 edits while reducing measured discovery
21.46%, including ownership copying. Coverage remains 266 events / 173 roots;
all native records and cold replay results match exactly. This creates a measured
cost opportunity, not a new SAT class or a complete efficient partition.

Next compare larger discovery budgets with the 64-root baseline at their actual
total costs. The 245 root-budget stops may contain reachable patterns that the
current limits miss. The 104 no-useful-literal cases need stronger consequences,
not more searches of the same abstraction. Acquisition, proof compilation,
live-query improvements and independent-domain evidence remain open. Resume
`experiments/results/cnf-shortening-prepared-source/checkpoint.json`.

## Previous evidence: elementary reachability filtering has limited coverage value

[Endpoint and weak-component filters](shortening-reach-filters.md) prove absence
of selected paths in the supported binary graph, never satisfiability of the
whole CNF. Ternary-first recognition rises from 263 to 266 events; weak components
add no further success. None of the eleven earlier ordering regressions closes,
and neither 48-case edit group improves. The three new roots are already known
to ordinary whole-query search. These losses of expected benefit are preserved.

Contrapositive edge pairs allow exact removal of the incoming index with identical
programs. The measured runtime saving is small. Next examine reusable immutable
source/template preparation, retaining cofactor-dependent checks, while treating
the 104 endpoint-filter fixed points as unresolved sources needing more than
another no-path filter. Broader relation discovery, useful origin acquisition
and live gains remain separate obligations. Resume the new filter checkpoint.

## Previous evidence: structural ordering changes which bounded patterns close

[Ternary-first search ordering](shortening-root-priority.md) prioritizes literals
whose checked exclusion would shorten more current ternary source clauses.
It recognizes 263 saved events versus 202 with numeric reuse, with 72 gains and
11 losses. Fewer conditioned states reduce measured discovery time 9.89% after
charging the score scans. Thirty-eight roots beyond both previous controls have
native proofs; ordinary whole-query search already knows all of them.

This is a scheduling improvement, not a new inference rule or complete SAT
partition. All 11 regressions exhaust the root budget. The next experiment is
to filter structurally impossible paths before spending fresh BFS slots, while
retaining both ordering controls and charging index work. The 257 remaining
root-budget stops, 95 no-useful-literal cases and two regressions with no simple
endpoint/component exclusions remain explicit. Edited-case checks improve but
share the exposed source families; live and independent-domain evidence is open.

## Previous evidence: exact negative-search reuse broadens bounded recognition

[Closed reachable sets](negative-reach-reuse.md) let the shortening detector
reuse completed failed searches after deletions and checked additions to the
implication graph. Cache membership uses original source coordinates. Results
rise from 142 to 202 refuted event patterns / 97 to 134 local roots on the saved
census, without losing an earlier refutation. All new roots have native proofs,
but ordinary whole-query search already stores them.

The larger-budget uncached control recognizes 211 events at nearly the same
time. Four events are cache-only and thirteen are larger-budget-only, so neither
policy dominates. Reuse remains optional. The next discovery target is a charged
structural root priority or exact incremental conditioning rule, tested on those
disagreements and then held-out edits. Retain 320 root-budget stops and 93
no-useful-literal cases as unresolved. Completed local recognition, automatic
useful origin acquisition and uniform arbitrary-SAT coverage remain separate.

## Previous evidence: discovery preparation is cheaper; coverage is unchanged

[Shared contexts](shortening-context-reuse.md) reduce discovery time 57.63% while
preserving all 615 programs and every matched native proof archive. This removes
repeated normalization without skipping template, reason or conflict checks.
Ordinary solving remains faster; the new preparation stays optional. The failed
transport attempt and the corrected disappearing-variable regression are retained.

The 388 root-budget stops are the next concrete coverage target. Investigate
repeated unsuccessful roots, unchanged implication components and structural
root priorities. Recognition reuse must bind the exact checked graph and account
for changed edges and coordinates. Charge the remaining 5.18-second initial
binding phase and all misses; cheap preparation alone supplies neither useful
origins nor a uniform solution of arbitrary CNF.

## Previous evidence: checked shortening expands local recognition

[Iterative partial shortening](guard-partial-shortening.md) recognizes 104 event
patterns / 67 distinct roots missed by both initial SCC contradiction detection
and full-clause covers on the same checked graph. Every transition and the
terminal contradiction compile into existing native certificates. Selected
supports can be reused across enclosing formulas after reopening the store.
All 67 roots are eventually retained by ordinary search. The one other previously
absent root closes without shortening, through additional checked guards; that
inventory effect is reported separately. No whole-query result changes.

The bounded census leaves 388 root-budget stops and 85 attempts without a useful
forced literal. Neither a budget stop nor a fixed point proves satisfiability or
absence of a stronger decomposition. Ordinary solving remains an essential
matched control; initial guard acquisition, discovery misses and repeated source
binding remain part of the total cost. The implementation stays optional.

## Previous evidence: smaller shared cover proofs; partial shortening remains open

[Selected-support composition](guard-cover-support.md) makes the cover compiler
substantially smaller and faster than full-context composition and reuses saved
cores after cold reopen. All seven pending proposals are now certified, giving
18 distinct local roots; ordinary search already retains all of them. Measured
preparation costs and small-case regressions prevent a universal or live gain
claim. No query-level coverage result changes.

The next concrete separation needs partial shortening: checked guards force
not-x, while four ternary source clauses `(x or +/-y or +/-z)` become contradictory
binary clauses only after that fact is used. Neither current guard SCC nor full
clause-cover recognition detects the original source. Test exact derived-edge
supports and closure iteration on unresolved contexts and fresh mixtures, using
the smaller persistent proof supports. The six-variable example is exhaustive
small evidence, not a new tractability theorem or a completed arbitrary-SAT
partition.

## Previous evidence: supported wide-clause covers compile, but cost more

[The new cover experiment](guard-clause-covers.md) checks every selected learned
edge against its actual source, compiles under strengthened branch contexts and
publishes ordinary native proof nodes. It certifies 15 proposals/11 distinct
local roots, nine at formerly inconclusive gate sites. All 11 are eventually
known to ordinary search. No whole-query outcome changes.

Full-context composition is slower and larger than ordinary local solving;
keep it offline and reduce proofs to their necessary shared supports. Seven
additional proposals from relaxed discovery limits remain explicitly unchecked.
The next broader pattern is partial clause shortening using checked forced
literals, which can expose new binary interactions even before an entire wide
clause is covered. Its iteration, source supports, acquisition and total costs
must be measured on unresolved contexts and fresh mixtures. None of this gives
an efficient complete partition of arbitrary SAT.

## Previous evidence: a satisfiable guard graph can still exclude a source clause

[The shared-context experiment](guard-context-reuse.md) reduces repeated local
checking but leaves all eight whole queries unresolved and provides no complete
worker speedup. It preserves every native proof and is optional. The next gap
is useful interaction coverage, not another assumed speedup from fewer visits.

A preserved 12-variable, 13-clause UNSAT example has only ternary source clauses.
Six individually checked learned binary guards form a satisfiable graph, yet
that graph excludes all three literals of an actual wider source clause. The
current guard SCC gate and original-binary clause-cover recognizer both miss
this local pattern. Its 4,096 assignments are exhaustively checked. Ordinary
search may still solve it cheaply; no total-cost gain is established.

Next test bounded wide-clause covers in the augmented graph, first offline on
the 635 inconclusive sites and fresh controlled examples. Recompose only after
checking every selected guard support and each strengthened branch context.
Retain actual wide-clause identity, adversarial overlap, absent support and SAT
edits; never reinterpret graph edges as source clauses. This extends a specific
recognizer if successful, not an efficient partition of every CNF. Templates
remain supplied; acquisition, useful coverage and resource bounds remain open.

## Previous evidence: reuse the stored history as well as its proofs

[Layered publication](history-layer-publication.md) preserves the exact prior
six-table union while publishing only its 173 appended native records. Complete
publication workers fall 71.40%, and incremental archive output falls to 38.1 KB.
The immutable parent and 2.10 GB materialized history remain necessary; cold
restoration and full logical comparison regress. This closes a publication
inefficiency without adding any discovered SAT category or completed query.

Return to the solver's measured context-sharing opportunity: prepare one exact
local CNF/position binding per contradiction witness and share it across selected
guard certificates, retaining changed-context invalidation and native checking.
Use fresh unlabelled inputs to test coverage and total recognition costs. Compact
core recognition before guard rediscovery remains a candidate, but the older
negative-pool failures rule out assuming a cheap broad scan. Automatic origins,
wider interactions and efficient arbitrary-CNF closure remain open. The new
checkpoint names a layer-aware restoration function and preserves the previous
full snapshot for legacy readers.

## Previous evidence: compact supports survive different enclosing formulas

[Native composition on clause supports](guard-support-composition.md) makes the
selected contradictory support an explicit reusable native root. Exact
membership and the existing negative subset rule lift it to the local CNF;
variable overlap needs no independence assumption. Sparse names and an absent
premise variable are handled explicitly. A dedicated cold test reuses one core
across two enclosing formulas. This is a tested transfer mechanism, not general
pattern recognition or an efficient arbitrary-CNF partition.

Across the eight exposed edits, 34 closures use proper supports containing
2,433 literals versus 32,371 in the enclosing contexts. Five existing support
roots are reused, without distinguishing origin-prefix from within-query hits.
Solve time falls 3.61% and checked native state 5.17% versus the witness gate,
but ordinary search remains faster and no additional whole query completes.
Next within the solver, share exact local context binding across selected
certificates, the largest remaining gate phase in the profile. The final audit
separately identifies a larger publication cost: recompressing 2.10 GB for 173
new rows takes 109.15 seconds. A checked parent-plus-delta archive is therefore
the highest immediate publication target; it would not improve SAT coverage. Preserve changed-context invalidation and
native proof checks. Earlier negative/partial-residual pool failures remain
relevant before trying broader ready-core retrieval. Automatic origin discovery,
fresh inputs, wider guards and unrestricted closure remain open.

## Previous evidence: discover the support behind a closed guard interaction

[Deferring guard proof preparation](guard-witness-deferral.md) reduces checked
local consequences 92.86% while preserving 34 closures and the eager policy's
native databases. The four-arm comparison still leaves all eight exposed
queries unresolved. Solve time falls 7.01% against the eager gate but remains
7.87% above ordinary search. This improves a discovery filter's cost without
establishing broader whole-query coverage or a memory saving.

The next structural description is the union H of the actual source clauses
supporting a selected contradiction. If H is a checked subset of C and has a
native refutation, the existing negative subset rule refutes C. This does not
require H to be an independent component and gives no SAT join. Measure whether
H is small enough to avoid repeated full-context cofactor construction and to
reuse its refutation across distinct enclosing CNFs. Support extraction, exact
membership, variable rebinding (including absent guards), proof composition,
persistence and cold replay remain obligations.

The profile supports this target: native composition accounts for 0.17224 of
0.22224 cumulative seconds in the deferred gate on edit 28; selected support
transport is down to 0.02386 seconds. These nested times are not additive. No
compact support bound for arbitrary CNF follows. Automatic origin acquisition,
wider interactions, fresh unlabelled evaluation and complete efficient coverage
remain open. Resume the witness checkpoint and retain all earlier authorities.

## Previous evidence: distinguish candidate graphs from checked proof paths

[Live short-guard closure](guard-closure-live.md) reaches 25 local closures with
unit guards and 34 with binary guards, but completes no additional whole query.
Two alternating comparisons on all eight exposed edits regress 7.40% / 18.80%
in solve time against ordinary search. The binary policy checks 1,218 consequences
across 669 sites while 635 sites remain inconclusive. More recognized local
structure has not yet repaid its discovery and proof-preparation costs.

The next structural filter separates tentative recognition from checked use.
The graph of all matching short guards contains the graph of locally supported
guards. If the former is satisfiable, the latter cannot contradict. If it is
contradictory, only a pair of paths whose actual supports and unit/split proofs
pass checking may refute the original local CNF. Missing support requires bounded
reconsideration or ordinary fallback; a tentative graph supplies no source
verdict. The largest regression's profile identifies local RUP preparation as
the dominant gate cost. Test deferral before adopting more elaborate matching
or storing every local consequence. Wider guards, automatic origin discovery,
fresh evaluation and a uniformly efficient arbitrary-CNF partition remain open.

## Previous evidence: guard interactions yield checked local closures

[Composing local guard consequences](guard-interactions.md) adds an exact
interaction description. Each admitted guard consequence is RUP-checked on the
actual residual C after source restriction and coordinate transport. If Q is
their conjunction, C entails Q and has exactly the models of C together with Q.
The region satisfying Q still requires C; a satisfiable consequence graph is
not a replacement solver. Components of Q can share support variables in C.

The short-clause fragment contradicts 61 distinct local residuals. Every closure
now has a native source-level unit/split certificate; 20 need binary guards
beyond original binary clauses and unit guards. Three roots were absent after
the earlier query exhausted its shared budget. This is local coverage, with no
new whole-query completion. Among the other 587, satisfiable fragments there
are 735 candidate events using binary guards beyond existing binary paths and
direct unit hints. Counts from contradictory graphs are kept separate: path
differences there are not new logical backbones.

Next test a selective live closure gate, beginning with opposite unit guards
(40 closures), then original binary interaction (one more), then binary guards
(20 more). Local closure acquisition is promising, but all-context discovery
and persistence dominate its measured saving, and isolated-exclusion compilation
regresses. Wider guards, fresh origin recognition, cold use and full query costs
remain explicit. No efficient closure for every CNF or unrestricted polynomial
expansion bound follows. Resume the guard-interactions checkpoint.

## Previous evidence: direct local reuse leaves the interaction gap

[Conditional certificate transport](local-certificate-transport.md) replaces 148
fresh local refutations with checked saved traces. Further assignments skip
redundant steps or expose an earlier conflict, provided every surviving support
clause occurs in the actual cofactor. Fresh probe propagation visits fall 17.19%
on eight exposed edits. Solve time falls only 0.55%, complete-worker time rises
0.20%, and all inputs remain unresolved. This adds a reusable proof operation,
not broader root coverage or a default performance improvement.

The next discovery question concerns guards with several unfixed assumptions:
which interactions decompose into independently reusable local supports, which
regions overlap or complement each other, and which residual regions still
require fresh work? Inspect actual local cofactors with exact source bindings;
a full-source exclusion cannot automatically certify a selected component.
Retain the previous guard-frontier tree as negative comparison evidence.
Automatic origin recognition and fresh evaluation remain open, as does any
uniformly efficient classification of arbitrary CNF.

## Previous evidence: local exclusions need cheaper use and useful composition

[Live guard-guided probing](guard-probe-selection.md) now changes ordinary probe
selection without retaining the census event graphs. Exact tracking controls
reproduce original counters and proof files with 1.27% aggregate solve overhead.
Guided selection costs 1.84% more overall and leaves all eight exposed edits
unresolved. It selects a guard offer at 148 contexts, changing 75 variables;
those events are not additional solved instances or new tractable categories.

The largest regression's profile shows that matching is small compared with
normalization, restriction and certificate checking. Next test direct local
transport of the saved conditional support, preserving the same selection path
and checking actual component containment. This may avoid recomputing a known
local refutation, but supplies no verdict on the remaining branch. Broader
coverage still requires useful composition among surviving guarded regions,
automatic recognition and fresh evaluation. Preserve previous failed memo
experiments; do not infer efficient global closure from more local hints.

## Previous evidence: guards identify untried local refutations

[The guard-guided probe census](guard-probe-census.md) observes all eight saved
origin/edit pairs without changing search. It finds 394 distinct negative local
cofactors across 648 ordinary probe contexts. Ordinary probing does not try 260
of those polarities; 232 use a different variable. Every proposal is checked on
its actual local child. A source guard alone cannot certify a selected component
or clause subset, as a preserved counterexample demonstrates.

The observation introduces no additional whole-input coverage: all eight edits
still stop at 256 dispatches with identical native proof files. Capture adds
31.71% aggregate solve time, and posthoc checking/storage costs 3.15887 seconds.
The next step is a bounded live selector that repays exact matching, coordinate
maintenance and checking. Compare branch-order controls, preserve explicit open
regions, and then test fresh unlabelled inputs. Provisioned source banks remain
a recognition limitation; local opportunities do not give compact closure of
arbitrary SAT or imply that their individual savings will add along a new path.

## Previous evidence: larger excluded regions do not guarantee cheaper acquisition

[Shared guard-frontier selection](guard-frontier-selection.md) improves the
closed assignment mass of all eight saved banks at the same 129-node limit.
Origin 63 rises from 1.02% to 27.34%, and control 27 from 6.81% to 45.70%.
Every template is independently checked against the current target, every
remaining region is explicitly open, and the native proof boundary is unchanged.
The full bank remains saved for alternative clause-deletion outcomes.

Cold target 64 improves 27.38% in solve mean against the old plan, while target
28 regresses 4.66%. Both remain unresolved; ordinary solving is faster on both.
Erasing the new tree's supports retains almost all of the target-64 gain, so
the evidence mainly concerns branch selection. Closed assignment mass is
neither SAT-instance coverage nor a search-cost guarantee.

Only ten retained guards are subsumed and five complementary pairs remain
among the per-origin inclusion-minimal guards. Next test how the conditional
exclusions can constrain ordinary search without forcing a separate tree.
Existing checked binary trace-learning offers relevant source-binding machinery;
multi-assumption exclusions still require exact justification and proof lifting.
Preserve open cases, invalidation, all controls and fresh-evaluation obligations.

## Previous evidence: conditional reuse from unfinished origins needs better composition

[Passive source-bound capture](stopped-origin-supports.md) extracts 342 checked
conditional unit supports from the seven stopped origins and 53 from the
completed control. All survive the corresponding edit. Exact original counters,
verdicts and retained proof payloads are unchanged, and extraction uses only
the causal prefix before each edit. Rolled-back endpoints are recorded as
unretained. Every template is independently checked and persisted as a
conditional target proof; none gives an unfinished parent a verdict.

The bounded trees leave explicit open regions. They reuse 31/15 support leaves
on targets 28/64 but neither target completes. Relative to the same tree with
all leaves open, solve mean rises 6.31%/5.62% and database size 1.06%/0.20%.
Those negative controls separate conditional support use from branch selection
and publication policy. All inputs are exposed; no population result follows.

The next discovery question is how to represent and use the guarded exclusions
without expanding a poor tree. Measure subsumption and shared prefixes among
the saved assumptions, retain exact source supports, and compare bounded shared
composition or checked guard-derived clauses. The existing tree's uniform
closed-assignment mass is only 0.0254%--6.8146%; this is not instance coverage or
a cost model. Remaining open regions, automatic origin recognition, variable
transport and fresh evaluation remain obligations. Restriction/propagation
sharing may reduce the separately measured extraction cost.

## Previous evidence: unfinished origins are outside the whole-plan route

[Deferred preparation](probe-binary-lazy.md) saves 3.57% fresh solve time versus
eager binary closure while preserving exact certificates. It still costs 4.97%
more than handoff-only, and adds no completed roots. All three policies retain
40/48 exposed and 34/48 fresh coverage. The fresh unresolved set spans eight
random-three roots, four disjoint-mixture roots and two shared-mixture roots.
A fixed local recognizer's lower preparation cost is not broader tractability.

The largest fresh paired regression is edit 64. Its preceding source 63 is also
unfinished; they differ by exactly one removed and one added clause in identical
variable coordinates. The whole-plan route only extracts from completed checked
negative roots. It scans ten such candidates without a hit and cannot use 63 as
an origin. Existing exact residual reuse remains in place.

A census of all 24 fresh base/edit pairs finds seven origins unfinished when their edit is queried, each
with an unfinished target, across all three costly categories. Next inspect
which checked conditional leaves and branch contexts can be retained from such
searches. An open leaf has no authority; a stopped root is not UNSAT. Exact
source supports, edit invalidation, coordinate transport and exhaustive split
composition are required. Use 27/28 as a control: completed-origin reuse already
preserves 22/27 leaves there and still stops. No new coverage or efficient
partition follows merely from making unfinished origins eligible.

## Previous evidence: more local refutations do not ensure broader coverage

[Binary closure after unit-consistent probes](probe-binary-closure.md) finds
19 additional negative cofactors in an unchanged 353-probe exposed census.
Existing unit and implication-path certificates check every source lift. The
optional live gate compiles 80 fresh negative cofactors, but both policies
still close the same 40/48 roots in both streams. Fresh solve time rises 8.86%,
complete-worker time 5.03%, proof payload 2.72% and retained Python state 2.69%.
All paired comparisons regress. A binary SAT result remains inconclusive for
its full cofactor, and one excluded polarity does not refute its parent.

The next cost gap is unnecessary preparation of misses: fresh worst regression
38 performs 67 full-residual normalizations for six certificates. Test binary
discovery in raw post-UP coordinates before paying for canonical publication.
This has not been implemented or timed. Keep the gate experimental and preserve
the two original timing controls. Six fresh random-three roots and two
shared-mix edits remain unresolved; lower recognition cost alone would not
establish an efficient partition of their interactions or arbitrary SAT.

## Previous evidence: more preparation reuse leaves the structural frontier intact

[Consumed preparation lifetime](probe-lifetime.md) separates reference cleanup,
earlier admission and a larger original allowance. Early release saves 3.54%
fresh solve time versus 2 MiB retention, but original 4 MiB retention nearly
matches it. Cleanup alone does not improve solve mean. Native search, proof
bytes and coverage are identical in all four policies: 42/48 exposed and 40/48
fresh. A 2 MiB pending cap reaches a 4.61 MB full-visit accounting envelope;
the exact-prefix allocation trace shows no substantial memory reduction.

The fresh unresolved set has six random-three roots plus two edited mixtures.
The next discovery hypothesis is to inspect nonconflicting whole probes for
binary-core refutations using already computed unit assignments and existing
source-bound paths. Fresh case 37 already has ten native binary-subset
refutations, 135 satisfiable-subset misses and 49 whole-probe misses. This does
not establish that an additional probe can be refuted: first run a census,
charge failed recognition and retain unknowns. Include mixture edits 61 and 67;
case 61 retains 20/25 previous proof leaves but still cannot close the rest
within the budget. All recognition must use only the current CNF and its causal
history, with exact source mappings and recomposition. Further buffer changes
alone cannot establish efficient coverage of the unresolved interactions.

## Previous evidence: preparation reuse preserves coverage and reduces repeated work

[Exact probe-to-child handoff](probe-handoff.md) binds earlier inconclusive
probe preparation to the actual ordinary child. Pool reuse, recognition order,
branch choices and all certificate checks remain in place. With 2 MiB of
selected preparation payload, four paired repetitions reduce solve mean 3.58%
exposed and 2.68% fresh. A 256 KiB allowance instead adds 0.31% and 1.16%.
All models, native dispatches and proof bytes remain identical.

Coverage remains 42/48, with six fresh random-three roots unresolved. This is
cheaper preparation within the current classification, not an expanded tractable
family. The strongest immediate reuse opportunity is lifetime: consumed ancestor
offers remain held while deeper search runs and block descendant admissions.
Establish safe ownership transfer and disposal before raising capacity again.
Keep broader decomposition of the unresolved residuals as the discovery goal;
random-three still consumes 76.64% of fresh solve time.

## Previous evidence: complete-first arbitration avoids unnecessary reconstruction

[Complete-result priority](whole-pool-priority.md) retains the same source-derived
near-match rule and tries an existing complete proof or model before extracting
a partial branch plan. The two exposed 57/58-dispatch regressions become checked
zero-dispatch hits. Five fresh complete hits include a 77-dispatch reconstruction.
No family label or later answer enters discovery; every result passes the same
native authority.

Both streams retain 42/48 coverage. Fresh solve time is essentially unchanged,
but complete-worker mean falls 1.63% and native payload 3.03% relative to partial
reuse. Against affine completion alone, solve mean is still 0.98% higher. The
useful earlier partial transfer survives, while its new complete-lookup miss
adds work. Arbitration saves some repeated acquisition without closing the six
remaining fresh random-three roots. Investigate whether inconclusive probe
preparation can serve the ordinary child; first verify that it is the same
cofactor and preserve recognition priority and full certificate checks.

## Previous evidence: open proof frontiers retain useful conditional structure

[Partial whole-proof plans](whole-proof-frontiers.md) keep checked unit supports
when a prior refutation contains unsupported endpoints or exceeds extraction
limits. Every uncovered leaf remains a native SAT obligation. Automatic matching
and recomposition certify the exposed edit 70 within 223 dispatches, raising
coverage from 38/48 to 39/48 without a supplied guard or future result.

The fresh stream retains 42/48 coverage and regresses 4.04% in solve time.
On two edits, a one-dispatch completion becomes 57/58 dispatches. The next
discovery question is arbitration: recognize an available complete reusable
result before constructing a partial plan. The causal prefix checks use the
existing proof/model pools; retain their misses and the successful partial
transfer. A finite exact branch plan still leaves difficult residuals and does
not establish tractability of every SAT category.

## Previous evidence: a checked small affine space can close a whole-input gap

[Whole-input completion](whole-input-affine-completion.md) reuses the equations
already extracted at the acquisition gate. Exposed case 43 has four free bits;
all 16 candidates fail a leftover clause. The existing negative-exhaustion
authority verifies UNSAT with no native expansion, raising distinct-root
coverage from 39/48 to 40/48. Positive completion instead supplies a full-source
checked native model. This integrates an existing restricted method and adds no
proof format or unrestricted tractability claim.

The fresh fixed-seed stream triggers no bounded completion and preserves the
preceding policy's proofs and coverage. Ten distinct roots remain unresolved:
eight random-three inputs and two edited mixed inputs, all without directly
extracted affine equations. The next promising transfer is chronological:
case 69 is refuted before its edit 70 exhausts the budget. Discover which checked
branches survive the edit and test automatic partial recomposition, including
recognition and extraction costs. The expensive random-three cases remain
controls; a known nearby proof does not itself certify an edited source.

## Previous evidence: a consistent affine core is being ignored at whole-input acquisition

[Probe preparation specialization](ordered-probe-preparation.md) preserves all
lookahead certificates and saves 4.54% solve mean on fresh inputs. It adds no
coverage. The new stream also exposes a stronger opportunity: unresolved case
43 has 111 checked equations of rank 108, 112 actual variables and 61 leftover
clauses. Its complete affine space has only 16 assignments. Existing completion
and negative-exhaustion checkers already support this small free dimension;
the current top-level affine probe uses only inconsistent Gaussian rows.

Investigate that integration before further normalization work. The diagnostic
has not yet decided the coupled formula. Positive answers must satisfy the full
CNF, negative answers must pass the existing exhaustion checker, and costs on
no-equation inputs must remain visible. Eight unresolved random-three roots have
no extracted affine core. Lookahead completes 39/48 distinct fresh roots against
38/48 for the current binary policy, but is slower and stores more evidence on
this workload; no uniform speed, storage or arbitrary-SAT conclusion follows.

## Previous evidence: earlier completion need not expand distinct-root coverage

[Bounded whole-clause lookahead](whole-cnf-lookahead.md) receives only fresh CNFs.
It saves native dispatches and retained proof data, but increases solve time.
One 108-variable base query completes within the common 256-dispatch cap and
then supplies useful reuse to its edit. The baseline eventually completes the
same root on a repeat. Both arms therefore cover 47 of 48 distinct held-out
roots, despite different counts of completed query attempts.

The 84-variable edited root (held-out case 1) remains unresolved. Probe misses
repeat preparation and propagation; 499 held-out candidate attempts produce
no exclusion. The next gap is recognizing useful probes cheaply and reusing
prepared cofactors while preserving exact cached results. Price recognition on
both random and shared mixtures, retain this unresolved interaction, and freeze
another holdout before tuning. A complete classification, efficient acquisition
of every class and compact closure remain separate open obligations.

## Previous evidence: finer covers can leave the unresolved computation unchanged

[Admitting recomposed origins](refined-proof-origins.md) puts the earlier
finer-branch hypothesis into the live chronological stream. It retains more
supports but still needs 32 native dispatches and five missing leaves.
Preparation/query mean regresses 2.39%, hints grow 45.89%, and no new whole-CNF
coverage cell is added. All answers remain checked and unchanged.

Return to unlabelled whole-input discovery with fresh fixed generator seeds,
archive novelty recorded, matched budgets and explicit unresolved interactions.
Inspect the existing automatic guard recognizers before extending them. The
current counterexample shows why a finer structural description is insufficient:
it can add certificates while leaving the expensive residual unchanged. Price
remaining acquisition and recomposition, not just the fraction of intact leaves.

## Previous evidence: preparation reuse preserves coverage but does not save total time

[One-use leaf preparation](missing-leaf-handoff.md) preserves exactly the same
conditional answers, branch events and native proof payloads while removing
five normalizations. Preparation/query mean nevertheless regresses 2.29%.
These already solved inputs add no classification cell. Keep the experiment
optional; cheaper construction in one place need not lower total cost.

A causal diagnostic tests three newly recomposed origins. All preserve the
number of missing leaves; the case-19 origin gives no smaller missing residuals
for case 20. Case 15 offers a finer split that reduces one case-20 residual by
only ten literals and one variable. Price that specific subbranch opportunity
before generalizing admission. If it does not amortize, return to useful guard
and correspondence discovery on unlabelled inputs. Efficient arbitrary-CNF
acquisition and compact reusable closure remain open.

## Previous evidence: source provenance can survive proof transitions exactly

[Carried original representatives](carried-clause-origins.md) provide an exact
reuse invariant: equal residual clauses remain equal under later restrictions,
so their minimum original index suffices. A source-variable index updates only
affected live representatives, while component edges retain the global map.
Extracted supports and their assumptions remain byte-for-byte equivalent.

This lowers local cover-discovery cost but regresses on whole-stream time; it
adds no SAT coverage cell. The next gap is passing already prepared missing
leaves into native acquisition without duplicate normalization or weakened
checks. Efficient arbitrary-CNF acquisition, automatic guards and variable
correspondence remain unresolved.

## Previous evidence: preparation sharing preserves the structural classification

[Prepared partial reconstruction](prepared-partial-recomposition.md) retains
exactly the same branch decisions, supports, native proofs and learned hints.
It removes six repeated leaf preparations and one unchanged frame. The small
0.98% mean preparation/query saving varies across repeats; it does not broaden
coverage or establish a baseline speed advantage.

First-use cover discovery remains expensive on both SAT and UNSAT edits. The
next gap is carrying original-clause provenance through a checked proof rather
than repeatedly rescanning its full source. Preserve path assumptions,
source-coordinate maps, duplicate representatives and extraction limits.
Automatic guard discovery and efficient arbitrary-CNF acquisition remain open.

## Previous evidence: partial supports can be recomposed exactly

[Partial-cover reconstruction](partial-cover-recomposition.md) handles missing
support clauses by acquiring only affected leaves and keeping intact reasons.
A negative root requires every reachable branch; a positive leaf lifts and
checks a full-target model. Checked units prune only incompatible paths. Four
chronological transfers include both outcomes and use no future origin.

Dispatches fall 39 to 32, but the 3.99% preparation/query saving against complete
covers still leaves a 2.45% loss against baseline. Two later edits improve;
first extraction and reconstruction regress on two earlier targets. The next
gap is duplicate conditioned-residual and support preparation. This is a
checked transfer pattern with explicit unresolved budget stops, not efficient
coverage of arbitrary SAT. Supplied guards/maps and origin selection remain.

## Previous evidence: partial covers retain useful structure after edits

[Unit gating](unit-cover-gate.md) avoids three unnecessary cover attempts and
preserves two useful transfers, improving preparation plus query by 5.53%
against ungated learning. It still loses 6.76% against baseline, so neither
complete matching nor reduced dispatch counts establish overall efficiency.

Two prospective edits reveal a more precise pattern: one leaf loses one clause
while three of four conditional supports from an earlier origin remain intact.
The current matcher rejects the whole cover. The next task is exact partial
recomposition: reuse intact branches, acquire failed leaves and lift either a
full negative proof or a positive witness. Path conditions and unit-prefix
restrictions must remain explicit. The measured opportunities do not certify
the target by themselves or add an efficient arbitrary-CNF class.

## Previous evidence: complete conditional covers transfer, but discovery can lose

[Learned covers](learned-conditional-covers.md) expose a precise reusable pattern:
every path in a complete binary tree implies a checked conditional unit
refutation whose clauses remain in the target. Native recomposition validates
the full cofactor. This reuses three earlier outcomes across edits after the
existing negative pool misses, reducing 43 to 33 expansion dispatches.

All inputs already solved under the baseline. Preparation plus query regresses
7.74% and retained state grows; avoiding search alone is insufficient. The next
gap is to recognize a cheap full-target unit conflict before constructing a
larger learned cover, then price amortization across distinct edits. Partial
covers never decide the target, and the nearby SAT control remains positive.
Guard/map discovery and efficient whole-input classification remain open.

## Previous evidence: shared preparation exposes a cluster of expensive edits

[Shared template preparation](template-preparation.md) removes 71 repeated
constructions without changing any decision, native proof or coverage cell.
Preparation-plus-query means fall 14.35% across four paired repeats, with no
complete-worker improvement. This is a construction saving under explicit
source/guard binding; native verification and proof storage stay unchanged.

The next discovery target is now a measured cluster: five negative cofactors
from three related sources consume 56.28% of native-fallback time. Determine
whether conditional supports learned on the first source survive subsequent
clause deletions and improve on the already active negative pool. Preserve the
nearby positive cofactor, all split assumptions and chronological availability.
Useful conditional transfer is separate from recognizing or solving a whole CNF
category efficiently. The [ranked record](structural-reuse-priorities.md) binds
the concrete inputs and controls.

## Previous evidence: earlier recognition preserves an existing proof

[Checked pools before recovery](pool-priority.md) move twelve saved-answer hits
ahead of the native expansion dispatcher. All proof bytes and decisions remain
identical to compact reuse; local preparation-plus-query means improve 2.50%,
with no complete-worker gain in the two-order comparison. Recovery still costs
more overall. This is recognition scheduling, not a smaller branching proof or
a new coverage class.

The next profiled duplication is in 71 template applications: the caller already
holds the exact guarded cofactor, but materialization repeats containment,
restriction and normalization. Reuse that preparation under explicit immutable
bindings and preserve native checking. Automatic pattern/guard/map discovery,
whole-input composition and arbitrary-CNF storage bounds remain unresolved.

## Previous evidence: a missing unit reason selects one failed literal

[Conditional support recovery](conditional-support-recovery.md) supplies a
precise restricted pattern. If a checked unit-refutable strengthening differs
by one missing clause, a nonconflicting unit fixed point leaves at most one
unassigned literal of that clause. Its opposite value is forced. The remaining
cofactor can be SAT or UNSAT; both branches of that distinction are validated.
This uses the existing deletion-guard and failed-literal implication.

Discovery still has to pay. Forced recovery reduces fresh search on the exposed
hard cases but loses overall to existing compact reuse, because later queries
already hit cheaper negative-core or witness pools. The next task is to preserve
those hits before preparing a recovery path and to charge full proof assembly.
No new whole-input coverage cell or efficient partition of arbitrary CNF follows.

## Previous evidence: conditional certificates match an existing stronger baseline

[Conditional unit supports](conditional-unit-support.md) expose six reusable
unit-refutation patterns, with ancestor reasons lifted to original variable
coordinates and unnecessary assumptions removed. Their 40 conditional reuse
hits are also found by conditioning and slicing existing causal cores. Partial
matches after a core-breaking deletion do not decide the whole CNF and do not
establish additional coverage against that stronger comparator.

A provenance-free active cache cuts hint bytes by 77.84%, while keeping native
proofs and the full diagnostic archive. Fresh query expansions fall 68 to 28,
but total preparation-plus-query times regress against native-only solving on
this small supplied-guard workload. Discovery and compactness must be evaluated
separately from avoided expansions. The next useful cases are support deletions
that leave alternative UNSAT reasons and one that becomes SAT. Their bound inputs
and counters are in the [ranked gap record](structural-reuse-priorities.md).

## Previous evidence: small construction reuse exposes conditional reason structure

[Direct joint-prefix reuse](joint-prefix-reuse.md) removes two reconstructions
while retaining all proofs and checks. The main opportunity is now the surviving
mixed-width proof: five splits and nine unit nodes. Those unit nodes contain
6,495 stored literal occurrences but use 148 in their explicit local reasons,
including twelve ternary reason clauses. Six are conflict leaves and three still
require a child proof. These counts do not identify one transferable core.

Discover which conditional supports recur across edits under explicit variable
maps and checked source membership. Compare against the existing causal core bank,
retaining all split assumptions and nonterminal child obligations. Recognizing a
sound reusable pattern cheaply is separate from having a small reason trace after
solving. The [ranked record](structural-reuse-priorities.md) binds the precise
branch, prefix and three earlier IDs. No new whole-input coverage cell or uniform
arbitrary-SAT guarantee is established by this checkpoint.

## Previous evidence: an exact representation invariant saves reconstruction work

[Fused causal reconstruction](preimage-fusion.md) reuses checked canonical order
and untouched clause tuples while lifting child support to its parent. It keeps
the first representative, full child-key comparison and native verifier. Query
means improve locally, with unchanged proof bytes, storage, expansion counts and
decision coverage. Balanced repeats including setup save 6.32% on controls and
4.49% on nearby new edits; complete-worker cost barely changes.

The unresolved structural question is still how to recognize useful interacting
patterns from arbitrary inputs. The largest new deletion leaves a nine-expansion
mixed binary/ternary branch. Inspect related conditioning and path-reason
construction there before broadening consequence discovery. Exact source bindings,
renaming and full-CNF composition must remain visible. The [ranked gaps](structural-reuse-priorities.md)
bind its historical prefix and three earlier native IDs. Saving construction
work within an existing cell supplies no efficient partition of all SAT inputs.

## Previous evidence: arbitrate with an existing full-CNF certificate

[Consequence priority](consequence-priority.md) checks an ordinary cofactor before
following one late binary consequence. It recovers the observed wider-discovery
failure while retaining the useful joint case. Six new edits save 4.54% query
time versus joint conditioning and 3.34% versus one-target search; controls remain
0.80% slower than one-target. All 15 targets already closed, so no coverage cell
is added. The rule remains optional and does not identify an optimal continuation.

The remaining largest replacement takes fewer expansions but more time than
joint conditioning. Its profile points to repeated normalization and causal
support extraction around a six-expansion mixed-width branch. Discover which
conditioned clauses and proof reasons recur and can be reused exactly. The
[ranked gaps](structural-reuse-priorities.md) bind the source, historical prefix
and earlier IDs. Preserve full-source composition and unrestricted bounds as
separate obligations.

## Previous evidence: useful consequences depend on their continuation

[Joint binary consequences](joint-binary-consequences.md) share a source-bound
graph and combine two checked forced values. The exposed branch and its sign
variants fall from nine expansions to four; the original saves 24.10% query time
and 24.86% new proof payload. Wider discovery alone takes six expansions in a
posthoc single-selected ablation. This improves acquisition within an existing
coverage cell; all 15 targets already close under the baseline.

New edits use fewer expansions overall but regress 4.05% in query time and grow
native payload 8.65%. One deletion rises from four to seven expansions, and its
changed intermediate proofs also affect the next query. The next gap is deciding
when a correct binary consequence helps the full mixed-width continuation.
Investigate a cheap, source-bound assessment and a matched-state ablation before
broadening discovery further. Preserve the successful case and the harmful case;
the [ranked gaps](structural-reuse-priorities.md) bind both. General defaults and
unrestricted-SAT obligations remain unchanged.

## Previous evidence: continuation reuse is conditional on the route

[The synchronous fallback](live-fallback.md) closes the exposed restart gap:
17 -> 11 expansions with identical proof bytes. It saves work when routing
returns to native search. Six new edits finish in the probe or select a partition,
so they gain no expansion saving and regress in query time. This adds no coverage
cell and does not change the general solver default.

Return to structural discovery in the dominant partition branch. The saved
125-variable binary/ternary source still requires nine expansions. Investigate
whether several independently forced binary values can share discovery and
propagation, with every path bound to the exact source and every final decision
checked. A bounded set of consequences need not exist or suffice on arbitrary
CNFs. Automatic donors/maps and source-level recomposition remain open; the
[ranked gaps](structural-reuse-priorities.md) bind the exact next seed.

## Previous evidence: a new consequence exposes a continuation cost

[Trying one more binary target](binary-target-fallback.md) finds a checked
implication consequence missed by the first target. It preserves all decisions;
the exposed branch remains nine expansions and no whole-input coverage cell is
added. Six new edits improve from 69 to 60 expansions and by 8.29% in query time,
but controls regress. General defaults remain unchanged.

One replacement crosses the eight-expansion probe boundary: direct solving takes
11 versus 8 expansions, while probing then restarting takes 17 versus 8. The next
reuse opportunity is the unfinished acquisition continuation, alongside already
retained checked proofs. A continuation is work state, not answer authority.
Preserve exact bindings, bounded retained state and independent final checking.
The dominant 29-expansion deletion still needs better consequence selection or
structure. Automatic donor/map discovery, source composition and unrestricted
interactions remain open. See the [ranked gaps](structural-reuse-priorities.md).

## Previous evidence: shared construction exposes the remaining branch cost

[Partition preparation](partition-preparation.md) shares producer work while
retaining independent source/child checking. It preserves the exact first-false
regions, proof bytes and verdicts. New-edit query time improves, but full worker
time does not; this adds no new coverage cell.

The next saved branch has 125 variables, 57 binary clauses and 263 ternary clauses
and still needs nine expansions. Its exact pre-acquisition state is preserved
without the answer. Inspect the interaction for reusable consequences or a useful
checked decomposition, and compare current bounded recognizers before adding
another. This is a residual-level opportunity: source recomposition, automatic
donors/maps and unrestricted interactions still require their own construction
and cost bounds. See the [ranked gaps](structural-reuse-priorities.md).

## Previous evidence: reuse prepared structure without repeating recognition

The [direct cofactor handoff](cofactor-handoff.md) replaces broad memo lookup
with an exact producer-to-child connection. It saves normalization and unit scans
without changing any decision or proof byte. New-edit query time falls 2.66%,
but complete worker time does not improve and the probe policy still loses to
binary-frequency routing on those edits. This adds no tractable SAT class.

The next reusable structure is the first-false partition itself: the selected
query constructs the same six-branch structure four times. Share immutable
preparation for acquisition/composition while retaining independent record checks,
exact source/guard/ordered-clause bindings and fresh child availability checks.
This applies across the branch solvers' recognized categories, but does not make
all resulting branches cheap. Automatic donors/maps, original-source coverage and
unrestricted interaction remain open. See the [ranked gaps](structural-reuse-priorities.md).

## Previous evidence: a reuse hit must pay for its recognition

The [prepared-cofactor comparison](prepared-cofactors.md) preserves every proof
byte and decision while reducing normalizer input work by 7.34% on new edits.
Query time rises 0.75%. The memo has 101 misses for 13 hits; its added
work offsets the normalization saving. This is a checked negative result for a
reuse strategy, not a new SAT class.

Next, test a direct handoff to the selected child and reuse of source-bound unit
propagation evidence. Preserve discovery priority, negative-cache lookup and
source-model checking. All 15 targets already close under the comparison policies;
a narrower preparation mechanism would improve acquisition only. Automatic
whole-source coverage and uniformly cheap unrestricted expansion remain open.

## Previous evidence: polarity-complete probing still needs cost-aware admission

[Checking both cofactors](bipolar-routing.md) recognizes the missed deduction
on the saved residual and both tested sign variants. Each takes four ordinary
expansions instead of 30 under binary-frequency routing. The native unit and
split checkers validate either polarity; no new trusted proof rule is needed.

The added recognition also increases query time and retained proof size on
nearby edits. These are routing and acquisition results: all comparison targets
already close under the original policy. They add no whole-source coverage cell
or efficient partition of arbitrary SAT. The next gap is pricing the probes and
the surviving search together, with source-bound reuse of completed evidence
and explicit accounting for inconclusive propagation. The profiles and exact
pre-query publications are retained in the [ranked gaps](structural-reuse-priorities.md).

## Previous evidence: a routing regression survives an insufficient guard

The [matched-state study](binary-routing.md) confirms that target policy alone
reproduces the ten-versus-33 expansion difference on the exposed residual.
Checking the ordinary split's false cofactor before selecting another binary
consequence saves only one expansion there and increases aggregate control and
new-edit query time. The unsuccessful rule and all proofs remain preserved.

The next exact counterexample has a unit-refutable **true** cofactor, which the
false-only gate misses. Test polarity selection and signed variants from the
saved pre-target state. This is a concrete discovery restriction, not a new
tractable SAT class. Coverage still depends on supplied donors/maps and residual
to source composition. See the [ranked gaps](structural-reuse-priorities.md).

## Previous evidence: a forced consequence can expose a cheaper continuation

The [bounded target-ranking comparison](ranked-binary-targets.md) finds two binary
consequences missed by the previous candidate selection. The saved branch falls
from 61 to nine expansions, and six new local edits fall from 107 to 51. All
16 targets already finish under the baseline, so this improves acquisition rather
than decision coverage. Existing native path checking and compilation suffice.

The main counterexample is a replacement branch that rises from ten to 33
expansions. Its earlier reused proof is still present, so the next comparison
must isolate routing from an identical pre-branch state. A useful consequence
need not induce the cheapest cofactor. Automatic donor/map retrieval, source
composition and arbitrary wide-clause interaction remain open. The [ranked
cost record](structural-reuse-priorities.md) identifies the saved next target.

## Previous evidence: cheap probes and an expensive residual branch

The [probe/partition experiment](probed-support-partition.md) widens the supplied
support gap to six clauses and retains checked proof prefixes from a short native
probe. It avoids preparing partitions for cheap queries. Query totals improve on
both the exposed boundary and six new edits, but all targets already close under
the baseline. This adds a tested strategy, not a new tractable class.

A fresh deletion remains informative: the combined policy spends 86 expansions
where native solving spends 65, with 61 in one branch. Its exact pre-branch state
is saved without the later answer. The next recognition target is the binary
and shared-variable structure inside this branch. Donor selection and original
source-query integration remain open; a residual conclusion cannot discharge
unrepresented source branches or assumptions. See the [ranked costs](structural-reuse-priorities.md).

## Previous evidence: conditioning can expose useful binary structure

The [transported-support pilot](transported-support-partition.md) checks a
first-false cover when two to five clauses of a transported UNSAT support are
absent. Case 31 benefits despite two nonterminal branches: reverse order reduces
expansions from 69 to 17; its combined edit stream falls from 143 to 92 through
the addition. Deletion exceeds the five-clause cap and regresses by one expansion.
Both historical nonterminal branches use existing binary-backbone reasoning. The old screen
rejects this case while accepting two already cheap cases that regress.

This is a supplied-candidate residual experiment with exact historical prefixes,
not automatic classification of whole CNFs. All nine targets already finish in
the baseline; no new coverage cell or tractability theorem is claimed. Next,
measure bounded recognition of the structure exposed by conditioning, including
archive hits and total branch costs. Preserve the explicit fallback, all-branch
UNSAT obligation, SAT witness lifting, and source/residual distinction. See the
[ranked priorities](structural-reuse-priorities.md) for storage and replay regressions.

## What a valid partition must mean

The universe is all valid finite CNF encodings, including satisfiable and
unsatisfiable formulas. Invalid encodings are reported separately. Keep two
objects distinct: classification of whole formulas and decomposition of the
assignments/constraints of one formula. Splitting clauses into easy families
does not make their conjunction easy; shared-variable compatibility must remain
in the representation and cost account.

For whole-input classification, retain a versioned vector of deterministic
recognition outcomes rather than hiding overlapping patterns behind the first
successful recognizer. With outcomes in {recognized, excluded, unresolved},
the sets of inputs producing each outcome vector form disjoint cells covering
the universe. Empty cells can be omitted. "Excluded" requires a complete test
or a checked exclusion argument for the stated property; a budget stop or a
failed sufficient recognizer is "unresolved". Recognition-policy version,
deterministic work budget and any fixed seed or archive snapshot belong to the
cell definition. Wall-clock timing measures cost, not reproducible membership.
Cells describe recognition outcomes,
not necessarily the formula's full semantic class membership.

This supplies a bookkeeping partition immediately, but is not the research
achievement. The objective is to explain and progressively split its unresolved
cells using useful structural invariants and checked transformations. Reporting
only "known family versus everything else" does not meet the next milestone.
Overlapping class certificates remain available for alternative solver choices;
a routing priority must not erase them. Recognizers must terminate with an
explicit outcome, including when their search budget expires.

For decomposition within one formula, record exact source-linked residuals:

- Conditioning on x=false and x=true partitions assignments and combines by OR.
  UNSAT needs both branches unless another checked refutation already applies.
- Components on disjoint remaining variables combine by AND. Shared variables
  require an exact interface relation or conditioning before independent solving.
- A recognized residual can retain a family certificate and reuse operation.
  Unresolved residuals remain explicit and use the complete checked fallback.

These rules give semantic coverage, with no promise of a small decomposition.
The supplied strong-backdoor, scattered-class and component-depth literature in
[the existing analysis](arbitrary-sat-expansion.md) is the starting point. Read
primary sources before extending their results; retain their hypotheses.

## First milestone: an audited pattern inventory

**Implemented checkpoint:** the [664-input study](../experiments/results/cnf-pattern-inventory/README.md)
now records seven overlapping pattern outcomes, source bindings, independently
checked component partitions and bounded conditioning alternatives. It recognizes
the full direct encoding of one parity equation within a width cap. Two levels
explain 102/152 non-exhaustive inputs; 50 remain unresolved. Analysis adds time
and space and is not enabled as a solver optimization. The 24 observed root cells
are not a complete enumeration of all possible signatures. The next experiment
refines connected unresolved cells by exact clause support/sign patterns.

**Follow-up implemented:** [explicit affine extraction](../experiments/results/cnf-affine-patterns/README.md)
groups complete parity halves by support, retains every leftover clause, and
checks triangular GF(2) row operations. It recognizes direct overlapping affine
systems and inconsistent affine subsystems with couplings. New outcomes have
versioned identities; the previous inventory and archives remain valid. At depth
two, original non-tiny closure rises from 102/152 to 116/152. All eight seeded
gains come from unit/binary contradictions exposed by conditioning. Pure growing
affine cases close, but adding one binary coupling clause keeps four growing
controls unresolved. Their two-variable interfaces are the next target for
exact projection and composition, with checked witness lifting. General hidden
affine recognition and efficient arbitrary-CNF decomposition remain open.

**Exact projection implemented:** the [775-input study](../experiments/results/cnf-affine-projection/README.md)
eliminates only affine variables absent from leftovers, checks the resulting
boundary relation, and lifts reduced models. Direct boundary CNF encoding is
budgeted before enumeration; a miss preserves the original planner. All six
growing coupled controls now close without conditioning, but the original 36
open sources remain open at depth two. The matching/parity remainder still mixes
an easy matching component with one bridge clause. Its positive-only bridge
variable identifies the next discovery target: checked leftover simplification
and interface-aware conditioning, tested against constrained and random cases.
Lean now proves composition with an arbitrary leftover predicate invariant on
eliminated variables; the Python pipeline remains outside that refinement.

**Checked simplification implemented:** the [841-source study](../experiments/results/cnf-simplification/README.md)
reuses unit propagation and checks whole-residual pure elimination, exact child
bindings and model lifts. The matching/parity remainder now exposes matching
without conditioning. Combined depth-two coverage rises from 217/329 to 290/329
beyond the exhaustive tiny sources, closing all 36 old misses. Units alone reach
289/329 and are faster; most gains are standard propagation, not new families.
Harder controls retain 38 of 48 new random 3-CNFs unresolved, plus one renamed
wide-boundary case. These are the next discovery targets. The random group costs
3.26 of 4.62 seconds of combined discovery. Profile its failed alternatives and
test structure-aware conditioning under matched work budgets before adding more
families or depth. Preserve the unit-only comparator and all regressions.

**Conditioning investigation completed:** the [949-source comparison](../experiments/results/cnf-conditioning/README.md)
tests a frozen MOMS-inspired ordering at the same depth and candidate cap. It
improves unit-only coverage from 322/437 to 330/437, with two gains on 72 fresh
formulae. On gains with an OR root, the winning root variable was already tried
by the old policy; subsequent short-clause choices expose the new closure.
The policy creates more distinct intermediate residuals despite trying fewer
candidates, increasing time and storage. Combined unit/pure processing retains
five closures it misses. All new 20/32-variable 3-CNFs remain unresolved under
every measured policy. The next experiment is a checked conditioning-plus-unit
edge that avoids duplicated intermediate acquisition while retaining source
dependencies, failed alternatives and cold verification. This supports further
discovery; it does not resolve the remaining interaction or depth obligation.

**Checked edge fusion implemented:** the [same 949-source corpus](../experiments/results/cnf-fused-conditioning/README.md)
now contracts conditioning followed by simplification into one source-bound edge.
All choices, terminal/component behavior and coverage results are unchanged;
full comparison checks all 3,999 archived OR plans across three policy pairs.
Shortest-clause SQLite falls from 96.911 to 65.573 MB and total time from 21.170
to 17.638 s. No new closure follows. The remaining payload is dominated by
unresolved CNFs and OR alternatives. Next test bounded unit-conflict probing on
binary-rich conditioned residuals, deriving forced values only from checked
refutations of the opposite assumption. Keep probe work, failed probes and
unresolved cases explicit; a fixed discovery budget need not cover arbitrary SAT.

**Checked failed literals implemented:** the [1,025-input study](../experiments/results/cnf-failed-literal/README.md)
preserves the 949 old sources and adds 64 fresh random formulas plus 12 controls.
The optional four-variable probe policy raises non-tiny closure 358/513 ->
484/513, and fresh random closure 19/64 -> 51/64. SAT and UNSAT gains are both
present. Reasons independently justify each forced value; inconclusive probes
are retained, and units/components/recognized families keep their priority.
Total time and storage fall, but 29 inputs remain open and some become slower.
Full binary-variable probing on these misses closes only two more at higher
cost. Existing inconclusive traces already contain common consequences under
both assumptions in 245 archived nodes (179 unresolved). Using these consequences
is the next exact-discovery experiment; it has not yet added root coverage.
Keep arbitrary split depth separate from per-residual probes and forced chains.

**Checked common consequences implemented:** the [1,101-input comparison](../experiments/results/cnf-common-consequence/README.md)
applies the necessary assignments from the first complete probe pair with a
nonempty unit intersection, after the unchanged failed-literal phase. It proves
and checks exact reduction and lifting, with all attempts retained. One old case
gains closure (536/589 -> 537/589); the 64 fresh random cases have no gain.
Time, storage and cold replay all increase, so the policy remains optional.
Smaller selected residuals trigger more subsequent probing. Next test checked
signed-equivalence substitution from the saved paired traces on selected
unresolved nodes: 16 selected nodes affect 16 of the 52 missed source paths.
Complete recognition, full-CNF substitution, transport and matched costs remain
implementation obligations; these opportunities are not achieved new coverage.

**Checked signed substitution implemented:** the
[1,137-source study](../experiments/results/cnf-probe-equivalence/README.md)
substitutes a signed block certified by the first eligible opposite probe pair
through the full CNF. Exact child binding and model lifting preserve shared-variable
interactions; old recognition priorities and archives remain valid. Seven old
sources gain closure (567/625 -> 574/625 non-tiny), but 24 fresh random formulas
show no gain. The targeted pilot slightly reduces time/storage; the full run
increases both, so the policy remains optional. The 51 remaining source misses
contain 77 selected unresolved nodes. Their saved reasons imply 552 absent binary
clauses, of which 333 are already reachable through binary paths. The remaining
219 node/clause pairs affect 37 missed sources. Next test bounded checked local
learning on these paths, preserving the implication dependencies and charging
extra clause/propagation/archive work. No-path evidence is not semantic
nonredundancy, and no added closure or total-cost benefit is yet established.

**Bounded implication learning implemented:** the
[1,173-source study](../experiments/results/cnf-probe-learning/README.md)
checks each learned binary clause on the original source, then permits one
bounded continuation pass. A child requires strict support reduction; unsuccessful
learning stays recorded without clause-only recursion. Non-tiny closure rises
604/661 -> 607/661, including one fresh 48-variable source, with higher runtime,
space and cold cost. Counterfactual continuation choices without additions still
reduce the selected nodes on both old gains, while the fresh gain's node needs
the additional propagation in this pass. Do not conflate changed ranking with
stronger inference. The next supporting target is reuse of checked closures:
10,018 continuation certificates are identical to earlier ones. Test the added
clauses under the old closure before recomputing it, with exact dependencies and
shared proof checking. This could support further investigation of the 48 selected
leaves where learning remains inconclusive; no new benefit is yet measured.
The policy remains optional and all 54 remaining source misses are explicit.

## Checked closure reuse and the next selection gap (9 November 2026)

The [closure-reuse study](../experiments/results/cnf-probe-closure-compact/README.md)
implements the preceding supporting target. After checking all original probe
reasons and the learned batch, test additions under the same saved assumption
and unit closure. Reuse its proof only when every added clause is satisfied or
has at least two unassigned literals; otherwise perform full propagation.
Restriction preserves the original clause prefix and reason indices. Fresh
assumptions, edits and active additions cannot silently inherit the closure.
The old trace remains a valid derivation under extension, but a fixed point is
not a SAT answer. Lean proves the derivation and exact added-clause criterion;
Python separately checks references, source bindings, transport and model fibers.

The 1,209-input study preserves all 13,066 semantic nodes and every source plan,
with 634/697 non-tiny and 15/24 fresh random closures. Of 17,548 continuations,
14,705 reuse checked closures; 672 active repeated assumptions and 2,171 fresh
assumptions remain full probes. The compact sample gives modest total savings
(time 62.759 -> 61.687 s, SQLite 197.104 -> 196.096 MB, cold replay 26.785 ->
25.094 s). The failed verbose identity instead grows storage to 200.323 MB and
is preserved. Single-sample timings and checkpoint overlap are disclosed; the
ordinary solver is unchanged and no new family coverage is claimed.

Sixty-three source misses remain. Their selected remainder has 94 distinct
unresolved leaves: sixty learning-clear and 34 clear. Twenty batches reach cap
four; candidate enumeration up to sixteen exposes 61 further eligible clauses
on sixteen leaves across thirteen missed source paths. Thirty-eight existing
batches draw all clauses from a single assumption. The
[frontier](../experiments/results/cnf-probe-closure-compact/learning-frontier.json)
retains each candidate and its checked source reason, including no-opportunity
leaves. It does not execute a new batch or establish extra closure.

**Next experiment:** preserve the four-clause and probe caps, and compare batch
selection by activation of saved closures and diversity of assumptions with the
current first-four order. Check exact entailment/composition, charge candidate
recognition and ranking, retain all failures, and include a fixed-variable-choice
control. This returns the priority to splitting unresolved discovery cells;
active-continuation resumption is a smaller supporting optimization. General
compact coverage and polynomial arbitrary-SAT acquisition remain unproved.

## Bounded clause selection: one gain and one loss (9 November 2026)

The [selection experiment](../experiments/results/cnf-learning-selection/README.md)
implements the preceding target. It selects at most four clauses from sixteen
eligible original-source implications, preferring activation of uncovered saved
closures, a new origin assumption, total activation and original candidate order.
The checker first validates the source proofs, then reconstructs the exact
selection and checks the continuation, strict support reduction, child and lift.
Earlier family recognition/decomposition priorities remain unchanged. Any subset
of originally entailed clauses preserves all source models; Lean now records
that corollary. Neither its correctness nor a high score guarantees useful discovery.

The thirteen-source pilot gains one previous miss. The full comparison retains
all 1,209 previous inputs and adds 24 random 3-CNFs at 20/32/48 variables plus
twelve growing, signed and edited controls. It gains **1024** (SAT guarded input)
but loses **956** (SAT random 20-variable input): **662/733** non-tiny closures and
**16/24** fresh random closures under either policy. All twelve new controls
remain closed. The independent solver checks every original source and keeps
12,516 residuals per mode; a structural miss is not an incorrect SAT answer.
Seventy-one sources and 103 distinct selected leaves remain unresolved.

Total time rises **71.417 -> 73.194 s**, SQLite **227.385 -> 227.832 MB**, cold
replay **29.815 -> 30.359 s** and targeted Python peak **20.022 -> 20.121 MB**.
The peak excludes native memory/RSS and full-corpus peak. These are single
sequential samples without concurrent tests, builds or commits. Selected
unresolved literals fall 17,687 -> 17,327 while acquired nodes and logical probes
rise. Preserve this failed aggregate improvement; do not enable it by default.

Four independently checked local controls at each of 606 changed parents cross
old/new batches with old/new continuation choices. They distinguish a changed
clause set from changed choices but do not recompute whole-source coverage.
The [explicit path fixtures](../experiments/results/cnf-learning-selection/selection-paths.json)
show that source 1024 gains a forced reduction under identical choices and equal
scalar activation counts. At source 956 both batches activate zero saved
closures, and all four controls still force a variable. Old choices first
refute `14=true`; new choices first refute `16=false`, under either batch.
The actual new source plan then stays open. A local `forced` label, activation
count and origin diversity fail to capture this relevant structural difference.
Source 1189 has a locally improved common reduction but still does not close.

**Next experiment:** apply the selected batch while freezing continuation
variable choices/order to those computed from the old first-four batch. Charge
that baseline batch/ranking work; retain the clause/probe caps. Test 956, 1024
and 1189, then all old and fresh inputs. This policy is not yet implemented or
measured, and fixed choices do not guarantee old coverage. Track interacting
learned clauses, the first conflict and the child structure to refine discovery
features. Keep the existing pool-filter incompleteness explicit: it can use
edges from candidates later omitted, although every retained clause is sound.

All **353 Python tests** pass, including exhaustive small model fibers, signed
mixtures/edits, independent full replay, forged selections, corrupt reasons,
disabled mode and cold coexistence. All three full, three pilot and four preceding
archives replay byte-identically; warm reuse inserts nothing. Lean's build/axiom
audit passes at **4,122 declarations / 1,965 theorem declarations**. No Python
refinement, efficient complete classification or unrestricted SAT bound follows.

## Fixed choices reveal a residual-representation gap (9 November 2026)

The [fixed-order comparison](../experiments/results/cnf-learning-fixed-order/README.md)
executes the preceding controlled policy. At each exact parent, it reconstructs
the old first-four batch and variable ranking, then propagates the selected batch
under those choices. The checker recomputes the ranking after validating original
proofs. Earlier recognition/decomposition, exact reductions, strict support
decrease, model lifting and all local caps remain unchanged. The rule stays
optional and has a separate persistent identity.

The three-source pilot and full comparison both keep the previous gain 1024 and
loss 956; 1189 remains open. On all 1,245 old inputs plus 24 fresh random 3-CNFs and
twelve growing/signed/edited controls, non-tiny closure is **692/769** and fresh
closure **18/24** under all three policies. Fixed order changes no source closure
relative to selection. **77 sources** remain unresolved; the unchanged decision
solver checks every original source and retains **13,641 residuals** per mode.
All twelve new controls close. This is an exact but incomplete discovery layer.

Total time is **77.916 / 82.421 / 80.720 s** for baseline/selection/fixed, with
SQLite **252.244 / 252.498 / 252.391 MB** and cold replay **33.506 / 33.585 /
34.309 s**. Fixed order is 3.60% slower than baseline; the lower sample time than
selection is not a general speed claim. Selected unresolved literals fall
18,362 -> 17,971 while nodes and probes rise. The current frontier preserves
111 distinct unresolved leaves, including recognition outcomes, full probe
traces and unused implications. All timing samples are sequential and exclude
concurrent tests, builds and commits; targeted Python peak excludes native/RSS
and full-corpus allocations.

The [saved parent controls](../experiments/results/cnf-learning-fixed-order/mechanisms.json)
identify the missing structure. At source 956's 18-variable parent, baseline and
fixed order both force only `14=false`, leaving the **same 54-clause original
restriction**. Their learned views then retain three versus four extra clauses.
The baseline 17-variable/57-clause child closes; the fixed 17-variable/58-clause
child stays open with eighteen unresolved literals. Both batches are entailed
by the original source, so their restrictions have identical model relations.
Fixing immediate choices has not made recognition or descendant search invariant
to redundant representation. On 1024, the selected clauses still close the
27-variable child under the same forced `3=true` assignment.

**Next experiment:** represent the restricted original core separately from
checked propagation hints. Compare core-based identity/recognition with current
learned views on 956/1024/1189, the saved frontier and full old/fresh inputs. Keep
hint/policy context on discovery plans, even if a semantic core can share stored
decisions or certificates. Charge reconstruction, implication checks, transport,
lookup, serialization and cold replay. Changed source clauses, assignments or
dependencies invalidate stale hints. Retain failures and useful hints rather
than assuming all redundancy should be deleted. The proposed change is not yet
implemented or a measured gain. It uses explicit certified entailment and a shared
original source, not unrestricted semantic canonicalization.

All **358 Python tests** pass, including exhaustive small fibers, independent
full trace checks, changed-order fixtures, adversarial edits, invalid orders,
corrupt reasons and cold coexistence. Four full, four pilot and three preceding
archives replay byte-identically; both reports' 43 fingerprints match. The
unchanged Lean build/axiom audit passes at **4,122 declarations / 1,965 theorem
declarations**. Complete efficient classification, compact arbitrary-CNF coverage
and uniform acquisition bounds remain open.

## Parent-scoped hints recover the lost core (9 November 2026)

The [core comparison](../experiments/results/cnf-learning-core/README.md) implements
a deliberately scoped version of the previous proposal. The parent checks and
uses its learned hints, then restricts/substitutes only its original clauses into
the child. Terminal conflicts remain false. Descendants rediscover their own
hints; this is not yet inherited hint transport. Identical normalized cores at
the same policy/depth can therefore share plans without hidden context. Earlier
recognition overlaps, priorities, exact recomposition and unresolved cases remain.

The full 1,317-input study closes **719/805** non-tiny sources, versus **718/805**
for baseline and fixed order. It recovers 956 relative to fixed order and retains
1024, with no lost closures against either. All close **14/24** fresh random
inputs; **86 core sources** remain structurally unresolved. The independent
solver checks every original decision and retains 15,069 residuals per mode.
The saved 956 parent has the same forced `14=false` assignment and 54-clause
original core under both checked batches; that core closes while the fixed-order
58-clause augmented child stays open. The common-core test reuses the exact child.

This discovery gain has a cost. Baseline/fixed/core totals are **94.870 / 97.402 /
97.835 s**, SQLite **284.111 / 284.299 / 284.094 MB**, cold replay **40.281 / 41.160 /
40.384 s**, and six-case traced Python peaks **20.022 / 20.127 / 20.265 MB**.
These are single sequential samples; peak excludes native memory/RSS and full
corpus. The selected pilot's favorable time/memory results do not carry over.
The implementation still constructs the checked augmented target before its core.
This adds expected O(L+q+v) time and O(L+v) space; parent proofs remain stored.

The archive has 449 successful learned edges, 385 with changed normalized child
syntax, but **no two learned parents share a child core**. Its measured gain is
therefore a discovery effect, not large observed within-run core compression.
The frontier retains 124 distinct unresolved leaves (86 learning-clear, 38 clear).
Fresh 48-variable source 1297 is the largest unresolved discovery case at 1.47150 s;
its profile again identifies restriction, unit checking and propagation. Only
one successful learned parent appears there, limiting the reach of hint transport.

The next experiment transports checked implication evidence separately from core
recognition. Diagnostics find **907** eligible clause occurrences absent from the
immediate child core; **319** are learned again in that child's batch across
**165 edges**. Bind each transported hint to its source proof, exact reduction,
variable map and propagation context. Test those edges, 956/1024/1189, the saved
frontier and all old/fresh inputs, charging recognition, checking, storage and
cold replay. Repeated occurrences do not establish unique implications, saved
seconds or additional closure. Useful hints may expose structure, while context
changes can still alter bounded search. Supporting work should reuse checked
propagation state on the remaining dominant scans.

All **366 Python tests** pass, including exhaustive small fibers, independently
expanded reference checks, signed/adversarial edits, preserved terminal conflicts,
wrong-child rejection and cold coexistence. Two new Lean semantic restriction
lemmas pass the full build/audit at **4,125 declarations / 1,967 theorem
declarations**; Python and resource refinement remain open. Four full, four pilot
and four preceding archives replay byte-identically, warm reuse inserts nothing,
and both reports' 47 fingerprints match. There is still no uniformly efficient
construction of all arbitrary-CNF classes or compact global closure.

## Portable evidence isolates a ranking miss (9 November 2026)

The [hint-transport study](../experiments/results/cnf-hint-transport/README.md)
translates parent implication prefixes into independently checked unit-refutation
proofs against the exact normalized child. All **1,005 eligible occurrences**
across 494 learned-parent edges succeed without fresh proof search. The 449 prior
parents are extended by 45 distinct parents from 36 fresh sources. There are 984
distinct core/clause records. Source proof, assignment/substitution and variable
mapping are checked during preparation; portable replay needs only the exact core.
These are established proof-checking ideas applied to this representation gap,
not a new SAT class or a universal transport-completeness theorem.

An explicit context-keyed local plan recognizes the core, preserves earlier
overlaps/priorities, then optionally tries one bounded pass with transported
hints and core-ranked variables. An inconclusive pass falls back to the original
planner; ordinary descendants receive no implicit inherited context. The complete
ordered hint set is part of plan identity. Checked reductions and model lifts
preserve the exact child relation, but this extra pass is additional work.

Local closure is **223 -> 224 / 494**, with no losses. The one gain is local case
**97**, a 25-variable, 81-clause depth-zero core in an **unselected alternative of
source 977**. No saved selected source path includes it. In a controlled crossing,
both transported and child-rediscovered batches close with choices `(4,5,7,19)`;
both remain open with baseline-continuation choices `(4,5,7,11)`. Both successful
controls refute `19=true` and force `19=false,13=false`. Thus the observed cause
is ranking, not stronger transported clauses. Original-source coverage remains
the preceding study's **719/805**; this local result must not increment that count.

Runtime rises **14.41354 -> 16.82765 s**, plus **0.95129 s** preparation, SQLite
**55.120 -> 63.885 MB**, cold replay **4.70738 -> 7.72522 s**, and six-core Python
peak **7.372 -> 7.431 MB**. Ordinary nodes shrink but hint/context state outweighs
that saving. All **374 Python tests**, the Lean audit (**4,126 / 1,968 declarations /
theorems**) and four new byte-identical cold replays pass, with 51 matching
fingerprints. These local synthetic controls do not show a global speedup.

**Next:** use core-ranked continuation choices with the existing learned batch
and number of passes, beginning with 97/977 and 956/1024/1189 before full source
workloads. Keep all prior policies and any losses. Integrate portable hints into
an existing continuation only as a separate experiment. Original probe closures
show 1,456 inactive versus 102 active hint deltas across 196 cores; their reuse
requires proof validation and delta checks, and is not yet a measured saving.
Efficient arbitrary-CNF discovery, total closure size and global resource bounds
remain open.

## Core-order trial: reduced work, lost coverage (9 November 2026)

The [matched continuation-order study](../experiments/results/cnf-core-order/README.md)
keeps the selected learned batch, core child, priorities and caps. Choices come
from a complete original trace only after independent validation. Extraction is
O(p), avoiding a second learned view solely for ranking; earlier acquisition and
proof checking remain charged. No additional pass or inherited hint context is
introduced, and distinct policy identity preserves prior plans.

On 1,389 input queries (512 exhaustive tiny, 877 non-tiny), closure falls
**776 -> 775 / 877**, with no gains and a loss on source **956**. Both close
30/36 prior hint-study queries and 27/36 new queries. The local case 97 closes,
but source 977 remains open. Whole-source decisions all agree with the independent
solver. Operation time falls **120.81853 -> 116.67493 s**, discovery **88.69202 ->
85.68326 s**, SQLite **347.566 -> 346.976 MB**, cold replay **50.51029 -> 47.82982 s**,
and six-case Python peak **20.265 -> 19.623 MB**. The 1.13 s solver-time variation,
limited memory sample and single sequential run prevent a general speed claim.
This optional policy does not dominate the existing one.

At the saved 18-variable, 62-clause parent of 956, the selected batch is unchanged.
The old choices `(17,9,14,16)` refute `14=true`. The core choices `(9,17,18,2)`
are all inactive under the batch and stay clear. This separates useful old-trace
reuse from discovery of a newly informative variable. The resulting source has
one unresolved leaf with sixteen literals. The saved full paths retain this
ranking failure separately from the earlier redundant-child representation loss.

Among shared CNF/depth states, **239** learned reductions become clear, and
**16** clear states gain a reduction. In 189 of the losses, no original pair is
active. In all 255 gained/lost local states, active core variables plus novel
old-ranking variables have union size at most four; seven other changed states
already require five. This suggests a bounded continuation using these two
kinds of evidence, with original certificates retained and delta checks charged.
Inactive unchanged pairs cannot acquire a new outcome in the present forced/
common/equivalence procedure. This is not an executed combined policy, proof of
source-level recovery, or universal bound on the necessary candidate set.

The next run should test that combined selection on the saved controls, then
full old/fresh queries; preserve first-conflict and descendant regressions. The
frontier has **102 sources / 142 distinct leaves**, 99 learning-clear and 43 clear.
Source 1194 remains a useful cost control at 1.45407 s discovery; restriction,
unit checking and propagation dominate its separate profile. Sharing the already
checked sixteen-clause candidate pool can separately preserve old choices while
avoiding reconstruction, but cannot by itself expand structural coverage.

All **380 tests**, the unchanged Lean audit (**4,126 / 1,968 declarations/theorems**),
three full, three pilot and four previous cold archive checks pass. Fifty report
fingerprints and analyzer/report hashes match. The new choice policy's Python
implementation and lifetime resource bounds are not formally refined. No new
tractable category covering every CNF has been established.

## Activity-guided continuation and a signed-core gap (9 November 2026)

The [new policy](../experiments/results/cnf-activity/README.md) keeps old
continuation candidates unless both original closures remain inactive under the
checked selected batch. It fills freed positions with active core variables,
truncating only additions. All original proofs and earlier priorities remain.
A fixed source/batch cannot lose an old local reduction: omitted unchanged pairs
cannot supply a new outcome; all informative old candidates fit the cap and remain
ordered. An additional higher-priority reduction still gives local progress.
This argument does not give monotone whole-source coverage or formally refine
Python's implementation.

The full 1,425-query run preserves **806/913 non-tiny closures** with no gains or
losses. Source 956 is recovered relative to core-only ranking. Source 977 now
selects the old local case-97 core; its open part falls 138 -> 22 literals and two
leaves -> one. It remains unresolved. All 421 old learned reductions among 3,001
saved states survive; sixteen clear states gain one. All 255 prior gained/lost
local controls now reduce. The seven five-candidate controls truncate additions
while retaining every informative old choice.

Logical continuation attempts fall **31,741 -> 7,184**, but active/new propagation
increases **5,334 -> 5,569**. Single full-run time falls **161.35645 -> 134.22746 s**,
with substantial unchanged-solver timing variation. Balanced repeated eight-query
trials instead average **3.85140 -> 3.88671 s**. No runtime speedup is established;
the policy remains optional. Cold replay also grows, despite slightly lower stored
bytes and traced memory. All costs, unchanged/failed paths and trials are retained.

The next frontier is more informative than another ranking variation. It contains
107 sources and 147 distinct leaves: 61 inconclusive continuations, 39 empty ones,
46 clear passes without a learned batch and one without binary-ranked candidates.
An offline signed-subsumption diagnostic changes 105 leaves, removes 217 clauses /
666 literals, and exposes **seven 2-CNF cores**. Each removed clause has a retained
signed subset; exact source indices, complete coverage, normalized cores and
variable maps are saved. Original and reduced formulas have the same models on
the original variable universe, with disappearing variables unconstrained.

These witnesses could complete the current selected plans of **977, 1044, 1053
and 1365**, while 907, 1179 and 1363 retain another open leaf. This is a conditional
integration target, not four new measured source closures. The existing decision
solver's positive-clause subsumption does not provide this general signed step
in the pattern inventory. Next implement exact family exposure with source-bound
witnesses, checked lifting/recomposition and persistence, retaining earlier family
recognition. Charge discovery over all relevant states and cold replay; the
672,003 subset comparisons on the selected frontier are not full-workload cost.
Test signed/reordered/edited inputs and invalid retained-clause dependencies.

All **388 tests**, the unchanged Lean audit (**4,126 / 1,968 declarations/theorems**),
three full, three pilot and three previous cold checks pass. Both reports have 53
matching fingerprints, and diagnostic/timing hashes are retained. The existing
UP, model-lifting and semantic arguments remain distinct from an unproved global
acquisition, closure-size or unrestricted-SAT efficiency guarantee.

## Signed subset witnesses expose four sources (9 November 2026)

The [integrated terminal policy](../experiments/results/cnf-signed-subsumption/README.md)
now closes **977, 1044, 1053 and 1365**. No closure is lost. Across 1,461 inputs,
coverage rises **833 -> 837 / 949 non-tiny**; the old subset rises 806 -> 810 / 913.
Every removed clause has a retained signed subset. Exact source indices, core
normalization and model lifts are independently checked. Values on disappearing
variables are arbitrary, as established by three new Lean semantic lemmas.
Earlier discovery priorities remain; failed searches stay archived. Terminal-only
exposure preserves baseline boolean closure under unchanged earlier rules and
exact transports, without a formal Python refinement or resource guarantee.

The cost regression is retained: full single-sample total time **145.71977 ->
156.17943 s**, discovery **105.46141 -> 117.30413 s**, SQLite **404.410 -> 408.302 MB**
and cold replay **61.80056 -> 66.82085 s**. Twelve-query ABBA BAAB trials average
7.28617 -> 6.98024 seconds, but include all four gained sources; no general speedup
follows. New-query closure remains 27/36. The policy stays optional.

There are 3,753 terminal searches, 31 exposures and 3,722 unexposed cores. Each
of discovery/checking performs 33,367,619 subset comparisons. **81.17%** compare
equal-width distinct normalized clauses, which cannot contain one another.
Length filtering is the immediate cost target; no filtered implementation is
measured here. Saved search/evidence fields occupy 3.706 MB. Smaller node count
alone does not mean less memory or cheaper cold replay.

The remaining **112 sources / 149 distinct selected leaves** expose the next
structural gap. An offline control replays original probe proofs and uses all
their binary consequences as subset witnesses, including transitively redundant
clauses excluded by the current learning filter. It exposes **eight 2-CNF leaves**.
The current plans of **1185, 1289 and 1368** could close; five other affected sources
retain an unresolved leaf. These are prospective, not measured closures. The next
integration must charge implication enumeration, subset indexing, original-proof
checking, exact child mapping and cold replay without fresh probing or hidden
inherited context. All source witnesses and failed controls are saved.

Repeated restriction/propagation and proof checking remain the broader runtime
cost: source 1194 takes 1.60328 s discovery, with 5,763 restrictions, 4,657 unit
checks and 2,221 propagations in its separate profile. Efficient treatment of
irreducible interactions and a lifetime storage bound remain open. All **395 tests**,
the **4,129 / 1,971** Lean audit, three full/pilot/previous cold archives per group,
and 56 fingerprints in both new reports pass.

## Original implication proofs expose five more sources (9 November 2026)

The [integrated follow-up](../experiments/results/cnf-implied-subsumption/README.md)
uses all distinct absent binary implications from the original probe traces,
including binary-transitive consequences excluded by learning selection. A proved
binary can remove a longer clause even when it adds nothing to propagation.
Original subset exposures retain priority; only their failures try the augmented
core. Recognition still uses existing families and no generator labels. A new
Lean lemma proves model equivalence by composing entailment with signed-subset
coverage. Original proofs are checked before their origin coordinates, augmented
witnesses, normalization and lifts. Edited sources must be checked anew.

On **1,497 inputs**, closure rises **864 -> 869 / 985 non-tiny**, with gains on
**857, 1185, 1289, 1368 and 1467** and no losses. The old subset improves **837 ->
841 / 949**; fresh-query closure **27 -> 28 / 36**, including **15 -> 16 / 24** new
random 3-CNFs. All independent SAT answers agree. There are **82 implication
exposures** across encountered alternatives, not 82 additional source closures.
The remaining frontier has **116 sources / 148 leaves / 33,651 literals**.

Full-sample operation time is **169.84716 -> 169.80609 s**, discovery **127.44196 ->
126.71711 s**, SQLite **438.288 -> 437.621 MB**, cold replay **71.70525 -> 69.97623 s**,
but logical node state **178.289 -> 179.396 MB** and six-case Python peak **20.390 ->
21.161 MB**. No general speed or memory improvement follows. Pool enumeration,
proof replay, unsuccessful searches and persistence remain charged. Indexing skips
equal-width distinct clauses while preserving the old deterministic witnesses;
repeated literals use the old fallback. The new implication policy has its own
namespace; prior archives remain available.

An offline control filters every nonempty pool to proved binaries contained in a
long clause of the original minimal core. The pool shrinks **29,897 -> 7,505**,
with all **82** encountered exposures preserved. However, **no additional selected
leaf** becomes recognized, and the relevance scan costs **2,278,253 comparisons**.
This is a possible storage/acquisition improvement, not an integrated result or
universal family-preservation theorem. Further coverage needs new certified
relations or exact decompositions of unresolved interactions. Source 1194 remains
the largest unresolved discovery case at **1.67226 s**, with **5,763 restrictions,
4,657 simplification checks and 2,221 propagations** in its separate profile.

All **403 tests**, the **4,130 / 1,972** Lean audit, full/pilot/prior cold checks
and **59 report fingerprints** pass. Semantic composition does not formally refine
Python or establish polynomial acquisition, compact closure, lifetime storage or
an efficient partition for unrestricted SAT. Detailed controls and saved failed
pools are in the study; earlier results are preserved.

## Exact-check reuse preserves the discovery partition (9 November 2026)

The [bounded cache experiment](../experiments/results/cnf-checked-probe-reuse/README.md)
changes the cost of repeated proof replay while preserving every source profile,
selected plan, proof and database byte on all 1,497 saved inputs. Coverage remains
**869/985 non-tiny**, with **116 sources / 148 leaves / 33,651 literals** open.
A full source/proof/policy key binds each previously successful check; no first
check, newly edited input or unverified implication can enter through a hit.
Cold replay starts empty, and the persistent evidence remains unchanged.

Full-sample time falls **168.30879 -> 150.39216 s**, discovery **125.59834 ->
108.60557 s**, and cold replay **71.60183 -> 62.58623 s**. Twelve-query repeated
means are **6.17550 -> 5.33388 s**. SQLite is unchanged; six-case Python peak grows
**21.161 -> 22.258 MB**. These results are scoped to synthetic workloads. The
1 MiB retained-string cap is not a process-memory bound. All 410 tests pass;
the preliminary tuple/list key-alias counterexample and fix are retained.

The largest baseline miss, source 1194, now has **3,399 restrictions / 2,303
simplification checks**, down from 5,763 / 4,657; propagation stays at **2,221**.
First-time propagation and reusable source preparation are the next runtime
hypothesis. New coverage still needs new certified relations or exact decomposition
of unresolved interactions. This cache has no new family recognition, proof of
compact closure or unrestricted-SAT efficiency consequence. Prior Lean sources
are unchanged; the Python cache invariant is not formally refined.

The original acceptance criteria and remaining integration scope follow.

Build an analysis mode over the current residual solver. It should discover
patterns from CNF input without generator labels and preserve source identities.
The solver already has propagation, Horn/dual-Horn/2-CNF leaves, matching
recognition, independent components and exact variable splits. Instrument and
extend these capabilities rather than presenting them as absent or duplicating
their logic. The history adapters' whole-base restrictions are a separate gap.

Record, per formula and residual: all recognition outcomes; checked evidence;
connected components and shared interfaces; attempts at explicit equivalence,
parity and matching structure; discovered conditioning variables/depth; and the
size and structural profile of the unresolved part. Report measured or supplied
width bounds separately from an uncomputed optimum. Explicit XOR input is not
evidence that hidden parity in arbitrary CNF has been recognized.

Start with exhaustive normalized CNFs over two variables (including empty
formulas and empty clauses), then seeded larger samples and structured mixtures.
Include renamings, literal/clause reorderings, duplicates, redundant encodings,
connected mixtures, bridge clauses and the guarded arbitrary-CNF unit expansion.
Evaluate whole inputs and conditioned components. Compare to existing routing
on identical inputs; the corpus generator's label must not select the method.

Acceptance criteria:

1. Every valid input receives exactly one outcome-vector cell, with all applicable
   positive certificates retained and unresolved cases visible.
2. Exhaustive small cases check coverage, classifier consistency and exact
   branch/component recomposition against truth tables. Tests complement proofs;
   they do not establish universal coverage or complexity by themselves.
3. Report how much unresolved literal/residual work remains, new distinct
   residuals and certified reuse, not just total SAT successes or timing wins.
4. Charge discovery failures, certificate verification, preprocessing, memory,
   updates, serialization, persistence and cold replay. Preserve regressions.
5. Save counterexamples that expose missing patterns or invalid combinations.
   Repeated restarts should reuse these results rather than rediscover them.

## 2026-11-09: cheaper acquisition with identical structural coverage

The [ordered occurrence experiment](../experiments/results/cnf-ordered-propagation/README.md)
preserves all 1,497 profiles and database bytes while reducing discovery time
111.13169 -> 97.76173 s. Balanced selected-query controls support the saving;
short-conflict and forward-chain regressions remain visible. Coverage is still
869/985 non-tiny, with the same 116 open sources and 148 selected unresolved leaves.
The proof-order argument and per-call resource bounds are recorded in
[ordered propagation](ordered-propagation.md). No new recognized class or
unrestricted acquisition bound follows.

Restriction and residual reconstruction now outrank propagation in the expensive
source's profile. Sharing exact source/assumption state is the next acquisition
opportunity. Broader coverage still needs a concrete certified relation or exact
interaction decomposition in the unresolved frontier; faster repeated checks
are supporting work, not a substitute for that discovery obligation.

## 2026-11-09: source-index sharing preserves coverage but exposes a cost tradeoff

The [restriction-index study](../experiments/results/cnf-indexed-restriction/README.md)
shares prepared immutable source state across assumptions and preserves all previous
answers, profiles and archive bytes. Coverage remains 869/985 non-tiny, with the
same 116 sources unresolved. First-sample discovery and cold replay improve, but
full total initially regresses and six-case memory grows; selected controls favor
reuse, while new/equal-source controls regress. The reversed full run gives paired mean savings of
4.37% total, 8.36% discovery and 7.30% cold replay, with the initial regression
and memory increase retained. Two samples per mode establish no universal win.
The stronger structural discovery obligation is
unchanged. The next named compute bottleneck is independent simplification checking.

The [source/index invariant](indexed-restriction.md) makes immutability, object
lifetime, edited sources, fallback and output assembly explicit. It supports an
exact implementation of restriction, not a new SAT category. Further coverage
needs source-entailed relations or exact interaction decompositions; savings in
existing acquisition should support those experiments rather than replace them.

## 2026-11-09: cheaper independent checking and a concrete missing class

The [one-pass reconstruction study](../experiments/results/cnf-single-pass-check/README.md)
keeps all current recognition outcomes and archive bytes, with 6.60% less full
discovery time and 5.62% less total time. Cold replay slightly regresses and
six-case peak memory is unchanged. The support-cache alternative regresses and
is preserved; no additional cache is selected. Tests and the prefix invariant
support the independent direct checker without a Python/Lean refinement claim.

The next-gap probe finds **35 of the 148 selected unresolved leaves** admit a
consistent variable polarity change making every clause Horn. Positive flips are
directly checked; negative implication paths refute only the auxiliary pair
constraints. All 512 two-variable formulas agree with exhaustive flip enumeration.
The 35 positives contain 852 literals, versus 33,651 across the frontier, so most
remaining interaction is still unexplained. This is a known recognition reduction,
not a newly discovered tractable class; the full study links its primary source.

This gives the next concrete integration task: a source-bound, versioned polarity
certificate and exact model transport, followed by ancestor recomposition and
matched full acquisition/cold replay. No new root closure is claimed yet, and
the existing inventory remains at 869/985 non-tiny closure with 116 source misses.
Retain overlaps, negative class certificates and unresolved cases; do not interpret
failure to rename as an UNSAT certificate for the original CNF.

## 2026-11-09: checked renaming closes residuals across source classes

The [full integration](../experiments/results/cnf-polarity-horn/README.md) closes
all 35 saved positive leaves and recomposes **29 additional complete sources**.
Non-tiny structural coverage rises **869/985 -> 898/985** with no losses. The
current remainder is **87 sources / 106 selected leaves / 32,404 literals**. All
106 leaves have independently checked exclusions from renamable Horn; there are
no pair-budget misses on this selected frontier. Most are width-three CNFs.

A separate normalized-original-source probe records negative renaming
certificates for **all 29 gains**. Their whole source does not admit this renaming;
existing conditioning and reductions expose residuals that do. This supports
composition across classes, rather than merely adding a whole-source category.
The new recognizer is a terminal fallback, not a globally evaluated overlap
coordinate. A cap remains unresolved; auxiliary UNSAT never certifies original
UNSAT. Lean proves the polarity involution and SAT/UNSAT transport. Python
pair recognition, normalization, persistence and costs remain separate obligations.

Single-run discovery falls 4.95%, fresh SQLite 4.63% and six-case Python peak
15.73%; warm replay regresses. Old archives remain preserved and consume space.
All 441 tests, complete cold audits and the Lean axiom audit pass. Detailed
resource and provenance limits accompany the saved results.

The next investigation should use the saved auxiliary conflict paths as exact
obstructions to this recognition class. Search for shared obstruction variables
or interfaces whose conditioning exposes useful families in both branches,
measuring coverage and acquisition under matched budgets. The paths do not prove
a small interface exists, and a full Boolean partition alone is not an efficient
solution. The unresolved sources still consume 70.6% of discovery time; source
1448's profile puts reconstruction, normalization and indexed subset checking
ahead of polarity recognition. Reuse those computations where exact bindings
make it economical, without replacing the broader discovery objective.

## 2026-11-09: direct obstruction overlap misses indirect interactions

The [obstruction-conditioning experiment](../experiments/results/cnf-obstruction-frontier/README.md)
preserves checked source-linked negative evidence and tests a fixed alternative
ranking at the same budgets. Giving both policies one extra split at each saved
frontier leaf closes 60/106 under the existing ranking but only 57/106 under the
new rule. Three gains and six losses, slower discovery and larger SQLite are
preserved. The optional rule is not promoted. Original-source coverage remains
898/985; the frontier experiment must not be added to that denominator.

Five of the six displaced old winning variables lie outside the recorded
obstruction's source support. The raw-restriction invariant is still correct:
without assigning a source-support variable, those exact path clauses survive.
It does not imply that later propagation or a different recognized family cannot
close a branch. A guarded fixture also proves that pair endpoints alone omit
relevant whole-clause deletion variables.

Original checked probes already explain case 4's indirect interaction. Variable
6 lies outside the obstruction, but its two closures force variables inside it
and damage the saved paths without new propagation. This does not explain cases
17 and 50, whose original traces leave the paths intact; subsequent checked
acquisition closes their branches. Missing original probes for other candidates
remain explicit. The next task is reuse of these existing consequences across
classes and candidate diversity, not treating the first auxiliary refutation as
a complete model of structural opportunity. The union 63/106 is only a coverage
observation; a cheap combined policy remains to be constructed and measured.

All 448 tests pass; cold and warm replay preserve all results. The proof and
conditional resource account are in [obstruction conditioning](obstruction-conditioning.md).
Lean's existing exact branch semantics apply, but its sources are unchanged.

## Following iterations

First split the largest informative unresolved cells. Favor discoveries that
transfer across several families: component-local recognition, shared-variable
interaction, and conditioning that reveals different tractable classes in
different branches. Then investigate canonical descriptions and checked transports
that let equivalent discovered structures share state across histories.

Test edits that preserve a certificate and edits that invalidate it. A bridge
clause can merge components; a unit can expose an arbitrary guarded CNF. Preserve
old results while rebuilding only the affected valid dependency closure.

Choose each iteration by likely expansion of certified structural coverage and
reduction of unresolved interaction, with discovery and total cost measured.
Propagation queues, dense-posting compression and known-family speedups remain
useful, especially when they enable the discovery experiment; they no longer
automatically outrank discovery merely because a synthetic case is expensive.

The remaining universal question is whether all inputs admit useful states and
updates with uniform construction, size and evaluation bounds. An exhaustive
partition, small-case coverage or inexpensive updates after unbounded preparation
does not settle it. Keep the cost of the prepared oracle explicit.

## 2026-11-09: the information gap in single-assumption probe ranking

The [probe-reuse test](probe-rank.md) keeps every baseline conditioning candidate.
Original checked unit counts only reorder them. Frontier closure stays 60/106,
but mean discovery regresses 4.82% across reversed execution orders. The fresh
96-case comparison keeps 71 closed and changes no order: 36/39 OR states lack
binary clauses, and 147/156 candidate positions have no paired original traces.
A normalized minimum-width-three CNF cannot yield a unit after assigning just
one variable. This identifies a concrete discovery gap: multi-variable interactions
or the newly exposed binary relation, rather than more tuning of unit counts.
Keep exact composition and recognition costs explicit; no uniformly small
interface is established. The old policy stays at 898/985 original-source coverage.

Two Lean lemmas prove membership preservation and local closure invariance under
explicit child correspondence. All 453 Python tests pass, including old-row/cold
preservation and exhaustive small model checks. The optional heuristic is not
promoted; both complete execution orders and every earlier result are retained.


## 2026-11-09: binary paths expose redundant wide clauses

The [retained-binary experiment](binary-paths.md) turns original implication
paths into checked wide-clause deletions, without deleting their binary reasons.
It expands original non-tiny closure 898/985 -> 901/985, with gains at sources
1007,1065,1072,1363 and one loss at 1471. The loss concerns bounded structural
search, not SAT correctness: a sound deletion removes variable 1 from a local
candidate pool even though its old plan closed. Both archives remain retained.
Their union covers 902/985 known inputs, without an efficient combined policy.

The extra-depth frontier closes 63/106 rather than 60/106, also against a direct
binary-subsumption control; transitive reasoning contributes three gains. A new
96-case sample stays at 75 closures. Discovery costs rise 19.06% and fresh archive
bytes 13.93% on the full corpus, so this extension is not the default. Acyclic
binary graphs dominate the unresolved states, limiting an SCC-only next step.

Next transport successful plans through equivalent reductions, reuse preparation
across those reductions, and test certified literal elimination using the same
relations. Explicit source/name transport and invalidation are necessary. The
rule is established SAT preprocessing; neither complete cheap classification nor
uniform polynomial acquisition follows. All 461 Python tests and the Lean build
and axiom audit pass. Four new lemmas prove the retained-path semantic rule.


## 2026-11-09: preserve a closure independently of the new scheduler

The [exact-plan reference](retained-plans.md) turns the previous archive union
into an integrated prepared-history policy. The earlier closed plan is verified
under its own configuration and referenced at the same normalized CNF and depth.
The new scheduler need not rediscover its successful variable choices. Full
closure rises 901/985 -> 902/985, recovering source 1471 without losses against
either earlier policy. Preparation remains an explicit prerequisite.

This expands available certified coverage, not the list of recognized SAT
families. The 96 fresh depth-two inputs still close 88; their 20 internal
references are all family leaves and give no acquisition-node saving. Discovery
regresses 3.46% there. Full prepared-history discovery improves 16.65% and added
storage 37.36%, while sampled Python peak grows 19.68%. General equivalent-core
transport and upgrades after later preparation remain open. The optional run
leaves 83 original sources, 99 selected leaves and 31,203 literals uncovered.

Next distinguish references that avoid nontrivial descendant acquisition from
cheap family matches, and investigate checked literal elimination or interfaces
on genuinely new cores. The newly identified repeated storage census is a large
metadata cost to remove, but does not itself broaden structural coverage. All
469 tests pass; the existing Lean audit passes, with no new Python refinement.


## 2026-11-12: archive accounting exposes the remaining discovery work

The optional [accounted residual solver](residual-accounting.md) eliminates a
full archive census after every ordinary query. The same 1,497 prepared sources
retain exactly the same profiles, plans and 902/985 non-tiny closures. All source,
pattern and residual evidence digests agree. Query cost drops 171.12270 ->
87.88366 seconds; discovery stays near 81 seconds and now accounts for about
92.6% of the remaining total. The 83 unresolved sources, 99 selected leaves and
31,203 literals are unchanged. This is not a discovery gain.

Prepared-history fresh controls keep 88/96 closures while query cost falls
15.20412 -> 8.38678 seconds; an empty-history control shows no clear acquisition
saving (7.70202 -> 7.73052). Opening and conflicts can still require a full scan.
One counter row and five triggers add 4 KiB; prior evidence is preserved.

The next discovery-supporting step is a source-bound checker for selected sound
proof dependencies, retaining the complete failed acquisition trace separately.
Then test transport into different equivalent cores and checked binary variable
elimination to broaden the unresolved cells. Accounting neither shrinks these
cells nor bounds their search. Keep the default 898/985 policy and optional
prepared 902/985 result distinct.


## 2026-11-12: reuse partial evidence without inventing closure

The [prepared-probe extension](prepared-probes.md) independently checks saved
probe traces from exact old unclosed plans. Other recognition and planning still
run. A failed overall expansion can thus supply valid intermediate analysis,
but the hint proves neither an old closure nor UNSAT. Source and settings changes
must prevent reuse; no old classification or descendant graph is trusted.

The 1,497-input comparison keeps every root, profile, summary, answer and stored
evidence byte unchanged. It reuses 2,437 traces and reduces fresh probe attempts
21.63%, while discovery time falls only 1.62% in this ordered run. Verified probe
attempts are unchanged, and no new structural coverage follows. The same 83
sources / 99 selected leaves / 31,203 literals remain open. The new cost attribution
puts 82.74% of previous discovery time in the 83 open sources, shifting immediate
attention from closed-proof references to their still-expensive intermediate
checks and transformations. Exact transport into shared cores and checked binary
variable elimination remain coverage candidates. Default coverage stays 898/985;
prepared optional coverage stays 902/985. No polynomial bound is established.


## 2026-11-12: distinguish equal CNFs from shared structure across different CNFs

The [reconstruction investigation](indexed-check.md) finds little amortization from
source-object indexing. A no-eviction audit of source 1194 observes 2,537 source
objects but 2,167 distinct exact CNFs. Only 370 admissions could be removed by exact
whole-CNF interning before charging recognition. The 96-input control and isolated
restriction-memo pilot regress; neither candidate is promoted. No new family closes.

The next discovery-supporting question is whether different branch residuals share
clause blocks or small checked edits that permit cheaper recognition and independent
checking. Preserve source bindings, clause order and reason positions. The previous
clause-support cache already regressed, so overlap alone is insufficient: a useful
pattern must avoid more work than recognizing and maintaining it adds. The earlier
83 unresolved original inputs remain the coverage target; these local diagnostics
are not a new full-corpus or unrestricted-SAT result.


## 2026-11-12: shared clauses do not yet make discovery cheaper

The [clause-mask investigation](clause-mask-reuse.md) confirms about 70% clause
identity reuse across different residuals in two costly sources. A bounded,
independently validated mask reduces literal work 55.10% in the 96-input control,
including preparation. However, both execution orders take more total time and
about 41% more sampled Python peak memory. All answers, evidence and 88 closures
agree; every cold replay preserves its archive. The candidate remains optional,
with no default change and no new full-corpus or structural-coverage result.

This narrows the next discovery question. Prefer bounded checked variable
elimination and transport into shared equivalent cores on the 83 unresolved
original sources. Measure eligibility and transformation growth before designing
another cache, retain source binding and model lifting, and count recognition,
checking and output work. Sharing unchanged clauses is already substantial;
merely adding scalar summaries does not remove their per-clause processing.
Coarser block or delta representations remain open but unimplemented. Complete
bookkeeping coverage still does not establish efficient closure of every cell.


## 2026-11-12: exact elimination exposes 29 additional original-source closures

The [bounded-elimination policy](variable-elimination.md) projects an unresolved
CNF by completely resolving a selected variable's opposing clauses. The checker
reconstructs every pair, rejects growth of clauses or literal occurrences, binds
the exact child and restores models. Its null witness means unresolved, not
nonmembership. Lean proves existential projection with explicit tail-independence
premises; Python refinement and cost verification remain open.

The 99-leaf study closes 37 leaves, compared with 14 for pure-only elimination and
zero for the preceding policy. A separate whole-input run on the 83 saved misses
closes 29 originals, versus 11 pure-only and zero baseline. The bounded result
retains every pure-only closure. It leaves 54 originals, 59 selected leaves and
26,205 literals unresolved. These are gains on the saved failures, not evidence
that every CNF admits a non-growing elimination or an efficient family endpoint.

All acquisition and retained state remain charged. Original-source query time
increases 64.76503 -> 80.09857 seconds and the archive increases
605,675,520 -> 621,146,112 bytes. The ordinary solver's counters do not change.
The next questions are the structure of the growth barrier and exact reuse of
failed occurrence-neighborhood analyses. Retained-clause subsumption of resolvents
is an explicit candidate. Recognition, source edits, witness checking and model
compatibility must be included; the added closures do not erase those costs.

## 2026-11-12: redundant resolvents do not explain the remaining closure gap

The checked [subsumption fallback](subsumed-elimination.md) permits ten new
elimination steps on the 59 remaining leaves, but closes none. On all 83 original
misses it preserves exactly 29 closures, with higher query time and storage.
The same 59 selected leaves retain 26,181 rather than 26,205 literals. This
separates the existence of a valid simplifying step from reaching a recognized
family. Every new edge is checked independently; source and child decisions
agree in separate diagnostics. The negative control remains optional.

A stronger discovery opportunity is the current literal non-growth restriction.
With non-growing clause count, normalized intermediate CNFs still have at most
m0*n0 literals along an elimination-only chain. The final diagnostic finds a
candidate in 48/59 leaves without subsumption, or 49/59 with it, if up to eight
additional literals are permitted. Fifteen plain candidates need only one. The
next experiment is plain clause-count-based admission with exact checking and
explicit intermediate width. These counts do not establish additional closures,
universal elimination availability or efficient classification of arbitrary SAT.

## 12 November: clause-count admission gives two more original closures

The [clause-count-only fallback](clause-bound-elimination.md) permits a checked
increase in literal count after the earlier joint non-growth proposal is null.
Full opposing-pair projection, exact source/target bindings and model restoration
remain checked. On the 59 final leaves from the previous subsumption run it
closes one; on the 83 original prior misses, with the same paid preparation, it
closes **31 versus 29**, losing none. Both added originals have 48 variables.
They are selected earlier failures, not untouched holdouts. There remain
**52 original sources / 57 selected leaves / 25,488 literal occurrences** open.

The gain costs more: original-source query time **78.06321 -> 113.63899 seconds**
and archive bytes **621,146,112 -> 674,234,368**. All 2,504 new elimination edges
pass independent endpoint solving and SAT model restoration; complete cold
replay preserves prior rows and bytes. The ordinary solver's answers and search
counters match. This is broader certified structural coverage, not reduced SAT
search or a fresh full-corpus measurement. The optional rule is not promoted.

Lean proves the conditional counting invariant: normalized formulas with at most
m0 clauses over decreasing support from n0 variables occupy at most m0*n0 literal
slots per formula, with at most n0 steps and (n0+1)*m0*n0 total formula slots on
one chain. It does not prove a next pivot exists, that a useful order can be found
efficiently, or that the whole discovery graph is small. A failed greedy chain
also does not exclude a successful order from its original formula. This keeps
recognition outcomes distinct from membership in a stronger semantic class.

The fixed B=64 opposing-pair cap would also bound a chain permitting clause
growth by m0+B*n0 clauses. Such a policy remains unimplemented. Local closure
opportunities, their transfer and their total acquisition cost must be measured
before inferring anything about efficient coverage of all CNFs.

## 12 November: extra low-growth steps do not imply useful endpoint coverage

The checked [additive budgets](additive-elimination.md) allow one or two extra
clauses after the preceding elimination rules fail. Fifty of the prior 57 leaves
had an eligible initial pivot at allowance two. Nevertheless, both new policies
close zero saved leaves and retain exactly the baseline's 31/83 original-source
closures. The extra 1,021 / 2,530 edges all pass independent endpoint checks and
SAT restoration. They expose no additional recognized original endpoint under
the selected orders. Selected residual literals and persistent acquisition bytes
increase. The controls therefore separate local availability, exact projection,
bounded formula size and successful structural classification.

Lean bounds one accepted normalized chain by n0 steps, m0+d*n0 clauses per state
and (n0+1)*n0*(m0+d*n0) formula slots. It does not prove pivot availability, an
efficient useful order or a small whole planner. The next discovery question is
which pivot choices expose units, implications, separators or a recognized
family, and whether that signal can be found and reused at lower total cost.
Small-budget alternative orders and explicit failed lookahead records are more
informative than assuming larger clause-growth budgets will improve coverage.
The current optional policies are not promoted. The full-corpus baseline remains
902/985; these selected old failures do not update that measurement.

## 12 November: reuse a necessary condition inside subset recognition

The [subset follow-up](anchored-subsets.md) finds no repeated ordered CNF within
independent proposal or checking roles on the costly retained trace. Whole-input
caching has zero hits there. A required-literal posting index instead skips
impossible retained subsumers, preserving exact first-witness certificates and
all source-level classifications. Independent checking rebuilds its own index.
Lean proves the abstract filtering and witness-order lemmas; all 521 tests pass.

This is supporting cost work, not broader coverage. Matched histories must be
byte-identical, so failed alternatives and prior proofs remain available. The
shared-literal regression and extra temporary index allocation are retained.
The next discovery question remains whether a small, charged set of alternative
pivot orders exposes a useful endpoint on the stalled cores. Local variable
reduction, a larger allowance and a conditional small-chain bound have already
failed to supply such progress in the preceding additive experiment.

## 12 November: different pivots mostly recover already known open cores

The [bounded alternative-pivot study](pivot-alternatives.md) retains up to eight
fully recognized alternative targets from four earlier elimination ancestors
per open original. It preserves exact projection, source/target bindings and
old plans. Any gained local endpoint must compose through the original AND,
conditioning and unary proof structure before counting as source coverage.

The first schedule tries 316 alternatives on the 83 originals and gains no
closure; 295/316 reach exactly the same selected unresolved canonical frontier.
A follow-up prioritizes pivots sharing a clause with the selected pivot, raising
interacting trials from 45 to 74 but still gaining no closure. It finds seventeen
novel selected leaves, compared with thirteen before. Both retain 31/83 original
and 88/96 repeated-control closures. These are negative development results,
not evidence that other orders or semantic classes have been excluded.

This exposes an important distinction: new immediate CNFs can lead to exactly
the same already stored unresolved problem. The next discovery target is a
useful divergent continuation, with exact-state reuse and a cap on newly explored
states. Later ancestors and coupled deviations remain untested. Compatible new
proof rows are retained as base-bound deltas, keeping every failed exploration
available for future reuse. All 527 tests pass; formal semantics are unchanged.

## 12 November: moving deviations toward unresolved terminals

The [ancestor-selection study](frontier-pivots.md) tests the previous later-node
gap explicitly. Both schedules reuse the union of all prior pivot proof graphs
and failed trials. Nearest-terminal selection ranks elimination nodes by longest
selected open path to a terminal and tries four, versus the early four-node
control. Both receive eight new trials per open input, with exact prior trials
checked and skipped rather than reacquired.

The frontier schedule adds 102 trials / 90 recognition nodes on the originals,
versus 145 / 266 for the control. Neither improves 31/83 coverage. Twenty trials
in each expose new selected leaves, and the frontier schedule still reconverges
in 82/102 trials. On the repeated control, frontier search exposes changed leaves
in 7/10 trials, but all seven increase unresolved literal count; coverage remains
88/96. Novelty, smaller local size and a later ancestor are insufficient endpoint
signals in these tests. This is evidence to narrow the next search toward coupled
changes at retained divergent states, with an explicit descendant-state budget.
It neither exhausts later ancestors nor supplies a tractable partition of all CNFs.

## 12 November: two-step continuations and a concrete growth obstruction

The [coupled continuation study](coupled-pivots.md) tests an interacting second
pivot on up to four previously retained divergent first routes. Both steps retain
the same pair/growth limits. An admission guard counts all newly entered recognizer
states and descendants, with a per-input limit of 32; it never turns a budget stop
into closure or a negative SAT result. All completed child proofs persist.

The selected originals gain 25 pair records and 32 nodes without changing 31/83
coverage. Repeated controls gain 15 / 17, retaining 88/96. No admission cap binds.
Relative to retained first routes, 17/25 original and 11/15 repeated trials have
the same unresolved frontier. All but one original trial use only seed leaves;
the repeated run introduces no new unresolved leaf. This separates new paths from
new structural coverage and from globally unseen residual states.

The sole new core (35 variables, 150 clauses) provides a reproducible local
obstruction. Within the 64-pair cap, its 30 admissible first pivots grow by at
least three clauses, and all 662 admitted ordered pairs grow by at least seven.
Interacting pairs grow by at least fifteen. The candidate cap truncates none of
these variables. A temporary relaxation with final growth at most four therefore
cannot unlock this core. The result concerns this representation and move rule,
not SAT complexity or semantic membership in every tractable family. The CNF and
all pairs persist for a controlled growth-three escape plus ordinary simplification.
Any subsequent leaf closure must be checked through the saved open alternative
routes before claiming an original-source gain.

## 13 November: bounded growth exposes a complete alternative plan

The [controlled escape](growth-escape.md) admits the unique minimum-growth-three
pivot in that saved core. Its raw projection grows from 150 to 153 clauses, but
the unchanged recognizer then closes it through four newly acquired probing
states. The target retains the old configuration and remaining depth, allowing
exact reuse of earlier descendants. Growth two admits no pivot on the same core;
a 32-state cap permits this four-state acquisition without being reached.

New finite route witnesses compose the result through saved open coupled/pivot
alternatives, requiring complete component and conditioning premises. A least
fixed point permits only finitely justified closure; replay rejects cycles,
missing premises and incorrect route bindings. Selected-original coverage rises
31/83 -> 32/83. The gained 48-variable original, core and target are independently
refuted by the complete reference solver, whose 212 proof nodes are preserved.

The pattern to investigate is an exact projection that enables effective bounded
probing, even when it initially enlarges the CNF. Minimum raw growth, support
reduction and a new residual do not individually promise such progress. Compare
the changed implication/probe structure before applying the same bounded policy
to other preserved cells. The earlier raw-pair admission obstruction is unchanged:
this success uses ordinary simplification after the first exception.

All 540 tests pass. The new source witness has 47 steps, including one coupled
route and one growth exception. These results concern one selected development
source, not an efficient covering partition, an independent holdout or a new
full-corpus measurement. Acquisition, paid-history verification, finite-plan
composition, serialization and cold replay are recorded separately.

## 13 November: the apparent growth barrier also hides a probe-selection gap

The [probe-window diagnostic](probe-window.md) finds that the successful projection
does not create its first useful failed assumption. Source variable 14=true was
already refutable; removing two binary clauses promotes it into the bounded probe
window. Complete checked single-assumption traces distinguish this ranking effect
from a new propagation refutation. They do not establish a universal relationship
between elimination and propagation strength.

A source-bound continuation now reuses the original recognizer configuration,
tries the next four untried binary-frequency variables, and persists both clear
and forced windows. At most four unresolved sources and 32 new recognition states
are visited per input. Checked transformations survive interrupted target
acquisition, but only actual checked targets become coverage premises.

Selected-original coverage rises 32/83 -> 36/83, with three SAT and one UNSAT
gain among the 48-variable development sources. All 36 stay covered when the
earlier growth-exception route is removed. The experiment adds 70 window records
and 81 nodes; paid-history verification remains much costlier than resident search.
All 543 tests and cold artifact/reference checks pass. No independent holdout,
full-corpus result or efficient arbitrary-SAT partition is asserted.

The largest observed discovery gap is continuation after a clear window: 51 of
52 still have 3--24 later ranked binary candidates available. Current reuse of a
source/width record avoids repeating a test but does not advance its position.
The next change should bind an explicit continuation position and reuse the
already checked prefix. Forced-but-open residuals remain a separate group; a
forced value alone does not guarantee complete structural coverage.


## 13 November: shared checked prefixes advance the discovery cursor

The [prefix-continuation study](probe-continuation.md) adds source-bound blocks
whose offsets require complete checked clear predecessors. Negative attempts are
referenced without rediscovery; forced blocks resume exact residuals. Missing or
foreign prefixes, skipped candidates and unsupported exhaustion are rejected.
All previous recognizer identities, failed trials and solver results persist.

Coverage rises **36/83 -> 39/83**: one SAT and two UNSAT 48-variable development
originals, independently checked. All 39 remain covered without growth-exception
routes. The run retains 51 continuation blocks (43 clear / eight forced), five
initial windows and 45 nodes. It performs 409 new assumption attempts while
reusing 408 previous ones. No budget binds: at most 13 new states / three sources.

Matched warm ranking/discovery/checking uses 373 versus 781 attempts and median
0.13230 versus 0.27631 seconds (2.09x substep speedup). This excludes already-paid
prefix verification, persistence and target recognition in both modes. Resident
expansion costs 0.56578 seconds, whereas preparation, full cold audit and separate
route replay cost 64.41, 110.39 and 63.13 seconds. Working storage grows 1,359,872
bytes. There is no end-to-end solver speedup, peak-RAM or new full-corpus claim.

All 547 tests and eight-table cold reconstruction/reference checks pass. The
saved suite log retains 20 existing SQLite warnings. The complete history now
has 41,461 pattern nodes, 75 windows and 51 continuation blocks, plus all previous
trial/source/proof tables. The separate reference archive retains 513 nodes.
Formal sources and manuscript are unchanged; earlier full coverage stays 902/985.

Next: 42 clear streams retain 2--20 eligible candidates, and four forced targets
remain open after finite composition. Continue these saved streams before raising
caps, inspect the unresolved targets, and profile cold proof replay for the largest
runtime opportunity. Candidate availability and complete cursor bookkeeping do
not establish efficient coverage of arbitrary CNF.


## 13 November: resumed prefixes close six originals and certify a probing limit

The [resumption study](probe-resumption.md) restores the complete verified
checkpoint lineage and keeps the four-source/32-state policy. Coverage increases
39/83 -> 45/83: four SAT and two UNSAT gains, independently checked on six reused
48-variable development sources. All 45 remain covered without growth-exception
routes. Forty-six new blocks (39 clear / seven forced), 327 attempts and 74 nodes
persist; 758 saved-prefix attempt references avoid repeating prior discovery.
Case 46 closes after using all 32 admissions. No input is interrupted.

Resident search/check/persist/compose costs 0.53596 seconds, preparation 65.21,
full cold inventory 108.60 and separate route replay 63.07. Storage grows
1,581,056 bytes. These are additional discovery costs, not a whole-solver speedup.
The current history has 41,535 pattern nodes, 75 windows and 97 continuation
blocks, with all previous trials, source bindings and solver proofs retained.
The separate reference archive adds 1,238 checked proof nodes.

The open selected paths expose 41 clear streams across 38 originals. Thirty-six
streams retain 1--16 candidates; five exhaust the binary ranking. A separate
source-bound diagnostic proves that these five have no single-assumption unit
refutation: 104 checked attempts cover all 52 binary-variable instances, and
79 remaining instances cannot create an initial unit under either value. This
excludes that inference rule, not satisfiability or stronger structural reasoning.
The 11-variable encoding-cap source has minimum width five: at most three assigned
variables leave clause width at least two. The other four sources have width two.

The useful next reuse gap is extracting common consequences, equivalences and
binary implications from all saved trace pairs. The old bounded initial profile
did not consume the later window traces. If those facts are insufficient, target
bounded nested reasoning on the width-two sources and a different structural or
adequately deep approach on the width-five source. Continue the remaining streams
as a coverage control, with cold dependency checking still the largest runtime
cost and peak RAM/independent evaluation still open.

All 557 tests pass. The acquisition artifact separately preserves 552-test and
cold-reconstruction/reference evidence. Two diagnostic status-assumption failures
are retained: learning_clear separates original-source attempts from a nested
augmented-source continuation. The final diagnostic directly checks the original
traces and excludes the nested ones. Its successful run costs 5.35440 seconds
including restoration, with 0.02974 seconds for the required source checks; the
aborted preliminary replay times were not retained. Manuscript and Lean sources
are unchanged, and the earlier full prepared result remains 902/985.

## Saved-pair reuse checkpoint, 13 November 2026

[Saved trace reuse](saved-trace-reuse.md) checks all 1,240 retained assumptions on
41 exposed clear sources. One equivalence, x27=x5, reduces a 37-variable source
to 36 variables; no common-value pair appears. Five acquired target nodes and
42 new target-recognition probes still leave the residual open, so coverage
remains 45/83. The independent residual UNSAT proof is retained separately and
is not a structural family certificate. All 40 negative pair scans are saved.

The larger opportunity is composition of checked implications: the capped scan
retains 284 candidate binary clauses on 39 sources, including 161 from later
traces on 37 sources. Test graph paths/components and then bounded augmented-CNF
propagation. Four sources reach the 16-clause cap, and initial-profile candidates
may repeat earlier learning. The width-five obstruction and a width-two stalled
source with no such candidates need different treatment. This refines the open
frontier; it does not partition arbitrary SAT into efficiently decidable cells.

## Retained implications with full-CNF lookahead, 13 November 2026

[The retained-implication study](saved-implication-learning.md) rules out a further
pure binary-graph gain on the saved evidence: complete checked reachability finds
only the old equivalence, with no forced literals or contradiction on 41 sources.
Using 284 checked clauses in 39 capped full-CNF follow-ups does strengthen two
sources: a new equivalence on case 32 and a forced value on case 31. Same-variable
controls on the original source remain clear, separating this from ranking changes.

Fifteen acquired nodes leave selected residuals with 27, 39 and 35 variables.
All remain open, so coverage stays 45/83; reference answers are kept separate.
The 27-variable leaf is the most concrete next target and has 17 untried ranked
variables. The 36 clear augmented trials are also retained for a bounded
continuation with explicit learned-clause dependencies. This improves exact
reductions on two examples without establishing a broader tractable SAT class.

## Learned-target continuation checkpoint, 13 November 2026

[Bounded continuation below the learned targets](learned-target-continuation.md)
raises the same development-original coverage from 45/83 to **46/83**. Case 58
is independently proved UNSAT, and all 46 remain covered without growth-exception
routes. Case 32's leaf shrinks from 27 to **23 variables / 97 clauses**, while
case 31 stays at 39 variables / 160 clauses. Both remaining leaves now exhaust
their ranked ordinary probes. The step-cap flag on case 32 occurs after its final
partial clear block; it does not identify unused candidates.

The next discovery opportunity is stronger reuse of the later traces on the
23-variable leaf, followed by a controlled comparison with bounded conditioning.
The other exhausted leaf and the 36 earlier clear augmented formulas remain
secondary targets. The gain demonstrates another exact composed route, not a
new tractable category or a controlled estimate of the marginal value of learned
clauses over equal extra probing. All unsuccessful blocks remain stored.

## Later augmented lookahead checkpoint, 13 November 2026

[Continuing exact learned formulas](frontier-learning-continuation.md) raises
coverage **46/83 -> 47/83**. Case 32's original is independently proved SAT;
its 23-variable residual closes after a later forced block and 17 target states.
All same-variable original-source controls remain clear, separating stronger
propagation from ranking changes. The complete original route also includes
further target recognition. All 47 remain covered without growth exceptions.

Saved pairs and complete binary graphs alone did not reduce either starting
source. The 39-variable source stays open even after its six-clause augmented
formula exhausts single-assumption unit refutation. Raising that same batch cap
alone adds nothing. Retained augmented traces may support another learning layer
with explicit dependencies, or serve as a control for bounded conditioning.
The highest immediate coverage opportunity is applying the new continuation
mechanism to the 36 earlier clear learning records, filtering already-covered
sources. This reuses their existing clauses and initial augmented probes.

Nine later blocks, eight inconclusive, remain persistent with both original-source
exhaustion certificates and the augmented exhaustion certificate. These findings
refine the remaining inference gap without establishing polynomial coverage of
arbitrary CNFs or an independent-workload performance result.

## Retained-learning batch checkpoint, 13 November 2026

[Continuation across the saved bases](retained-learning-batch.md) raises
structural coverage **47/83 -> 52/83**, independently proves all five newly
covered originals SAT, and retains all 52 closures without growth exceptions.
The pass acquires 141 later blocks and 77 recognition states under one shared
admission budget. It neither reacquires source clauses nor repeats initial probes.
Six of ten reduced targets arise with clear same-variable original controls;
four controls also force a value. The experiment therefore separates stronger
propagation from extra lookahead rather than attributing every gain to learning.

The remaining cells now distinguish 18 ready bases, nine exhausted bases, six
covered sources, five acquired open targets and three initially successful bases.
The smallest selected target leaf has ten variables, 51 clauses and one untried
ordinary probe; this is the next coverage target. The 18 ready augmented bases
retain 92 unused ranked variables. Five additional raw queue entries are already
exhausted, so queue size alone overstates remaining discovery opportunities.

All earlier proof rows and reference answers persist. This is a refinement of
the same development cases and of the scheduler's discovery outcomes, not a new
tractable CNF category, independent holdout result or unrestricted-SAT bound.

## Saved-cofactor checkpoint, 13 November 2026

[Splitting from retained unit traces](saved-trace-splitting.md) raises coverage
**52/83 -> 53/83**, independently proves case 2 (`holdout3`, n32, original 894)
SAT, and retains the growth-exception ablation. The ten-variable source has no
single-assumption unit refutation: both polarities of every binary variable are
checked clear, and the other five variables cannot start unit propagation.
Nevertheless, two of those saved clear traces supply exact cofactors whose plans
close after five new recognition states. Both branch premises remain mandatory.

This refines an unresolved inference cell: failed-literal exhaustion does not
make the retained cofactors useless. The split is standard exact conditioning,
with an additional explicit expansion step beyond the old depth policy. Its
source references, unit assignments and both canonical child transports are
checked; missing children cannot supply coverage. The method does not establish
a new polynomial SAT category. Four acquired open targets and the 18 previously ready
learned formulas remain for comparison of cofactor reuse with further lookahead.

Avoided search operations also do not imply lower runtime. The one warm matched
cofactor control is 0.50192 ms with saved traces versus 0.46004 ms fresh. The
negative timing result and the unsuccessful pilot checks remain persistent.

## Matched saved-cofactor acquisition, 13 November 2026

The [isolated split/probe comparison](saved-cofactor-batch.md) freezes four open
leaves and their saved-pair rankings on the same 53/83 parent. With at most 32
state admissions per source, splitting reaches **55/83**, ordinary probing
**54/83**. Case 37 is independently UNSAT; case 77 is SAT. The split arm closes
three of four selected fragments with 30 states in 0.14475 s, plus 0.05791 s
ranking. The control uses seven states in 0.09725 s and reproduces case 37's
closure. Both arms' partial/inconclusive work is retained. This supports selective
conditioning, not a claim that it is always cheaper.

Their immutable union adds 36 distinct pattern nodes, four ordinary windows,
thirteen continuations and four external splits; working SQLite grows 720,896
bytes. No state cap binds. All 585 tests and the full inventory audit pass;
independent cold arm/union replay disables discovery. All 1,175 earlier reference
proof nodes survive in the 1,721-node archive. The comparison pipeline takes
405.18 s, dominated by repeated cold preparation and verification.

The next selected frontier is **27 variables / 101 clauses**, below the true
cofactor of the remaining 33-variable parent. Its sibling is closed. Inspect
`diagnostics.json.gz` → `children`; the old target view does not follow open
external splits. Eighteen ready learned bases retain 92 ranked variables as an
alternative queue. Restore `experiments/results/cnf-split-batch/report.json`
through `compare_cnf_split_batch.restore_checkpoint` and `routes_for`, retaining
all five split records. The earlier loader alone loses this progress. Manuscript
and Lean are unchanged: finite checked coverage does not establish efficient
closure or polynomial construction for unrestricted SAT.

## Continuation below saved splits, 13 November 2026

[The split-frontier continuation](retained-split-frontier.md) replaces the old
33-variable scheduling view with its exact acquired 27-variable descendant,
then reduces that leaf to **22 variables / 90 clauses**. It adds six recognition
states, two windows and five continuations; **six blocks are clear, one forced**.
Coverage remains **55/83**, including the ablation. Navigation costs 0.00688 s and
bounded continuation 0.06866 s; working SQLite grows 176,128 bytes. All 589 tests
pass. The full inventory audit and cold replay preserve prior evidence; all 1,721
earlier reference nodes remain within the 1,750-node extended archive.

The remaining formula has a checked single-assumption unit-refutation obstruction:
38 saved clear traces cover both values of all 19 binary-clause variables; the
other three cannot create an initial unit. No retained pair yields the implemented
common-value/equivalence rewrite. These facts do not decide SAT/UNSAT or rule out
stronger inference. Next compare another source-proved learned batch against
nested cofactor splits, with the 18 ready bases / 92-variable queue as an
alternative. Do not restart ordinary probes on the unchanged exhausted source.

Resume `experiments/results/cnf-split-frontier/report.json` through
`continue_cnf_split_frontier.restore_checkpoint` and `routes_for`, including all
five splits. `diagnostics.json.gz` and `obstruction.json` preserve the exact
22-variable source and its remaining obligations. The frontier follows saved
splits, selected internal plans and ordinary forced routes; it is not a minimal
or exhaustive analysis of every alternative proof plan. Manuscript and Lean
remain unchanged; unrestricted efficient construction and compact closure remain
open.

## Learning versus saved conditioning, 13 November 2026

[The matched learning/split trial](learning-versus-saved-split.md) starts from
the exhausted 22-variable / 90-clause source. A new 16-clause batch has a clear
initial block and five clear later blocks, then exhausts the augmented candidate
pool without a reduction. The complete graph of saved source implications also
provides no forced value, equivalence or contradiction. These are retained
negative results for this precise inference, not barriers to arbitrary methods.

One split ranked from eight saved pairs needs four new recognition states and
reuses its already closed sibling. The selected remaining leaf becomes
**19 variables / 84 clauses**, but original coverage remains **55/83**, including
the ablation. Both cofactors are acquired. Local acquisition is 0.03825 s for
learning and 0.03446 s for splitting, with another 0.02471 s for pair ranking.
The 32-state allowances do not equalize CPU work. Cold preparation, full audit
and preservation scans dominate the 434.32-second pipeline.

The union adds 57,344 working SQLite bytes to 769,617,920 bytes, with 41,710
pattern nodes; all inherited rows remain unchanged. The reference archive
preserves all 1,750 old nodes within 1,775 checked nodes. Source, augmented formula
and both cofactors are independently SAT; reference answers are separate from
structural coverage. The failed first export and all completed proof archives
are preserved. Peak RAM and unrestricted compact closure remain unproved.

Resume `experiments/results/cnf-learning-split/report.json` through
`compare_cnf_learning_split.restore_checkpoint` and
`compare_cnf_split_batch.routes_for`, retaining all **six splits, 42 learned
bases and 155 augmented blocks**. `diagnostics.json.gz` -> `frontier` identifies
the 19-variable leaf and its ten untried ordinary candidates. The 18-base /
92-variable learned queue remains an alternative. Do not repeat the exhausted
source/batch. Dependency-local verification and delta export are high-cost
implementation gaps. Manuscript and Lean are unchanged.

Validation: all **589 tests** pass (88.787 s); full inventory audit and independent
cold replay pass. Cold replay takes 297.82 s with discovery disabled and history
bytes unchanged. On the 106-clause augmented formula, 42 saved clear traces cover
both values of 21 binary variables; variable 12 cannot trigger an initial unit.
This certifies failure of every single-variable unit-refutation attempt after
the new batch, without deciding a broader complexity question.

## Portable probing obstruction, 13 November 2026

[Continuation from the merged checkpoint](retained-split-frontier.md) tests all
ten remaining ordinary candidates on the 19-variable / 84-clause leaf. Three
clear blocks, then exhaustion, add no recognition states and no original closure:
coverage remains **55/83**, including the ablation. Twenty-eight saved clear
traces cover both values of all fourteen binary variables; the other five cannot
start unit propagation. No retained pair supplies the implemented common-value
or equivalence rewrite. This is a checked inference boundary, not SAT/UNSAT or a
lower bound for arbitrary methods.

A new self-contained certificate retains only the exact formula and the required
clear traces. It occupies **6,562 JSON bytes / 1,347 compressed bytes**. Two fresh
processes per mode, with reversed order, check identical proofs in **0.08218 /
0.12492 s** from the compact certificate versus **14.10469 / 14.20055 s** from
history reconstruction. Startup and teardown are included; OS caches are not
flushed. Packing/checking costs 0.00288 s once traces are available; the exporting
diagnostic also pays 14.03 s to restore history. These costs and all old evidence
remain charged. Compact replay verifies only this source's unit-refutation
obstruction, not whole-inventory correctness, ancestry or structural coverage.

The continuation itself costs 0.00870 s; its pipeline totals 271.54 s, including
a 113.33 s inventory audit and 64.40 s cold route reconstruction. The working
database grows 28,672 bytes to **769,646,592 bytes** with 41,710 pattern nodes,
87 windows and 128 ordinary continuations. The reference archive's 1,775 nodes
and bytes are unchanged. All 17 relevant tests, full inventory audit and
154.19 s independent cold replay pass. The parent's 589-test suite remains
preserved; no new full-suite run is claimed. Peak RAM is unmeasured.

Resume `experiments/results/cnf-reuse-frontier/report.json` through
`continue_cnf_reuse_frontier.restore_checkpoint` and `routes_for`, including six
splits, 42 learned bases and 155 augmented blocks. Stop unchanged ordinary probes
on this leaf. Compare source-proved augmentation, verified parent-lemma transport
and another split from its fourteen saved pairs. Elimination and binary-path
steps require explicit transport conditions; a parent's negative certificate
cannot simply be reused on a child. The 18-base / 92-variable queue remains an
alternative. Dependency-local positive-plan validation is the larger cost gap.
The manuscript now explains compact negative-fact replay and its limitations;
Lean sources and unrestricted-SAT claims are unchanged.

## 2026-11-13: parent lemmas survive, but do not bypass the current obstruction

[Parent-lemma transport](parent-lemma-transport.md) now has a portable checker for
source-proved consequences across conditioning, complete elimination, binary
path deletion and exact renaming. On the retained 22-to-19-variable path, eight
of sixteen lemmas survive; seven are absent from the final formula. The leaf's
saved traces already prove those seven plus four more. Both checked augmentations
remain clear under every binary-variable pair; new exhaustion certificates are
bound separately to their 91- and 95-clause formulas. No new structural closure
or recognition state is claimed, and the 55/83 coverage and 769,646,592-byte
history remain unchanged.

The positive transport proof is 2,362 compressed bytes. Compact replay of the
augmentation and obstruction facts takes 0.111--0.162 s; adding reconstruction
and ancestry checking takes 13.85--14.43 s. Export costs 14.05 s and earlier
acquisition remains charged. All 37 relevant tests and two read-only cold ancestry
checks pass. These are narrow fact checks, not a complete coverage-plan audit;
Python is not newly refined by Lean. The manuscript states the transport argument
and the negative coverage result.

The next structural candidate is another saved cofactor of the 19-variable leaf.
A second learning round from the new augmented traces is a distinct untested
alternative; do not infer full clause saturation from this one batch. Preserve
`experiments/results/cnf-lemma-transport/` as sidecar evidence while resuming the
unchanged inventory from `cnf-reuse-frontier/report.json` with all six splits,
42 learned bases and 155 augmented blocks. The other 18-base / 92-variable queue
and full dependency-local coverage verification remain open.

## 2026-11-13: saved conditioning closes the 19-variable leaf and one original

[The saved-cofactor checkpoint](saved-cofactor-closure.md) ranks all fourteen
retained pairs and selects variable 15. Its 11/36 and 17/71 cofactors both close
with eighteen new recognition states, under a shared 32-state allowance. This
completes the retained decomposition of development case 71 (original 1441,
48 variables / 204 clauses), raising coverage **55/83 -> 56/83**, also without
growth exceptions. The seven saved split sources and eleven acquired learned
targets now have no remaining open or pending obligations. Independent reference
proofs confirm SAT and verify both lifts; structural closure checks both branches.

The expansion costs 0.05914 s after 0.04395 s ranking, while the complete pipeline
costs 271.74 s and includes a 110.36 s inventory audit. Working SQLite grows
200,704 bytes to 769,847,296 bytes / 41,728 pattern nodes; the delta is 9,471
compressed bytes. All old rows survive unchanged. The reference archive preserves
all 1,775 earlier nodes within 1,869 nodes. Fourteen relevant tests, full inventory
audit and 163.74 s independent cold selection/coverage/reference replay pass.
These are adaptive development results, not a general runtime or coverage bound.

The cold snapshot maps 27 open originals to 29 distinct selected leaves, with no
exact leaf shared between originals. All eighteen ready learning bases (92 ranked
variables left) occur on those paths. A concrete next pair of candidates is the
20-variable / 80-clause exhausted leaf of case 73 for saved conditioning, versus
four unfinished augmented probes on the 29-variable / 120-clause leaf of case 30.
The 11-variable encoding-cap example has a previously established width-five
no-trigger obstruction; use different structure or explicitly deeper conditioning.
The previous split scheduler has completed its selected frontier and should not
be blindly rerun. Resume the new report through
`continue_cnf_saved_splits.restore_checkpoint`, preserving seven splits, 42 bases,
155 augmented blocks and all earlier sidecars. Lean and the older full-corpus
study are unchanged. Full dependency-local positive-plan verification is still
the dominant cost opportunity.

The encoding-cap source also exposes a concrete broader family to implement next:
the existing affine checker confirms two consistent equations and **one** leftover
eleven-literal clause (`encoding-cap-affine.json`). A particular affine solution
and nullspace basis determine whether any literal of that clause is compatible;
one compatible literal gives a model, while all forced-false literals give a
refutation. This ordinary linear-algebra argument avoids direct CNF expansion of
the affine relation. The new family checker and its integration are not yet
implemented; no additional coverage is claimed. Multiple interacting leftover
clauses retain the general SAT difficulty. Prioritize this exact structural
opportunity alongside the bounded cofactor/learning alternatives above.


## 2026-11-13: affine/one-clause family and the remaining non-affine frontier

The [checked affine/one-clause rule](affine-one-clause.md) raises structural
coverage **56/83 -> 57/83**, also without growth exceptions. It reuses triangular
rows to construct a particular solution and complete nullspace basis, checks the
full source partition and every vector, and either supplies a full CNF model or
proves that the sole remaining clause is forced false. More than one leftover
clause is outside this rule, not an UNSAT result. No new Lean refinement or
unrestricted-SAT bound is claimed.

All 29 selected open leaves were checked. The sole gain is case 0's encoding-cap
residual (11 variables / 49 clauses), closing its 14-variable / 132-clause original.
All **28 remaining selected leaves have zero directly extracted parity equations**.
This excludes a direct opportunity for the same rule on their current encodings,
not hidden affine structure. The next discovery target is the 20-variable /
80-clause exhausted leaf of case 73, compared with the four unfinished learned
candidates on case 30's 29-variable / 120-clause leaf. Do not repeat the unchanged
affine scan or the completed earlier split scheduler.

The selected-leaf pass costs 0.00599 s; the full pipeline costs 82.32152 s,
including 14.80944 s restoration and 64.60772 s preparation. The new family proof
is 1,056 compressed bytes; historical SQLite stays byte-identical at 769,847,296
bytes / 41,728 pattern nodes. All 1,869 reference nodes are preserved within 1,883.
Matched generated cases show 1.11--1.24x local exact-source reuse speedups, with
normalization and checks charged; a full nullspace representation can still use
quadratic bits. Complete positive-plan checking from actual dependencies remains
the largest measured runtime opportunity.

Twenty-one targeted tests and independent cold selection/coverage/reference
replay validate this step. The new cold check covers reachable inventory
obligations, not a new full scan of unrelated unchanged rows; the parent audit is
retained. Two diagnostic JSON key-comparison failures and their correction are
preserved. The old full-suite and 902/985 corpus results are unchanged.

Resume `experiments/results/cnf-affine-clause/report.json` through
`continue_cnf_affine_clause.restore_checkpoint` **and its `routes_for`**, preserving
all **five evidence lists**: rewrites, 42 learned bases, 155 augmented blocks,
seven splits and the new affine family record. Earlier lemma sidecars remain
separate and preserved. Using an older four-list route loader would lose the
newly checked closure.


## 2026-11-13: resume an original through its retained cofactor pair

The [original-frontier split](original-frontier-split.md) selects case 73's
20-variable / 80-clause / 285-literal leaf using support/literal order, ranks all
fourteen saved pairs and chooses variable 18. Ten new recognition states close
the true branch and reduce the false branch to **13 variables / 62 clauses /
219 literals** through binary-path deletion and five eliminations. Independent
reference proofs establish SAT of the source and both cofactors and verify
model lifting. Structural coverage stays **57/83**, also without growth exceptions;
the remaining leaf still needs a recognized decomposition.

That leaf has no directly extracted parity equation. Its already saved probes
cover variables **6, 9, 12 and 13**, while ordinary candidates **1, 4, 7 and 8**
remain untried. Test this single four-variable block before another conditioning
layer. Preserve a clear outcome if obtained, then compare newly available pairs
or source-proved augmentation. The older 18-base / 92-variable learned queue
remains available. Use the external split frontier to avoid restarting the
exhausted 20-variable parent; selected original routes expose a different view.

Local acquisition costs 0.04525 s, but the full pipeline costs 267.75550 s,
including 65.86672 s preparation, 107.92519 s full audit and 63.93178 s cold routes.
The two-trace matched control is one tiny resident sample and establishes no
robust timing advantage. SQLite adds 126,976 bytes to **769,974,272 bytes /
41,738 pattern nodes**. The immutable delta is 8,671 compressed bytes; sidecars
are additional. All earlier rows and 1,883 reference nodes remain preserved
(1,898 reference nodes now). A smaller live residual does not shrink the archive
or establish a polynomial expansion bound.

Twenty-seven targeted tests, full inventory audit and **164.80960 s** independent
cold replay pass, including source selection, both branch obligations, all five
evidence lists, baseline monotonicity, growth ablation, model lifting, immutable
preservation and no new discovery. The old full-suite and Lean results are
unchanged. The manuscript records this local structural progress and its costs.

Resume `experiments/results/cnf-original-split/report.json` through
`continue_cnf_original_splits.restore_checkpoint` and `routes_for`, keeping all
**five evidence lists**: rewrites, 42 learned bases, 155 augmented blocks,
**eight splits and one affine family record**. Earlier lemma sidecars remain
separate and intact. `frontier-profiles.json.gz` records the precise smaller
source and next variables; `open-originals.json.gz` retains the original/queue
mapping. Dependency-local verification of complete positive plans remains the
largest measured runtime opportunity alongside discovery of smaller residuals.

## 2026-11-13: forced continuation reduces the open split leaf to ten variables

The [probe continuation](original-frontier-probe.md) follows case 73's saved
split and tests the next four-variable candidate block on its 13-variable leaf.
The first attempt refutes variable 1 = false. Restricting the forced opposite
literal, two eliminations and binary-path deletion leave **10 variables /
44 clauses / 151 literals**, down from 13 / 62 / 219. Four new recognition states
suffice. Coverage stays **57/83**, also without growth exceptions; one acquired
structural leaf remains open and no child is pending.

That leaf has zero directly extracted parity equations and saved ordinary pairs
for **10, 3, 5 and 6**. The next ordinary candidate is **7**. Test it before another
split; if clear, retain the result and rank the saved cofactor pairs. Variables
are local to each normalized residual. Do not repeat the obsolete source's
remaining probes or use the original-frontier view to restart its larger parent.
The 18-base / 92-variable alternative learning queue remains retained.

Local acquisition costs **0.02000 s**, but the pipeline costs **282.11723 s**:
preparation 69.25253 s, full audit 115.65564 s and cold routes 65.40336 s dominate.
SQLite grows **57,344 bytes** to **770,031,616 bytes / 41,742 pattern nodes**;
the delta is **6,225 compressed bytes** plus sidecars. All old rows and 1,898
reference nodes remain preserved (1,906 reference nodes now). No global runtime
speedup, peak-RAM reduction, holdout gain or arbitrary-SAT bound is established.
Dependency-local verification of complete positive plans remains the largest
measured runtime opportunity.

Resume `experiments/results/cnf-original-probe/report.json` through
`continue_cnf_original_probes.restore_checkpoint` and `routes_for`, keeping all
**five evidence lists**: one rewrite, 42 learned bases, 155 augmented blocks,
eight splits and one affine family record, plus earlier lemma sidecars.
Twenty-nine targeted tests, the full inventory audit and **164.19006 s**
independent cold replay pass, with zero new discovery and unchanged reconstructed
bytes. Details are recorded in this checkpoint's `validation.json`.
The preliminary probe and corrected validator import failure are both retained.

## 2026-11-13: a completed probe pool and saved split close case 73

The [probe-and-split continuation](exhausted-probe-split.md) raises coverage
**57/83 -> 58/83**, also without growth-exception routes. The last ordinary
variable 7 is clear in both polarities. Ten saved traces cover all five binary
variables; the other five cannot start unit propagation. The source-bound
exhaustion certificate is not a SAT verdict. Ranking all five pairs selects
variable 10, with score **[1, 1, 9, 96, 10]**: its true branch reuses the empty-CNF
terminal, and seven new states close its nine-variable false branch through
probing, two eliminations, two binary-path reductions and a polarity change to
Horn form. Both plans complete the 48-variable / 204-clause original case 73.

All **nine saved splits** now have closed sources, with no open descendant or
pending child. The selected original queue retains **27 leaves across 25
originals**. Its smallest is **case 30, 29 variables / 120 clauses / 362 literals**,
with ordinary candidates **7, 10, 16, 18, 20, 21, 23, 28, 29** still available.
Compare the first four with the saved pair ranks and learned-clause route.
The selected pair in this run was already available before the new probe;
exhaustion is not a prerequisite for a split. The empty branch already witnesses
SAT, whereas acquiring both branches serves complete structural coverage. The alternative queue retains 18 bases / 92 candidates, including the
previous four augmented candidates on case 30. Use the original-input frontier
now; the current experiment intentionally requires an open split descendant.

Ordinary acquisition costs **0.00181 s**, exhaustion checking **0.00620 s**, pair
selection **0.04998 s** and cofactor acquisition **0.01667 s**. The full pipeline
costs **270.70538 s**, including 66.55717 s preparation, 108.42947 s full audit
and 64.45513 s cold routes. Saved two-trace replay is slower in the tiny matched
sample (0.000430 versus 0.000349 s fresh); no robust runtime comparison follows.
SQLite grows **90,112 bytes** to **770,121,728 bytes / 41,749 nodes**. The delta
is **5,411 compressed bytes**, plus sidecars. All prior rows and 1,906 reference
nodes survive (1,940 reference nodes now). Reference proofs independently establish
SAT and check model lifts. No new general tractability or minimum-cost claim is made.

Resume `experiments/results/cnf-probe-split/report.json` through
`continue_cnf_probe_split.restore_checkpoint` and `routes_for`, retaining all
five evidence lists: one rewrite, 42 learned bases, 155 augmented blocks,
**nine splits and one affine family record**, plus earlier lemma sidecars.
Thirty-eight targeted tests, the full inventory audit and **167.82586 s**
independent cold validation pass. Cold validation stages only the checked clear
window before replaying the original selection, then checks the complete child
checkpoint without fresh discovery;
its results and next-source mapping are retained in this checkpoint. Complete-plan
verification from actual dependencies remains the largest measured runtime gap.

## 2026-11-13: compare bounded lookahead before expanding another original

[The frontier-option comparison](frontier-option-comparison.md) retains a clear
ordinary continuation on case 30's 29-variable residual and exhausts its existing
augmented base with one further clear block. These results do not decide SAT or
exclude stronger inference. All twenty saved pairs are ranked before acquiring
children. Variable 24 was already preferred among the original sixteen pairs:
its false branch is the shared empty terminal; three new states reduce the true
branch from 28 variables / 114 clauses to **27 / 111**, via elimination and
binary-path deletion. Coverage remains **58/83**, including the growth ablation.
The empty branch witnesses SAT for the residual, separately from complete-plan
coverage. Literal count briefly grows during elimination.

Resume `experiments/results/cnf-frontier-comparison/report.json` with
`continue_cnf_frontier_comparison.restore_checkpoint` and `routes_for`, keeping
all five lists: 1 rewrite, 42 bases, **156 augmented blocks**, **10 splits**, 1
affine family, plus earlier sidecars. All prior rows and 1,940 reference nodes
survive (1,949 now). Forty-one targeted tests and the full audit pass; the cold
validator separately checks ranking using only staged clear evidence, then
checks the acquired delta, composition and reference models without discovery.
Independent cold replay passes in **176.26154 s**; its result is retained in
`validation.json`.

Acquisition takes **0.02748 s**; the pipeline takes **270.71536 s** and preflights
add **82.05829 s**. Independent validation is extra. SQLite grows **57,344 bytes**
to **770,179,072 bytes / 41,752 nodes**, with a **5,746-byte compressed delta**,
a 307-byte compressed learned block and other sidecars/reference data. Full
history preparation/checking dominates. The single matched trace sample is not
a robust or whole-solver runtime comparison; no peak-RAM or arbitrary-SAT bound
is established.

Next compare the new leaf's saved pairs **11, 5, 8, 15** with ordinary candidates
**19, 24, 9, 13**. Use the acquired split descendant, not the older source; its
exact key is in `frontier-profiles.json.gz`. It has 19 remaining ordinary
candidates and zero directly extracted affine rows. The wider queue now has
**17 ready learned bases / 88 candidates**. Do not repeat the exhausted older
learned base. Dependency-local complete-plan verification remains the principal
measured runtime gap.

## 2026-11-13: a failed literal avoids acquiring two new cofactor plans

[Forced continuation on case 30](frontier-forcing.md) reduces the open leaf from
**27 variables / 111 clauses / 342 literals** to **25 / 99 / 304**. The four saved
pairs all require two missing children. In the next ordinary block, variable 19
is clear and assuming normalized variable 24 false gives 21 unit reasons and a
contradiction. Its true restriction is acquired; binary-path deletion and one
elimination add three inventory states including the new unresolved terminal.
The proposed block stops before testing variables 9 or 13. Elimination increases
clauses and literals relative to its immediate input. Coverage stays **58/83**;
no new original or tractable family is closed, and a global minimum-cost claim
is not supported by comparing pair ranks alone.

The pipeline takes **277.21655 s**, including **0.02582 s** acquisition, 67.09237 s
preparation, 108.74312 s full audit and 67.28829 s cold routes. The direct preview
adds 0.00116 s of kernel work. SQLite grows **57,344 bytes** to **770,236,416 bytes /
41,755 nodes**; the compressed delta is **6,081 bytes**, with other artifacts
additional. All previous rows and 1,949 reference nodes survive (1,977 now).
The targeted 33-test suite, full audit and **174.55350 s** independent cold replay
validate the checkpoint; `validation.json` retains the separate replay checks.

Resume `experiments/results/cnf-frontier-forcing/report.json` through
`continue_cnf_frontier_forcing.restore_checkpoint` and `routes_for`, retaining
all five evidence lists (**1, 42, 156, 10, 1**) and earlier lemma sidecars. Use the
new split-frontier leaf, not its successful forced parent. Compare saved pairs
**5, 6, 8, 11** with the next ordinary block **13, 15, 7, 9**. There are 17 ordinary
candidates left at the new source, zero directly extracted affine equations,
and 17 ready learned bases / 88 candidates elsewhere. The next experiment should
batch bounded local continuation under one shared state allowance and compare
its evidence with the corresponding sequential prefix; a full reconstruction
and audit per window dominates local discovery. Dependency-local complete-plan
checking, measured batch savings and unrestricted resource guarantees remain open.


## 2026-11-13: batch ordinary continuation with a matched preparation control

[The bounded batch](frontier-batching.md) retains five clear probe blocks across
17 remaining ordinary candidates of case 30's 25-variable / 99-clause leaf.
A sixth advance detects exhaustion; no recognition state is admitted. All six
prefixes, final logical tables and coverage agree with a control that rebuilds
checked routes between advances while preserving the inventory cache, search
queue and common 32-state allowance. Coverage remains **58/83** and 21 saved
pairs can now support subsequent conditioning or common-consequence reuse.

Instrumented search is **0.31960 s** versus **5.46878 s**, including six snapshots
in each arm. Five avoidable route preparations cost **5.14561 s**. Initial
preparation is **65.62419 / 70.54924 s**; its single-run variation is not a batching
benefit. The pipeline, including both arms, takes **358.12190 s**. Full audit
(**111.99494 s**) and cold routes (**66.03018 s**) remain dominant. This is a
measured preparation saving on reused development data, not a general SAT-solver
speedup or an efficient complete partition.

SQLite grows **53,248 bytes** to **770,289,664 bytes** without adding pattern nodes
(41,755 total); one window and four continuation rows yield a **2,990-byte**
compressed delta. All previous results and the 1,977-node reference snapshot
survive. The targeted 37-test suite, full audit and independent replay validate
this checkpoint; detailed results and limitations are in the linked note.

Resume `experiments/results/cnf-frontier-batch/report.json` using
`continue_cnf_frontier_batch.restore_checkpoint` and `routes_for`; all five lists
(**1, 42, 156, 10, 1**) and earlier sidecars remain required. Use the retained
pair/rewrite diagnostics for the next expansion, rather than rerunning this
exhausted ordinary pool. The alternative learning queue has 17 bases / 88
candidates. Dependency-local complete-plan verification remains the major cost
gap, while finding a smaller certified decomposition remains the coverage gap.

The checked next-option ranking selects **variable 7**: its true cofactor is the
shared empty terminal, and its false cofactor (**24 variables / 94 clauses /
287 literals**) needs acquisition. This pair was available in the first new
window; requiring pool exhaustion would do avoidable discovery. No common-value
or equivalence rewrite is found among the 21 pairs. The four nonbinary variables
(2, 4, 12, 21) have unit-free restrictions, so single-assumption unit propagation
cannot start on them. Independent replay passes in **169.35837 s**. The retained
positive witness has **593 explicit steps**; measure its full dependency closure
before claiming a selective verification bound.


## 2026-11-13: acquire the missing branch of a retained pair

[The reused variable-7 split](reused-branch-expansion.md) shares the existing
empty true cofactor and acquires the false cofactor with three new recognition
states. Binary-path deletion and elimination reduce case 30's open leaf from
**25 variables / 99 clauses / 304 literals** to **23 / 93 / 288**. The intermediate
24-variable formula has 92 clauses and 281 literals, so elimination's support
reduction increases both other measures. Coverage remains **58/83**, also without
growth exceptions; no child is pending. Both cofactors are independently SAT,
with checked model transport. The unclosed structural plan is not an unknown
SAT verdict or a new tractability theorem.

Acquisition takes **0.02474 s** in a **271.17740 s** pipeline. Preparation costs
65.75065 s, full audit 106.37684 s and cold routes 63.97337 s. Reusing the chosen
pair avoids reacquiring its two propagation traces, but new child recognition
still reports 36 probe attempts. SQLite adds **49,152 bytes** to **770,338,816
bytes / 41,758 nodes**; immutable delta **4,841 compressed bytes**, with split and
other sidecars additional. All previous rows and 1,977 reference nodes survive;
the reference now has 1,998 nodes. The 37-test suite, full audit and independent
cold replay validate preservation and correctness.

Resume `experiments/results/cnf-reused-branch/report.json` with
`continue_cnf_reused_branch.restore_checkpoint` and `routes_for`, keeping all five
lists **(1, 42, 156, 11, 1)** and earlier sidecars. Compare the new leaf's saved
pairs with ordinary candidates **7, 9, 16, 17** before choosing the next bounded
step. Follow retained external splits; do not restart the exhausted parent.
Dependency-local checking of complete positive plans remains the dominant cost
opportunity; the retained 593-step witness still has unmeasured inherited
checking dependencies.

Cold replay passes in **171.36780 s**. The new leaf has saved pairs **5, 6, 11,
13**, each requiring two missing children; the best rank is **[2, 2, 20, 376, 5]**.
There is no common-value/equivalence rewrite among them and no directly extracted
affine equation. The wider queue retains **17 learned bases / 88 candidates**.
The exact source SHA-256 is
`a38c8326bbc493edae23be08aa73a85b288d74cf5a80dde578d126891e21ae92`.


## 2026-11-14: replay only the external dependencies of a positive proof

[Selected-route verification](selected-route-verification.md) replays the same
593-step certificate for 58/83 roots with the existing validators, loading only
selected external records and their required prefixes. In two cold repetitions
with reversed order, mean replay falls **35.72304 -> 30.35446 seconds (15.03%)**.
Both arms start with fresh verifier caches and check the same positive claim.
The comparator reconstructs all external routes; it is not a full archive audit
or the previous complete expansion pipeline.

Corrected to include the retained-policy verifier cache, the checking closure
falls **13,211 -> 11,955 pattern nodes**, and node JSON payload falls
**109,165,321 -> 97,225,536 bytes**. The original report counted only the current
view; timing samples already included both. Neither payload is a peak-RAM
measurement. Crucially, the selected replay still checks **11,362 nodes beyond
its 593 explicit steps**. Internal profiles, stored alternatives and summaries
remain recursively checked. Measure their successful semantic dependencies
before attempting a standalone positive checker; a short outer witness does
not establish cheap or compact complete checking.

All archive bytes and prior results remain unchanged; coverage remains 58/83.
This positive-only subset is not a complete discovery catalog, and omitted
routes prove no exclusion or UNSAT claim. The new six-test module checks lazy
prefix dependencies and tampering; matched cold replay disables fresh discovery.
The older expansion runners remain unchanged, so no full-pipeline reduction is
claimed. Resume the **23-variable / 93-clause** frontier from
`cnf-reused-branch/report.json`, preserving all five evidence lists **(1, 42,
156, 11, 1)**. Saved pairs **5, 6, 11, 13** and ordinary candidates **7, 9, 16,
17** remain the next discovery options. Detailed scope and reproduction commands
are in the linked note and `cnf-selected-routes/report.json`.


## 2026-11-14: expose retained proof steps and correct dependency totals

[Expanded positive coverage](expanded-coverage-dependencies.md) replaces the old
proof's implicit bases with explicit internal plans and exact retained-policy
references. The same 58 roots now have **2,748 ordered steps**, exposing **2,155**
hidden steps. Both conditioning branches, shared component occurrences and all
selected external rules survive. Independent cold replay passes with fresh
discovery disabled; the 57-test suite covers missing or forged dependencies.

The accounting audit found a separate prepared-policy cache omitted from the
previous dependency summary. Selected replay actually checks **11,955 nodes /
97,225,536 node JSON bytes**, including **1,697 prepared nodes / 8,610,646 bytes**.
Full-route replay checks **13,211 nodes / 109,165,321 bytes**. Timing samples had
included this work, so the prior 15.03% mean replay saving remains unchanged.
Historical reports are preserved; the new report records their corrected totals.

**9,207 checked nodes / 78,657,022 node JSON bytes** are outside the expanded
positive graph. They include primitive/external dependencies as well as history
and losing alternatives; they are not all proved removable. The next checker
must establish sufficient primitive premises before pruning them. Expansion
costs **0.26315 s** after checking; the graph is **777,176 compressed bytes** and
still depends on the full history. Cold expanded replay costs **34.50104 s**
versus **30.51477 s** for the old selected witness in this run, so this step makes
proof obligations explicit without an achieved runtime reduction.

Coverage, SQLite, every previous result and the 23-variable / 93-clause discovery
frontier are unchanged. Resume `cnf-reused-branch/report.json`, retaining all five
evidence lists **(1, 42, 156, 11, 1)**. The new report is a verification study,
not a new reconstructible discovery checkpoint or an unrestricted-SAT result.


## 2026-11-14: validate selected semantic steps without historical search replay

[Hybrid primitive replay](positive-primitive-replay.md) validates the unchanged
2,748-step graph for the same 58/83 roots. It handles 2,687 internal steps directly;
five subsumption steps and 56 external routes retain the original validators.
Exact CNF/configuration/depth bindings, complete resolvents, source-bound probe
reasons, retained references, component multiplicity and both conditioning
children remain required. Positive results never enter historical validation
caches: they do not certify search ranking, failed recognizers or losing plans.

Two matched cold repetitions in reversed order reduce mean replay from
**30.15238 to 2.71821 seconds (90.99%)**. Full historical checking falls
**11,955 -> 471 nodes**, including both policy views; distinct inventory rows
read fall **11,955 -> 2,797**. The old caches retain 97,225,536 node JSON bytes;
the hybrid's historical caches retain 3,096,763 bytes, with a further 18,568,514
bytes read directly for graph steps. These are logical payloads, not peak RAM.
The 56 external routes and their 25 ordinary/26 learned prefixes remain checked.

The warm regression is preserved: **0.25349 -> 1.88878 seconds** on average,
because direct transformations are revalidated rather than cached. Restoring
history and sidecars takes **20.91624 seconds**, now the larger preparation cost.
A sufficient selected-proof bundle plus explicit open-frontier dependencies is
the next integration target; a partial catalog cannot prove exhaustion. Older
expansion runners and complete archive audits are unchanged.

All **132 relevant tests** pass, including 512 two-variable clause subsets and
504 applicable normalized eliminations checked against exhaustive semantics,
changed bindings/reasons, missing resolvents and branches, retained references,
fused closures, projections and external evidence. The matched run disables
fresh recognition/discovery and confirms byte-identical SQLite and logical table
digests. The archive remains **770,338,816 bytes / 41,758 nodes**, all previous
results survive, and no new SAT family, Lean refinement or general polynomial
bound is asserted.

Resume discovery from `cnf-reused-branch/report.json` with all five lists
**(1, 42, 156, 11, 1)**. The 23-variable / 93-clause leaf, saved pairs **5, 6, 11,
13**, next ordinary candidates **7, 9, 16, 17**, and 17 learned bases / 88
candidates are unchanged. The new `cnf-positive-primitives/report.json` is a
verification study, not a discovery checkpoint.


## 2026-11-14: standalone data for positive proof replay

[The positive data bundle](positive-proof-bundle.md) captures exact SQL reads
from fresh checking caches, retains all five evidence lists, and binds the
ordered proof to separately supplied source/configuration claims. It includes
**2,797 pattern rows and 82 external-record rows**. Consumers build a new
read-only temporary database and rerun semantic checking; missing premises,
unused SQL rows, duplicate identities, changed claims and invalid scope fail.
No file digest or saved closure flag replaces the proof checks.

Independent processes outside the repository's working directory replay the
same **58/83 roots / 2,748 steps**, with lineage restoration disabled. Two
matched repetitions in reversed order reduce mean complete cold process time
**23.95282 -> 3.03614 seconds (87.32%)**. Semantic replay remains about 2.7 s;
the gain comes from preparation. The artifact is **3,169,051 compressed bytes**
and rebuilds **40,538,112 bytes** of temporary SQLite instead of 770,338,816.
The original archive is unchanged, so this adds persistent storage while reducing
cold working data. No peak-RAM reduction is claimed.

Production still pays **20.82422 s restoration, 2.78123 s capture, and 1.53465 s
serialization/compression**, plus integrity and diagnostic work. The complete
study, including producer and four consumers/controls, takes **80.64054 s**.
All **139 relevant tests** pass and the preceding artifacts remain unchanged.
The earlier warm-replay regression is not addressed by this data packaging.

This is positive-only data, not a discovery checkpoint or complete catalog.
Next establish source-local frontier dependencies and explicit completeness and
admission contracts: a row absent from the bundle is not necessarily a new state
or evidence of exhaustion. Keep full history authoritative and preserve all new
deltas. Resume discovery from `cnf-reused-branch/report.json`, retaining evidence
counts **(1, 42, 156, 11, 1)**. The 23-variable / 93-clause source, saved pairs
**5, 6, 11, 13**, next ordinary candidates **7, 9, 16, 17**, and wider 17-base /
88-candidate queue are unchanged. No new family, SAT verdict, Lean refinement or
unrestricted polynomial bound is established.


## 2026-11-14: source-local ordinary expansion and exact historical membership

[The source-local path](source-local-expansion.md) now advances the open
23-variable / 93-clause source without preparing a complete route catalog or
copying all history. Each local miss consults a pinned, read-only authoritative
snapshot; old nodes and saved prefixes pass their original validators, and every
insert checks authoritative membership. New-row metadata separates imported
premises from novel records. The partial maps cannot enumerate global routes.
A missing local row therefore never establishes novelty or stream exhaustion.

The matched single-block workers produce identical records, discovery counts
and byte-identical deltas. Mean complete worker process time falls **10.99932 ->
0.12683 s (98.85%)**, including preparation and delta export. Working SQLite
falls from **770,347,008 to 94,208 bytes**, but the separate full authority is still
required. First restoration costs **20.59393 s**; merge costs **0.10878 s** and
cold delta checking **0.06109 s**, outside that worker comparison. Probing itself
is slightly slower. The full four-worker study takes **45.50471 s**. Two reversed
samples share OS caches; this is no peak-RAM or complete SAT-solver speed claim.

The saved window checks both assumptions for **7, 9, 16, 17** and is clear. It
adds one record, no pattern nodes and no closure edge; coverage stays **58/83**.
History becomes **770,347,008 bytes / 41,758 pattern nodes**. Its **2,025-byte
compressed delta** merges idempotently and cold-checks, with all parent bytes
preserved. All **146 relevant tests** pass, including omitted-state reuse,
checked prefix restart, bounded exhaustion, forced pending work, shared admission,
rollback, changed identities and corrupt deltas. No new Lean refinement or
unrestricted complexity result is claimed.

Resume through `continue_cnf_source_local.restore_checkpoint` from
`experiments/results/cnf-source-local-checked/report.json`, retaining the five
lists **(1, 42, 156, 11, 1)**. The preliminary `cnf-source-local/` run is preserved
with an invalid-metadata note and is not a checkpoint. Next ordinary candidates
are **18, 21, 22, 23**, compared with saved split pairs **5, 6, 11, 13** under one
allowance. The learned queue remains 17 bases / 88 candidates. Source-local split
and learned dependencies, global selection and amortizing restoration remain
open; the ordinary-stream API does not provide their completeness contracts.


## 2026-11-14: source-local forced reduction and global recomposition gap

[Forced source-local expansion](source-local-forcing.md) advances the saved clear
prefix and proves **source variable 22=true**. The block checks both assumptions
for 18 and 21, then derives a conflict under 22=false. Fourteen unit reasons and
the conflict are checked. The exact target shrinks **23 variables / 93 clauses /
288 literals -> 22 / 88 / 272**, with one admitted unresolved node and no pending
acquisition. Coverage remains **58/83**, and the 2,748-step positive proof replays.
Reference solving confirms source and target SAT, with a checked lifted model;
all 1,998 former reference nodes survive among 2,012 verified nodes.

Eager and source-local workers produce identical records, ordinary probe counts,
admitted identities and byte-identical deltas. Two reversed fresh-process trials
reduce mean one-block process time **10.03384 -> 0.13717 s (98.63%)**, including
preparation and export with an available authority. Actual advance/recognition
is slightly slower. Local SQLite is **126,976 bytes**, but still depends on full
history. Initial reconstruction costs **21.99791 s**; global preparation costs
**6.47823 s**, and global composition/checking costs **55.48722 s**. The full
four-worker study takes **115.19078 s**, excluding the unmeasured exploratory
propagation used for adaptive selection. This is no complete SAT-solver or
peak-RAM claim. Global checking caches hold 22,603 nodes / 191,717,696 node-JSON
bytes, exposing the next maintenance cost.

The **4,447-byte compressed delta** adds one continuation and one pattern node.
Full history grows by **24,576 bytes** to **770,371,584 bytes / 41,759 nodes**;
parent records are unchanged and merge is idempotent. All **148 relevant tests**
pass. A fresh full checkpoint reconstruction checks the new records, table digests
and positive proof. No new Lean refinement, tractable category or unrestricted
construction bound is claimed.

Resume via `continue_cnf_local_forcing.restore_checkpoint` from
`experiments/results/cnf-local-forcing/report.json`, retaining all five lists
**(1, 42, 156, 11, 1)**. The new leaf has SHA-256
`545c51d457452dc1fd3dec970e5eadc1f85ba4012c889be2164277966968bf29`.
Next ordinary candidates are **16, 18, 21, 22**, in new canonical coordinates
(new 22 is old 23); saved split pairs rank **13, 5, 6, 11**. The learned queue
remains 17 ready bases / 88 candidates. Next investigate those discoveries and
exact incremental coverage maintenance with a complete reverse-dependency index;
partial catalogs or stale negative caches must not substitute for that contract.


## 2026-11-14: incremental finite coverage and the cold-cost boundary

[The complete coverage index](incremental-coverage.md) updates the affected
reachable rules after the saved forced append. Across full and without-growth
controls, four source-option checks replace 25,605 source visits. Warm composition
and original proof checking average **0.26146 -> 0.03949 seconds**; including the
shared **0.94030-second** complete external-route refresh gives an indicated
**18.47%** saving. The two full-control times vary substantially. Most of the old
55-second cold cost is historical semantic validation, already avoided by warm
verifier caches; do not attribute all of that difference to incremental closure.

The new index preserves both split obligations and duplicate premises, propagates
changed negative coverage results, and handles existing pending routes that become
available after target admission. It requires immutable historical pattern rows,
a fixed policy and a complete checked external catalog. Removed or rebound rules
require rebuilding. Cold loading recomputes closure and audits every reachable
option, rather than trusting persisted negative flags.

First index construction costs **55.68532 s**. Cold index replay is **64.41089 s**
versus **62.62709 s** for full recomposition: a retained regression. Both validate
22,603 historical nodes. Full snapshot serialization costs **7.96452 s** and adds
**11,241,021 compressed bytes / 94,113,609 raw JSON bytes** for two graphs, with
most source keys duplicated. No peak-RAM reduction is established. All **156
relevant tests** pass, including exhaustive graph/base combinations and real
pending-target activation; independent cold replay and full composition agree.

No new recognition state or structural coverage is acquired by this maintenance
study: coverage remains **58/83**, full history **770,371,584 bytes**, and the active
leaf **22 variables / 88 clauses**. The new index artifact is in
`experiments/results/cnf-incremental-coverage/`; discovery still resumes from
`experiments/results/cnf-local-forcing/report.json` through
`continue_cnf_local_forcing.restore_checkpoint`, preserving all five evidence lists
**(1, 42, 156, 11, 1)**. Next advance ordinary candidates **16, 18, 21, 22** or saved
split pairs **13, 5, 6, 11** in a bounded warm session with one admission allowance.
Complete route refresh, cold catalog revalidation and full-snapshot persistence
remain costs. Use the reusable graph for actual discovery before another isolated
verification optimization; no unrestricted construction claim follows.


## 2026-11-14: warm discovery batch reaches another original through 2-CNF

[The eight-step discovery batch](warm-expansion-batch.md) raises structural
coverage **58/83 -> 59/83**, closing original case **1189**, a 48-variable /
204-clause development input. A forced value on the 22-variable source exposes
five binary-implication path deletions and six eliminations, reaching a
15-variable / 55-clause leaf. Its remaining ordinary probes are clear; a saved
split on local variable 4 closes both cofactors through 2-CNF terminals. Both
branches independently check SAT. Closure propagates through 65 sources per
coverage graph, reusing retained ancestors. This is one observed interaction of
existing transformations, not a new unrestricted tractability guarantee.

The session consumes **21/32 state admissions** without resetting between eight
steps or between the two split branches. It retains **21 new pattern records,
two windows, five continuations and one split sidecar**. The database delta is
**15,484 compressed bytes**; full history grows by **335,872 bytes** to
**770,707,456 bytes / 41,780 pattern nodes**. All previous rows remain, and merge
is idempotent. The reference archive preserves all 2,012 old nodes and checks
2,041; the expanded positive proof now has 2,828 steps. All **160 relevant tests**
and fresh checkpoint reconstruction pass.

Actual acquisition costs **0.11884 s**, eight full route refreshes **7.59057 s**,
and warm composition/checking **1.30709 s full / 0.30604 s incremental**. Including
selection, acquisition and refresh gives an indicated **11.00%** saving, with
substantial first-control timing variation. Initial reconstruction, preparation
and complete catalog audit cost **91.13181 s**; the whole study costs 122.01047 s.
Saved split-trace replay is slower on this one pair (0.000719 versus 0.000452 s).
These costs and the absence of a peak-RAM bound remain explicit.

Resume **`experiments/results/cnf-warm-batch/report.json`** through
`continue_cnf_warm_batch.restore_checkpoint`, preserving all five evidence lists
**(1, 42, 156, 12, 1)**. The retained split frontier is now empty, but **24 original
inputs remain structurally uncovered**. Do not rerun only that empty selector.
Use `continue_cnf_original_splits.select` / `selected_frontiers` for another
original, or compare the **17 ready learned bases / 88 candidates**. The smallest
ready base has 33 variables / 359 literals, eight candidates left at offset 24,
and identity `1ad496f104725f62b5d8f754633a96c47aac13064bc6bf977b2f79001dfbde24`.
Test transfer of the restriction/implication/elimination/split pattern while
preserving one admission allowance. Complete-route maintenance remains the
largest repeated warm cost; cold auditing and persistence are still substantial.


## 2026-11-14: another original exposes a closed-cofactor scheduling gap

[The original-frontier batch](original-warm-expansion.md) selects case **1445**,
following its **33-variable / 121-clause / 359-literal** residual. Two saved splits,
three binary-path reductions and two eliminations leave one open **29 / 103 / 307**
residual with **7/32 admissions**. Both splits reuse the same earlier empty-CNF
terminal. Coverage remains **59/83**: part of the transformation sequence transfers,
but this batch does not close another original. All 74 new external probes are clear.

The selected split traces already existed in the immutable source nodes. Ordinary
exhaustion nevertheless consumed seven clear blocks before those two splits;
their full route refreshes cost **6.73336 s**. Compare earlier selection of a
known closed-cofactor pair against continued probing, including the possibility
of a cheaper forced reduction. This is an identified opportunity, not a measured
counterfactual speedup or a guarantee of such a pair for every CNF.

Discovery/acquisition totals **0.20427 s**, while twelve complete route refreshes
cost **11.55914 s**. Full/incremental warm composition and checking cost
**1.38586 / 0.47716 s**; with shared selection, acquisition and refresh, the indicated
saving is **6.80%**. Initial reconstruction and complete preparation remain
**94.52082 s**; the whole study costs **129.39795 s**. The **14,150-byte compressed
delta** preserves seven patterns and ten probe blocks; two split sidecars are
added. Full history is **770,924,544 bytes / 41,787 patterns**, growing by 217,088
bytes. Previous rows and all 2,041 reference nodes survive; 2,075 reference nodes
and the unchanged 2,828-step positive proof check. All **176 relevant tests** and
independent reconstruction with new recognition disabled pass.

Resume **`experiments/results/cnf-original-warm/report.json`** through
`continue_cnf_original_warm.restore_checkpoint`, with evidence counts
**(1, 42, 156, 14, 1)**. The new selector resumes retained obligations first, then
selects uncovered originals if that frontier is empty. It follows selected paths,
not all possible decompositions. The active leaf SHA-256 is
`ef925b9a7d10a3bab64accecd2ce12015dfa400b13bc949f39781e28c55069f8`.
Six ordinary candidates remain at offset 12: **18, 20, 23, 24, 28, 29**. The best
saved split is **local variable 12**, with one closed child and one missing
28-variable / 281-literal cofactor. Test that reuse opportunity next, retaining
case 1189 as a contrasting forced-reduction control. No unrestricted construction,
peak-RAM or new Lean guarantee is established.


## 2026-11-14: early closed-cofactor reuse helps one case and costs another

[The matched policy comparison](early-closed-expansion.md) tests using an already
checked closed cofactor before fresh ordinary probes. On case **1445**, early reuse
reaches the same state-budget boundary in **6 rather than 8 advances**, avoiding
12 assumption attempts. Expansion time falls **8.08296 -> 6.27974 s (22.31%)**;
complete worker time falls **20.70618 -> 17.90584 s (13.52%)**. Both arms enter the
same 32 state identities, store identical pattern payloads and choose identical
split records. Acquisition itself is slower because of extra candidate checks.

On the earlier forcing case **1189**, both policies preserve the same successful
8-step / 21-state proof, but early search takes **8.00118 versus 7.87241 s** for
expansion: a **1.64% regression**. It ranks 94 pairs versus 15, with eight misses.
These are single paired development runs, not independent holdout estimates or
a universal speedup. Saved forcing and unfinished pairs retain priority; both
children remain mandatory for structural coverage.

The current case reaches a **27-variable / 93-clause / 287-literal** source.
Its split on local variable **4** closes the false **22 / 72 / 211** cofactor
through 24 states, ending in a polarity transformation to a **6-variable Horn
terminal that is not 2-CNF**. The true **23 / 70 / 196** cofactor remains pending:
four more states were entered before the 32-state allowance ended, without
completed rows for those four states. Thus 32 admissions yield 28 new stored
patterns. Resume that exact target; the limit is not evidence of intrinsic hardness.

Both policies' results, including the regression, are preserved and merged into
current history. Each comparison arm has its own allowance; the union is not a
single 32-state experiment. Coverage remains **59/83**. The combined **19,191-byte
compressed delta** adds 28 patterns and six probe blocks, with two new split
sidecars. Full history is **771,342,336 bytes / 41,815 patterns**, growing by
417,792 bytes. All previous rows and all 2,075 reference nodes survive; 2,115
reference nodes and the unchanged 2,828-step positive proof check.

All **181 relevant tests** and independent reconstruction of all four arms pass.
Current/control reconstruction costs **32.97981 / 25.34922 s**; final complete
route preparation and all-original coverage checking cost **7.44994 / 60.00692 s**.
The full study costs **227.90943 s**. No peak-RAM, new Lean refinement or unrestricted
construction bound is supplied.

Resume **`experiments/results/cnf-early-closed/report.json`** through
`compare_cnf_early_closed.restore_checkpoint`, preserving evidence counts
**(1, 42, 156, 16, 1)**. Pending target SHA-256:
`69d0f3cad2b4d527495373e3fecf905d0c538d98adb833dbd0373598cfb0280e`;
split source SHA-256:
`6be85c519f3e56d3096ab3e1ed2ad63597d70459193d435d885457fca290ca39`.
Resume the pending true branch before another ranking search. Then investigate
incremental candidate checks with explicit invalidation for new traces, admitted
targets and changed coverage. Do not rerun all four comparison arms to continue.

## 2026-11-14: resume the pending cofactor and complete another original

[The exact saved split resumes](pending-warm-expansion.md) without reranking its
27-variable parent. Its closed false cofactor uses zero admissions. The true
23-variable cofactor uses twenty, ending at a seven-variable Horn and zero-valid
terminal after four probes, four binary-path deletions, ten eliminations and a
polarity transformation. It is not 2-CNF. Both branches now close, raising
structural coverage **59/83 -> 60/83**; the reference result for original case
1445 is SAT. All sixteen retained splits close, but 23 originals remain uncovered.

Four of the twenty entered states were unfinished at the previous cap and are
recomputed. All twenty now have completed rows. No previously completed identity
is admitted again. This measures a remaining persistence gap: local reduction
work on unfinished recursive ancestors is not checkpointed. A future pending
representation must preserve checked obligations without asserting their closure.

Acquisition takes **0.05998 s**, complete route refresh **0.98680 s**, and initial
reconstruction/preparation **103.25725 s**. The full producer takes **127.60236 s**.
The **11,805-byte compressed delta** adds twenty patterns and no external probe
blocks. Full SQLite grows **249,856 bytes** to **771,592,192 bytes / 41,835 patterns**.
The positive proof has **2,948 steps**, and all **2,115** earlier reference nodes
remain among **2,135**. All prior rows and experimental comparisons are preserved.

Resume `experiments/results/cnf-pending-warm/report.json` through
`continue_cnf_pending_warm.restore_checkpoint` with evidence counts
**(1, 42, 156, 16, 1)**. The next selected original is case **1304 / index 52**,
with a **34-variable / 148-clause / 490-literal** leaf; local variable **34** is
its last ordinary candidate at offset 12. Test transfer of the reduction chain
while amortizing complete preparation across useful steps. Neither this new
coverage nor an empty retained frontier establishes efficient arbitrary SAT.

## 2026-11-14: conditioning transfers through refutation and zero-valid structure

[Two warm advances](transfer-1304.md) close case **1304 / index 52**, raising
structural coverage **60/83 -> 61/83** in both views. On its 34-variable residual,
the last ordinary candidate is clear. A saved split on local variable **32** then
uses **10/32 admissions**: three failed-literal reductions refute its false
cofactor, while six reductions reach a **12-variable / 18-clause / 40-literal
zero-valid** SAT terminal on the true branch. The latter is neither Horn,
dual-Horn nor 2-CNF. Both branch answers and the SAT model lift are independently
checked. All seventeen retained splits close; 22 originals remain uncovered.

This exhibits a further reuse opportunity: the refuted cofactor proves a forced
value at its parent. The current checkpoint retains the split and branch proofs;
it does not introduce a new inferred-unit route. Reusing that value would require
the negative proof and exact source/transport binding, not a structural closure
bit. The two closed SAT branches in case 1445 show why that distinction matters.

Acquisition plus ranking costs **0.20118 s**, complete route refresh **2.01995 s**,
and initial reconstruction/preparation **106.78542 s**. The whole producer takes
**133.16301 s**. The early policy ranks 50 pairs, including seventeen immediately
rechecked after ordinary exhaustion; this is an avoidable candidate-maintenance
cost, subordinate to cold preparation. Two external assumption attempts and
nineteen retained internal assumption traces must be accounted for separately.

The **9,914-byte compressed delta** adds ten patterns and one continuation, plus
one split sidecar. Full history grows **122,880 bytes** to **771,715,072 bytes /
41,845 patterns**. All 2,135 earlier reference nodes remain among **2,259**, and
the expanded positive proof has **3,043 steps**. Cold reconstruction checks all
original coverage flags, exact next selection and reference proofs without fresh
recognition, taking **109.00529 s**.

Resume `experiments/results/cnf-transfer-1304/report.json` with
`continue_cnf_pending_warm.restore_checkpoint`, evidence counts
**(1, 42, 156, 17, 1)**. Next: case **1299 / index 48**, selected leaf
**36 / 162 / 517**, ordinary candidates **33, 34, 36** at offset 12. No currently
saved pair has a present child root; variable **17** has the best size rank.
These are adaptive development results, without a general expansion bound.

The next saved candidates expose a ranking tradeoff: variable **17** gives
34- and 32-variable children (927 total literals), while variable **1** gives
16- and 35-variable children (617 total literals). The latter's smaller branch
could be useful, but neither candidate has been acquired. Compare them under
matched allowances after the remaining probes, retaining both branch obligations.
All **181 relevant tests** pass for this checkpoint.

## 2026-11-14: matched first splits separate storage from completion cost

[Case 1299's matched comparison](split-cost-1299.md) retains thirteen new patterns
for initial variable 1 versus twenty-nine for variable 17. Each starts from the
same seed after six clear ordinary attempts, with twelve advances and a shared
32-state budget. Two repetitions reverse the arm order and yield identical
logical results. Compressed arm deltas are **15,849 vs 28,842 bytes**, but mean
expansion is **12.72181 vs 12.72706 s** and neither source closes. The runtime
comparison changes direction across repetitions; the smaller arm's complete
worker is **3.03% slower**. Complete route refresh consumes about **94%** of warm
expansion. The smaller acquired representation is no proof of a faster complete
solution or a minimum-cost split.

Both paths expose SAT terminals on one first cofactor: **5 / 5 / 10** is Horn,
2-CNF and zero-valid; **5 / 7 / 16** is Horn and zero-valid, but not 2-CNF. On the
other side, a later split refutes one cofactor through two probe reductions,
reusing the same empty-clause terminal. The remaining leaves are **28 / 110 / 351**
and **29 / 108 / 337**. Both have exhausted ordinary probes, with 21 clear pairs
and no candidate child presently acquired. Similar open leaves suggest checking
exact shared structure; they do not yet have a certified equivalence or transport.

Coverage stays **61/83** in both views. The preserved union has 42 unique new
patterns, 21 probe blocks and four split records; it is not one 32-state run.
The **43,317-byte compressed delta** grows full history by **884,736 bytes** to
**772,599,808 bytes / 41,887 patterns**. The positive proof remains 3,043 steps.
All 2,259 earlier reference nodes remain among 2,605. All **181 regression tests**
and the independent **214.315 s** audit pass, including exact seed/arm replay,
original closure flags, next selection and reference checking without fresh
recognition or reference solving.

Resume `experiments/results/cnf-split-cost-1299/report.json` through
`compare_cnf_split_cost.restore_checkpoint`, evidence counts **(1, 42, 156, 21, 1)**.
The next selected 28-variable source is
`dd04e43d15b115ab5d60b5b4aef44d03001fcfe6910263b218b5f35776ed70ab`;
its current best rank is **[2, 2, 26, 571, 17]**. Continue that obligation while
investigating shared structure with the alternative and incremental/deferred
catalog refresh. Keep decision witnesses, reference answers and structural
coverage separate. The complete producer costs **252.67688 s**; retained disk
bytes are not peak RAM, and no arbitrary-SAT efficiency bound follows.

## 2026-11-14: exact projection reuses a completed alternative

[The two leaves are connected by a certified projection](projection-bridge.md).
Eliminating variable 16 from **29 / 108 / 337** checks ten opposing clause pairs
and gives **28 / 111 / 356**. Removing one clause subsumed by `[-19, 5]` yields
the exact retained **28 / 110 / 351** target. The ordinary two-clause growth
budget rejects the intermediate result; the checked final target satisfies it.
This establishes existential equivalence with a bound variable transport, not
similarity or an inferred SAT/UNSAT label.

Both modes complete the same two leaves from independent identical seeds. Two
reversed repetitions use **25 vs 13 completed new states** and **7 vs 6 advances**
for independent vs bridge completion. Including **0.00691 s** of bridge discovery,
mean warm expansion falls **15.09%** and complete worker time **6.99%**. The bridge
adds **1,468 compressed bytes**; the pattern/probe delta plus that route is
**13,170 vs 18,956 bytes**. These are local development measurements, with shared
OS caches and no unrestricted bound or peak-RAM claim.

The retained union closes original **1299 / index 48**, raising structural
coverage **61/83 -> 62/83** in both views. It stores all 25 new patterns, four
probe blocks, three split records and the bridge. Full history is **772,972,544
bytes / 41,912 patterns**; its positive proof has **3,104 steps**. All 2,605 old
reference nodes remain among 2,921. Every source of the 24 saved split records now closes; 21
originals remain uncovered. The complete four-arm pipeline takes **219.34858 s**,
including **49.62108 s** of restoration and **67.16398 s** of final global checking.

Resume `experiments/results/cnf-projection-bridge/report.json` through
`compare_cnf_projection_bridge.restore_checkpoint`, preserving the five evidence
lists **(1, 42, 156, 24, 1)** **and** the separate `bridges` archive. Build routes
with `compare_cnf_projection_bridge.routes_for(h, evidence, bridges)` and check
extended positive proofs with `cnf_projection_bridge.verify_positive`.
The next original is **1298 / index 47**, leaf **37 / 151 / 455**, source SHA-256
`dd822fabc78af1efd220882ae9ead41593645ea916f4753c13b000b080a162b7`.
Next: recognize converging projections against retained structure before separate
acquisition, including final subsumption in the growth decision. Indexing,
failed proposals, arbitrary renaming and complete route refresh remain open costs.

## 2026-11-14: automatic projection target discovery and a bounded miss

[The new proposal catalog](projection-lookup.md) indexes **19,841 current-policy
formulas** by **17,801 minimal-clause signatures**. It recovers the previous
bridge without a supplied target, including the target's two redundant clauses.
Every hit still needs the original exact projection/subsumption checker and a
justified target proof. All **23 unresolved frontier sources** miss this bounded
search; coverage stays **62/83**, and the solver authority is unchanged.

Three alternating repetitions query 24 sources, including the known control.
Indexed discovery takes **0.87112 s**, versus **1.55276 s** scanning the same
prepared signatures. Construction costs **14.42661 s**, with **28,110,848 bytes**
of extra SQLite storage (**23,149,996 compressed bytes**). These are lookup
measurements, not demonstrated total expansion savings. Of 967 variable
proposals, 95 exceed the opposing-pair cap and 845 exceed final growth even after
subsumption; just 27 reach lookup. Only the known control has an acquired match.

Next: acquire the selected 37-variable residual's **variable-13** projection
within a bounded, matched comparison. Subsumption reduces its raw **154 clauses**
to **153 on 36 variables**, satisfying final growth two, but no acquired matching
target exists. Preserve the next ordinary probes **15, 18, 19, 20**. The exact
candidate is archived in the new study's `selected-diagnostics.json.gz`. Keep the
global index optional until broader reuse justifies its preparation and space.
Resume the unchanged `cnf-projection-bridge/report.json` authority with all five
evidence lists and its separate bridge archive. New catalog and negative results
are preserved in `experiments/results/cnf-projection-lookup/`.

## 2026-11-14: bounded projection acquisition closes a case but loses on cost

[Acquisition of the saved candidate](projection-acquisition.md) now closes
original **1298 / index 47**, raising structural coverage **62/83 -> 63/83** in
both views. Source **37 / 151 / 455** projects by local variable **13** to
**36 / 153 / 470** after one checked subsumption deletion. Pending acquisition
cannot become a bridge, and the helper preserves one shared admission budget.

Two reversed repetitions compare ordinary continuation with projection from
independent identical seeds, with **12 advances / 32 states** each. Both close
the source. Ordinary uses **4 advances / 8 new states / 4.45329 s** expansion;
projection uses **8 / 9 / 8.70178 s**. Complete worker means are **16.62221 vs
21.45978 s**. External continuation needs **20 vs 44** assumption attempts.
Full route refresh costs **4.05191 vs 8.15891 s**, over 90% of expansion.
The smaller formula is more expensive here; the prior successful bridge reused
an already acquired target. Candidate discovery is charged in the preceding
study, not repeated in these conditional means.

Both paths select the same variable under the projection map, source **22** /
target **21**. The false cofactor is refuted after three failed-literal reductions;
the true cofactor reaches the same five-variable disjoint-component key after
two reductions. These paths and independent reference witness lifts are checked.
Both split pairs already occur in their respective initial pattern records,
suggesting an earlier saved-pair policy as the next matched test. Transferring
unit-propagation traces or unsuccessful searches across projection still needs
additional justification.

The union preserves **14 new patterns**, eight continuation blocks, one probe
window, two split records and the new bridge. Three new exact keys are shared
between the arms. Full history is **773,255,168 bytes / 41,926 patterns**; the
union delta is **16,475 compressed bytes** and the positive proof has **3,145
steps**. Both bridge targets and all 26 retained split sources close. Twenty
originals remain uncovered. Independent cold replay takes **221.51064 s**, with
fresh recognition and reference expansion forbidden; all **3,022 reference
nodes**, both repetitions, global coverage and resumable selection check.
All **199 relevant tests pass**.

Resume `experiments/results/cnf-projection-acquisition/report.json` with
`compare_cnf_projection_acquisition.restore_checkpoint`, preserving five evidence
lists **(1, 42, 156, 26, 1)** and its separate two-bridge archive. Report SHA-256:
`d865c287709cccdd0af56c1a23a564618e369be41fd4e971c21c0834b3510b2a`.
Use the bridge-aware `routes_for` and `cnf_projection_bridge.verify_positive`.
The new `projection_frontier` sidecar has two closed targets and no leaves.

Next original: **1160 / index 29**, selected **37 / 151 / 456** leaf, SHA-256
`614772f5cb0f59835870e117b1653b225e008eb44416371335350a725cac6149`.
Its next ordinary variables are **13, 15, 16, 17**; sixteen saved pairs have no
acquired candidate child root, with best rank **[2, 2, 35, 794, 19]**. Despite
similar dimensions, its normalized clause set shares no exact clause with the
completed leaf. Prioritize existing split evidence and incremental route
maintenance while continuing broader structural discovery. Neither a minimum-cost
policy nor an unrestricted SAT resource bound has been established.

## 2026-11-14: early saved-pair selection improves both matched cases

[The new scheduling comparison](early-saved-expansion.md) raises structural
coverage **63/83 -> 64/83**, closing original **1160 / index 29**. Saved clear
pairs already carry checked restrictions for both polarities; exhausting the
ordinary probe pool is not required for their correctness. `EarlySavedExpansion`
uses the best existing pair immediately, preserving pending/known-forcing
priority, both child obligations and one shared admission budget. The ordinary
policy already permits early pairs with closed children. Neither uses reference
answers or interprets a clear probe as a SAT certificate.

Two reversed repetitions per case use identical independent seeds, twelve
advances and 32 states. On case 1160, the same sixteen new keys require **2 vs 12
advances**; expansion falls **13.62996 -> 2.24986 s** and complete worker time
**26.38845 -> 14.69517 s** (**44.31% lower**). Extra external assumption attempts
fall **80 -> 0**, while recognizer-internal probing remains charged. Both paths
split source variable **19**, expose binary implications and elimination on its
false branch, then split the remaining **34 / 135 / 404** leaf on local variable
**14**. That split has a refuted branch and a SAT branch ending in **6 / 7 / 14
2-CNF**, neither Horn nor dual-Horn. The first split's true branch reaches the
retained empty-CNF terminal. Both first-level branches are independently SAT;
full structural classification remains distinct from earliest SAT decision.

On historical forcing control **1189**, reconstructed from its older seed,
complete worker time falls **20.45091 -> 15.37364 s** (**24.83% lower**) and
new states **21 -> 20**, using three splits instead of further forcing followed
by one split. Its two new pattern key sets are disjoint. The early policy stays
optional: two successful development examples do not bound the advantage of a
future forcing opportunity or establish a universal selection rule.

The combined checkpoint preserves both policies and all earlier results. It adds
**36 patterns**, nine continuation blocks, one probe window and five split
records. Full history is **773,828,608 bytes / 41,962 patterns**, with **27,393
compressed delta bytes** and a **3,190-step** positive proof. All 31 retained
split sources and both bridge targets close; nineteen originals remain uncovered.
The union is not one 32-state run. Full route refresh still consumes most warm
expansion. The complete study costs **334.32398 s**, including current restoration
**57.71801 s**, historical control restoration **25.38864 s** and final global
preparation/checking **68.76609 s**. Complete worker means charge preparation,
checking and persistence separately from the quoted expansion phase totals.

All **204 tests** pass. Independent cold replay checks all eight arms and
**3,203 reference nodes** with recognition and reference expansion forbidden,
including repeated results, exact next selection and idempotent merging. The
157-page paper builds, preserving all 64 proof blocks. All **533 earlier
artifacts / 17 manifests** remain hash-identical.

Resume `experiments/results/cnf-early-saved/report.json` through
`compare_cnf_early_saved.restore_checkpoint`, keeping the five evidence lists
**(1, 42, 156, 31, 1)** and the separate two-bridge archive. Use bridge-aware
`routes_for` and `cnf_projection_bridge.verify_positive`. Report SHA-256:
`995476297ac2e99710b26b67d9ecc3e95963ab624e68282e7b5108da077999d3`.
Next: original **1263 / index 42**, leaf **37 / 152 / 470**, source SHA-256
`746b92609a26b66fe74b529bdeb36a5a46ca58129c1bcca04c5088bd23d02eeb`.
Its remaining ordinary variables are **32, 33, 34, 37**. Sixteen saved pairs have
no acquired child root; best rank **[2, 2, 35, 817, 6]**. Broaden the comparison
while seeking forcing regressions, and test incremental route maintenance with
explicit activation and invalidation conditions. General efficient SAT coverage
and minimum-cost expansion remain unproved.

## 2026-11-14: clear probe metadata reuses the complete route catalog

[The checked maintenance comparison](clear-probe-maintenance.md) closes original
**1263 / index 42**, lifting coverage **64/83 -> 65/83** in both views. The new
helper retains a complete checked route catalog only after a verified clear
probe with no acquired state, no semantic edge and unchanged sidecars. Exact
SQLite accounting and row binding constrain the change; forcing, acquisition
and new evidence rebuild fully. External or schema changes require reopening
checked inventory state. Saved candidates remain available.

Identical ordinary scheduling on matched seeds yields the same operations,
patterns and final logical tables. Case 1263 uses **4 advances / 11 states**;
two skipped rebuilds reduce mean expansion **4.56885 -> 2.46956 s** and worker
**17.23793 -> 14.87208 s (13.72%)**. Historical forcing control 1189 uses **8
advances / 21 states**; six skipped rebuilds reduce expansion **8.10837 ->
2.24496 s** and worker **20.13427 -> 14.18042 s (29.57%)**. Both modes still
perform **16 / 51** external assumption attempts and retain both branch proofs.
The later forcing result is preserved and activated by a full rebuild.

Persistent deltas are identical: **12,933 / 15,484 compressed bytes** and
**241,664 / 397,312 SQLite bytes**, current case/control. Extra serialized
sidecar snapshots occupy **1,220,757 / 941,068 bytes**, excluding transient
serialization and Python overhead. This is computation reuse, not a storage
reduction or a peak-RAM estimate. Current authority reconstruction costs
**62.36289 s**, final preparation/global coverage **67.55856 s**, and the full
producer **316.04814 s**. Preparation and export remain major worker costs.
Two development cases and two reversed repetitions give no holdout or general
SAT guarantee; do not add these gains to early-saved scheduling gains untested.

The first split is source-local variable 6, then variable 9 of the remaining
31/125/377 leaf. Probe, binary-path and elimination reductions reach retained
Horn/dual-Horn 2-CNF and matching 2-CNF endpoints, plus an empty-clause UNSAT
endpoint. All SAT lifts and both split obligations are checked. Independent
cold replay passes in **313.36574 s** with new recognition/reference expansion
forbidden, including all **3,259 reference nodes**, repeated logical results,
exact selection and idempotent merges. All **209 relevant tests** pass.

Resume **`experiments/results/cnf-clear-maintenance/report.json`** through
**`compare_cnf_clear_maintenance.restore_checkpoint`**, SHA-256
`b4aa304049758bff8e80b2118437321a9edf7128657b3a9303a4985ae57daa78`.
Retain five evidence lists **(1, 42, 156, 33, 1)** and the separate two-bridge
archive; use bridge-aware `routes_for` and `cnf_projection_bridge.verify_positive`.
The union adds **11 patterns, 1 window, 1 continuation and 2 splits**. History
is **774,000,640 bytes / 41,973 patterns**, **172,032 bytes** larger. All 33
split sources and both bridge targets close. Eighteen originals remain open.
Next: original **1154 / index 27**, **38 / 158 / 500**, source SHA-256
`f33c327595b24645a6f64e8a072295c51fb2a414872d0de0f84da49192f0085d`.
Its ordinary pool is exhausted. Eleven saved pairs have no acquired child;
best rank **[2, 2, 36, 906, 30]**. Test that pair, then investigate shared family
structure and scheduling choices in its descendants. Prepared checked state and
incremental activation after acquisition remain the next large maintenance gaps.

The manuscript builds to **158 pages** with all **64 proof blocks** unchanged,
no overfull boxes and no undefined references. All **660 earlier artifacts /
18 manifests** remain hash-identical. The new study preserves **124 manifested
artifacts** plus its manifest, including producer, cold-replay, test and build
logs, exact deltas, reference results and source fingerprints.

## 2026-11-14: combined reuse improves one cofactor but leaves pending expansion

[The combined-policy comparison](combined-expansion.md) acquires the best saved
pair of original **1154 / index 27**, **38/158/500**, at local variable 30. Both
modes use this same initial split and checked clear-probe maintenance, then
compare ordinary and early-saved descendant scheduling. Two reversed-order
repetitions preserve one twelve-advance / 32-state allowance per independent
worker. No production recognition rule or default policy changes.

Stepwise reconstruction proves that the same true cofactor closes after **9
advances / 30 states** ordinarily, versus **2 / 19** early. Beyond the common
ten states, this is **20 vs 9 additional states**, with mean expansion
**3.64836 vs 1.11924 s**. The early variable-23 split of the 31/130/416 leaf sends
both branches to the retained empty-CNF terminal. Ordinary forcing first reaches
26/101/329, then variable 5 reaches an empty terminal and an existing Horn 2-CNF
plan. These are different checked routes to the same completed cofactor.

The full original remains structurally open; coverage stays **65/83**. Ordinary
spends **12 advances / 30 admitted and stored states**; early spends **4 advances /
32 admitted / 27 stored / 5 unstored ancestors**, with both final split targets
pending. Mean worker time is **17.80102 / 17.20828 s** and expansion **4.98209 /
4.64624 s**. These unfinished obligations differ, so no whole-original speedup
is established. Both modes still pay about **4.3 s** for four full route refreshes;
eight extra ordinary clear blocks already avoid rebuilding. Stored delta sizes
**26,971 / 20,877 compressed bytes** likewise do not compare equal completed work.

The union preserves **47 new patterns** (ten shared, twenty ordinary-only,
seventeen early-only), **6 continuations / 4 windows / 5 splits**. History grows
**765,952 bytes** to **774,766,592 bytes / 42,020 patterns**. The union is not one
32-state run; the five interrupted ancestors are not counted as stored results.
Producer time is **231.79591 s**, including **67.80502 s** restoration and
**67.41552 s** global preparation/coverage. Independent cold replay passes in
**302.33071 s**, forbidding fresh recognition and reference expansion. It checks
all **3,422 reference nodes**, both polarities, SAT model lifts, interrupted
accounting, idempotence and exact next selections. First-repeat stepwise replay
inserts only then-available rows and certifies cofactor-completion times; exact
operation histories agree within each mode across repetitions. All reference
split sources and raw children are SAT. Complete structural coverage is a
stronger objective than producing a SAT witness.

Resume `experiments/results/cnf-combined-expansion/report.json` using
`compare_cnf_combined_expansion.restore_checkpoint`, report SHA-256
`33c45cc536dc9ada0acdb4d1ef9a17bd9a71e260704644aa656af42835c349c3`.
Keep five evidence lists **(1, 42, 156, 38, 1)** and the separate two-bridge archive;
use bridge-aware `routes_for` and `cnf_projection_bridge.verify_positive`.
Resume the pending **30/116/363**, local-variable-26 split, source SHA-256
`f68661ab48e945151f89e250ebbcc35eb2ff8034799d2a83e2ddd88d7306567d`.
Its targets **29/108/336** and **19/54/140** are absent; a **33/130/400** leaf
also remains. The last interrupted advance writes no pattern/probe row but pays
**1.06672 s** refreshing routes against **0.03448 s** acquisition. A guarded
pending-sidecar update is a more immediate maintenance target than that small
reentry cost. Preserve both obligations and test activation when targets later
arrive. General efficient coverage and minimal expansion remain unproved.

Verification: **209 regression tests pass**; the manuscript builds to **158
pages**, with all **64 proof blocks unchanged** and no undefined references or
overfull boxes. SHA-256 checks preserve all **784 artifacts in 19 prior
manifests**. The new manifest binds **81 artifacts** (4,377,743 bytes), including
producer/cold logs, both policy histories, stepwise findings, progress summaries
and validation metadata. One existing SQLite ResourceWarning appears in the
passing regression log; no solver or test module changed.

## 2026-11-14: inactive pending splits preserve routes; one cofactor remains

[The pending-split maintenance study](pending-split-maintenance.md) implements
an optional guard for zero-write interrupted splits. It checks the exact sidecar
change, both polarity bindings, missing targets and entered-state accounting.
A split with an absent child adds no active edge; any write or other sidecar
change rebuilds routes, including later activation. The guard is independent of
CNF category, with linear sidecar serialization plus split-checking costs.

Two reversed-order repetitions compare clear-only maintenance with this guard.
The historical interruption preserves identical operations and stored results
while the final route update falls **1.08509 -> 0.01138 s**. Mean expansion falls
**4.71930 -> 3.59923 s** and worker time **17.55753 -> 16.15178 s (8.01%)**.
The current resumption writes nodes in every advance, so all three updates
rebuild and expansion remains **3.54491 / 3.54578 s**. No persistent-memory
saving or completed-original speedup follows from the interruption comparison.

Resumption acquires the old variable-26 pair with nine states and closes its
23-variable leaf via a variable-13 split with eight more. The two new splits'
false branches reuse the same UNSAT empty-clause terminal; a true branch reaches
a **10/10/21** polarity-transformed Horn, zero-valid residual. The separate
**33/130/400** source splits at variable **18**, acquiring its false **29/96/275**
cofactor with two states but entering thirteen ancestors of the true
**30/111/330** cofactor without storing them. All **32 admissions** are charged;
**19 new patterns** are completed. The true cofactor is independently SAT; the
missing obligation is reusable structural decomposition. Coverage stays
**65/83**, with one pending target and no acquired open leaf in the frontier.

The union preserves old history and adds **19 patterns / 2 split records / no
external probe rows**, reaching **775,004,160 bytes / 42,039 patterns**. The delta
is **307,200 SQLite bytes / 12,874 compressed bytes**. The independent reference
archive preserves **3,422** prior nodes and has **3,467** total. The positive
certificate still has **3,239 steps**. Producer time is **368.96634 s**, including
**72.00904 s** current restoration, **67.51801 s** historical restoration and
**68.15113 s** final route preparation/global coverage.

Resume `experiments/results/cnf-pending-maintenance/report.json` using
`compare_cnf_pending_maintenance.restore_checkpoint`, report SHA-256
`9a48fc85512e52c566dd60f0396a4bacf842b48267ee47606394d271d221f8d0`.
Keep five evidence lists **(1, 42, 156, 40, 1)** and two separate bridges, using
bridge-aware `routes_for` and `cnf_projection_bridge.verify_positive`.
The pending source SHA-256 is
`1fab57607093cb833cc8fa0f21d88c2e7e9eb094dac7cdd416e8a786e3fcf056`;
its missing true target is
`5124e2d5f451e42b274ed6886d29676c94f89e27bb3054f77b530f2f3091a3a4`.
Resume this exact pair, retain its acquired false child and charge reentry of
the thirteen unstored keys. The next maintenance opportunity is complete
activation of affected routes after actual acquisition. A reverse dependency
index must cover all route types and newly satisfied old pending obligations.
Current final acquisition costs about **0.06 s**, versus **1.08 s** for rebuild;
continuation-checkpoint work should be judged against that measured difference.

Independent cold replay passes in **487.75798 s**, with all **3,467 reference
nodes** checked and no fresh recognition or reference search. All eight workers
have identical operations and logical results within each workload. Four
stepwise prefix replays compare complete maintained and fresh catalogs,
coverage and next selections using only then-available rows. All five previously
interrupted states are reentered and now stored; thirteen new unstored states
remain explicit.

Verification: **215 tests pass** (209 prior plus six new regressions). The
manuscript builds to **159 pages**, preserving all **64 proof blocks** exactly,
with no overfull boxes or undefined references. All **865 prior artifacts in
20 manifests** remain hash-identical. The new manifest binds **104 artifacts**
(3,977,775 bytes), including matched operations, deltas, independent findings,
reference results and logs. SQLite ResourceWarnings in the passing suite and
the initial external-write fixture correction are recorded in validation
metadata. No completed result or earlier experiment was removed.


## 2026-11-14: exact pending-pair resumption closes case 1154

[The retained-pair experiment](pending-pair-resumption.md) raises structural
coverage **65/83 -> 66/83**, also without growth exceptions. Both independent
repetitions resume the exact local-variable-18 split. Its already acquired
false branch takes no new admissions; sixteen states on the true **30/111/330**
cofactor expose a **19/66/214** residual. A saved variable-3 split takes eight
and six further states. The two branches reach different seven- and
nine-variable Horn, zero-valid terminals after checked reductions and polarity
changes; neither is 2-CNF. These are overlapping family recognitions and
similar reduction patterns, not a shared terminal proof. Both raw branches are
SAT in the independent reference check. Full structural closure still checks
both branch obligations.

All **30 admissions** are stored, including all thirteen ancestor keys that
were entered but unstored in the previous run; their reentry is charged.
No retained split obligation remains open. **Seventeen original formulas** are
still uncovered, and the next selected residual belongs to **1062 / index 14**,
with **39 variables / 161 clauses / 495 literal occurrences**.

Mean expansion costs **2.38750 s**: acquisition **0.12262 s**, complete route
updates **2.17729 s (91.2%)**, selection **0.08558 s**, and coverage **0.00201 s**.
Preparation and export cost **8.01578 s** and **4.76630 s**; whole worker time is
**15.23836 s**. These are two identical-policy repetitions, not a comparative
speedup. Both updates change patterns and correctly rebuild. Arrival of the
last missing target activates an old split; the following split attaches with
both targets acquired. These transitions are concrete fixtures for a future
complete dependency-based maintenance implementation.

The union adds **30 patterns / 1 split / no external probe records**. Internal
probe certificates are stored with pattern nodes. The delta is **446,464
SQLite bytes / 17,007 compressed bytes**, and full history grows **372,736 bytes**
to **775,376,896 bytes / 42,069 patterns**. The positive certificate has
**3,360 steps**; reference evidence preserves all **3,467** prior nodes and
contains **3,575**. Parent restoration costs **76.28286 s**, final preparation
and global coverage **68.16053 s**, and the complete producer **196.65984 s**.
Persistent byte counts do not measure peak RAM or establish arbitrary-SAT bounds.

Resume `experiments/results/cnf-pending-pair/report.json` through
`continue_cnf_pending_pair.restore_checkpoint`, SHA-256
`0e310e043cc74e29d102115663db88c513acf8bf865fac7412fea1e0eb4f5760`.
Keep evidence lists **(1, 42, 156, 41, 1)** and **two bridges**, using bridge-aware
`routes_for` and `cnf_projection_bridge.verify_positive`. The report's `source`
is the now closed 38-variable ancestor. **Select the next work from
`next_selection`**, not that completed focus. Broader conditional-family
discovery and complete incremental route activation remain the priorities.


Independent cold reconstruction passes in **289.93906 s**, checking all
**3,575 reference nodes** without fresh recognition or reference search.
Both repeat prefixes reconstruct only then-available rows and reproduce the
complete maintained/fresh catalogs, closure and next selections. All **3,467
previous reference payloads** and **969 earlier artifacts in 21 manifests**
remain unchanged. **215 tests pass**; the manuscript builds to **159 pages**
with all **64 proof blocks unchanged**, no overfull boxes and no undefined
references. The new manifest binds **40 artifacts (4,005,929 bytes)**,
including operations, deltas, reference evidence, cost and structural findings,
validation metadata and logs. No new Lean theorem or general SAT tractability
claim is made.


## 2026-11-14: selective activation after real pattern acquisition

[The activation helper](pattern-activation.md) closes the dominant warm
maintenance gap for guarded pattern-only appends. It indexes missing premises
of all conditional route types, activates affected routes when their targets
arrive, and preserves the full builder's order. Both split branches remain
required. Other writes or sidecar changes use existing checked maintenance;
external writers require reopening the inventory. Initial and cold checking
remain complete. The index is additional live state, not a persisted trust
cache or a storage reduction.

Two reversed-order repetitions compare identical scheduling and independent
seeds. Historical complete-worker time falls **15.08509 -> 12.86353 s (14.73%)**;
current bounded-worker time falls **16.85095 -> 13.40605 s (20.44%)**. Route-update
costs fall **2.18377 -> 0.02296 s** and **3.33336 -> 0.03679 s**, respectively.
Current acquisition/selection now cost **0.26735 / 0.13948 s**, compared with
**0.03679 s** maintenance. Preparation and export remain **7.83564 / 4.97464 s**,
and their variation is not an activation improvement. The historical case
closes the same thirty states; current partial expansion stores thirty-two
states but leaves identical unfinished obligations in both modes.

The current **39/161/495** source of original **1062 / index 14** splits on
local variable 25. Its false branch reaches an existing **36/144/434** unresolved
plan after two reductions; the true branch exposes **35/149/466**. A variable-8
split of that leaf takes **2 / 21** states, with the true branch reaching a new
**7/9/19** Horn, zero-valid terminal after checked reductions and polarity
change. The remaining **34/143/440** leaf splits at variable **5**. Its false
branch takes the last three states to reach **31/122/370**; its true
**32/136/405** target is absent and was never admitted. No entered state is
unstored. Every current split source and raw cofactor is SAT in the separate
reference check; complete structural coverage still requires both children.

Coverage stays **66/83**, with **3 open split records / 2 acquired leaves /
1 pending target**. The union preserves **32 patterns / 3 split records / no
external probe rows**, growing history **434,176 bytes** to **775,811,072 bytes /
42,101 patterns**. The delta is **516,096 SQLite bytes / 23,539 compressed bytes**,
identical across current modes. The index ends with **697 route entries** and
one missing-target link. The positive certificate has **3,360 steps**; reference
evidence preserves all **3,575** prior nodes and contains **3,734**.
The complete producer costs **369.75582 s**, including current restoration
**80.22699 s**, historical restoration **76.75811 s**, and final route preparation
and global coverage **68.84394 s**. Peak RAM and unrestricted-SAT bounds are not
measured or established.

Resume `experiments/results/cnf-pattern-activation/report.json` using
`compare_cnf_pattern_activation.restore_checkpoint`, SHA-256
`7af092282dfda5070c4dbf1006daa8cff22a218487af28e40b59e8dc51894c7c`.
Retain evidence lists **(1, 42, 156, 44, 1)** and **two bridges**, with complete
bridge-aware `routes_for` and `cnf_projection_bridge.verify_positive`.
Resume the exact variable-5 pair; retain the acquired false child and both
other open leaves. Pending source:
`26f134186dbdd90745599fa2d41308823b8c08b752f19d5f53124ffd4ecd73f1`.
Missing true target:
`72697c710335660e1dc9c934e995f7c37577a9226c546fd7233d4e3685cb3615`.
After the maintenance saving, structural discovery and reuse in these remaining
cofactors, plus cold setup/export costs, are the priorities. The alternative
first variable-17 split remains untested.

Validation: independent cold reconstruction passes in **498.30431 s**, checking
all eight matched workers and **3,734 reference nodes** without fresh discovery
or reference solving. Four first-repeat prefixes match complete rebuilt
catalogs, order, closure, next selection and activation counts. All **222 tests**
pass; existing SQLite resource warnings remain in the log. The manuscript
builds to **160 pages**, with no overfull boxes or undefined references and all
**64 previous proof blocks** unchanged. All **22 prior manifests / 1,009
artifacts** and all **3,575 previous reference payloads** remain unchanged.
The new manifest binds **98 artifacts / 4,355,064 bytes**; commands, source
fingerprints and checks are in the checkpoint's `validation.json`.

## 2026-11-14: another conditional Horn branch and interrupted acquisition

[Conditional-frontier resumption](conditional-frontier-resumption.md) finishes
the missing true **32/136/405** branch of the retained variable-5 split in
**11 new states**, reaching a **17/26/62** Horn, zero-valid formula through
probes, binary-path reduction and a polarity change. Its acquired sibling
needs no new admissions but still leads to **31/122/370**. Both structural
obligations remain required; recognizing one branch does not close the source.

The next split uses local variable **2** on that 31-variable residual. Its false
**29/110/329** cofactor takes eight states to reach unresolved **24/88/274**.
Its true **29/115/343** cofactor enters thirteen states before exhausting the
shared allowance. Those thirteen have no stored pattern certificates. Each
repeat therefore enters **32 states / stores 19 / leaves 13 unstored**. Their
exact inputs remain in the operation logs; their shapes are not certified edges.
Two independent repeats reproduce the same operations and persistent results.
Coverage stays **66/83**; there are **4 open splits / 2 acquired leaves /
1 pending target**, including the earlier unresolved **36/144/434** plan.

Mean expansion is **0.25005 s**: selection **0.09339**, acquisition **0.13225**,
maintenance **0.02355** and focus coverage **0.00086 s**. Preparation/export are
**8.06032 / 4.85783 s** and the complete worker costs **13.25993 s**. This is
an identical-policy continuation, not a comparative speedup. Preparation and
export account for roughly 97% of worker time. The full producer costs
**209.79814 s**, including **92.09233 s** restoration and **67.60414 s** final
route preparation plus global coverage. The index ends with **698 routes /
one pending link**; no peak-RAM reduction is claimed.

The union adds **19 patterns / 1 split / no external probe rows**. History grows
**253,952 bytes** to **776,065,024 bytes / 42,120 patterns**. Its delta occupies
**319,488 SQLite bytes / 14,220 compressed bytes**. The positive certificate
remains **3,360 steps**; reference nodes grow **3,734 -> 3,781**.

The code stores a pattern only after its recursive acquisition returns. Thus,
for an unchanged history with a deterministic unary chain of L unrecorded
states and no intervening completed branches, a repeated allowance B < L can
fail before any row is stored on every retry. The linked analysis gives the
induction over retries and the requirements for checked local continuations.
This is a restart-policy limitation, not a SAT lower bound. The current
interruption does not show that its full path exceeds a fresh allowance of 32.

Resume `experiments/results/cnf-conditional-frontier/report.json` through
`continue_cnf_conditional_frontier.restore_checkpoint`, SHA-256
`f55bdcefe556222a5b6043f03591e38f10ad8c76bc3c3c73a8eb45aed73c0ef8`.
Keep evidence **(1, 42, 156, 45, 1)** and **two bridges**. Resume the variable-2
pair of source `09831bee0e0295f91c4d21b79ffe25508d3dad8b48e5052b4bfde74367574914`;
its missing true target is
`944e1c80b727c779838a814ab6d1509ae46b22afbde7e978523bb96c8f0ce859`.
Charge reentry of all unstored inputs, preserve the acquired false branch and
both open leaves, and distinguish pattern recurrence from identical-formula
reuse. Startup/export reuse promises the larger measured runtime saving;
interruption-safe continuations address progress and avoid repeated discovery.

Independent cold reconstruction passes in **305.33218 s**, verifies all
**3,781 reference nodes**, and reproduces global coverage and the next
selection without fresh discovery or reference search. Both stepwise prefixes
match full catalogs, ordering and activation counts. All **222 tests** pass;
existing SQLite resource warnings remain visible in the log. The **161-page**
manuscript builds with no overfull boxes or undefined references, and all
**64 previous proof blocks** remain unchanged. The restart-policy argument is
textual; no new Lean theorem is claimed.

All **23 previous manifests / 1,107 artifacts** and all **3,734 previous
reference payloads** are unchanged. The new manifest binds **40 artifacts /
3,720,830 bytes**, including operation logs, deltas, reference evidence,
structural findings, cost summary, validation metadata and test/build logs.
See `experiments/results/cnf-conditional-frontier/validation.json` for exact
commands and source fingerprints.

## 2026-11-15: export the appended evidence and retain the next conditional family

[The guarded exporter](append-delta-export.md) avoids comparing old payloads
when an exclusively owned, verified history has only appended rows. It checks
schema/data versions, suffix counts, total cardinality and connection-wide
write counts. Counting still touches historical index pages. Independent
certificate checks and full cold reconstruction remain required; the helper
is optional and does not change the frozen discovery implementation.

Two reversed-order repetitions use the same pending pair and shared 32-state
allowance. They produce identical operations and delta bytes. Mean export
falls **4.87738 -> 0.76122 s**, with **0.66334 s** boundary setup charged to
preparation. Complete worker time falls **13.11241 -> 9.92093 s (24.34%)**.
Preparation now costs **8.84331 s** and dominates. The complete comparison
producer costs **228.86791 s**, including **90.58347 s** historical restoration
and **68.23153 s** final route preparation plus global coverage. This is a
matched bounded-expansion result on reused development inputs, not a cold
end-to-end speedup or an arbitrary-SAT complexity bound.

The resumed true 29-variable cofactor closes through **21 new states** to a
**9/16/43 one-valid terminal**, neither Horn, dual-Horn nor 2-CNF. Its chain
contains nine elimination, eight probe and three binary-path nodes. All
thirteen previously unstored inputs are reentered, charged and now stored.
The sibling remains open at **24/88/274**. Its new split leaves both targets
missing: **20/68/198 false** and **21/71/208 true**. Eleven entered inputs
remain unstored. Coverage stays **66/83**, with **five open splits / one
acquired leaf / two pending targets**, including the separate unresolved
36-variable leaf. A SAT model on one branch does not discharge the other
structural obligation.

The union stores **21 patterns / one split / no external probe rows**. History
is **776,331,264 bytes / 42,141 patterns**, growing by **266,240 bytes**. Both
methods retain **327,680 SQLite bytes / 12,754 compressed bytes**. Reference
nodes grow **3,781 -> 3,803**; the positive certificate remains **3,360 steps**.
The activation index has **699 routes / two missing-target links**. There is
no persistent-space saving or measured peak-RAM reduction.

Resume `experiments/results/cnf-append-export-checked/report.json` through
`compare_cnf_append_export.restore_checkpoint`, SHA-256
`81e1c7c0b887277cefa62df011738e73c809a9fef16897ba5238e84bf45732d4`.
Keep evidence **(1, 42, 156, 46, 1)** and **two bridges**. The method note records
both pending target hashes. Priorities are checked startup profiling, resuming
both pending cofactors, and preserving unfinished recognition through checked
local continuations. No new Lean theorem or efficient unrestricted partition
is claimed.

The first attempted comparison rejected immutable legacy tables before
acquisition. Its baseline, rejected implementation and log are preserved under
`experiments/results/cnf-append-export/`; they support no matched speedup.
The corrected helper permits unchanged legacy tables and rejects their writes.

Independent cold replay passes in **365.45167 s**, checks all four workers and
all four intermediate catalogs, and verifies **3,803 reference nodes** without
fresh discovery or reference search. All **229 tests** pass. The manuscript
builds to **161 pages**, with no overfull boxes or undefined references; all
**64 previous proof blocks** are unchanged. All **1,147 artifacts across 24
prior manifests** and all **3,781 prior reference payloads** are preserved.
The new manifest binds **73 artifacts / 3,954,783 bytes**, including the rejected
attempt. Exact commands, source fingerprints, concurrency notes and checks
are in `experiments/results/cnf-append-export-checked/validation.json`.

## 2026-11-15: reuse checked state across bounded expansion batches

[The retained-session study](retained-expansion-session.md) profiles startup
before changing it. Checked route construction takes **7.56459 of 8.83102 s**
in the uninstrumented sample. The helper retains the same verified inventory,
cache and complete maintained catalog across batches. It resets only the
admission ledger after checking write/schema versions, maintenance state,
sidecars and policies. This requires exclusive ownership and immutable old
rows/cached objects. Cold process restart still reconstructs checked authority.

Two reversed-order repetitions compare two consecutive 32-entry batches under
each policy. The mean sum of complete workers falls **23.32780 -> 16.18611 s
(30.61%)**, including initial checking. Both policies enter **64 states**, store
**44 patterns** and produce identical per-batch deltas. Thirteen unfinished
first-batch entries are charged again; seven final entries remain unfinished.
Session retention preserves completed checking, not unfinished recursive work.
The producer separately charges **95.47416 s** historical restoration and
**69.18542 s** final route preparation/global coverage. The retained second
worker still spends **3.69664 s** on preparation; snapshot copying and digests
need separate measurement before the next optimization.

The acquired nodes include conditional **6/7/18 Horn/one-valid/zero-valid** and
**4/3/6 Horn/2-CNF/zero-valid** terminals. Coverage stays **66/83**. The frontier
shrinks to **two open splits / no acquired open leaf / one pending target**.
The remaining **36/144/434** source has an acquired false **31/120/344** child
and a pending true **32/110/308** child. Resume that exact split while preserving
the acquired child. The method note binds source and target hashes.

History grows **540,672 bytes** to **776,871,936 bytes / 42,185 patterns**.
The union adds **44 patterns / two split sidecars / no external probe rows**,
retaining **622,592 SQLite bytes / 22,766 compressed bytes**. Reference evidence
grows **3,803 -> 3,830 nodes**; the positive certificate remains **3,360 steps**.
The index ends with **701 routes / one missing-target link**. Retention extends
cache lifetime and gives no persistent-space or measured peak-RAM reduction.

Resume `experiments/results/cnf-expansion-session/report.json` through
`compare_cnf_expansion_session.restore_checkpoint`, SHA-256
`a9133c94e01789bb80298de290f17177f71ae428f6d827142bd287722dca9793`.
Keep evidence **(1, 42, 156, 48, 1)** and **two bridges**. Further priorities are
the pending conditional branch, separately measured snapshot/cold costs, and
checked local continuation of unfinished recognition. No new tractability or
Lean theorem, compact-state bound or efficient arbitrary-SAT partition is claimed.

Independent cold replay passes in **518.83008 s**, reproducing all eight
workers and their intermediate catalogs without fresh discovery or reference
search. It verifies **3,830 reference nodes**. All **233 tests** pass. The
manuscript builds to **162 pages**, with no overfull boxes or undefined
references; all **64 previous proof blocks** remain unchanged. All **1,220
artifacts across 25 prior manifests** and all **3,803 previous reference
payloads** are preserved. The new manifest binds **101 artifacts / 4,289,703
bytes**, including the startup profile, eight workers, cold replay, structural
findings and test/build logs. The initial failed external-write test fixture
is retained and explained; its correction changes stored bytes rather than
issuing an external no-op update. Exact commands, source fingerprints and
concurrency notes are in
`experiments/results/cnf-expansion-session/validation.json`.

## 2026-11-15: close the retained split without overstating original coverage

[The session-frontier continuation](session-frontier-closure.md) completes the
pending true **32/110/308** cofactor through **29 new patterns**: five probe,
five binary-path, eighteen elimination and one family node. Its **7/21/85**
terminal is one-valid and outside Horn, dual-Horn and 2-CNF. The completed false
branch and its empty-clause refutation are reused. Both independent repeats
stop after one advance in the first 32-entry batch; the second allowance is
unused. All seven previously unfinished entries are reentered and charged.

The enclosing **39/161/495** retained focus closes, leaving no open saved split,
leaf or pending target in that frontier. **Original-input coverage stays 66/83.**
Seventeen originals still have unresolved leaves; case 1062 retains a different
**40/174/541** leaf. Closing the acquired conditional obligations is not a
certificate for every original. The global navigator now selects **39/162/510**
from original **case 1120** (retained index **22**), with `learning_clear`
status, ordinary-probe offset twelve and no pending split.

Mean complete-worker time is **12.41063 s**, with **12.16111 s** preparation
(including **7.38139 s** initial checked session setup), **0.15429 s** expansion
and **0.01920 s** append export. Acquisition alone is **0.08840 s**. The producer
costs **221.94795 s**, including **99.77114 s** restoration and **70.02150 s**
final route preparation/global coverage. These are repeated discovery runs,
not competing implementations or a new speedup measurement. Profiling cold
restoration and the remaining snapshot preparation costs is still warranted.

The union retains **29 patterns / no new split sidecars / no external probe
rows**. History grows **364,544 bytes** to **777,236,480 bytes / 42,214 patterns**.
The delta occupies **438,272 SQLite bytes / 15,542 compressed bytes**. The
reference archive stays at **3,830 nodes**, the global positive certificate at
**3,360 steps**, and the live index at **701 routes / zero missing-target links**.
No memory reduction, compact-state bound or efficient arbitrary-CNF guarantee
is established. Conditional recognition of the existing all-true family does
not bound the work of finding comparable reductions for other inputs.

Resume `experiments/results/cnf-session-frontier/report.json` through
`continue_cnf_session_frontier.restore_checkpoint`, SHA-256
`8349c88556f684eaaed5d0ea296e465cddf85086c2d240d30644ecb2e7436625`.
Preserve evidence **(1, 42, 156, 48, 1)** and **two bridges**. Choose the source
from its bound `next_selection` archive; the report's `source` is the completed
focus and must not be reused as the next expansion target. The selected key is
`4270b94e85e15c2b76fb43fe6a320f98d3908c0020fa3a27e6daf5404c3831f5`.
The next investigation should retain this binding to an uncovered original,
inspect reusable interactions and saved alternatives, and distinguish local
closure from an original-input coverage gain.

Independent cold replay passes in **346.50085 s**, reproducing both workers
and every intermediate catalog without fresh discovery or reference search.
It checks all **3,830 reference nodes**, verifies both cofactor results and
confirms the seven previously interrupted states are now stored. All **233
tests** pass. The manuscript builds to **162 pages**, with no overfull boxes
or undefined references; all **64 previous proof blocks** are unchanged.
All **1,321 artifacts across 26 prior manifests** and all prior reference
payloads are preserved. The reference archive and global positive certificate
are byte-identical to the parent. The new manifest binds **40 artifacts /
4,103,023 bytes**, including the local/global frontier distinction and the
negative exact-overlap check on the next 32 candidate targets. Commands, source
fingerprints and concurrency notes are in
`experiments/results/cnf-session-frontier/validation.json`.


## 2026-11-15: signed-renaming exclusions and case-1120 expansion

The [new investigation](signed-renaming-filter.md) implements and checks a
necessary invariant for signed variable renaming. All 32 saved candidate
targets have different profiles: all 496 pairs are excluded, including the
three pairs with matching size counts. Equality is inconclusive; tests retain
a nonisomorphic equal-profile counterexample. Exclusion does not decide SAT,
rule out semantic equivalence, or justify efficient solving of every class.
The audit takes 0.03586 seconds including writing and changes no scheduler.

Two independent retained sequences each enter 64 states across two allowances,
store 54 patterns and reach a 5/4/9 Horn, zero-valid terminal. One first-batch
interruption is reentered and completed; nine final inputs remain unstored.
Coverage stays 66/83. The pending 25/96/309 split has targets 23/89/277 and
22/73/215. Resume it from `cnf-original-1120/report.json` using
`continue_cnf_original_1120.restore_checkpoint`, preserving evidence
(1, 42, 156, 54, 1) and two bridges. The linked record binds exact source and
report hashes and separates the pending selection from original case 1120.

Mean summed workers cost 18.01738 seconds, with 16.81073 seconds of preparation
and 0.91088 seconds of expansion. History grows 749,568 bytes to 777,986,048 bytes
and 42,268 patterns; the new delta is 38,073 compressed bytes. The reference
archive grows to 4,114 nodes with all 3,830 prior payloads preserved. The global
positive certificate remains byte-identical. Next priorities are convergence
after checked reduction, remaining preparation/cold costs, and checked local
continuations if repeated unfinished frames become dominant. No new speedup,
peak-memory saving or arbitrary-SAT complexity bound is asserted.

Independent cold reconstruction passes in **419.43195 seconds**, reproducing
both sequences and every intermediate catalog without fresh discovery or
reference search. All **238 tests** pass. All **1,361 prior artifacts / 27
manifests** and **3,830 previous reference payloads** remain unchanged. Cold
findings also identify actual reuse after reduction: an inherited two-variable
plan and the empty-CNF terminal, distinct from the newly recognized Horn
terminal. The manuscript preserves all 64 proof blocks and builds to 163 pages
without overfull boxes or undefined references. The checkpoint manifest and
`validation.json` bind the audit, results, source fingerprints and checks.


## 2026-11-15: mixed conditional terminals and preparation profile

The [new continuation](reduction-reuse-profile.md) resumes the exact pending
25-variable split inside case 1120's original-bound focus. It stores 35 patterns
and reaches a 7/7/19 zero-valid terminal outside Horn, dual-Horn and 2-CNF, plus
a 6/6/12 2-CNF terminal outside Horn, dual-Horn and both uniform-assignment
classes. The conditional pair closes; the enclosing focus remains open and
coverage stays 66/83. The next saved pair is 34/120/355, with pending targets
31/102/295 and 31/104/295. Sixteen first-batch interruptions are charged again;
thirteen final inputs remain unstored.

Ordinary workers cost 17.86459 seconds, including 17.31958 seconds preparation
and 0.34281 seconds expansion. A separate instrumented repetition locates the
remaining second-batch cost: 3.78143 of 4.78940 seconds recomputes all eight table
digests. Profiling timings are diagnostic, not a comparative speedup. Investigate
per-table costs and checked reuse of unchanged digests; changed tables and
cold authority still require validation. A key-ordered digest cannot generally
be updated by hashing newly appended rows alone.

History grows by 430,080 bytes to 778,416,128 bytes / 42,303 patterns. The union
delta occupies 18,876 compressed bytes and adds one split sidecar. All previous
reference payloads are preserved; reference nodes grow to 4,153. The global
positive certificate stays byte-identical. Resume `cnf-reduction-reuse/report.json`
through `continue_cnf_reduction_reuse.restore_checkpoint`, preserving evidence
(1, 42, 156, 55, 1) and two bridges. The linked record supplies source hashes,
commands, profile data, limitations and the distinction between focus and pending
interaction. No efficient arbitrary-CNF guarantee is inferred.

Independent cold replay passes in **417.85190 s**, checking every intermediate
catalog with fresh discovery and reference search disabled. It verifies all
**4,153 reference nodes**, preserves all **4,114 prior payloads** and all
**1,428 artifacts / 28 prior manifests**, and confirms exact reuse of the sixteen
completed false-cofactor certificates. All **238 tests** pass; the manuscript
builds to **163 pages** with all **64 previous proof blocks** unchanged. The
checkpoint manifest binds **65 artifacts**, with commands and limitations in
`validation.json`.

## 2026-11-15: live digest scans and closure of original case 1120

The [matched digest study](guarded-table-digests.md) resumes the 34/120/355 split
and closes the original-bound focus in one 32-entry batch. Six independent arms
(two reversed-order repetitions of copied full, live full and guarded live scans)
store identical patterns: 15 probe, 8 elimination, 6 binary-path, 2 family and
1 polarity. Coverage rises 66/83 to 67/83; no admitted input remains unstored.
History grows 405,504 bytes to 778,821,632 bytes / 42,335 patterns. The next open
original is case 1061, index 13, with source 39/167/519 and no pending split.

Mean copied/live-full worker costs are 12.68940/8.55304 seconds. Both hash every
row; this measures the effect of reading the owned database, not cached hash
reuse. The focus closes before any second expansion batch. A separate replay
of the exact append reuses seven unchanged tables but shows no average refresh
improvement (0.42716 guarded versus 0.42444 seconds full), with slower complete
sequences (6.22119 versus 4.71509 seconds). Preserve the regression. Favor live
full scans and investigate retaining the checked session across originals;
startup still consumes about 7.54 seconds and global preparation/coverage 69.47
seconds. Guarded initial count scans remain a smaller, explicitly charged overhead. No polynomial arbitrary-SAT or minimum-expansion result.

Resume `cnf-guarded-digests/report.json` via
`compare_cnf_guarded_digests.restore_checkpoint`; use `next_selection` because
`source` is completed. Detailed bounds, preconditions and validation are in the
linked investigation and checkpoint artifacts.

## 2026-11-15: checked state across original cases closes case 1061

The [original-transition comparison](original-session-handoff.md) replays the
completed case-1120 query, checks the binding to case 1061 and then compares
restarting with retaining that checked session. Two reversed-order repetitions
per method each store the same six probe patterns. Their two conditional chains
reach an inherited empty-clause contradiction. Coverage rises **67/83 -> 68/83**;
all admissions are complete. The raw new patterns are neither Horn, dual-Horn nor
2-CNF and accept neither uniform assignment. This is checked reduction to shared
contradiction evidence, not a new claim of tractability for their raw class.
The conditional residual is UNSAT, while original case 1061 has an independently
checked SAT model. Completing that residual covers one obligation of the original;
it does not refute the original formula.

Mean complete sequence time falls **18.99400 -> 11.61121 seconds (38.87%)**,
including the initial construction, stored-original query, original binding and
expansion. Worker-only time falls **8.56483 -> 0.94843 seconds**; this excludes
the common initial query. Retention ends with **3,100 / 108** checked pattern and
prepared objects, versus **2,453 / 11** after restart. Those separate cache counts
are not peak RAM. Persistent evidence is identical between methods. History
grows **77,824 bytes** to **778,899,456 bytes / 42,341 patterns**. The union delta
is **7,095 compressed bytes**; reference nodes increase **4,198 -> 4,413** and
positive coverage steps **3,518 -> 3,564**.

The next large live cost is global recomposition and navigation: final route
preparation plus coverage takes **69.64522 seconds**, versus **0.14447 seconds**
mean retained local expansion. Compare `CoverageIndex` with full composition on
exact appends, including complete catalog changes, implicit rules and pending
activation. The current transition consumes an already checked global selection;
it does not maintain that selector incrementally. Parent replay remains a
separate **119.01318-second** cold cost. No global minimum-expansion or uniformly
polynomial arbitrary-CNF guarantee follows.

Resume `cnf-original-handoff/report.json` through
`compare_cnf_original_handoff.restore_checkpoint`, preserving evidence
**(1, 42, 156, 56, 1)** and **two bridges**. Follow `next_selection`, since the
report's `source` is completed: **40/158/467**, original **case 1443**, retained
index **72**, no pending split. The linked record supplies exact source and
report hashes, costs, contracts and validation commands.

Independent cold replay passes in **514.17263 seconds**, reproducing all four
arms without fresh recognition or reference search and checking all **4,413
reference nodes**. All **4,198 prior reference payloads**, **1,567 artifacts /
30 prior manifests** and **91 historical source files** are unchanged. All
**249 tests** pass; the manuscript builds to **164 pages** with **64 previous
proof blocks** preserved. The new manifest binds **67 artifacts**. Cold validation
overlaps other checks and is not a speed comparison. The validation record also
preserves the corrected interpretation: conditional refutations do not imply
that the original is UNSAT; its SAT model is independently checked.

## 2026-11-15: retained global inventory and indexed original selection

[The global navigation comparison](indexed-original-navigation.md) replays the
saved six-pattern append without new acquisition. Retaining the checked inventory
reduces the complete measured two-query sequence **138.45321 ->
75.96089 seconds (45.14%)**, including initial
construction and both original selections. The final query alone falls
**65.45308 -> 1.40345 seconds**.
Most of the old cold global cost is repeated semantic checking.

**Next cost to remove:** complete route rebuilding still costs **1.12777 of
1.40345 seconds (80.36%)** in the warm full query. Original selection costs only
**0.07732 seconds**. Reuse the existing complete route-maintenance state during
fresh bounded expansion and global queries; do not prioritize more selector
micro-optimization. The index reduces graph visits (26,109 to six option-source
checks across two graphs), but it adds retained state and changes selection time
only slightly. All methods end with **20,270 / 2,916** checked pattern/prepared
objects; indexes additionally retain **13,055 / 13,054-node** graphs.

The new indexed selector preserves exact selections and uses full composition
for sources outside its original graph. Both indexed updates check only
**6 option sources**, but complete-sequence results against retained
full composition are mixed: **74.19371/73.95375 seconds** in the first repetition
and **75.46496/77.96803 seconds** in the second (indexed/full). Keep the index
optional. A mean from two variable observations does not establish a stable
net benefit or reduced peak RAM. Coverage remains **68/83**; this is replay of
previous work, not a newly completed original.

Resume fresh discovery from **`cnf-original-handoff/report.json`** using
**`compare_cnf_original_handoff.restore_checkpoint`**. Next is **40/158/467**,
original **case 1443**, retained index **72**, no pending split. Preserve evidence
**(1, 42, 156, 56, 1)** and **two bridges**. Keep the inventory and complete
maintained routes alive through a bounded sequence of new expansions and global
queries. Cold reconstruction, initial global checking and growth of retained
state remain open; no unrestricted-SAT efficiency bound follows.

Independent cold validation passes in **259.30996 seconds**, checking all
**twelve selections and coverage certificates** with the original algorithms on
fresh inventories and verifying all **4,413 reference nodes**. The copied
scheduler bodies match their frozen baseline after reversing only the closure
calls and extra argument. All **254 tests** pass; the manuscript builds to
**165 pages** with all **64 previous proof blocks** unchanged. All **1,634 prior
artifacts / 31 manifests** and **95 historical source files** are preserved.
The new manifest binds **32 artifacts**. Validation tasks overlapped, so cold
elapsed time is not a performance comparison.

## 2026-11-15: share maintained routes with global queries

[Maintained global queries](maintained-global-catalog.md) reduce mean updated
query time **1.52633 -> 0.23719 seconds (84.46%)** while performing the same
full composition, plan checks and original selection. Both methods retain the
same inventory and route maintenance; the baseline rebuilds another catalog.
The **complete short sequence regresses 70.96985 -> 71.79572 seconds (1.16%)**:
initial checking varies more than the warm-query saving. Preserve that result;
measure longer retained sessions before claiming a total-cost improvement.

Fresh expansion stores **27 patterns** and closes the selected residual of
**case 1443**. One cofactor reaches an inherited contradiction after two probes;
the other uses 25 new nodes, interleaving binary-path reductions, elimination
and probes before a polarity change exposes a **Horn, zero-valid** terminal.
Coverage stays **68/83**: other original obligations remain. This shows a
composable reduction chain, not a new tractable class for every CNF.

**Next discovery target:** **40/163/490**, original **case 1190**, index **31**,
no pending split. Keep the checked inventory and complete maintained catalog
alive across several such residuals, measuring startup amortization. Investigate
repeated reduction chains using exact certified edges, not shape similarity.
**Largest complete-cost gap:** parent restoration **124.46543 seconds** and
initial global checking/construction **67--69 seconds**; cold final coverage
is **71.74615 seconds**. These dominate the remaining **0.23719-second** warm
query. Positive-only stored proofs cannot certify negative frontier claims.
Within the first retained worker, preparation costs **1.04254 seconds** versus
**0.22849 seconds** local expansion; full-table digests alone cost **0.48173
seconds**, and a complete seed copy remains. Compare removing redundant
copying under the checked append boundary before further query tuning; retain
the earlier append-time guarded-digest regression.

Resume **`cnf-session-catalog/report.json`** using
**`compare_cnf_session_catalog.restore_checkpoint`**, report SHA-256
`f856409b5a58b402ccf6f545dc8570cae22952a79b2b06460a8f68ab2635e10b`.
Use `next_selection`, not the completed `source`. Evidence is
**(1, 42, 156, 57, 1)** with **two bridges**. History is **779,272,192 bytes /
42,368 patterns**, up **372,736 bytes**; delta **438,272 bytes / 20,280 compressed**.
Both methods end with **710 routes**, no pending targets, and
**20,297 / 2,916** checked pattern/prepared objects. Catalog sharing adds no
persistent index; peak RAM is unmeasured. Reference nodes grow **4,413 -> 4,481**;
positive coverage stays **3,564 steps**. Guards preserve acquisition ledgers and
reject stale authority, but rely on immutable caller-owned cached objects.

All **259 tests**, independent replay of **eight global queries**, prefix
catalog checks and reference validation pass; all **64 previous proof blocks**
are preserved. The detailed validation record binds previous artifacts and
sources. No unrestricted-SAT complexity or minimum-expansion bound follows.

## 2026-11-15: batch copies and continued conditional discovery

[The batch-copy comparison](expansion-without-batch-copy.md) stores **82 new
pattern records** across four bounded expansions: 30 eliminations, 27 probes,
17 binary-path reductions, three family terminals and five unresolved records.
The terminals include Horn/zero-valid and 2-CNF cases, but overall coverage stays
**68/83**. The sequence charges **105 admission entries**, including re-entry;
twelve final entries remain unstored. Recognized endpoints do not imply cheap
recognition or acquisition of every ancestor.

**Retain the negative result:** omitting all per-batch seed copies avoids
**3,118,911,488 logical copied bytes**, yet mean four-worker time regresses
**4.61350 -> 6.28484 seconds (36.23%)** and the complete sequence regresses
**75.23972 -> 77.78679 seconds (3.39%)**. Both methods still hash all historical
tables and retain identical evidence. The first digest without a copy takes
about **3.28 seconds**, versus **0.44--0.50 seconds** after copying; later scans
are similar. OS/cache causality is unmeasured. Keep the copied-seed default;
test copying the first batch only during subsequent fresh discovery. That
combined policy has not been measured and cannot inherit a speedup by adding
times from separate runs.

**Resume** `cnf-copyless-sequence/report.json` with
`compare_cnf_copyless_sequence.restore_checkpoint`, report SHA-256
`0cf43154fba97eae8b971d700b7381fa671d2347aac4f45a41300ad208e1dcfd`.
Use **`next_selection` with its pending split**, at **26/94/284**, not the initial
`source`. Preserve evidence **(1, 42, 156, 63, 1)** and **two bridges**. Initial
binding is original **case 1190, index 31**; retained selections have an empty
original-index list. Cold validation checks actual dependency ancestry rather
than inventing a selector binding. Such a path does not transfer SAT truth or
complete the original's other obligations.

**Largest total-cost gaps:** initial global checking/construction remains
**67--69 seconds**, parent restoration **129.01658 seconds**, and final cold
coverage **71.31630 seconds**. Warm query cost is only **0.25 seconds**, plus
**0.31 seconds** output serialization. Reuse the checked session, then investigate
complete cold authority and resumable unfinished work. Persisted positive
coverage alone cannot certify the unresolved frontier. For broader discovery,
track certified reduction chains and the interaction left after each terminal,
not just family labels or matching shapes.

History grows **1,085,440 bytes** to **780,357,632 bytes / 42,450 patterns**;
the union delta is **1,175,552 bytes / 52,938 compressed**. Both methods retain
**20,379 current / 2,916 prepared checked objects**, with no measured peak RAM.
Reference nodes grow **4,481 -> 4,750**. Failure-only archives preserve committed
rows as explicitly unchecked evidence and cannot become verified checkpoints.
All **266 tests**, independent acquisition-prefix and twenty-query replay, and
reference validation pass. No unrestricted-SAT or minimum-expansion bound follows.

## 2026-11-15: checked canonical order and the next original

[Checked canonical-source reuse](checked-canonical-sources.md) closes
**case 1190**, raising structural coverage **68/83 -> 69/83**, and stores **25
new records**. Twelve eliminations, seven binary-path reductions, four probes,
one polarity change and one Horn/zero-valid terminal complete the pending split.
The terminal has **8 variables / 10 clauses / 27 literals**. All twelve formerly
unstored states now have records; the batch enters and stores 25 states.

The new representation check avoids sorting and renaming only after scanning
the source and proving that its order and compact labels already satisfy the
old normal form. It keeps exact keys, maps, certificate policy and stored bytes;
other sources fall back to the original normalizer. No retained cache is added.
Two reversed-order repetitions reduce the **complete startup-and-expansion
sequence 71.96107 -> 68.45498 seconds (4.87%)**; initial global preparation drops
**69.51709 -> 65.98742 seconds (5.08%)**. These are development-case measurements,
not a held-out or unrestricted-SAT guarantee. Both methods keep the batch copy;
the preceding copy-removal regression remains unchanged.

**Next discovery target:** **40/165/494**, original **case 1227**, retained index
**38**, no pending split. Resume **`cnf-canonical-source/report.json`** with
**`compare_cnf_canonical_source.restore_checkpoint`**, report SHA-256
`50c57ea9172332c0bca659299311680db68097e45343f8ef91d71bce9225ed3f`.
Use **`next_selection`**, not the completed `source`. Keep evidence
**(1, 42, 156, 63, 1)** and **two bridges**. The restorer and independent replay
still use the original normalizer; the new inventory is an optional equivalent
implementation for subsequent comparisons and discovery.

**Largest remaining costs:** parent restoration **134.48837 seconds** and
initial global checking still dominate. A cold profile places normalization
at about **20% of instrumented query time**; unit fixed-point reconstruction
is the larger individual primitive. Investigate repeated source-bound checking
and sharing of immutable structure before expanding caches. The existing probe
cache evicts often, but repeated use of those evicted keys has not been measured.
Check whether already validated authority can survive restoration into startup.
A positive certificate does not establish complete negative frontier information.

The candidate accepts **28,169 / 48,182** canonicalization calls and still pays
**20,013** fallbacks. It replaces 11,031,610 old-normalizer input-literal charges
but adds 16,666,740 precheck visits; these counts are not a total CPU-work saving.
History grows **319,488 bytes** to **780,677,120 bytes / 42,475 patterns**. Delta:
**380,928 bytes / 14,120 compressed**. Both methods retain **20,404 / 2,916**
checked current/prepared objects; peak RAM is unmeasured. Reference nodes grow
**4,750 -> 4,802**. All **274 tests**, independent eight-query/prefix replay and
reference checking pass. No previous proof blocks or experiment sources change.

## 2026-11-15: retain checked evidence through replay

[Checked checkpoint replay](checked-checkpoint-replay.md) removes repeated node
verification across the latest five append checkpoints and their startup query.
Two reversed-order runs reduce **replay plus startup 94.29444 -> 87.70659 seconds
(6.99%)**. Suffix replay falls **28.92930 -> 24.22978 seconds (16.24%)**; startup
falls **65.36514 -> 63.47681 seconds (2.89%)**. Node verifications fall
**28,059 -> 23,320**, avoiding **4,739 repeats (16.89%)**. Both arms keep full
archive/source identity checks, ten full table-digest scans, all delta/positive
checks and the complete global query. These are development-history observations.

The live verifier carries exact checked immutable dependencies through guarded,
conflict-checked appends. Failed appends roll back and invalidate it. External
changes, unexplained own-connection writes and policy/schema changes reject reuse;
exclusive file/connection ownership and immutable Python cache objects remain
requirements. No trust cache is persisted. Positive coverage does not establish
complete negative frontier information, so startup still builds and queries the
complete catalog. The fresh control uses the same merge guards and discards
verifiers between phases; the independent audit uses the frozen old restorers.

There are **no new pattern rows or coverage gains** in this replay experiment.
History remains **780,677,120 bytes / 42,475 patterns**, structural coverage
**69/83**, and reference evidence **4,802 nodes**. The candidate carries **1,027**
checked nodes into startup. Both arms finish with **23,320** checked nodes, also
their maximum recorded count. This is not a process-RAM measurement; retaining
objects longer and auxiliary caches still cost memory. All **283 tests** pass.

**Next priority:** resume structural discovery on **case 1227, index 38**, at
**40 variables / 165 clauses / 494 literals**, with no pending split. The verified
acquisition checkpoint remains **`cnf-canonical-source/report.json`**, SHA-256
`50c57ea9172332c0bca659299311680db68097e45343f8ef91d71bce9225ed3f`; use its
**`next_selection`** and **`compare_cnf_canonical_source.restore_checkpoint`**.
Keep evidence **(1, 42, 156, 63, 1)** and **two bridges**. This run changes replay
machinery only, so it does not replace that acquisition checkpoint.

Cold startup still costs about **63.48 seconds**; older parent restoration is
separate (observed **114.50 seconds**, overlapping tests before measured arms).
Extend checked reuse into earlier checkpoint schemas only after verifying their
contracts. A further specific gap is repeated expanded-certificate traversal and direct
semantic rule checking: later positive checks still cost about **2.6 seconds** even when they verify
zero new inventory nodes. Measure source/evidence binding and decoding before
adding another cache. Current evidence supplies no unrestricted-SAT bound.

## 2026-11-15: conditional refutation and shared terminals

[Conditional refutation with a shared terminal](conditional-refutation-reuse.md)
closes **case 1227**, raising structural coverage **69/83 -> 70/83**. A saved
split exposes two chains of three and two new probe reductions. Both reach the
same existing contradiction terminal. Two independent runs store the same
**five new records** in one advance, with no interrupted admissions. This is
exact terminal reuse and a new covered original, not a new tractable SAT class.

Mean local expansion costs **0.15935 seconds**, the complete worker **1.18892
seconds**, and the full sequence **68.83255 seconds**. Initial construction,
global checking and serialization still cost **66.68418 seconds**; the separately
charged parent restore is **140.08953 seconds**. These repeated development runs
do not establish a speedup against another solver. Structural history grows
**73,728 bytes** to **780,750,848 bytes / 42,480 patterns**. Reference evidence
grows **4,802 -> 5,182 nodes**, adding **3,702,784 SQLite bytes**; that validation
cost remains separate from the structural delta. Peak RAM is unmeasured.

**Next discovery priority:** **case 1406, index 64**, **40/168/505**, no pending
split. Resume **`cnf-case1227/report.json`** with
**`continue_cnf_case1227.restore_checkpoint`**, report SHA-256
`240f8151528c19ef69cac3b958abfc489710ffa1961944799d957545ff10f722`.
Use **`next_selection`**, not the completed `source`. Preserve evidence
**(1, 42, 156, 64, 1)** and **two bridges**. Thirteen originals remain unresolved.

Cold checking remains the dominant measured cost. Continue discovery through
retained sessions where possible; extend checked replay only with its exact
source, policy and immutable-dependency guards. Similar reduction chains do not
supply proof transport between different CNFs, and a short refutation on this
case supplies no uniform acquisition bound for arbitrary SAT.

## 2026-11-15: retained discovery across original scopes

[Discovery across retained original scopes](retained-discovery-sequence.md)
raises structural coverage **70/83 -> 72/83**, covering **cases 1406 and 1195**
before continuing into **case 1062**. Two independent four-batch runs store the
same **63 records**: 19 probe reductions, 27 eliminations, 13 binary-path
reductions, one family terminal and three unresolved records. They charge **74
admission entries / 71 distinct inputs**; three entries repeat interrupted work,
and eight inputs still have no stored record.

The first two selected residuals are UNSAT, while their original formulas are
SAT. Their checked paths include earlier conditioning, so local refutation does
not transfer SAT truth to the original. A later **4/5/14** terminal is both
zero-valid and one-valid, but neither Horn nor 2-CNF. It does not close case 1062's
remaining branches. Classification coverage and SAT decision remain distinct.

Mean four-batch sequence time is **73.47861 seconds**, including **66.09003
seconds** initial catalog/global checking, **4.17511 seconds** workers and
**1.02047 seconds** local expansion within those workers. The shared parent
restore costs another **145.39246 seconds**. One paid startup now serves all four
batches; no matched fresh-per-batch comparison or universal speedup is claimed.
History grows **856,064 bytes** to **781,606,912 bytes / 42,543 patterns**.
Reference evidence grows **5,182 -> 5,488 nodes**; peak RAM remains unmeasured.

**Next priority:** resume the pending split at **19/77/261**, within **case 1062,
index 14**. The selector's original-index list is empty for this retained work;
independent dependency-path checking supplies the scope. Resume
**`cnf-retained-discovery/report.json`** with
**`continue_cnf_retained_discovery.restore_checkpoint`**, report SHA-256
`0d59f8bb3018c78b5da947a31d1a0d492103c15968df7d706b7ad1910b038f84`.
Use **`next_selection` and its pending split**, not the initial source bound to
case 1406. Preserve evidence **(1, 42, 156, 69, 1)** and **two bridges**.

The touched prefixes have **75 occurrences / 64 distinct records**. Within
these prefixes across three original scopes, only the inherited contradiction terminal is shared;
**none of the 63 new records is shared across scopes**. This limits the current
cross-input reuse claim. Eleven originals remain uncovered. Continue the mixed reduction chains and
measure whether any nonterminal identities or exact boundary summaries can be
shared; matching reduction names alone is not such reuse. Keep unsuccessful
choices and eight interrupted input identities. Cold reconstruction and checking
remain the largest costs, and support further guarded reuse or a verified
materialized checkpoint. No compact closure or polynomial acquisition bound for
arbitrary SAT follows from these observations.

## 2026-11-15: materialized checkpoint reuse

[Materializing a checked checkpoint](materialized-checkpoint-reuse.md) reduces
measured reconstruction **155.45916 -> 9.94660 seconds**.
Including a fresh complete catalog and global query, mean startup falls
**220.33037 -> 74.76157 seconds (66.07%)**.
Two reversed-order repetitions reconstruct byte-identical databases, retain all
five evidence groups and two bridges, and select the same pending split.
This is a checkpoint-reuse result; structural coverage remains **72/83** and no
new patterns or reference proofs are acquired.

The optional compressed snapshot adds **87,337,082 bytes** of local disk storage.
Publication from an already checked history costs **7.88791 seconds**; a
separate authoritative reconstruction costs **150.88545 seconds**.
Both are charged. The fast path checks the complete database byte identity
before opening SQLite, all logical table digests, code/policy/parent bindings,
all sidecar bytes, bridges and the positive coverage proof. Complete catalog and
negative-frontier checking remain separate, paid startup work. A hash is useful
only relative to the descriptor bound by the reviewed experiment report.

**Next priority:** use the optional restorer in
`experiments.cnf_materialized_resume.restore_checkpoint` with
`experiments/results/cnf-materialized-checkpoint/report.json`, or the unchanged
`continue_cnf_retained_discovery.restore_checkpoint` with the acquisition report.
The final entry point additionally checks all **125 historical source fingerprints**;
this separately measured guard costs **0.01286 seconds**. All **299 tests** pass.
Both return the same acquisition state. Resume its **`next_selection` plus
pending split at 19/77/261**, case **1062 / index 14**, whose selector original-index
list remains empty. Preserve evidence **(1,42,156,69,1)**, **two bridges** and the
**eight interrupted input identities** in the acquisition artifacts. Eleven
originals remain structurally uncovered. With reconstruction reduced, complete
startup checking (64.49429 seconds) remains the largest repeated
cost; keep one checked session across further discovery batches. Investigate
shared nonterminal or boundary descriptions in the pending mixed reductions.
No compact closure or uniformly polynomial acquisition bound is established.

## 2026-11-15: complete the pending mixed reductions

[Completing the pending mixed reduction chains](pending-discovery-closure.md)
closes **case 1062**, raising structural coverage **72/83 -> 73/83**. Two independent
four-batch runs store the same **68 records**: 23 probes, 22 eliminations, 13 binary-path
reductions, three polarity transformations, five family terminals and two unresolved
intermediate records. They charge **84 admission entries / 68 distinct inputs**;
16 entries repeat interrupted work inside this sequence. All **eight earlier
interrupted inputs** and all newly interrupted inputs are now stored.

Three polarity transformations expose Horn terminals without reducing variables,
clauses or literals: **8/10/23**, **14/17/43**, **6/6/16**. A separate **9/18/49**
terminal is all-zero satisfiable but neither Horn nor 2-CNF. These are applications
of existing checked rules, not new tractable classes. The first 19-variable branch
closes before another 36-variable branch is selected; selected size alone is not
monotone progress. Original coverage requires all outstanding structural premises.
The original and all four touched split sources are **SAT**; classification coverage
is separate from SAT decision.

Mean complete sequence time is **70.46120 seconds**, including
**63.74848 seconds** startup and **0.84877 seconds** local
expansion. Checked materialized parent restoration adds **8.70349 seconds**.
History grows **843,776 bytes** to **782,450,688 bytes /
42,611 patterns**; reference evidence grows **5,488 -> 5,612 nodes**. Peak RAM is
unmeasured. Repetition establishes reproducibility, not a matched speedup.

**Next priority:** **case 1121 / index 23**, **41/174/513**, no pending split.
Resume **`experiments/results/cnf-pending-discovery/report.json`** with
**`experiments.continue_cnf_pending_discovery.restore_checkpoint`**. Use
**`next_selection`**, not the completed initial 19-variable source. Preserve evidence
**(1,42,156,72,1)** and **two bridges**. Its default restorer uses the existing checked
materialization of its parent and then applies the new delta; independent audit
uses the original reconstruction chain with that cache disabled.

Touched prefixes reuse **two probe records and one contradiction terminal** from
the preceding case-1062 prefixes. The intersections with earlier cases 1195 and
1406 contain only that terminal. This supports reuse within a resumed original,
without establishing shared nonterminal representations between different inputs.
Across the six case-1062 batches in both checkpoints, **148 entries / 121 distinct
inputs** expose **27 repeated admissions**. All 121 records are now stored; preserving
unfinished control frames remains a possible way to avoid re-entry, with runtime
benefit still unmeasured. Ten originals remain uncovered. Continue discovery in a retained
session and measure actual shared identities or certified boundary descriptions.
No compact closure or uniformly polynomial arbitrary-SAT acquisition bound follows.

## 2026-11-15: a pending branch survives a complete admission ledger

[The next mixed-family sequence](case1121-discovery.md) closes cases 1121 and
1336, raising structural coverage to **75/83**, and stores **67 records**.
All 67 admitted inputs are eventually stored, yet case 1063 retains a pending
**22/89/309** split whose second branch has admitted zero inputs. Completed
serialization is not complete structural expansion. Preserve the pending split
alongside interrupted input identities. The same run checks a **14/16/34 ->
13/14/30** affine projection, including exhaustive boundary-model comparison.
History grows **913,408 bytes**; separate reference evidence grows **5,423,104 bytes**.
Resume the new `cnf-case1121-discovery` checkpoint's `next_selection` in a retained
session. Eight originals remain uncovered; neither cross-original boundary sharing
nor uniformly polynomial acquisition is established. Full costs, replay evidence
and preservation anchors are in the linked record.

## 2026-11-15: retained branches complete three more originals

[The case-1063 continuation](case1063-discovery.md) raises structural coverage
**75/83 -> 78/83**, completing cases 1063, 1371 and 1158 with **54 new records**.
Case 1063 needs three additional records after fifty had been stored; all nine
inputs interrupted later in case 1371 are also completed. Horn/2-CNF overlap and
a polarity transformation into Horn remain explicit. Case 1158's selected residual
is UNSAT while its original is SAT, preserving the need for checked conditioning
ancestry. History adds **733,184 bytes**, separate reference evidence **3,682,304 bytes**.
The next source is **1196 / index 36**, **43/181/549**, no pending split. Follow the
new checkpoint's `next_selection`. Five originals remain uncovered; exact prefix
reuse, full costs and validation are in the linked record. Coverage of this retained
corpus remains distinct from generalization to new CNFs and an arbitrary-SAT bound.

## 2026-11-15: the retained 83-source subset is complete

[The case-1196 sequence](case1196-completion.md) raises checked structural coverage
**78/83 -> 83/83**, using six batches with the existing per-batch limits. Both
repetitions store **144 records** on **147 admissions**; all interrupted inputs
are completed and the final source selection is null. Four small terminals and
two polarity maps pass exhaustive bounded checks. All 83 source formulas exactly
match the historical retained-policy misses, so this is development-set completion,
not a fresh holdout or a new full-corpus measurement. History adds **2,019,328 bytes**;
separate reference evidence adds **15,405,056 bytes**. Restore the completed
`cnf-case1196-discovery` checkpoint for combined-policy full-corpus checking and
then frozen-policy evaluation on new unlabelled inputs. Do not restart an old
pending source. Certified sharing beyond terminals, paid trace acquisition and
generalization remain open; no arbitrary-SAT polynomial bound follows.


## 2026-11-15: checked union of the full historical corpus

[The explicit policy union](full-corpus-coverage.md) checks **1,497/1,497 historical
inputs**, including **985/985 non-tiny cases**, without acquiring new states. Every
source is bound to its own policy configuration and positive proof. Four fresh
processes pass; all **306 tests** pass. Mean replay is **46.48527 s** with historical
restoration and **11.22907 s** from an **11,271,594-byte compressed** standalone
bundle. Historical acquisition remains charged; the bundle adds storage and
cannot resume expansion. Peak RAM is unmeasured.

The old successful set shares **67 nonterminal steps** up to eighteen variables
after duplicate roots are collapsed, whereas the old/new policy proofs share
only twenty tiny family steps. The next experiment should test whether these
larger edit-family components reduce acquisition on unseen edits and mixtures
under a frozen policy and budget. This closes the combined historical-replay gap,
not generalization, globally minimal expansion or unrestricted polynomial SAT.


## 2026-11-15: transfer control separates reuse from early family exposure

[The 42-input study](subsumption-transfer-controls.md) finds that the candidate
shared eighteen-variable source reduces to 2-CNF. Twelve template transfers are
valid, but an early-family control needs no template and bypasses probing on
33 inputs. Coverage remains **41/42**; fresh probes fall **1,022 -> 503**, new
patterns **197 -> 107**, working SQLite **2,510,848 -> 1,466,368 bytes**, and mean
preparation plus queries **0.49636 -> 0.38107 s**. Two repetitions and a constructed
sample establish no general speedup or arbitrary-SAT bound. All **318 tests** pass.

The inherited admission counter does not cover fused-conditioning `_discover_profile`
entries: the initial diagnostic finds eighteen recorded nodes outside it in each
arm. Historical “32-state” counts refer to that ledger, not a global acquisition
bound. Preserve this correction and count actual stored and unfinished states.
The largest remaining cost is new input 41, a **48/204/612** random CNF with 272
probe attempts and unknown coverage. Inspect its persistent frontier, retaining
the frozen inputs and all previous results. The original 83-source checkpoint
remains complete and must not be restarted.


## 2026-11-15: complete admission exposes the unresolved interaction

[The corrected admission layer](complete-admission-frontier.md) accounts for both
acquisition entrances before profile computation and keeps all old proof formats.
At allowance 32 it avoids **40 fresh probes**, producing the **same 107 stored
patterns and 41/42 coverage**. No storage gain is claimed. At allowance 4096 the
last query returns normally on 391 admissions and 357 new patterns, but still
has one connected **38/165/502** selected residual at depth zero. This is the next
structural target, bound in `cnf-complete-admission/selected-frontier.json` to the
original 48-variable input; the generous archive is the next restoration source.

Four preserved 32-state restarts add 79 patterns to the previous 107 but repeat
33 admissions and remain capped. Investigate checked persistence of unfinished
profiles and transient restrictions. A complete state ledger does not bound
verification, repeated visits or total time. All 323 tests and sixteen cold
archives pass; the old 83-source checkpoint remains complete and unchanged.


## 2026-11-15: a saved-pair ranking counterexample and 42/42 coverage

[The equal-budget pair comparison](transfer-split-selection.md) closes the last
transfer input via residual variable 14, with 13 new records and 30 probes. The
initial smaller-cofactor choice, variable 6, remains open after 45 probes. Of four
saved pairs, only variable 14 closes both children: one reduces to two 2-CNF
components and the other to a contradiction. Testing all four costs 38 admissions
and 188 probes per repetition. This is adaptive completion, not a holdout or a
uniform arbitrary-SAT result.

The union checkpoint preserves 477 patterns and all four alternatives; all 42
originals have checked coverage and `next_selection` is null. Restore
`cnf-transfer-split/checkpoint.json` through its validator's restoration helper.
Next investigate indicators or reusable bounded lookahead that predict these
propagation cascades on newly frozen inputs. Cold history verification dominates
local expansion, and source-only controls show no fresh-probe reuse benefit for
the initial pair. All 327 tests and thirteen cold archives pass; no old source,
proof block, result or incomplete alternative is deleted.


## 2026-11-15: lookahead reuse exposes a candidate-availability gap

[The frozen 24-input study](lookahead-bank.md) finds no saved source pairs on
22 selected residuals at conditioning depth zero: their binary-clause count is
zero. Only two connected mixtures exercise saved-pair ranking. An optional checked
probe bank avoids 36 repeated probes, but lookahead still uses 106 probes versus
72 for size ranking, chooses the same pairs, stores more bytes and adds no original
coverage. No arm is capped. The bank is not enabled as a default optimization.

Next acquire a common candidate pool through charged ordinary conditioning or
broader source assumptions before comparing ranking. Keep both polarities,
verification and persistence in the cost account. The new 24 depth-zero unknowns
are distinct from the completed previous 42-input stream. All 331 tests and the
seed plus eight comparison archives pass cold checks; all previous proofs and
results remain intact. This is no unrestricted-SAT or negative SAT verdict.


## 2026-11-16: broader candidates and repeated split verification

[Exact source conditioning](bootstrap-conditioning.md) supplies candidates for all
24 selected residuals, including those without binary clauses. Both unit-closed
branches are checked and persisted before expansion. Under the supplemental
workflow comparison, enumeration covers 5/24 versus ordinary depth one's 4/24,
with 3,946 versus 5,699 probes and 558 versus 737 new patterns. It takes longer:
7.41975 versus 6.13657 seconds for the query stream. First and size selection each
cover 2/24. Source assumptions are charged separately from recognition admissions;
ordinary restarts the original while external routes reuse depth-zero ancestors.

The immediate reuse opportunity is exact incremental split verification: a
separate diagnostic reproduces the graph and finds 3,913 checks for 86 distinct
records. Rebuilding all earlier routes after each pair causes the quadratic sum.
Cache immutable checked evidence with exact policy/source binding, retain pending
child dependencies, and preserve independent cold replay. Then attack the nineteen
uncovered originals through deeper interactions and better component/pivot choices.

The union checkpoint retains 1,154 patterns, 96 pairs, 17 missing children and
5/24 coverage. All 335 tests and eleven cold archive checks pass. The initial
validator's archive-path collision was repaired with byte-identical original seed
reconstruction; the failure and recovery are preserved separately. The final
checkpoint and all earlier results remain usable. No arbitrary-SAT efficiency
bound, SAT/UNSAT verdict or new Lean refinement is claimed.


## 2026-11-16: incremental split checking removes repeated route work

[The matched registry comparison](incremental-split-checking.md) reduces mean
query time 7.41290 -> 4.26395 seconds and split checks 3,913 -> 258, while preserving
candidate choices, 3,946 probes, 558 new patterns, all archive bytes, positive
proofs and 5/24 coverage. Live metadata is additional; there is no persistent-space
or peak-RAM reduction. Cold proof checking is unchanged. All 341 tests and nine
cold archives pass, including pending-child activation without a new pair,
invalidations and acquisition-free replay.

The next discovery target is case 16, the largest mean unresolved query after
optimization: 0.31922 seconds, 205 probes and 27 admissions, below the cap. Its
59-variable / 245-clause / 743-literal selected component has four saved splits
with all eight child records present, but none covered under the full retained
union. Follow existing reductions and investigate deeper interaction; do not
repeat these acquisitions. Cases 17 and 22 are useful uncapped controls.

Restore the unchanged 1,154-pattern / 96-pair parent union, using the exact source
and branch bindings in `cnf-split-registry/next-discovery.json`. The enumeration
comparison's 643-pattern histories contain fewer alternatives. All previous
results and 64 proof blocks remain intact; nineteen current originals remain
unknown. No unrestricted-SAT efficiency claim follows from the runtime saving.


## 2026-11-16: nested conditioning closes case 16

[The deeper continuation](nested-conditioning-discovery.md) raises current
coverage 5/24 -> 6/24. All 59 first-level source pivots leave the original uncovered
under the fixed recognizer and flat history; nesting eleven new pairs below the
saved pivot 7 closes it. The original proof has twelve conditional nodes, depth
five, 265 unary reductions and nine family leaves. This is branch-dependent
conditional exposure with reductions, not a fixed five-variable backdoor or a
minimum-depth result. Only the canonical contradiction is shared, on five paths;
no broad nonterminal reuse is demonstrated.

Nested work uses 2,403 probes, 275 patterns and 22 source assumptions, versus
2,291, 272 and 110 for the unsuccessful flat control. The successful final
resumption adds 27 patterns and 215 probes with no fresh source assumption,
retaining 248 earlier new patterns. All 345 tests pass. Every primary batch archive
and the union have acquisition-free cold proofs; all old artifacts and 64 proof
blocks remain unchanged.

Resume from `cnf-nested-refinement/checkpoint.json`: 1,701 patterns, 162 pairs,
17 inherited missing children and 6/24 coverage. Preserve the flat control's
unsuccessful records as well. Case 16 is complete; next test the adaptive policy
on case 17's 60-variable / 255-clause / 765-literal component, with case 22 as a
control. Eighteen originals remain unknown. The main discovery gap is predicting
useful adaptive reduction paths; the 265 unary proof steps are a supporting
storage/checking target. Neither finite success nor shallow observed depth implies
uniform polynomial expansion on arbitrary SAT.


## 2026-11-16: transfer the policy and measure the value of added history

[The unchanged nested policy](case17-policy-transfer.md) closes case 17 in one
batch, raising coverage to 7/24. Both the full union and the pre-case-16 control
produce identical acquisitions, choices and target proofs: 89 new patterns, nine
pairs, eighteen source assumptions and 531 probes. None of the 547 patterns or
66 pairs acquired for case 16 contributes to the new proof. Seven older pattern
steps still contribute. This is policy transfer on development data, not evidence
of broad cross-input reuse of nonterminal components.

The checked 96-step proof has ten conditional nodes, 84 unary reductions, two
constant family leaves and maximum conditional depth six. Only the contradiction
is shared, on ten paths. There is no fixed six-variable backdoor or minimum-depth
claim. Full-history startup plus cold replay costs 11.50553 seconds, versus
0.62379 seconds local expansion. Mean full-stream time is 12.86418 versus 8.59953
seconds for the older-history control; the arms start with different coverage and
check different amounts of evidence. A checked source-local working view with
exact global fallback is a supporting opportunity, not an implemented speedup.

The preservation union keeps 1,790 patterns, 171 pairs, seventeen inherited
missing children and a 446-step proof for seven originals. All 345 tests and
independent checks of both parents, four trial archives and the union pass.
Seventeen originals remain unknown. The next bound discovery target is case 22's
disjoint binary mixture with a 48-variable residual. Test policy transfer and
separate easy-component reuse from random-core closure. No arbitrary-SAT
efficiency bound or new Lean refinement follows from this finite experiment.


## 2026-11-16: root-complete checking closes the disjoint mixture

[The optional scoped registry](scoped-refinement.md) preserves all reachable
ordinary and split routes, while deferring unrelated semantic checks to the full
cold audit. Both modes use the complete history and unchanged acquisition policy.
Case 22 closes with nine new patterns, two pairs, four source assumptions and
29 probes, raising coverage to 8/24. Acquisitions, choices, proofs and archive
bytes match across two reversed repetitions. Whole-stream time falls 12.59685 ->
6.94722 seconds (44.85%); mean process RSS falls 21.83%. No persistent bytes are
saved. Startup still scans global identities and historical row maps.

The original proof has 32 distinct steps: one decomposition, three conditional
nodes, 26 reductions and two family leaves. Twenty-three steps were retained and
nine are new. An easy nine-variable 2-CNF component is separate from the random
core's four contradiction leaves. Only the contradiction is shared; depth three
is not a fixed backdoor or a minimum-depth guarantee. All 351 tests pass, including
pending activation, interrupted resume, relevant corruption and writer/policy
invalidation. The complete parent, four trial archives and union pass independent
acquisition-free checks. A scoped live query alone does not validate unrelated
history. All earlier artifacts, sources and 64 proof blocks remain intact.

The full union retains 1,799 patterns, 173 pairs, seventeen missing children and
a 477-step proof for eight originals; sixteen originals remain unknown. Case 23's
connected binary mixture is next, with a 59-variable / 255-clause / 767-literal /
width-four residual and eight present but uncovered saved children. Use the new
checkpoint and bound successor. Full cold checking now takes about 86% of scoped
stream time; sharing a guarded session and complete audit across queries is the
next cost opportunity, requiring a separate matched test. No uniform arbitrary-SAT
efficiency bound, new Lean refinement or new SAT/UNSAT output API is claimed.


## 2026-11-16: grouped audits close three originals with a memory tradeoff

[Sharing the complete audit](grouped-checkpoints.md) closes cases 23, 18 and 15,
raising coverage 8/24 -> 11/24. Both workflows add 147 patterns and 21 pairs with
42 source assumptions and 707 probes. Each query proof is checked independently
on its exact snapshot; every intermediate archive remains stored. Full auditing
moves from every batch to group end, reducing sequence time 24.13644 -> 11.65332
seconds (51.72%). All acquisitions, proofs and snapshot bytes match. Unrelated
corruption detection is delayed; the grouped intermediate archives are not
globally certified during execution. Final publication requires the full audit.

Mean peak RSS rises 7.70%, from 453.58 to 488.51 MB, and persistent bytes are
unchanged. Preserve this regression. A separate retrospective validator fully
checks all twelve prefixes, original bindings, immutable history and reachable
catalogs; its 165.97-second validation cost is outside paired stream timings.
All 356 tests pass. Earlier artifacts, source files and 64 proof blocks remain
unchanged; no inference default or new Lean refinement is introduced.

The connected input closes through eight conditional nodes and 63 reductions,
with no decomposition step. Its leaves expose contradiction and a five-variable
2-CNF. The random cases add Horn/zero-valid and zero/one-valid family overlaps.
Depths four, four and five are branch-dependent, not fixed backdoor sizes. Only
the contradiction is shared within each proof; no later proof uses a newly
acquired pattern from an earlier query. The saving is audit reuse, with broader
nonterminal reuse still open.

The union retains 1,946 patterns, 194 pairs, seventeen inherited missing children
and a 665-step proof for eleven originals; thirteen remain unknown. Resume from
cnf-grouped-checkpoints/checkpoint.json. Case 19 is next, with a 58-variable /
276-clause / 841-literal / width-four residual and eight present, uncovered saved
children. One final full audit still takes 59.6% of sequence time; compression
takes 17.0%. Investigate checked parent reuse plus new-record verification with
explicit trust and fallback, and profile memory before growing groups. No
unrestricted-SAT efficiency bound or SAT/UNSAT output claim follows.

## 2026-11-16: case 19 closes; checked canonical form trims the full audit

[Canonical cold auditing](canonical-cold-audit.md) closes case 19 with 35 new
patterns, five pairs, ten source assumptions and 135 probes in one batch.
Coverage rises **11/24 -> 12/24**. The 42-step proof has six conditional nodes,
35 reductions (28 probes, four binary-path steps, three eliminations) and one
contradiction terminal. It reuses seven retained pattern steps and one split.
Maximum conditional depth is three, with changing coordinates, not a fixed
backdoor of size three. Only contradiction is shared within the proof; 48
unfolded occurrences become 42 steps. Larger reusable components remain open.

A profile of the frozen parent identified repeated normalization as a cost.
The optional complete auditor now uses the existing checked canonical-source
fast path in all verifier views. Every actual source is scanned; fallback keeps
the old normalization. It still independently verifies every node, split,
original binding and coverage proof. No parent-validity flag or warm cache is
trusted, and acquisition remains forbidden during checking. Earlier negative
checker-index experiments are preserved, not repeated without new evidence.

Four alternating-order paired runs give audit time **6.75146 -> 6.46583 seconds
(4.23%)** and whole-stream time **8.20199 -> 7.88948 seconds (3.81%)**. All
acquisitions, proofs and corresponding snapshot hashes match. Mean peak RSS
increases **589,824 bytes (0.153%)**; persistence is unchanged. The fast path
accepts 3,316 calls and falls back on 2,692. It adds precheck work, so the saving
is avoided sorting/renaming rather than fewer counted literal visits. The full
audit still consumes **82.0%** of stream time; compression takes about **9.0%**.

All **360 tests** pass. Independent retrospective replay checks all eight trial
archives, positive proofs, original bindings, complete reachable catalogs and
immutable prefixes; parent and union replay also pass. This research validation
takes 119.72 seconds, outside operational means and partly concurrent with the
test suite. All previous 290 sources, 3,290 artifacts and 64 manuscript proof
blocks remain unchanged. There is no inference-default change or new Lean proof.

The new union retains **1,981 patterns / 199 pairs / 17 inherited missing children**
and a **706-step positive proof for twelve originals**. Twelve remain unknown.
It occupies **37,580,800 SQLite bytes / 1,883,472 gzip bytes**, growing by 696,320
and 49,145 bytes respectively relative to the parent. Restore
`experiments/results/cnf-canonical-audit/checkpoint.json`.

**Next discovery target:** case **6**, random 3-CNF, selected residual
**36 variables / 148 clauses / 444 literals / width three**. All eight children
of its four saved pairs exist. The false child of saved pivot **13 is already
covered**, while its true child is not; the other six children are also uncovered.
Inspect and reuse that covered side before further acquisition. Historical
costs rank this target; they do not predict a new runtime bound. Keep broader
nonterminal reuse and conditional-depth growth as discovery gaps. Audit work
remains dominant; avoid assuming that more caches or weaker validation will
improve it. These finite measurements do not establish efficient arbitrary SAT.

## 2026-11-16: saved splits expose a minimum-cost selection counterexample

[Case-6 split-history control](saved-split-reuse.md) raises coverage **12/24 ->
13/24** and exposes a failure of the current remaining-literal heuristic. The
complete parent already selects pivot 13 and skips its covered branch. This
route adds **74 patterns / 547 probes / ten source assumptions**. An isolated
copy omitting only the four source-split records, while retaining every pattern
and every other split, reconstructs pivot 11 and adds **63 patterns / 345 probes /
twelve assumptions**. Both close in one batch. The intervention changes saved
selection information and certificate reuse together; it is not an empty-history
solve or a reason to discard history generally.

Visible remaining-literal scores for pivots 11,15,8,13 are 796,820,758,409.
An acquisition-free diagnostic replacing this by distinct uncovered obligations
changes no choice at twelve remaining source nodes. Do not implement that
ineffective fix on this parent. The better next test retains all alternatives
and charges bounded downstream simplification trials, reusing every admitted
state before committing further budget. Consult existing lookahead experiments
and retain regressions. Minimum visible frontier is not minimum future cost.

Two reversed paired runs give whole-stream **8.07061 vs 7.82088 seconds**, and
mean peak RSS **410,058,752 vs 384,090,112 bytes**, retained versus control.
The retained route has 17.46% more new patterns and 58.55% more probes, but slightly
faster local expansion (0.24952 vs 0.25645 seconds). It has more SQLite bytes but
a 1,275-byte smaller gzip snapshot. Cost dimensions disagree; no general speed,
memory or compression claim follows. Complete auditing still takes about 82%.

The retained/control proofs have **86/76 steps**, conditional depth **5/4**, one
component decomposition each, and contradiction, 2-CNF and Horn/zero-valid
terminals. Neither depth is a fixed backdoor-size claim. Their new pattern and
split sets are disjoint: the union retains all **137 new patterns / ten new split
identities**, with no new nonterminal reuse between these two routes. The
control's first split matches a historical identity but was reconstructed.

All **363 tests** pass. Frozen independent replay checks both initial variants,
all four trial archives and the union, plus query proofs, original bindings,
reachable catalogs and immutable per-variant prefixes. Successful validation
takes 88.50 seconds outside operational means; an earlier next-pointer failure
and its code are preserved separately. Missing optional roots are now checked
before composition and remain unknown. All earlier 294 sources, 3,338 artifacts
and 64 proof blocks remain unchanged.

Restore `experiments/results/cnf-saved-split-reuse/checkpoint.json`: **2,118
patterns / 209 pairs / 17 inherited missing children / 13 of 24 originals covered**,
with a **779-step proof** and **39,448,576 SQLite / 1,970,166 gzip bytes**.
Eleven originals remain unknown. Next is **case 11**, with a selected **45-variable /
196-clause / 608-literal / width-five** residual. Eight saved children are present
and uncovered. Its depth-zero original root exists; its optional depth-one root
does not. No inference default, Lean proof or arbitrary-SAT bound is changed.

## 2026-11-16: a charged pilot improves downstream route selection

[Testing two saved routes](pilot-refinement.md) closes case 11 and raises coverage
**13/24 -> 14/24**. The optional pilot completes one nested acquisition on each
of the two best saved routes before committing. All work shares the ordinary
128-admission / sixteen-operation batch allowance. Partial trials stay on their
arm until complete and survive cold restart. The current implementation requires
an unresolved source below a unary selected root prefix and two saved choices;
it is not a general component scheduler. Exact closure uses the frozen checker.

Initially pivot 6 has score 1106 and pivot 32 has 1118. The pilot spends **three
admissions / 28 probes** on the first, leaving three obligations and 1535 literals,
and **seven admissions / 27 probes** on the second, leaving one obligation and
559 literals. It selects pivot 32, and one further acquisition closes the original.
All losing-trial results remain stored. The older failed one-profile lookahead
and the case-6 counterexample remain preserved.

Committed/pilot totals are **44/19 new patterns, 178/77 probes, eighteen/six source
assumptions and nine/three new splits**. Both close in one batch. Two reversed
paired runs give expansion **0.27211 -> 0.11072 s (59.31%)**, whole stream
**8.23501 -> 7.85315 s (4.64%)**, and mean peak RSS **388,456,448 -> 382,541,824
bytes (1.52%)**. Total SQLite/gzip size falls 1.17%/1.43%. Full auditing still
uses 84.0% of candidate time, compression 9.5%, and expansion 1.4%. Do not scale
acquisition savings into total-cost or unrestricted-SAT claims.

The control proof has **53 steps / depth five**, the pilot **29 steps / depth two**.
Both use conditional nodes and unary reductions to expose contradiction, with
no component decomposition. The pilot proof uses sixteen new and thirteen
parent steps; its three losing-trial patterns are unused but retained. The arms
share exactly those three exploratory patterns and one split; no new pattern
is common to both final proofs. This is not broader nonterminal or cross-input
reuse. Depth uses changing local coordinates, not a fixed backdoor-size bound.

All **367 tests** pass, and independent frozen replay checks the parent, four
trial archives, query proofs, reachable catalogs, budget accounting, cold pilot
recovery and the union. Validation takes 75.45 seconds outside operational means,
partly concurrent with tests. All earlier 298 sources, 3,378 artifacts and
64 proof blocks remain unchanged. No default solver or Lean theorem changes.

The union keeps **2,178 patterns / 220 pairs / seventeen inherited missing children**,
with an **807-step positive proof for fourteen originals**; ten remain unknown.
It occupies **40,517,632 SQLite / 2,037,803 gzip bytes**, retaining sixty distinct
new patterns and eleven splits from both arms. Restore
`experiments/results/cnf-pilot-refinement/checkpoint.json`.

**Next test:** transfer the unchanged pilot and committed control to case **13**.
Its selected residual is **47 variables / 213 clauses / 649 literals / width four**.
All eight saved children exist; pivot 41's true child is covered, the other seven
are not. Both original roots exist. Check the unary-prefix precondition and
charge all trial work. Broader replication is needed before adopting the pilot;
known negative controls and worst-case acquisition/space gaps remain open.

## 2026-11-16: pilot transfer exposes the cost of an unnecessary trial

[The unchanged pilot on case 13](pilot-transfer.md) raises structural coverage
**14/24 -> 15/24**, but gives the same 38-step proof as committing immediately.
Both choose saved pivot 41. Committed/pilot totals are **27/37 new patterns,
128/179 probes, six/eight source assumptions and three/four splits**. The pilot
inserts exactly one alternative trial after the first operation, then performs
the same continuation. Its ten extra patterns add no measured corpus coverage
and are unused by this proof. They remain stored; future reuse is unproven.

Local expansion rises **37.18%** (0.13244 -> 0.18168 seconds), peak RSS **0.40%**,
SQLite **0.41%** and gzip **0.53%**. Whole-stream means are 8.33858/8.24283 seconds,
but the two paired comparisons disagree on the faster mode. Do not claim the
small mean difference as a reliable total-time gain. Complete auditing remains
about **83--84%** of time. Both modes use the same full parent, frozen policy,
shared budgets and independent checks; this is a known development input.

The proof uses four conditional nodes, 32 unary reductions and two terminals:
contradiction and a five-variable dual-Horn/one-valid residual. Eleven steps and
one split predate this continuation; 27 steps and three splits are new. Only
contradiction is shared within the proof. Depth four uses changing coordinates,
not a fixed backdoor bound. Identical proofs on the same original do not establish
new cross-input reuse, and structural coverage is not a SAT/UNSAT output API.

All **367 tests** pass. Frozen independent replay checks the parent, four trial
archives, union, query proofs, original bindings, reachable catalogs, immutable
prefixes, cold pilot phases and shared budgets. Validation takes 76.24 seconds
outside timing, partly concurrent with tests. The acquisition-free preflight
costs another 0.15935 seconds separately. All 302 prior sources, 3,417 artifacts
and 64 manuscript proof blocks remain unchanged. Only a transfer driver is added.

Restore `experiments/results/cnf-pilot-transfer/checkpoint.json`: **2,215 patterns /
224 pairs / seventeen inherited missing children**, with an **844-step proof for
fifteen originals** and **41,099,264 SQLite / 2,073,167 gzip bytes**. Nine remain
unknown. Every losing-trial result is retained.

**Next:** decide when a second trial is worth acquiring, tested against committed
and always-pilot controls on **case 21, a connected binary mixture**. Its selected
residual has **45 variables / 201 clauses / 616 literals / width four**. All eight
saved children of pivots 2,1,23,17 are present and uncovered; only the depth-zero
original root exists. Check the pilot prefix precondition. A gate based on whether
the first trial reduces unresolved literal mass is a post-hoc hypothesis only:
case 11 grew 1106 -> 1535; case 13 shrank 610 -> 539. Freeze the gate before new
acquisition. The earlier case-6 counterexample rules out trusting covered-child
presence alone. No default policy or unrestricted-SAT guarantee changes.

## 2026-11-16: a progress gate avoids an unhelpful second route on case 21

[The optional progress gate](progress-pilot.md) closes the connected binary
mixture **case 21**, raising structural coverage **15/24 -> 16/24**. The rule was
frozen before acquisition: after one completed trial, skip the second if the
selected unresolved literal mass strictly decreases, or the query closes.
Otherwise use the unchanged two-route pilot. The baseline and partial work
survive restart; all work shares the same 128-admission / sixteen-operation
batch allowance. This is a scheduling heuristic, not a cost bound.

The first route at pivot 23 falls **1141 -> 1099 literals** after **eight
admissions / 53 probes**. The gate stops exploration. Always-pilot tries pivot
17 for **seven admissions / 52 probes**, seeing **1097 literals** and switching.
Gated and committed totals are **24 patterns / 100 probes / eight assumptions /
four splits**, versus **32 / 175 / twelve / six** for always-pilot. The gate
matches committed operations, proof and SQLite/gzip bytes. The two-literal
advantage did not justify extra exploration on this input.

The committed/gated proof has **42 steps**, five conditional nodes, 36 unary
reductions and six contradiction occurrences. Eighteen steps and one split
predate continuation; 24 steps and four splits are new. The pilot proof has
41 steps and uses 24 new proof nodes, but retains eight unused trial patterns.
The different final proofs share no new node. Only contradiction is shared
within each proof; neither decomposes into separate components. Both have
conditional depth three in changing coordinates, not a fixed backdoor bound.
A shorter final proof therefore need not be cheaper to acquire.

Against always-pilot, the gate reduces new patterns **25%**, probes **42.86%**,
local expansion **35.25%**, RSS **0.65%**, SQLite **0.40%** and gzip **0.57%**.
Whole-stream means are committed/pilot/gated **8.48923 / 8.75818 / 8.62917 s**.
Pilot/gated pair rankings disagree; the 1.47% lower mean is inconclusive. Gated
whole time is 1.65% higher than committed despite matching evidence. Full auditing
still consumes about 82--83% of time. Two triples, with pilot always in the middle
position, do not establish a robust timing advantage. Parent acquisition remains
charged in earlier results, and these are history continuations.

All **372 tests** pass, including five new checks of shared budgets, interrupted
trials, baseline retention, skipped/explored routes and cold restart. An initial
method-rebinding implementation error was fixed before measured acquisition;
its source and test failure are retained. Independent full replay checks six
archives, original bindings, complete catalogs, query proofs, prefixes, budgets
and scheduling state in 106.11 seconds outside operational timing, partly
concurrent with tests. Preflight costs 0.20920 seconds separately. All previous
303 sources, 3,453 artifacts and 64 manuscript proof blocks remain unchanged.

Restore `experiments/results/cnf-progress-pilot/checkpoint.json`: **2,263 patterns /
233 pairs / seventeen inherited missing children**, with an **884-step proof for
sixteen originals**. Eight remain unknown. The union retains every losing trial:
48 distinct new patterns and nine splits, using **42,033,152 SQLite / 2,131,824
gzip bytes**. No inference default, Lean theorem or SAT/UNSAT output API changes.

**Next:** transfer the unchanged gate and both controls to **case 10**, random
3-CNF with selected **45 variables / 180 clauses / 557 literals / width five**.
All eight children of pivots 20,3,17,22 exist and remain uncovered; only the
depth-zero original root is present. Check the prefix precondition. Look for an
early literal decrease that masks expensive continuation; a successful local
step is not a global potential or a minimum-cost certificate. Broader shared
nonterminal patterns and full-history audit cost remain unresolved.

## 2026-11-16: failed gate transfer reveals four exact nonterminal joins

[The unchanged transfer to case 10](progress-transfer.md) raises coverage
**16/24 -> 17/24**, but the gate follows always-pilot onto a more expensive route.
The first trial grows **1042 -> 1468 literals**, from two obligations to three;
its seven admissions and 64 probes trigger exploration. The second trial uses
ten admissions and 67 probes, leaving two obligations / 1040 literals. Both
pilots choose pivot 17. The committed control stays on pivot 22.

Committed versus either pilot: **106/119 new patterns, 653/778 probes,
eighteen/twenty-four assumptions and nine/twelve splits**. Both pilots have
identical operations, proofs and archived bytes. Gated local expansion rises
**17.79%**, peak RSS **0.65%**, SQLite **0.54%** and gzip **0.57%**. Whole-stream
means are committed/pilot/gated **9.31591 / 9.39216 / 9.41249 s**; two triples
do not establish a reliable small total-time effect. Complete auditing remains
78--79% of time. No policy or budget was tuned, and the gate remains optional.

The useful structural finding is four joins between the different final proofs.
They share **39 new nodes** with identical rules and children: **33 unary
reductions, four conditional nodes and two 2-CNF terminals**. The four exact
entry formulas have **27/32/39/4 variables** and disjoint new descendant regions
of **12/12/13/2 nodes**. Two entries follow elimination and two follow probing
from distinct parents. Their union includes one inherited contradiction and
has a **40-step positive subproof**, independently checked without acquisition.
Full keys, parent hashes, shapes and proof are preserved under
`experiments/results/cnf-progress-transfer/joins/`.

In particular, two different 40-variable / 151-clause parents with 460 and 457
literals eliminate to the same 39-variable / 153-clause / 475-literal formula.
Literal growth can accompany useful convergence. The exact cache can reuse the
saved result once reached; the open problem is recognizing and reaching that
boundary cheaply on a new input. Equality of shape or an approximate match
cannot substitute for the complete policy/depth/CNF key and checked mapping.
The observed joins concern two routes through one original, not cross-input
reuse. Direct whole-root reuse already handles repetition of this original.

The committed proof has 116 steps and depth four; pilot has 122 and depth six,
with six unused exploratory patterns. Depth uses changing local coordinates,
not a fixed backdoor bound. Their acquisitions share 45 new patterns and five
splits; their final proofs share 39 new nodes and four splits. Raw shared pattern
keys/payloads total 283,851 bytes plus 39,431 split bytes, excluding SQLite and
Python overhead. This is not a measured memory saving. Join analysis takes
0.18489 seconds outside benchmark timing; full retrospective replay takes
111.93 seconds, partly concurrent with tests. Preflight takes 0.17075 seconds.

All **372 tests** pass, and independent full replay checks six archives, original
bindings, query proofs, complete catalogs, prefixes, shared budgets and cold
state. All earlier 307 sources, 3,500 artifacts and 64 proof blocks are unchanged.
The post-hoc analyzer is separately source-bound; an initial SQL column-name
error and its source are preserved, and corrected certificate checking passes.
No solver, gate, inference default, Lean theorem or SAT/UNSAT output API changes.

Restore `experiments/results/cnf-progress-transfer/checkpoint.json`: **2,443
patterns / 249 pairs / seventeen inherited missing children**, with a **999-step
proof for seventeen originals**. Seven remain unknown. The union retains every
trial: 180 distinct new patterns and sixteen splits, using **44,810,240 SQLite /
2,271,560 gzip bytes**.

**Highest next reuse target:** test related inputs with previously unseen roots
that reach the saved elimination/probing joins, with edits that invalidate the
shared image. Compare matched histories and charge all recognition, boundary
verification, acquisition, persistence and cold replay. Avoid fitting another
scalar threshold to these cases. The independent discovery pointer is **case 7**,
with selected **33 variables / 152 clauses / 470 literals / width four**. All
saved children exist; pivot 14's true child is covered and seven remain open.
Only its depth-zero original root exists. No arbitrary-SAT efficiency claim follows.


## 2026-11-16: cross-input join transfer and clause-edit limits

[Cross-input join transfer](join-transfer.md) avoids **35 acquisitions and 154
probes** on 24 distinct constructed CNFs. The unchanged solver receives only
CNFs. Its two matched histories differ by exactly **39 saved proof nodes and
four splits**. All 24 query proofs match across histories; the second visit
acquires nothing. Acquisition falls **206 -> 171**, probes **1132 -> 978**.
Three first encounters account for the entire difference: twelve, ten and
thirteen saved nodes below the 27-, 32- and 39-variable joins. The small anchor
and two nodes above the useful 32-variable descendants remain unused.

**Highest next discovery target:** clause-deletion controls receive no
acquisition saving and account for **136/171 new patterns and 768/978 probes**.
Inspect constructed **case 13** (33 variables / 95 clauses / 274 literals /
width four, 29 new patterns / 218 probes) against its matching preimage. Determine
which clause dependencies block transfer, and seek an exact shared residual or
checked split transport. An edit invalidating one projection does not exclude
all reuse. Keep variable maps, boundary checks and proof dependencies explicit.
Original **case 7** remains a separate broader coverage control, with seven
open saved children and pivot 14's true child already covered.

**Largest measured whole-stream cost:** full cold auditing, about **52%** of
14.48/14.33 seconds. Mean solve/bookkeeping falls 4.48%, but whole runtime only
0.99%; two pairs do not establish a reliable small timing effect. RSS rises
0.168%, SQLite 0.091% and gzip 0.486%. The treatment ends with all control rows
plus four unused preloaded nodes. Seed preparation takes **16.014 seconds**
separately and historical acquisition remains charged. This is a local reuse
saving, not a demonstrated net acquisition-plus-use or memory improvement.

**Secondary opportunity:** some positive preimages miss their specified anchor
under the default reduction order despite a checked one-pair projection. Reuse
the earlier projection infrastructure cautiously; its expensive global-index
preparation and negative frontier results remain preserved. Do not tune a new
route heuristic on these 24 constructed cases alone.

Restore `experiments/results/cnf-join-transfer/checkpoint.json`: **2,614 patterns /
259 pairs / seventeen inherited missing children**, preserving all earlier rows
and all trial additions. Original structural coverage remains **17/24**, with
the same **999-step proof**. The separate 24 constructed inputs have a **208-step
proof**, bound by `supplemental_queries` and `supplemental_proof`. Preserve both
catalogs in later unions. Storage is **47,181,824 SQLite / 2,375,854 gzip bytes**.
All **376 tests**, four independent stream reconstructions and 192 query-proof
replays pass. Prior 309 sources, 3,550 artifacts / 61 manifests and all 64
manuscript proof blocks remain unchanged. Runtime binds 313 sources; the final
ledger also binds the post-hoc analyzer and supplemental replay checker (315). Synthetic structural
coverage does not imply efficient arbitrary SAT or supply SAT/UNSAT answers.
Checkpoint SHA-256: `5bd57b9b2bf1007a4b447764c40d8c4d920450f6f90699342926218c41b9a652`.
Report SHA-256: `98eb6b23f6bcb2d80c9dc7714bad65ce5de37c6fb0875cdd8e9ee7c4160cf346`.
The new manifest adds **38 artifacts**; the next audit inherits **3,588 artifacts /
62 manifests**. The manuscript builds to **186 pages**.

## 2026-11-16: checked UNSAT reuse under clause deletion

[Checked clause-deletion guards](clause-deletion-guard.md) reduce new reference
residual nodes **502 -> 427 (14.94%)**, decision splits **200 -> 174**, and complete
stream time **1.27860 -> 1.17492 seconds (8.11%)** on twelve constructed edits.
This is a separate SAT decision experiment with the unchanged `ResidualSolver`,
not a structural-coverage increase or a new production policy. Six retained
UNSAT proofs justify forcing the removed clause false; six SAT premises decline.
Both modes return nine SAT and three UNSAT answers, independently replayed.

**Highest next target:** positive witness transfer. Edits **19, 21 and 23** use
**364/427 remaining reference nodes**, although their undeleted formulas are SAT.
The analyzer verifies that all six retained SAT-template models satisfy their
edited inputs. Implement checked witness reuse before fresh search, preserving
the UNSAT guard and an ordinary control. Charge matching, model checking and
persistence. The current wrapper does not yet use this positive transfer.

**Limits exposed:** case 13 remains at **22 reference nodes / eleven splits**
after forcing two variables; this is distinct from its earlier 29 structural
patterns. Case 7 uses two more splits. Cases 15 and 17 supply 67 of 75 avoided
nodes, reducing **43/26 -> 1/1**. The general exceptional cofactor can remain
arbitrary SAT: `F = H AND NOT x AND x` is cheaply UNSAT, while deleting `x` and
forcing it false leaves arbitrary `H`. The underlying clause-deletion reasoning
is established in transition-clause/MUS work; no new complexity claim follows.

**Accounting:** preparing the common 613-node reference seed costs **0.91359 s**
separately. SQLite falls 6.42%, but compressed database plus raw query sidecar
increases **760,368 -> 810,993 bytes**. Two repetitions establish only this local
measurement; the small RSS change is not broad memory evidence. Cold archive
checking remains about 28% of stream time. Tests and retrospective validation
run outside the timed workers.

Resume `experiments/results/cnf-clause-deletion-guard/checkpoint.json`. It retains
the unchanged **2,614 structural patterns / 259 pairs / seventeen missing
children**, original **17/24 coverage / 999-step proof**, and separate **24/24
supplemental coverage / 208-step proof**. Its `reference_study` binding preserves
the new decision archives and guard sidecars; keep them on continuation.
All **382 tests**, all four reference streams and all **96 query-result replays**
pass. The analyzer also checks the hardness construction on all 512 two-variable
CNFs. Runtime binds 319 sources; the final ledger binds 320 with the analyzer.
All prior 315 sources, 3,588 artifacts / 62 manifests and 64 proof blocks remain
unchanged. Original case 7 remains the separate structural discovery pointer.
Checkpoint SHA-256: `e182f0023fc82ecb8ec674cbdc33c913ca91a104066b0a6d67c72812f8ea6b05`.
Report SHA-256: `70507d8854ddf5d7110b00c16604f5956e452e9003fb4af2cd011deb71f5b005`.
The new manifest adds **32 artifacts**; the next audit inherits **3,620 artifacts /
63 manifests**. The manuscript builds to **187 pages**.

## 2026-11-16: checked SAT witness reuse and new deletion candidates

[Checked SAT witness publication](clause-witness-reuse.md) removes the dominant
positive-query search on the twelve constructed edits. Relative to the UNSAT
guard alone, fresh reference expansions fall **427 -> 59**, with **six answer
publications / 65 new stored rows**. Whole time falls **1.19691 -> 0.59381 s
(50.39%)**, RSS **18.15%**, and SQLite **40.27%**. Ordinary solving needs 502
expansions and 1.26932 s. All modes return nine SAT and three UNSAT answers;
all repeated visits add zero rows. These are conditional decision measurements,
not structural-coverage gains or an unrestricted-SAT guarantee.

**Highest next discovery target:** previously unseen deletions of the UNSAT
templates. Existing twelve roots are now cached. A seven-attempt, one-variable
model-rotation screen finds two valid new-input witnesses from case 9, both for
**28 variables / 81 clauses / 238 literals**, with absent reference roots.
Flipping variable 260 leaves only `(-230,120,260)` false; flipping 150 leaves
only `(-100,150,160)` false. Their complete CNFs and models are preserved in
`rotation-screen.json`. Publish/check these candidates and test a fixed broader
set of neighboring deletions against ordinary and guard controls, charging
all failed proposals and full or indexed clause checking. This uses established
model-rotation reasoning; no rotation speedup has yet been measured.

**Retained failures:** case 7's three flips leave two or three clauses false;
both case-13 flips leave three. Case 13 still needs 22 of 59 fresh reference
expansions. No SAT witness supplies an UNSAT conclusion. A checked negative
premise still leaves an exceptional cofactor that can contain arbitrary SAT.

**Dominant measured costs now:** complete reference checking and compression,
about **68%** of the shorter stream. Database gzip plus raw query sidecar is
**676,971 bytes**, versus 811,502 guarded and 760,874 ordinary. Sidecar size alone
increases. All modes inherit the same 613-node seed, whose acquisition cost of
**0.91359 s** remains separate; this run's seed preflight costs **0.18338 s**.
Three triples balance position, but these remain development examples.

Resume `experiments/results/cnf-clause-witness-reuse/checkpoint.json`. Its new
`reference_union` retains **1,169 distinct keys**, using **5,931,008 SQLite /
450,067 gzip bytes**. No reference key is newly discovered relative to the
combined previous arms; alternate valid SAT certificates remain in the trial
archives, and the union keeps earlier payloads. Preserve `reference_study`,
`witness_reuse_study`, `reference_decisions` and the separate rotation proposals.
The structural authority remains **2,614 patterns / 259 pairs / seventeen
missing children**, with original **17/24 / 999 proof steps** and supplemental
**24/24 / 208 proof steps**. Original case 7 remains its discovery pointer.

All **388 tests**, nine new stream reconstructions / **216 query replays**, the
four prior streams and the reference union pass. The control databases match
the prior study byte for byte. All prior 320 sources, 3,620 artifacts / 63
manifests and 64 manuscript proof blocks remain unchanged. Runtime binds 324
sources; the post-hoc rotation screen raises the final ledger to 325.
Checkpoint SHA-256: `79c224246b77270980ddb5685ab32464df19057dfe95a7db976a5b18019de63b`.
Report SHA-256: `3005787a6d6eb257b19ee39a7b4cd33137384f93ec0f3c2547142b31bfd254d2`.
The new manifest adds **49 artifacts**; the next audit inherits **3,669 artifacts /
64 manifests**. The manuscript builds to **188 pages**.

## 2026-11-16: bounded model rotation and negative proof-support gap

[Bounded model rotation](model-rotation.md) reduces fresh reference expansions
**1,876 -> 1,509 (19.56%)** on **257 previously uncached deletions** of three
checked UNSAT templates. It publishes 57 checked SAT certificates, making 1,566
new rows. Complete runtime falls **11.28948 -> 10.48075 s (7.16%)**, mean peak RSS
**3.86%**, and SQLite **4.15%** against the guarded control. Ordinary solving uses
6,126 expansions and 27.82621 s. All modes agree on **72 SAT / 185 UNSAT**;
repeated visits add no rows. Three process triples balance mode position.

**Highest next target: reusable negative proof supports.** UNSAT queries consume
**1,216/1,509 expansions (80.58%)**, unchanged by rotation. Old template 12
accounts for 612 of these, with new deletion-catalog case 11 alone using 47.
The exact inputs, removed clauses and target hashes are retained in
`cost-attribution.json`. Determine whether checked UNSAT certificates expose
small clause supports or shared negative cofactors that transfer to further
queries by checked containment. Do not assume that failed rotations identify
UNSAT, or that two individually safe deletions can be combined safely.

**Retained limits:** 189 flips yield 99 singleton-false outcomes and 90 failures.
Of these, 57 publish absent keys and 42 reach old ones. Only 37 first query
encounters use a published direct answer; publication count is not avoided-solve
count. The first two templates hit 64-flip caps with six queued flips each;
the third exhausts its chosen-witness queue after 61 flips. Alternative witnesses
can open different routes. All attempts, origins, models and cursors persist;
cold certificate replay works, while engine-state import/resume remains open.

**Storage remains a gap:** combined database gzip and raw sidecars is 9,921,762
bytes, below guarded 10,419,742 but above ordinary 8,541,670. Guard sidecars repeat
whole stronger CNFs. The durable union preserves all old payloads and adds
7,935 distinct keys: **9,104 keys / 32,595,968 SQLite / 2,524,507 gzip bytes**.
Smaller arm memory does not mean smaller total retained history. One-witness
rotation has a bounded scan budget, not a uniform efficient SAT guarantee.

Resume `experiments/results/cnf-model-rotation/checkpoint.json`. Preserve all
inherited reference studies/decisions and the new `model_rotation_study`,
`model_rotation_decisions` and `reference_union`. Structural authority remains
**2,614 patterns / 259 pairs / seventeen missing children**, original **17/24 /
999 proof steps**, and separate supplemental **24/24 / 208 proof steps**.
Original case 7 remains its independent structural discovery pointer.

All **394 tests**, nine cold archive checks / **4,626 query replays**, rotation
origins and every union node pass. Earlier twelve reference decisions also
replay unchanged. Selection/preflight costs 0.35307 s separately; earlier
acquisition costs remain in historical records. These are constructed
neighboring inputs including known positive candidates, not a blind holdout.
Runtime binds 329 sources; the post-hoc attribution brings the final ledger
to 330. All prior 325 sources, 3,669 artifacts / 64 manifests and 64 manuscript
proof blocks are preserved.
Checkpoint SHA-256: `1049220a45fe5de68b1d3657ffd86dd0ea8ed0fd7202120324f94472b4304e1a`.
Report SHA-256: `91b60f9fb1b3403cae305cc5a23df6f76cc0a8aa92d772b084c281de0fd36535`.
The new manifest adds **54 artifacts**; the next audit inherits **3,723 artifacts /
65 manifests**. The manuscript builds to **189 pages**.

## 2026-11-16: checked negative supports and their accounting cost

[Checked UNSAT supports](unsat-support-reuse.md) recognize new negative inputs by
exact containment in a retained refutation core. On **192 unseen double
clause deletions**, the full bank certifies **40 UNSAT queries** by this route
and cuts fresh expansions **524 -> 355 (32.25%)**. However, complete runtime
rises **28.51440 -> 39.96590 s (40.16%)**, mean peak RSS **28.15%**, and SQLite
**23.74%**. The regression occurs in all three repetitions; this remains an
optional experiment. All modes return **102 SAT / 90 UNSAT**. The small
three-core bank saves only five expansions and has no reliable runtime gain.

**Highest next target: exact incremental archive accounting.** A separately
profiled warm pass spends **5.80760 s** copying full row inventories and
**3.45805 s** recomputing archive size: **84.55%** of its **10.95876 s** loop.
Core matching takes only **0.01618 s**. Replace per-query full-history scans
with checked append-only deltas and maintained size totals, preserving a full
final audit. Then compare further unseen edits using the **already persisted
core bank** and identical full initial unions. Charge initial core acquisition
and retained storage explicitly; no amortized break-even has been shown.

**Structural gain and limit:** all 188 known negative sources yield 145 distinct
supports. The original templates shrink 82 clauses to 64 and 63, and 96 to 80.
Derived nodes use the frozen verifier and existing certificate format. A failed
match never implies SAT or UNSAT. Supports are not minimal, arbitrary renamings
are not searched, and the acquired proof DAG can still be exponential. The
full bank leaves **328 negative / 27 positive** fresh expansions.

**Retained compression evidence:** removing dominated supports leaves **121**
and preserves the recognized family for every superset query. Its required
preparation graph shrinks **4,092 -> 3,804 nodes**; this candidate has not been
benchmarked. Only **10/4,102 preparation nodes** are unused by the current full
bank and query proofs, so simple pruning offers little. No rows were deleted.
The main cost is real retained proof data plus repeated accounting over it.

Resume `experiments/results/cnf-unsat-support/checkpoint.json`; the bound study
points to `all-0/cores.json`. Preserve inherited studies and decision catalogs,
plus `unsat_support_study`, `unsat_support_decisions` and `reference_union`.
The union retains **13,869 keys / 43,380,736 SQLite / 3,479,528 gzip bytes**.
The new catalog has **139 direct certificates and 53 explicit guarded cofactor
records**; never substitute a cofactor key for the complete query identity.
Structural authority remains **2,614 patterns / 259 pairs / seventeen missing
children**, original **17/24 / 999 proof steps**, and separate supplemental
**24/24 / 208 proof steps**. Original case 7 is its separate discovery pointer.

All **403 tests**, nine cold archive checks / **3,456 trial query replays**, the
support screen, every union node, 269 inherited decisions and all 192 new
decisions pass. Earlier 330 sources, 3,723 artifacts / 65 manifests and 64 proof
blocks are preserved. Runtime binds 334 sources; post-hoc attribution and warm
profiling bring the final ledger to 336. These are constructed development
inputs, not independent evidence for uniformly efficient arbitrary SAT.
Checkpoint SHA-256: `07e1a04864038caf4ba5a60b388e8c22b1c90116d9b11d819e7b7bd7dd7d31cf`.
Report SHA-256: `f732924b833023efc8f3a52a33071bdff524d7abc105790eed8f41c8bfb4fdba`.
The new manifest adds **60 artifacts**; the next audit inherits **3,783 artifacts /
66 manifests**. The manuscript builds to **191 pages**.


## 2026-11-16: exact insertion deltas over persisted proof graphs

[Incremental archive accounting](incremental-archive-accounting.md) removes the
full-history query scans identified by the previous profile. On the next **192
unseen double deletions**, complete time falls **37.48164 -> 14.81201 s (60.48%)**,
and query time **23.96449 -> 1.37640 s (94.26%)**. All modes use the same retained
145-core bank and 13,869-key seed; initial extraction remains charged separately.
The existing ledger accounts for an 18.65% complete-time reduction; adding the
new guarded insertion cursor saves a further 51.42%. Full inventories fall
**772 -> 3**, with final preservation and cold proof checks retained.

**Regressions and boundaries:** peak RSS rises **9.56%** to 448,435,541 bytes.
Accounting adds 4 KiB SQLite / 696 gzip bytes; logical proof rows are identical.
The cursor requires an exclusively owned append-only session, detects external
commits/schema changes and rejects local rewrites. Opening, conflict repair,
full cold replay and compression remain charged. No proof-space compression,
new search algorithm, broader structural closure or amortized break-even is shown.

**Highest next cost target:** the unchanged cold audit is 67.95% of candidate
worker time, compression another 17.09%. A separate cold profile attributes
**7.21981 s** to **384 full archive-size censuses** within a **14.87488 s**
instrumented audit. Test one independently checked census for an immutable
snapshot while retaining every proof and query check. Also locate the RSS
regression before claiming a memory improvement. Do not mix instrumented and
unprofiled timings or add nested profiling categories.

**Next structural target:** all modes return 96 SAT / 96 UNSAT, with 41 core
hits, 96 witness publications and 55 guarded negative queries. Of these, 44
use fresh search, accounting for all **202 expansions**, including 56 splits. Cases 66 and 76 each use 16
expansions, case 41 uses 12. Inspect their shared supports/cofactors for further
reuse. Case IDs belong to this experiment's catalog. Repeated visits add no rows.
The antichain of 121 old supports remains an unbenchmarked alternative; it
preserves recognized supersets but need not reduce these unresolved searches.

Resume `experiments/results/cnf-incremental-archive/checkpoint.json`. Preserve
all inherited studies and decisions plus `incremental_archive_study`,
`incremental_archive_decisions` and `reference_union`. The new union retains
**14,208 keys / 44,781,568 SQLite / 3,563,875 gzip bytes**. Its new catalog has
**137 direct query certificates / 55 guarded cofactor records**; the latter
require source, guard and child together. Structural authority is unchanged:
2,614 patterns / 259 pairs / 17 missing children, original 17/24 / 999 proof
steps, separate supplemental 24/24 / 208, and original case 7's discovery pointer.

All **418 tests**, nine cold archives / **3,456 trial query replays**, every union
node, 461 inherited decisions and all new decisions pass. Preserve 336 earlier
sources, 3,783 artifacts / 66 manifests and all 64 proof blocks. Runtime binds
341 sources; the attribution and cold-profile tools bring the final ledger to
343. The manuscript builds to 192 pages without warnings.
Checkpoint SHA-256: `53cf74216546839373aeb00d7d14321be0617a3b35da4a2cefa086aa1ee6a02d`.
Report SHA-256: `9feaf6eb279c05a8355c19e1d855eba693946a9be536d8367e24e299acab0c89`.
The new manifest adds **48 artifacts**; the next preservation audit inherits
**3,831 artifacts / 67 manifests**.


## 2026-11-16: one census per cold proof snapshot

[Snapshot replay](snapshot-replay.md) replaces 384 repeated cold size scans with
one independent census on a pinned read-only view. It runs the same frozen
complete audit and verifier. On the next 192 unseen double deletions, mean
complete time falls **15.15167 -> 7.84969 s (48.19%)** and cold replay
**10.43075 -> 3.12634 s (70.03%)**. Four alternating process pairs preserve
identical expansion work and identical logical/physical proof archives. Peak
RSS rises **0.39%**; no memory or storage reduction is shown. The earlier delta
memory regression remains open.

**Current largest costs:** complete cold verification is **39.83%** of candidate
worker time, compression **33.07%**, query work **16.20%**, setup **9.56%**.
Further total-cost improvements need evidence about repeated proof normalization,
allocation or rewriting unchanged persistent evidence. Profile before choosing
another checker optimization; retain every logical check and all old certificates.
Snapshot totals are independently computed, not trusted from saved accounting.
The benchmark uses private closed clones and one owned process per audit; shared
service concurrency and hostile private-connection changes are outside scope.

**Next primary structural target:** **37 negative queries** still require fresh
search and account for all **270 expansions / 85 splits**. They belong to 40
guarded negatives; all modes otherwise use 54 core hits and 98 witness answers,
returning 98 SAT / 94 UNSAT. Cases 100, 41 and 188 use 21, 19 and 18 expansions;
original template 12 supplies 129/270. Compare refutation supports and guarded
cofactors across these cases. A full-query negative certificate requires checked
composition of the stronger UNSAT premise and the restricted child; treating
the child as the query is invalid. Charge construction, checking and persistence
when testing any transfer. The 121-core antichain remains unbenchmarked and
preserves existing superset coverage rather than expanding it.

Resume `experiments/results/cnf-snapshot-replay/checkpoint.json`. Preserve every
inherited study/decision field plus `snapshot_replay_study`,
`snapshot_replay_decisions` and `reference_union`. The union adds 422 keys and
retains **14,630 keys / 46,530,560 SQLite / 3,674,583 gzip bytes**. The new catalog
has **152 direct roots / 40 guarded cofactor records**; guarded replay binds the
source, guard and child together. All 384 earlier double-deletion answers were
excluded from selection, including those without direct roots. Do not multiply
speedups across different input sets or ignore earlier acquisition costs.

All **426 tests**, eight complete archive checks / **3,072 trial query replays**,
every union node, **653 inherited decisions** and all new decisions pass using
the ordinary solver for independent validation. All 343 prior source bindings,
3,831 artifacts / 67 manifests and 64 proof blocks are preserved. Runtime binds
347 sources; the post-hoc analyzer brings the final ledger to 348. The manuscript
builds to 193 pages without warnings. Structural authority is unchanged:
2,614 patterns / 259 pairs / 17 missing children, original 17/24 / 999 steps,
separate supplemental 24/24 / 208, and original case 7's discovery pointer.
Checkpoint SHA-256: `86ed6d602def81787d3b1b88c9b3151f8ccba1929f223d73a279acd438bd2bfe`.
Report SHA-256: `0b5be879e1beeda66a27fef48fd42cfa3fa5f7df02cd73bdc6e8202fe0f9fe22`.
The new manifest adds **42 artifacts**; the next preservation audit inherits
**3,873 artifacts / 68 manifests**.


## 2026-11-16: checked support transfer between guarded cofactors

[Cofactor support reuse](cofactor-support.md) certifies **16 previously uncached
restricted subproblems** through checked clause containment. Fresh expansions
fall **234 -> 162 (30.77%)**, and query time **1.33223 -> 0.87849 s (34.06%)**.
But constructing the whole bank adds **1,310 proof nodes** and makes complete
time **7.93324 -> 9.75898 s (23.01% worse)**, peak RSS **9.23% higher**, and SQLite
**3.23% larger**. Every matched pair regresses in total time. Keep this optional;
fewer expansions do not establish an end-to-end gain.

**Highest next target: defer new support proofs until a match.** Preparation
visits 1,075 old negative proof nodes and constructs 112 raw supports; the
containment antichain has 104 and preserves every superset match. Only 14 of
those supports are used here. The full retained bank needs 1,272 preparation
nodes, but the matched supports and query proofs need only **118**. Simple
pruning saves at most 38 nodes; building only after a checked match is the more
credible next test. Support proposals alone must never justify UNSAT. Discovery,
materialization, checking and persistence must all remain charged. The policy
has not yet been implemented or measured; selecting only the 14 observed cores
would use future workload information and can lose coverage.

**Preserve and reuse this acquired bank:** its 104 cores are already materialized
in the latest union. Load `cofactor_support_bank` and its `cores` field for warm
runs instead of extracting them again. To evaluate a new construction policy,
use explicitly matched historical seed clones or newly discovered supports, and
retain an unseen stream; do not present already-paid construction as a saving.

**Coverage limits and remaining cases:** 145 of 148 inherited guarded decisions
are negative; the three SAT cofactors do not supply negative supports. The new
stream returns 84 SAT / 108 UNSAT, with 63 old full-query core hits, 83 witness
publications and 46 guards (45 negative, one positive). Six targets were cached.
All 72 avoided expansions come from the 16 new cofactor hits. Each measured hit
shares the guard clause of its first retained origin; cross-guard transfer is
covered only by a unit test. No broader cross-category coverage is established.
The candidate still performs 151 negative / 11 positive expansions on 24 cases.
New-catalog case 7 is SAT; it is distinct from original structural case 7.
Largest remaining negatives are new cases 191, 82, 112, 184 and 87.

Resume `experiments/results/cnf-cofactor-support/checkpoint.json`. Preserve all
inherited fields plus `cofactor_support_study`, `cofactor_support_decisions`,
`cofactor_support_bank` and `reference_union`. The union retains **16,320 keys /
49,610,752 SQLite / 3,953,721 gzip bytes**. Earlier payloads win overlaps; sixteen
alternate certificate occurrences remain in trial archives. The new catalog has
**146 direct roots / 46 guarded records**. Guarded decisions bind source, guard
and child together; a negative child alone is not the complete-query identity.

All **434 tests**, eight complete archive checks / **3,072 trial query replays**,
every union node, **845 inherited decisions** and all new decisions pass. All
348 prior sources, 3,873 artifacts / 68 manifests and 64 proof blocks are
preserved. Runtime binds 352 sources; the post-hoc analyzer brings the ledger to
353. The paper builds to 194 pages without warnings. Structural authority stays
2,614 patterns / 259 pairs / 17 missing children, original 17/24 / 999 steps,
separate supplemental 24/24 / 208, and original case 7's discovery pointer.
Checkpoint SHA-256: `c27c247ca9b278ab7ce44fab7db020a933dc5dc1a688c4a3e01e5fc85c3c11f8`.
Report SHA-256: `6d2f204b3476475735747858344b2caaef52e86921b2e7fecf20672e21226692`.
The new manifest adds **50 artifacts**; the next preservation audit inherits
**3,923 artifacts / 69 manifests**.


## 2026-11-16: support proofs constructed on demand

[Deferred support construction](deferred-support.md) now implements the prior
highest-priority experiment. On a further 192 unseen constructed inputs, eager
and deferred policies transfer the same 19 supports to **23 novel targets** and
reduce fresh expansions **302 -> 177 (41.39%)**. Deferral constructs **209 rather
than 1,310** support-proof rows, cutting all new rows **1,648 -> 547**. Complete
time falls **11.43996 -> 10.30105 seconds (9.96%)** against eager construction,
but remains **9.21% above the old-bank control's 9.43274 seconds**. All three
matched triples have both effects. Keep the mode optional.

**What is established:** discovery returns the same 104-support antichain without
publishing derived proofs. A matched proposal must be materialized and checked
before the frozen subset rule can publish UNSAT. All 209 materialization rows
are used by this stream's query proof closure; 83 proposed roots remain pending
in the deferred trial. Eager construction retains 1,101 additional preparation
rows outside that query closure. This is measured liveness, not a minimum-proof
guarantee. No prior result is deleted. Guarded answers still require the complete
source--guard--child evidence.

**Cost limits:** mean query time is 19.22% higher than eager construction because
needed construction moves to the query, although complete time improves. Mean
RSS is 3.78% lower than eager, but paired differences change sign; no robust memory
gain is established. SQLite falls 2.92% and gzip 4.47% against eager. Relative to
the old bank, mean RSS rises 1.87%, gzip rises 0.17%, and raw sidecars add further
space. Discovery still costs **1.22612 seconds**, against **0.33067 seconds** of
query savings over the old bank. Cold replay and compression remain the largest
phases, at 34.94% and 29.71% of complete deferred time.

**Next acquisition target:** reuse persisted ready supports and source-bound
proposals, then profile incremental discovery on genuinely new negative sources.
Do not repeatedly re-extract the existing 104-core bank. Before another global
recognizer, inspect the **21 unmatched negative queries / 177 expansions** for
shared conditional supports, particularly template 8 (**90 expansions**). New
study cases 164 (20), 35/160 (17 each) and 16/136 (16 each) are the largest misses.
Every measured hit still shares its first origin's guard clause. Cross-guard
and broad cross-category discovery remain open; constructed neighbouring inputs
do not demonstrate an efficient partition of arbitrary SAT.

**Comparison scope:** all workers use identical historical **14,630-key**
pre-acquisition clones. Selection excludes all **768** previous sidecar answers
and complete roots from the **16,320-key latest authority**, which stays
preserved with its already-ready bank. This isolates a construction policy,
not savings from rebuilding an already-paid bank. The new outer timer includes
final digest and report generation; historical percentages are not composable.

Resume `experiments/results/cnf-deferred-support/checkpoint.json`. Preserve every
inherited field plus `deferred_support_study`, `deferred_support_decisions`,
`deferred_support_proposals` and `reference_union`. The union has **16,760 keys /
51,294,208 SQLite / 4,046,593 gzip bytes**, with 440 new keys and 46 alternate
certificate occurrences retained in trials. The new catalog has **138 direct
roots / 54 guarded negatives**. All 104 previously ready cores remain ready in
the final union; the 83 pending proposals describe only the historical trial.

All **442 tests**, nine full archive checks / **3,456 trial query replays**, every
union node, **1,037 inherited decisions** and all new decisions pass. Prior
**353 sources / 3,923 artifacts / 69 manifests** are unchanged. Runtime binds
357 sources and the analyzer brings the ledger to 358. Structural authority stays
2,614 patterns / 259 pairs / 17 missing children, original 17/24 / 999 steps,
separate supplemental 24/24 / 208, and original case 7's discovery pointer.
All 64 manuscript proof blocks remain unchanged; no new Lean claim.
Checkpoint SHA-256: `711be45dc4a9e5a79c3c94aaac179ee1a44af1013ca364f9633df8fc97af20cc`.
Report SHA-256: `3c762d725a6e0f058e309a098f124334a38feee3f4e8856069a2a41a5974bbb7`.
The manuscript builds to 195 pages without warnings. The new manifest binds
56 artifacts; the next audit inherits **3,979 artifacts / 70 manifests**.


## 2026-11-16: incremental discovery and old evidence costs

[Incremental support discovery](incremental-support.md) reuses the saved index
and extracts supports only from newly acquired negative results. Adding **99**
new sources to **145** old ones gives exactly the same frontier as full
rediscovery: **168 raw supports / 151 retained entries**, up from 112 / 104.
Three superseded old entries remain in history. Pending proposals survive
restart and further extension; they cannot justify UNSAT before materialization
and ordinary proof checking.

**Coverage gain:** on another 192 unseen constructed neighbours, the expanded
index transfers **18 rather than 14** targets and reduces expansions
**199 -> 162 (18.59%)**. Cases 53, 121, 163 and 190 account for all 37 saved
expansions. Three materializations add 39 proof rows. All modes return
**105 SAT / 87 UNSAT**, including one guarded SAT result. Every measured transfer
still shares its first origin's guard clause; broad cross-category discovery
remains open. Both extension modes have identical logical/physical archives.

**Cost result:** incremental extraction visits **715 rather than 1,697** proof
nodes (57.87% fewer), but preparation only falls **1.82786 -> 1.78856 seconds**.
Complete time is **11.69363 -> 11.64076 seconds**, a near-flat **0.45%** difference,
with no demonstrated practical speedup or memory improvement. Against loading
the ready bank (**11.17962 seconds**), extension still regresses **4.12%**, in
every matched triple. Gzip plus raw sidecars grows **11,064,817 -> 11,617,440 bytes**.
Keep extension optional. This is a current-union comparison, not another
historical construction replay: all workers begin with **16,760 keys**, and
selection excludes all **960** prior sidecar answers and cached complete roots.

**Next highest-value gap: repeated checking of saved evidence.** The diagnostic
records **7,216 proof reads / 14,281 canonicalizations** for incremental discovery,
versus **6,783 / 13,518** for rebuilding. Old provenance and ready-core checking
offset avoided extraction. Separate active match requirements from full lineage
audit, retaining both: a checked negative core justifies subset reuse independently
of its discovery guard, while a pending proposal needs checked materialization.
Test demand-driven checks or reuse within an owned append-only session, retaining
invalidation and a separately charged complete cold audit. Do not persist unchecked
trust flags. The diagnostic overlapped the correctness suite; use its call counts
and structure, not its elapsed times. Timed workers ran alone.

**Remaining coverage probes:** 18 negative cases need 154 expansions; guarded
SAT case 188 needs eight. Template 8 contributes 66 expansions, template 6 adds
51 and template 12 adds 45. Largest new-catalog negatives are 61 (19), 72 and
142 (18 each), and 19 (14). Keep these distinct from original structural case IDs.
Cold audit and compression remain 34.93% and 29.74% of complete incremental time.
The 151-entry trial frontier has 104 available roots and 47 pending proposals;
these 104 available roots are a different set from the original 104 ready cores.

Resume `experiments/results/cnf-incremental-support/checkpoint.json`. Preserve
all inherited fields plus `incremental_support_study`, `incremental_support_decisions`
and `incremental_support_proposals`. The latter stores the complete extended
index (including all raw supports, origins and dominance), not just ready cores.
For the next extension, supply the five old decision catalogs in their existing
order and only genuinely new batches. Repeated batch identities reject. Use the
extended index to preserve acquired discovery rather than returning to the old
104-entry frontier. Match-time proof checks still apply to every pending root.

The union retains **17,161 keys / 52,809,728 SQLite / 4,124,643 gzip bytes**, adding
401 keys while keeping every earlier payload. Eight alternate certificate
occurrences remain in trial archives. The new catalog has **149 direct roots /
43 guarded decisions** (42 negative, one positive). All 104 original ready cores
remain in history; the extended frontier has 104 available roots and 47 pending
proposals in the union as well as the candidate trials.

All **451 tests**, nine complete archive checks / **3,456 trial query replays**,
every union node, **1,229 inherited decisions** and all new decisions pass with
fresh validation search disabled. Prior **358 sources / 3,979 artifacts /
70 manifests** remain unchanged. Runtime binds 363 sources; the post-hoc analyzer
brings the ledger to 364. Structural authority remains 2,614 patterns / 259 pairs /
17 missing children, original 17/24 / 999 steps, separate supplemental 24/24 /
208, and original case 7's discovery pointer. No new Lean or unrestricted-SAT claim.
Checkpoint SHA-256: `6c60e95e1a8f0f0dc12fc2e24dba38178cc35ae5e13a07a28d43b30d0180700c`.
Report SHA-256: `c5c12f205dd77b370d4120ce0baf06e33ab0ecc1268e2fa7d8ac14fbd4ef5275`.
The manuscript builds to 196 pages without warnings; all 64 proof blocks are unchanged.
The new manifest binds 63 artifacts; next audit inherits **4,042 artifacts / 71 manifests**.


## 2026-11-16: active support checks with full cold lineage

[Active support checking](active-support.md) avoids checking unrelated old
lineage before queries while retaining complete cold proof, query and provenance
audit. Mean complete time falls **11.52069 -> 10.36579 seconds (10.02%)** versus
eager checking, and **6.85%** versus the loaded-index control. Every matched
triple improves. Both extension modes retain identical proof archives and search
work; no logical check is replaced by an unchecked persisted trust flag.

**Why it is sound:** a match checks the actual core's canonical identity and
ordinary negative proof before subset publication. Missing roots require checked
materialization. The current query's guard remains checked online. The cold
auditor runs the unchanged full proof/query audit, then checks all index origins
and dominance on the same pinned snapshot before closing it, including on
failure. Historical lineage is deferred, not removed. All modes pay for the
complete audit; this timing boundary is broader than earlier benchmarks.

**Measured work:** active preparation normalizes **517,355** literal occurrences
rather than **1,904,438**, and makes **1,563** database lookups rather than **6,625**.
Preparation falls **1.78958 -> 0.51719 seconds**. Query time rises **27.91%** as
checks move to active use, but complete time improves. Mean peak RSS is **7.89%**
below eager and **5.06%** below loaded; paired eager differences change sign.
There is no asymptotic memory improvement or persistent-space saving. Gzip plus
raw sidecars rises **11,657,158 -> 11,894,676 bytes** against loaded.

**Negative discovery result:** 42 new negative sources expand the frontier
**151 -> 170 entries**, but all modes still make **25 transfers / 187 expansions /
64 splits**. There are **no additional target hits**. Index growth is not a
coverage measure. The active method has not been compared with active loading
without extension, so this run does not establish that growing the bank pays.
Reuse the acquired 170-entry index rather than rebuilding it for a later claim.

**Next coverage target:** template 12 accounts for **169/187** remaining
expansions, template 8 for 18 and template 6 for none. Fifteen negative queries
need 145 expansions; guarded SAT cases **137 and 2** need **26 and 16**. Largest
negatives are 29 (23), 140 (18), 116 (17) and 149 (15). These are new-catalog IDs.
Inspect shared conditional structure and retained SAT-witness repair/transfer
on these residuals, including genuinely different guards. Every measured support
hit still shares its first origin's guard clause. Broader cross-category coverage
remains open. For cost work, compare active loading before further acquisition;
complete cold audit and compression now cost **40.03% / 31.81%** of active time.

All modes return **97 SAT / 95 UNSAT**, with 95 witness publications, 51 old
full-query core hits and 46 guards (44 negative, two positive). Four targets are
cached. Extension uses 22 supports for 25 transfers and materializes four roots
through 13 proof rows. Its frontier has 106 ready roots and 64 pending proposals.
The comparison uses the latest **17,161-key** union, excludes all **1,152** prior
sidecar answers and complete cached roots, and visits 192 new constructed
neighbours twice in three balanced process triples. This is not an arbitrary-SAT
benchmark, minimum-expansion result or uniform-polynomial guarantee.

Resume `experiments/results/cnf-active-support/checkpoint.json`. Preserve all
inherited fields plus `active_support_study`, `active_support_decisions` and
`active_support_proposals`. Load this complete 170-entry index, including pending
entries and its raw-support/origin history. Its six source catalogs stay in their
existing order; a subsequent extension must supply only a genuinely new batch.
The union contains **17,532 keys / 54,337,536 SQLite / 4,206,056 gzip bytes**,
adding 371 keys while retaining every old payload. Two alternate certificate
occurrences remain in trial archives. New decisions comprise **146 direct roots /
46 guards**, including the two SAT cases. The union also has 106 available retained
roots and 64 pending ones; pending entries cannot justify UNSAT before verification.

All **461 tests**, nine complete archive checks / **3,456 trial query replays**,
every union node, **1,421 inherited decisions** and all new decisions pass with
fresh validation search disabled. Prior **364 sources / 4,042 artifacts /
71 manifests** remain unchanged. Runtime binds 368 sources; the analyzer brings
the ledger to 369. Structural authority stays 2,614 patterns / 259 pairs / 17
missing children, original 17/24 / 999 steps, separate supplemental 24/24 / 208,
and original case 7's discovery pointer. No new Lean claim.
Checkpoint SHA-256: `ddab750444c8546722ca5d15acee2abbda32455e9dd2dcc785715ebdcfaa62b1`.
Report SHA-256: `9b616b087f471249cebe07ea6c29a864980c46d3736425e613b6cfa1de556b70`.
The manuscript builds to 197 pages without warnings; all 64 proof blocks are unchanged.
The new manifest binds 55 artifacts; next audit inherits **4,097 artifacts / 72 manifests**.


## 2026-11-16: witness signatures separate lookup from discovery

[Bounded witness exploration](witness-signatures.md) reaches two hard historical
SAT queries through sequences of flips, but adds no transfers on the next 192
inputs. All 96 SAT inputs already use the old witness route. Total runtime
regresses 6.04%; all 214 remaining expansions are UNSAT cases. Keep the new
bank optional. Equal false-clause signatures compress exact lookup but do not
preserve flip transitions; a two-variable counterexample is tested and recorded.
The fixed budget, all accepted assignments, failed attempts and seed origins persist.

The next coverage target is shared negative cofactors: template 6 now contributes
94 expansions, template 8 contributes 69 and template 12 contributes 51. Current
cases 123/189 share guard [130,140] and cost 17/16 expansions. Compare their
conditional supports and proof structure, then test transfer across different
guards and templates. Cold audit and compression remain 40.45%/33.11% of total
control runtime. Broader pattern coverage and efficient arbitrary-SAT acquisition
remain open; polynomial signature counts do not imply cheap construction.

Resume `experiments/results/cnf-witness-signatures/checkpoint.json` (17,947 keys).
All 473 tests, nine complete archive audits, every union node, 1,613 inherited
and 192 new decisions pass without fresh validation search. Old results and the
170-entry negative frontier are preserved. Structural authority remains 2,614
patterns / 259 pairs / 17 missing children, original 17/24 / 999 steps and separate
supplemental 24/24 / 208. The paper builds to 198 pages with 64 unchanged proof
blocks. No new Lean or unrestricted polynomial SAT claim.


## 2026-11-17: causally sliced unit supports

[Causal support extraction](causal-support.md) removes propagated assignments
unused by the conflict or selected negative child proof, while retaining their
backwards dependency closure. All derived certificates use the unchanged checker.
Nine additional cofactor hits reduce expansions **195 -> 100 (48.72%)** on a
fresh 192-query stream. Extending the previous extraction with the same new
sources gives no additional hits. All measured causal hits still share the first
origin's guard, so broad cross-guard transfer remains open.

Complete time increases **15.87%** against active loading despite **27.04% lower
query time**. Re-extracting all 389 origins costs 2.33282 seconds; 31 materializations
add 275 proof rows, raising new rows 423 -> 553. The next cost target is active
loading of the acquired causal frontier, followed by incremental causal discovery
on novel queries. Repeated exact queries cannot establish that new acquisition
amortizes. Remaining work is 95 negative expansions plus five on SAT case 42;
negative cases 187/159/50/60 cost 20/17/16/16 expansions.

Resume `experiments/results/cnf-causal-support/checkpoint.json` (18,672 keys).
Causal proposals require `CausalCoreBank` and its matching materializer; 34 roots
are ready and 142 remain pending. Both new frontiers use eight ordered provenance
catalogs, while the old 170-entry bank retains its six-catalog history. Every old
checkpoint field and all trial certificates remain preserved.

All 486 tests, nine complete archive audits, all union nodes, 1,805 inherited and
192 new decisions pass without fresh validation search. All 375 prior sources
and 4,174 artifacts / 73 manifests are unchanged. Structural authority remains
2,614 patterns / 259 pairs / 17 missing children, original 17/24 / 999 steps and
separate supplemental 24/24 / 208. The paper builds to 199 pages with 64 unchanged
proof blocks. No new Lean, minimum-core or unrestricted polynomial SAT result.


## 2026-11-17: retain causal discovery and compare proof choices

[Retained causal loading](retained-causal.md) avoids all 2,851 repeated discovery
node visits, reducing preparation 2.29443 -> 0.08099 seconds and total runtime
12.74826 -> 10.63701 seconds (16.56%) against rebuilding. The frontier files
and proof databases are identical, and every match plus complete cold lineage
remains checked. Pending roots still require the causal materializer.

Against loading the legacy frontier, six extra hits reduce expansions 120 -> 93
(22.5%), but total time is effectively flat and measured peak RSS rises 14.56%.
On the 19 targets both banks cover, causal materialization creates 74 rows versus
33 for legacy. Choosing an already cheaper proof is the next matched experiment;
that apparent 41-row opportunity is not a guaranteed saving under changed cache
histories. Remaining work comprises 74 negative / 19 positive expansions. Negative
cases 14/161 cost 19/15; SAT cases 45/91 cost 14/five. All measured transfers still
share their first origin's guard, so broad cross-guard coverage remains open.

Resume `experiments/results/cnf-retained-causal/checkpoint.json` (19,091 keys).
It adds `retained_causal_study` and `retained_causal_decisions`, preserving earlier
frontiers, their pending entries and every prior field. Both measured indices
retain their eight-catalog / 389-origin lineage; this run adds no new sources.
The causal frontier has 48 ready roots and 128 pending in the union. Incremental
causal discovery from new batches remains separate and unimplemented here.

All 492 tests, nine complete archive audits, all union nodes, 1,997 inherited and
192 new decisions pass without fresh validation search. All 381 prior sources
and 4,230 artifacts / 74 manifests remain unchanged. The broader test log retains
24 unclosed-SQLite ResourceWarnings during older tests; focused new tests emit
none with warnings enabled, and allocation origins are untraced. Structural
authority remains 2,614 patterns / 259 pairs / 17 missing children, original
17/24 / 999 steps and separate supplemental 24/24 / 208. The paper builds cleanly
to 200 pages with 64 unchanged proof blocks. No new Lean or general SAT bound.


## 2026-11-17: choose among acquired negative proofs

[Proof choice](proof-choice.md) preserves the causal frontier's 30 target hits
while reducing support derivation 137 -> 57 rows. It adds no new support origins
and establishes no new arbitrary-SAT category. The composite references the same
389 distinct origins across two acquired extraction policies. All hits still
share their first origin's guard; whole-query guards remain mandatory.

The next coverage experiment should incrementally acquire supports from preserved
new guarded negatives. Seven current residuals account for all 35 remaining
expansions: cases 46/48 cost seven, 27 six, 7/101/156 four, and 86 three. Compare
their conditional structures and genuinely changed guards. These IDs are local
to the current query catalog. Complete partitioning and efficient solution of
every cell remain separate obligations.

Verified resume: `experiments/results/cnf-proof-choice/checkpoint.json` retains
19,543 keys, 149 new direct results and 43 guarded negative decisions, preserving
all earlier payloads and checkpoint fields. Both source banks and their pending
entries remain bound; 137 later guarded-negative records are available for the
next acquisition experiment. All 502 tests, nine complete archive audits, all
union nodes and 2,189 inherited decisions pass. Structural authority remains
2,614 patterns / 259 pairs / 17 missing children. The paper builds to 201 pages
with 64 unchanged proof blocks. Older-test SQLite warnings are preserved;
the 10 focused new tests emit none with warnings enabled.


## 2026-11-17: incremental acquisition and alternative guards

[Incremental acquisition](incremental-causal.md) adds 27 retained causal
supports from 137 guarded-negative records but produces no extra hits on the
next fresh-query stream. The index grows without a demonstrated coverage gain;
the old and extended policies produce byte-identical proof archives.

The next discovery target is alternative guarded decompositions. A read-only
probe finds that current case 121 has a second valid guard whose target contains
an old checked support, while the chosen target costs 20 expansions. This is
local potential, not a timed batch saving. Test a bounded alternative check
before fresh solving, retaining source/guard binding and charging recognition,
verification and changed later sharing. The remaining 126 expansions comprise
120 negative and six positive. Case IDs belong to this current stream.

Verified resume: `experiments/results/cnf-incremental-causal/checkpoint.json`
retains 19,907 keys, all previous payloads and checkpoint fields, plus the optional
203-entry causal frontier. All 510 tests, eight complete archive checks, all union
nodes and 2,381 inherited decisions pass. The new index has 62 ready roots /
141 pending. Structural authority remains 2,614 patterns / 259 pairs / 17 missing
children. The paper builds to 201 pages with 64 unchanged proof blocks. Older-test
SQLite warnings remain recorded; eight focused new tests emit none.


## 2026-11-17: bounded alternative-guard selection

[Bounded alternative guards](alternative-guard.md) expose one additional
checked residual on a fresh 192-query stream. Case 36 changes guard, saving seven
expansions without new acquisition or materialization. The original guard remains
the fallback when the additional checked candidate has no ready proof.

No unseen removed-clause assignment is established: case 101 differs from its
core's first origin but matches another recorded origin. Compare all provenance
records before calling a transfer cross-guard. Next, price pending alternatives
for cases 23/85 (11/six expansions), with one-expansion case 103 as a control.
These are acquired descriptions, not yet checked negative proofs at selection.
Controlled probes need the pre-query state; fresh tests must exclude cached cases.

Verified resume: `experiments/results/cnf-alternative-guard/checkpoint.json`
retains 20,270 keys, all previous payloads and checkpoint fields. All 518 tests,
eight fresh-trial archive checks, all union nodes and 2,573 inherited decisions
pass. Frozen-worker parity and historical case 121 also pass; its one additional
regression proof remains in a separately retained archive. Structural authority
stays 2,614 patterns / 259 pairs / 17 missing children. The paper builds to 202
pages with 64 unchanged proof blocks. Older-test SQLite warnings are preserved;
eight focused new tests emit none.


## 2026-11-17: price pending alternative proofs

[Controlled prefix probes](pending-guard-costs.md) check all six pending matches
from the preceding guard study. Only case 85 reduces the publication footprint:
six fresh expansions / six rows become two rows, with added payload 11,350 ->
1,805 bytes. Case 23 adds 35 rows versus eleven; case 103 adds twelve versus one
under every candidate. All alternatives avoid fresh SAT search, demonstrating
that expansion counts alone do not price total work.

The useful distinction is a checked terminal unit conflict versus a unit proof
with a child. One terminal origin needs at most one derived core row and one
target subset row; this bounds neither bytes nor recognition/checking time.
The next target is a terminal-origin filter on fresh excluded inputs, keeping
recursive cases as controls. No new source-query coverage or runtime guarantee
is claimed. Resume `experiments/results/cnf-pending-guards/checkpoint.json`
(20,340 keys, 70 added, all prior payloads preserved). Nine reconstructed arms,
2,765 inherited decisions and 32 relevant tests pass. Structural coverage and
its separate original/supplemental proof authorities remain unchanged.


## 2026-11-17: terminal admission misses the fresh unresolved structure

[The fresh comparison](terminal-guard.md) gives no added coverage: both policies
use 68 expansions and 309 new rows on 192 excluded neighbours. Historical
controls admit terminal case 85 and reject recursive cases 23/103. The new scan
adds 3,064 candidate inspections but finds no pending support in the eight
unresolved targets. Timing variation establishes no total speedup.

Current cases 56 and 176 account for 41/68 expansions. Checked cores missing one
clause justify additional restrictions, reducing sizes 79/218 -> 67/172 and
86/240 -> 77/209 clauses/literals. No restricted endpoint is already reusable.
The next task is checked composition and a matched remaining-solve comparison,
including SAT case 155 as a control against premature UNSAT. Preserve recognition,
premise publication, acquisition and persistence costs. Resume
`experiments/results/cnf-terminal-guard/checkpoint.json` (20,649 keys; all prior
payloads preserved). Full proof replay, 1,013 solver tests and two additional
condition tests pass; structural authority and existing proof blocks are unchanged.


## 2026-11-17: compose restrictions and locate duplicate checking cost

[Guard-chain composition](guard-chain.md) reduces expansions/new rows **68 -> 29**
on eight exact historical pre-query prefixes. Added native payload falls 57.72%;
serialized deltas plus composition records fall 13.47%. All six strengthened
premises already exist. Case 155 remains SAT. Selection/checking outweighs the
child-solve time saved in single samples; no total runtime or peak-memory gain
is established. A separate read-only probe finds that checking those premises
without a separate support-proof traversal reduces verified nodes **148 -> 57**.
Implement that lookup order and prepared near-containment membership next, then
test new excluded queries. Missing premises still require checked derivation.

Resume `experiments/results/cnf-guard-chain/checkpoint.json`: 20,666 native keys,
17 added and all prior payloads preserved, plus eight checked chain conclusions.
Native proof format is unchanged; optional `GuardChainBank` must load and check
the bound sidecars for composed source reuse. All 16 trial arms, 2,957 inherited
decisions and 1,022 solver tests pass. Original and supplemental structural
coverage remain separate and unchanged. Historical savings do not establish
fresh coverage, optimal expansion or a polynomial bound for arbitrary SAT.


## 2026-11-17: fresh premise-first guard chains

[Prepared recognition and checked-premise priority](premise-guard.md) reduce
expansions **139 -> 67** and new native rows **436 -> 364** on 192 fresh neighbours.
The new selector preserves the old chain policy's native proofs while reducing
additional verified nodes **247 -> 102**. All eight strengthened premises already
exist. Seven cases improve, with no per-case expansion/publication regression.
Complete timings have mixed paired signs; retained trial bytes rise 0.414% versus
ordinary because chain records offset the smaller archive. No stable total-cost
or general memory gain is established.

The largest remaining case, 68, costs 27/67 expansions and is three clauses from
an overlapping ready core. Cases 6/135 cost seven each and need three/two missing
clauses. Next, price exact alternative coverage or disjoint branches by the first
falsified clause. A checked negative conjunction of several missing clauses
forces some clause false, not all. The pre-query diagnosis publishes nothing;
multiple-clause inference remains open. Cold checking and compact sidecars remain
supporting cost targets. Resume `experiments/results/cnf-premise-guard/checkpoint.json`
with 21,128 native keys, all prior payloads preserved, eight inherited and 192 new
chain conclusions. All 1,028 tests, six native/chain audits, 2,957 inherited ordinary
decisions and frozen-worker parity pass. No new Lean or unrestricted-SAT bound.


## 2026-11-17: exact multiple-clause composition and plan-cost gap

[First-false partitions](clause-partition.md) now cover a target using an existing
negative strengthened premise, earlier missing clauses held true, and the selected
clause falsified. All branches must be negative for UNSAT; a checked SAT branch
lifts to the original query. Native proofs remain unchanged; composed lookup
requires the bound partition sidecars. Exhaustive small-formula and SAT controls,
1,035 full-suite tests and independent native/sidecar replay pass.

Historical case 68 improves **27 -> 11 expansions** in the best tested order,
case 6 improves **7 -> 3**, and both case-135 orders regress **7 -> 8/10**. Trying
all eight plans costs 105 expansions versus 41 for the three baselines. These
post-hoc choices establish no fresh coverage or cheap plan-selection policy.
A read-only propagation probe finds terminal-conflict signals for the better
orders, but case 135's smaller residual still costs more. Next, implement bounded
screening that reuses its unit traces, retain 135 as a fallback control, and test
new excluded inputs with preparation, premise publication and cold replay charged.

Resume `experiments/results/cnf-clause-partition/checkpoint.json`: 21,225 native
keys, all previous 21,128 payloads preserved, and eight partition records for
three historical sources. All 2,957 ordinary inherited decisions and 200 inherited
chains replay. Structural authority and all 64 existing proof blocks remain
unchanged. No new Lean or unrestricted-SAT bound is claimed.


## 2026-11-17: bounded partition screening and a terminal-baseline counterexample

[Retained unit traces](partition-screen.md) now support bounded plan selection
and checked publication without repeating selected-branch propagation. Historical
controls use 23 new rows versus 41 baseline; nine wrapper/conflict publications
replace expansion calls and must remain in the accounting. Case 135's nearest
two-clause orders are rejected, but a three-clause alternative is admitted.

On 192 fresh queries, expansions 27 -> 26 coexist with rows 247 -> 249 and native
payload 495,506 -> 499,414 bytes. The only screened target already has a unit
conflict, so partitioning is unnecessary. Combined propagation visits rise from
8,190 to 12,369. Keep the selector optional; no stable runtime or peak-memory
improvement follows. First reuse the baseline terminal trace, then inspect
cases 43/172 (19 of 26 remaining expansions) after their extra guard, where this
policy currently stops screening. Plan budgets do not bound posting discovery,
cold proof checking or remaining unrestricted residual search.

All 1,042 tests, four fresh trial audits, six historical controls, 2,957 inherited
ordinary decisions and 406 composed records pass. The final union retains all
21,225 prior payloads and has 21,482 keys. Resume
`experiments/results/cnf-partition-screen/expanded-checkpoint.json`; the intermediate
fresh checkpoint and failed harness assumption are also retained. Preserve all
mixed sidecar catalogs separately from ordinary schemas. Structural authorities
and 64 prior proof blocks remain unchanged; no new Lean or unrestricted-SAT bound.


## 2026-11-17: terminal-first reuse and conditioned-core matching

[Terminal-first screening](terminal-first-screen.md) corrects unnecessary
repartitioning on saved case 176: three proof rows become one, native bytes
6,137 -> 2,229 and propagation visits 5,289 -> 1,110. No posting search, core read
or plan construction is needed after its baseline unit conflict. Prepared-index
setup and native verification remain charged. Nonterminal controls preserve
exact plans and proof deltas; no fresh coverage or stable total-time gain follows.

Cases 43/172 still hold 19/26 expansions after an extra guard. Their original
core bank has no eligible plan, but restricting checked negative cores by the
same guard assignments exposes two-clause gaps. Case 172's three-clause core-209
cofactor is already native-checked; case 43's nearest restricted roots need
certification or acquisition. Price these plans against ordinary clause splitting,
including model lifting and discovery. The read-only full-bank probe visits about
32,000 restriction literals per case across two passes and publishes nothing.
Assignment-sensitive projection caching is a candidate, not a measured guarantee.

Resume `experiments/results/cnf-terminal-first-complete/checkpoint.json`: all
21,482 native keys and the existing compressed archive are retained unchanged;
eight sidecars preserve both control policies. All 1,047 tests, 2,957 ordinary
and 414 composed records pass. Earlier sources, artifacts, structural authorities
and 64 manuscript proof blocks remain preserved. No new Lean or arbitrary-SAT bound.


## 2026-11-17: conditioned patterns can hide simpler forced assignments

The [conditioned-core comparison](conditioned-core.md) implements checked native
cofactor acquisition after units expose a conflict or two-CNF. This broadens the
acquisition gate, not certified input coverage. Fifteen historical arms show
that the useful case-43 partition is equally available through a smaller direct
premise proof. Same-order branch certificates are identical. Case 172 is literally
an existing-clause split, and 70 regresses. Conditioned supports should therefore
be treated as candidate generators whose benefit needs a direct control.

A checked read-only probe discovers a more informative simplification: one
assumption suffices to unit-refute each target (43: [-230], 172/70: [-40]). The
corresponding forced assignments leave absent native children. Price this exact
one-child decomposition before widening the policy. In 70 the support is the
binary pair [40,50], [40,-50]; in 43/172 a new propagation trace after deleting
an assumption is needed. Slicing one existing trace is not minimum-assumption
recognition. Charge bounded probing, remaining acquisition, lifting and replay;
then test adversarial edits and excluded inputs. No partition of all CNFs into
efficient cells, compact closure or arbitrary-SAT bound is established.

Resume `experiments/results/cnf-conditioned-core-exposed/checkpoint.json` (21,525
keys, prior payloads preserved). All 1,057 tests and independent replay pass.
Original structural coverage and four frontier counts remain unchanged; fifteen
new composed conclusions revisit three already known sources.


## 2026-11-17: candidate validity and candidate value are separate

[Priced single-assumption guards](assumption-guard.md) reduce rows on 43/172 but
increase them on 70. All three were valid checked forced assignments. Retaining
unit traces avoids repeated premise propagation; it does not change the stored
proofs or remaining child search. Aggregate native storage falls, while total
propagation and serialized decision size rise. These historical measurements
supply no fresh category coverage or universal beneficial-reduction rule.

A local discovery probe ranks up to four unforced variables by binary incidence,
with deterministic identifier ties and false/true order. It finds different
unit-refuted assumptions for all three targets after one/one/two probes, without
another bank scan. Their native children remain absent. Original versus
unit-residual scoring select the same first conflict here, although later orders
differ; the latter adds a restriction pass. Price
these choices before extending the fixed policy to excluded queries and mixtures.
Unsuccessful probes certify nothing; successful ones certify only the forced
assignment, not cheap remaining acquisition. Retain the case-70 regression.

Resume `experiments/results/cnf-assumption-guard/checkpoint.json` (21,528 keys,
all previous payloads preserved). All 1,064 tests and independent cold checks
pass. Structural authorities and four frontier counts remain unchanged.

## 2026-11-17: distinguish a discoverable guard from a cheap remaining problem

[Local binary-incidence discovery](local-guard.md) has a fixed four-variable
budget, shared baseline propagation and checked trace publication. It requires
no additional core-bank scan. Exhaustive two-variable cases and transported
representations pass, as do six exact-prefix historical arms and four matched
streams on 192 new neighbouring inputs. Those inputs exclude earlier query and
native roots, but still come from three templates; this is not broad arbitrary-CNF
coverage. Failed probes do not establish absence of a useful guard.

Historical rows improve 23 -> 19. Fresh rows remain 250 -> 250, while propagation,
sidecar bytes and observed complete time increase. Case 144's local forced child
needs ten expansions and misses a cached negative dependency used by baseline;
cases 167/190 close under unit propagation. The next useful distinction is thus
between a checked forced assignment and a residual whose acquisition is cheap.
Screen existing native answers or unit-terminal traces before guard publication,
preserve cheap native-family priority, and price the fallback. A strict gate also
rejects useful nonterminal historical cases 43/172, so retain them as controls.
Exact-prefix and another excluded-set comparison are still required; posthoc
selection is not a deployed saving. The recorded dependency root enables a later
investigation of checked proof transport through conditioning.

The 21,801-key checkpoint preserves every prior payload and retains 390 new
composed records alongside 438 earlier records, 2,957 ordinary decisions and six
projections. All 1,069 tests and independent cold replay pass. Existing structural
authorities remain unchanged. Discovery bounds do not bound the unrestricted
child solve, prove compact closure or supply a uniform polynomial SAT algorithm.


## 2026-11-17: admit checked children and retain rejection costs

[Checking the remaining child](child-admission.md) distinguishes a valid guard
from a cheaply certifiable residual. A known native answer or unit-refuted child
admits the proposal with at most two new native rows and no general child search.
Rejection leaves the archive intact and uses ordinary solving; native syntactic
families retain priority. Tautological sources also fall back because deletion
guards require a stricter source representation.

At identical prefixes, case 144 falls 11 -> 3 rows and 167/190 retain two rows each.
The gate nevertheless rejects useful 43/172 guards. Their residuals and both
rejection controls remain outside two-CNF/Horn/dual-Horn; all post-UP native roots
are absent. Beneficial 172 has 112 literals, versus 111 in regressing 70, refuting an
absolute monotone smaller-residual selector for these controls. Broader structural
recognition and checked dependency transport remain open. Another excluded stream
must test the fixed gate without posthoc selection. All 1,076 tests and independent
cold checks pass; structural authority is unchanged and 18 composed controls are
retained against the same 21,801-key archive. No arbitrary-SAT efficiency follows.


## 2026-11-17: fresh admission reveals reuse after propagation

[The unchanged child gate on 192 excluded query roots](child-stream.md) gives
three admitted unit-conflict children, two terminal targets and one failed
proposal search. Its eight-row saving coexists with greater propagation,
sidecars and observed complete time. The new queries still belong to three
old template families and do not enlarge the separate structural authority.

New case 85 supplies the next pattern: a source outside the cheap syntactic
families reduces after forced propagation to an already checked binary SAT
residual. A read-only check validates exact pre-query availability, the native
answer and model transport through 23 forced assignments. The gate currently
recognizes families before propagation and misses this reuse, paying four
failed probes and repeated baseline propagation. Check the exposed normalized
residual before ranking candidates, reuse the unit trace, and retain no-hit and
nonterminal controls. Recognition/checking cost and an excluded-stream test are
still required; the diagnostic is not an implemented speedup.

All 1,076 tests and independent checks pass. The new 22,036-key checkpoint
preserves every previous payload and 384 new composed records. Original and
supplemental structural authorities remain unchanged. No unrestricted-SAT
efficiency or compact-closure claim follows.

## 2026-11-17: recognize a cached residual after propagation

[Propagated reuse](propagated-reuse.md) now accepts a checked native answer or
recognized native family exposed by a nonempty unit prefix. The unit trace
provides exact source/residual recomposition for SAT models and negative proofs.
The new route repairs the selected case-85 regression (5,750 -> 955 visits)
without new storage savings. Twenty-one equal-state arms preserve the other
controls. Another 192 excluded roots produce no successful new residual lookup:
both admission policies retain identical proofs and propagation counts. There
is no added structural authority or stable general timing gain.

Two remaining cases retain useful prefixes even though their proposals are
rejected. Reusing those traces before general residual solving is the next
implementation candidate. Case 36's exposed 11-variable residual also has a
checked single-variable decomposition: all three clauses wider than two contain
canonical variable 6, and both assignments leave two-CNF. The posthoc artifact
retains both restrictions and checks pointwise equivalence on all 2,048 full
assignments. Case 186 has no such variable under the same exhaustive syntactic
test. This distinguishes a useful restricted cell from an explicitly unresolved
one. It neither bounds conditioning size for every CNF nor prices an alternative
proof; discovery and two-branch acquisition are still to measure.

The new 22,259-key evidence union preserves all earlier results and adds 597
composed records. All 1,085 tests and independent replay pass. Structural and
supplemental authority, four frontier lineages and six projections are preserved.
No new Lean proof, compact closure or unrestricted-SAT efficiency follows.


## 2026-11-17: preserve rejected-prefix work and detect positive child closure

[Retained-prefix fallback](trace-fallback.md) avoids repeating baseline propagation
when a guard is rejected, while leaving residual search unrestricted. Fresh
propagation falls 6.29% with identical native proofs; discovery still exceeds
baseline work and no stable total speedup follows. This improves work reuse
without adding a general structural category or reducing native storage.

A separate replay identifies a recognition asymmetry: new case 146's rejected
child is satisfied by its 26 unit deductions, with no residual clauses. The gate
accepts known answers or conflicts, missing positive unit closure. Its canonical
child model is checked. Next, transport it through the proposed assignment to
the original target and verify that whole target before publishing SAT directly.
A verified target witness does not require acquiring the proposed negative
premise. Original-target transport and alternate acquisition remain unimplemented.

The largest unresolved cases 0/131 still have nonfamily children after the
proposed condition and propagation. They account for 31 of 43 remaining child
expansions. All four baseline residuals fail the complete single-variable test
for two immediate syntactic two-CNF restrictions. This is not exclusion of closure
under subsequent propagation or mixed-family decomposition. Preserve those
negative controls and the previous case-36 positive control when pricing broader
conditioning. No bounded conditioning size for arbitrary CNF is established.

All 1,094 tests and independent replay pass. The 22,532-key evidence union retains
all previous results and 603 new composed records. Structural and supplemental
authority are unchanged. No new Lean proof or unrestricted efficiency follows.


## 2026-11-17: recover positive witnesses and distinguish query from child novelty

[Positive-child recovery](positive-child.md) now turns case 146's checked unit
closure into a whole-target SAT witness. It restores the proposed condition and
checks all target clauses before publishing one native row, avoiding the
negative premise and child acquisition. At the saved prefix, six rows become
one and native bytes fall 73.12%; discovery still exceeds native baseline
propagation. Negative results retain their existing certificates. This is a
restricted publication improvement, not efficient recognition of every SAT cell.

The next 192 raw query roots are new but 190 targets become known after ordinary
preparation. The remaining two close through a cached propagated residual or
unit conflict. No new positive-model recovery activates, and all three policies
retain identical native additions. This distinguishes source-root exclusion from
unfamiliar child acquisition. The next study needs different template families,
pre-query target-familiarity strata, charged generation and matched total costs;
the old neighbours remain valid warm-reuse controls.

Retain cases 0/131/159 for nonfamily interaction and case 146 for model recovery.
The older case-36 one-variable two-CNF decomposition remains an unpriced positive
structural control. Prior single-variable failures concerned immediate syntactic
two-CNF, leaving propagation-assisted and mixed-family closure open. No bounded
conditioning size or compact closure for arbitrary CNF is established.

All 1,102 tests and independent replay pass. The 22,729-key union preserves all
previous results and 615 new composed records. Structural and supplemental
authority are unchanged; there is no new Lean or unrestricted efficiency result.


## 2026-11-17: unfamiliar family transfer and futile premise probes

[Cross-family evaluation](cross-family.md) adds 48 unlabelled CNFs from four
finite generators and twelve same-template controls. All 48 fresh targets remain
unfamiliar after preparation; the twelve neighbours become known. Independent
truth tables enumerate 22,345,728 assignments across the 48 small formulas after
timing (1.409 seconds); this exponential validator is not a solver algorithm.
Both acquisition policies produce identical 398-row / 483,695-byte additions.
The optional policy performs 384 unsuccessful probes and raises propagation
65,842 -> 246,726 visits, mean query time 0.354 -> 0.482 seconds and complete
worker time 21.512 -> 21.963 seconds. Both timing pairs regress. All failed
screens and exact query prefixes are retained.

A posthoc necessary-condition audit identifies 192 futile probes / 73,488 visits:
after consistent baseline propagation, an unassigned variable without residual
binary-clause incidence cannot create another unit or empty clause, so a single
assumption cannot be unit-refuted. Implement and price this filter while reusing
the baseline trace. Original widths are insufficient; the documented unit-prefix
counterexample must remain a control. Random 3-CNF and coupled parity account
for 261/386 acquisition rows and 47,263/65,842 acquisition visits. Preserve cases
32/56/52 and 21 for broader decomposition; keep earlier useful/regressing guards.
Cold replay still dominates complete cost, so local probe savings have limited
end-to-end scope. This extends evaluation coverage, not structural authority.

All **1,106 tests**, 12 focused tests and independent reconstruction pass. The
new checkpoint is `experiments/results/cnf-cross-family/checkpoint.json`:
**23,127 native keys**, all 22,729 old payloads, **120 new composed records**,
3,045 previous composed records, 2,957 ordinary decisions and six projections.
There are no alternate native payloads. The union occupies 74,706,944 database
bytes / 5,364,377 compressed bytes. Ready/pending banks remain 132/38, 141/66,
86/90 and 86/117. All earlier 498 sources, 5,617 artifacts and 93 manifests
are unchanged. Structural authorities and all 64 manuscript proof blocks remain
unchanged. The 209-page manuscript builds without overfull or undefined warnings.


## 2026-11-17: skip binary-ineligible probes and retain positive discovery targets

[Residual binary filtering](binary-probe.md) now skips unassigned candidates with
no binary incidence after consistent baseline propagation. Original ranking,
candidate prefix and successful selections are preserved; skipped candidates do
not refill the budget. The saved trace records each omission. Independent
reconstruction checks all omitted screens and source bindings, and 2,048 small
formula/representation comparisons preserve every previous selection.

Twenty-six historical arms retain identical native/composed certificates, with
21 probes and 38,189 visits in either policy. Filtering adds incidence-scan
cost there. On 60 further excluded queries, 49 targets remain unfamiliar after
preparation. The filter removes 192/386 probes, cuts propagation 252,999 ->
179,463 (29.07%) and query/warm sidecars 15.13%, with identical 450-row / 521,286
native-byte additions. Query timing differences have opposite signs; complete
times regress 21.947 -> 22.234 seconds. Native baseline uses only 69,351 visits.
Cold replay remains dominant. No overall speedup is established.

The next discovery target is a useful result discarded by premise probing:
case 50's assumption -169 has an empty residual and an independently verified
whole-target model, but the policy selects only unit conflicts and then acquires
three native rows / 2,503 bytes. Implement and price positive-premise recovery
at this saved prefix. Eighty-nine conditioned residuals across twenty queries
are syntactically constant/Horn/dual-Horn/two-CNF; they still need checked
acquisition and recomposition. One refuted condition does not refute the parent.
As supporting work, signed incidence could exclude 83 remaining probes / 28,774
visits. Neither new route is implemented or timed. Keep negative-probe filters
scoped so useful positive witnesses are not silently excluded.

All **1,113 tests**, 24 focused tests and independent reconstruction pass.
Resume `experiments/results/cnf-binary-probe/checkpoint.json`: **23,577 native
keys**, all 23,127 earlier payloads, **206 new composed records**, 3,165 earlier
composed records, 2,957 ordinary decisions and six projections. No alternate
payloads are needed. The union occupies 75,649,024 database bytes / 5,474,412
compressed bytes. Ready/pending banks remain 132/38, 141/66, 86/90 and 86/117.
Prior 503 sources / 5,655 artifacts / 94 manifests, structural authorities and
all 64 manuscript proof blocks remain unchanged. The 211-page paper builds
without overfull or undefined warnings. No new Lean theorem or unrestricted-SAT
resource bound is claimed.


## 2026-11-17: checked positive-premise model recovery

[Positive-premise recovery](positive-premise.md) now lifts and checks complete
models from already saved unit screens of target-plus-assumption. It preserves
existing admitted choices and probes; a full target model, checked again by
native publication, replaces fresh fallback search. Saved case 50 shrinks
3 -> 1 acquired nodes / 2,503 -> 1,482 native bytes. Thirteen older controls
retain exact certificates. Fresh gated-Horn cases 26/54 also save two nodes
each; stream additions are 410/406 nodes and 472,534/469,867 native bytes for
previous/recovered policies. Neither broad taxonomy coverage nor an efficient
arbitrary-SAT reduction follows.

Mean query times are 0.4220/0.4018 seconds. Complete paired differences have
opposite signs, diagnostic sidecars grow about 0.36%, and process RSS is
essentially unchanged. Earlier discovery is still charged. Gated-Horn discovery
uses 73,886 propagation visits versus 5,751 acquisition visits. The next target
is checked solving and model transport for nonterminal conditioned Horn,
dual-Horn and two-CNF residuals, with exact negative-branch recomposition.
Positive discovery outside the binary filter and early positive stopping remain
open. All 1,120 tests pass; seven new tests include 2,048 small transported
clause-set comparisons, malformed traces, false residual hints and cold replay.


All **1,120 tests**, 31 focused tests, 135 counter audits and independent
reconstruction pass. Resume `experiments/results/cnf-positive-premise/checkpoint.json`:
**23,987 native keys**, preserving all 23,577 prior payloads, with 210 new
composed records alongside 3,371 inherited records, 2,957 ordinary decisions
and six projections. The union uses 76,537,856 database bytes / 5,571,577
compressed bytes. Three alternate model payloads remain in measured evidence
(six occurrences); preserved native payloads are never replaced. Ready/pending
banks remain 132/38, 141/66, 86/90 and 86/117. All 508 earlier source fingerprints,
5,780 artifacts and 95 manifests remain intact. The paper builds at 212 pages
with all 64 existing proof blocks unchanged. The initial replay validator's
scratch-directory failure and its separate corrected replay revision are retained.
No new Lean theorem, structural authority or unrestricted-SAT bound is claimed.


## 2026-11-18: uniform completion of conditioned residuals

[Uniform completion](uniform-premise.md) now uses checked saved unit traces to
recognize and transport all-false/all-true residual models before fallback.
It covers unit-closed Horn/dual-Horn and broader sign patterns. The two predicates
partition residuals into four cells, but the neither-completion cell still
encodes arbitrary SAT via unit closure and a fresh unequal-variable pair.
No unrestricted-SAT efficiency or complete easy partition is claimed.

Seventeen saved-prefix contexts preserve earlier controls; case 14 saves two
acquired nodes. Nine fresh gated-Horn cases save eighteen nodes, taking additions
452 -> 434 nodes / 535,908 -> 521,248 native bytes. All twelve gated targets now
use direct model publication. There are 96 failed graph-colouring checks.
Query-time differences have mixed signs; both complete-worker differences are
negative, with no general scaling inference. Diagnostic sidecars grow 2.83%.
All 1,129 tests pass, including nine new tests. Independent counter attribution
covers 138 records and a 256-formula embedding check.

Posthoc SCC diagnosis identifies four checked mixed models for fresh graph case
39 and sixteen checked negative conditions on fresh 43/51/55/59. Their timed
acquisition and negative parent recomposition remain open. These IDs refer to
this corpus. Gated-Horn discovery still uses 74,194 propagation visits despite
zero acquisition propagation: early positive stopping and canonical-form reuse
are the next direct computation targets. Preserve failed uniform attempts and
the SAT/UNSAT counterexamples to interpreting failure as refutation.


All **1,129 tests**, 23 focused tests, 138 counter audits and independent
reconstruction pass. Resume `experiments/results/cnf-uniform-premise/checkpoint.json`:
**24,444 native keys**, preserving all 23,987 prior payloads, with 216 new
composed records alongside 3,581 inherited records, 2,957 ordinary decisions
and six projections. The union uses 77,484,032 database bytes / 5,677,574
compressed bytes. Five alternate model payloads remain preserved (fourteen
occurrences). Ready/pending banks are 132/38, 141/66, **87/89** and **87/116**.
The two gains refer to one 568-byte negative certificate acquired by shared
ordinary preparation for neighbour case 1 in every mode: causal core 46 and
incremental-causal core 51. This activation is not a uniform-policy gain.
All 514 earlier sources, 5,918 artifacts and 96 manifests remain unchanged.
The paper builds at 212 pages with all 64 existing proof blocks unchanged;
structural authority and original coverage remain unchanged. No new Lean theorem
or unrestricted-SAT resource bound is claimed.

## 2026-11-18: stop on a checked positive completion

[Inline completion](inline-completion.md) brings uniform witness recognition
into the existing probe loop. The canonical binding, forced values and residual
are reused directly; a raw source/assumption model check precedes native
publication. The candidate cap and filter remain unchanged. A positive model
can replace a later guard, and saved evidence distinguishes an unvisited suffix
from failed or filtered candidates. This is cheaper discovery, with unchanged
solved coverage in the new sixty-query stream: thirteen model publications in
both policies. Exhaustive small cases exercise guard preemption and coordinate
transport. General SAT remains in the unresolved uniform-miss cell.

Probes fall 190 -> 106 and total discovery/acquisition propagation
171,670 -> 109,554. Query time and diagnostic storage improve, while complete
workers rise slightly; native acquisition stays 446 nodes. Next, integrate
source-checked mixed two-CNF models at the previous study's preserved prefixes,
and investigate positive witnesses excluded by negative-probe filtering.
Negative conditions still require sound parent recomposition.

Resume `experiments/results/cnf-inline-completion/checkpoint.json`: 24,922 native
keys with all earlier payloads preserved. All 1,137 tests, 276 counter audits,
independent reconstruction and the 213-page manuscript build pass; the existing
64 proof blocks are unchanged. Posthoc mixed-model conditions on fresh graph
cases 15/27/39/51 now offer four concrete next acquisition controls.

## 2026-11-18: mixed binary residuals and exhaustive negative covers

[Mixed completion](mixed-completion.md) extends uniform recognition with SCC
solving of live two-CNF residuals. No extra assumptions or altered candidate
budgets are used. A transported positive model is checked against the whole
raw target and assumption before ordinary native publication. Negative paths
remain conditional evidence. Four saved positive controls and two fresh graph
cases gain direct model completion; other negative cases remain explicit.

One fresh negative case has an existing source clause covered by three retained
conditional refutations. This is an exhaustive parent argument, unlike a single
negative condition, and is the next recomposition target. A native combined
certificate and its measured resource cost are still missing. The remaining
nonuniform, nonbinary residual cell still encodes general SAT by a fresh-variable
conjunction; the manuscript and 257-formula audit make this restriction explicit.

Resume `experiments/results/cnf-mixed-completion/checkpoint.json`: 25,334 native
keys preserve all prior payloads. All 1,145 tests, 292 counter audits and full
independent replay pass; the 214-page manuscript retains all 64 existing proof
blocks. Fresh case 59 and saved controls 43/47 supply three exhaustive negative
clause covers whose present parent acquisitions total 36 nodes / 50,554 bytes.
Their combined publication and its cost remain open. No exact ordered SCC
residual repeats within a query on the fresh sample.

## 2026-11-18: certify parent UNSAT by complete conditional coverage

A source clause supplies an exhaustive case split. Refuting F-and-literal
for every literal in that clause refutes the parent; a partial cover does not.
[The new compiler](negative-cover.md) reuses checked negative SCC conditions
and unit traces to construct ordinary native proofs, with exact canonical
rebinding and restriction transport. This closes three saved acquisition
opportunities and one fresh target without new discovery probes. The class
requires complete conditional coverage and checked transport; outside it the
previous selector/fallback remains. The native proof schema and structural
authority are unchanged.

The next concrete discovery target is **cover-directed candidate admission**.
Fresh cases 51, 55 and 59 each have a source clause missing just one refuted
literal, and that literal lies outside the current candidate set. Case 51
needs -158 for [-158, -54, 16]; case 55 needs -156 for [-156, -113, -12]
(or 191 for [-151, -56, 191]); case 59 needs -320 for [-320, -71, 52].
These are candidates for measurement, not already checked extra conditions.
Charge the added probes and retain failures; the missing condition need not
have a binary residual or a cheap proof. Earlier stopping at a completed cover
and covers exposed by baseline propagation are separate opportunities. A gated
K4 regression preserves the latter recognition miss.

Independent analysis finds no new ready support and no change to the discovery
pass on all 48 fresh family queries. Random three-CNF and coupled parity still
cost 253 acquired nodes / 47,204 propagation visits. Neither exact recomposition
nor the finite graph checks establish efficient classification of arbitrary CNF.

All **1,153 tests**, 24 focused tests, 294 counter audits and independent
reconstruction pass. Resume `experiments/results/cnf-negative-cover/checkpoint.json`:
**25,757 native keys**, preserving all 25,334 earlier payloads, with 234 new
composed records alongside 4,245 inherited records, 2,957 ordinary decisions
and six projections. The preservation union uses 80,306,176 database bytes /
5,993,018 compressed bytes. Eight roots have alternate certificates in sixteen
retained evidence occurrences. Ready/pending banks remain 132/38, 141/66,
87/89 and 87/116; there are no new support activations. Original structural
coverage remains 17/24 and supplemental positive coverage 24/24. All 529 prior
sources, 6,431 artifacts and 99 manifests remain unchanged. The 215-page
manuscript builds with all 64 existing proof blocks unchanged. No new Lean
theorem or unrestricted-SAT resource guarantee is claimed.

## 2026-11-18: classify a useful extra condition by what it completes

[Cover-directed probing](cover-directed-probe.md) uses source-clause interaction
to choose a literal outside the fixed variable ranking. A clause with exactly
one missing condition gives an explicit objective for one additional probe.
The condition can be negative, positive, nonbinary or unit-conflicting; no
negative result is presumed. Binary refutations complete an exact parent cover,
and positive models require whole-source verification. Other outcomes preserve
the preceding fallback. Recognition uses no family labels.

All three motivating cases close, plus one older saved control. Four fresh
conditions also complete covers. Eight new tests exercise all 64 four-vertex
graphs in two coordinate systems, positive completion, misses, corruption and
cold replay. The policy broadens checked acquisition while keeping the original
discovery record unchanged. It cannot seed unrepresented negative conditions,
complete multiple missing conditions with its one-probe budget, or resolve the
general nonbinary residual cell. Next investigate earlier cover admission and
structural discovery for families without an initial negative condition.

**Largest remaining measured acquisition cost:** coupled parity and random
three-CNF still add **308 native nodes / 52,385 acquisition propagation visits**,
unchanged across policies. Coupled parity alone adds 163 nodes / 25,354 visits;
random three-CNF adds 145 / 27,031. These dominate the remaining native work.
The existing pattern-discovery layer already extracts explicit affine equations
and preserves leftover clauses, whereas this native acquisition path currently
has uniform and binary leaves. The next broad-coverage investigation should
measure a source-checked bridge from that existing affine extraction to native
acquisition on unlabelled coupled inputs: record rank, free dimension and
leftover interaction before choosing a completion rule. Charge extraction,
projection, checking and any enumeration; a 2^d free-coordinate search is only
cheap when d is small, not uniformly polynomial for arbitrary CNF. Positive
models require full-source verification and negative results require their own
checked recomposition. This is a concrete integration target, not an already
measured improvement.

All **1,161 tests**, 24 focused tests, 300 counter audits and independent
reconstruction pass. Resume `experiments/results/cnf-cover-probe/checkpoint.json`:
**26,279 native keys**, preserving all 25,757 earlier payloads, with 240 new
composed records alongside 4,479 inherited records, 2,957 ordinary decisions
and six projections. The union uses 81,416,192 database bytes / 6,113,510
compressed bytes. Fourteen roots have alternate certificates in 27 retained
evidence occurrences. Ready/pending banks remain 132/38, 141/66, 87/89 and
87/116, with no new support activation. Original structural coverage remains
17/24 and supplemental positive coverage 24/24. All 534 earlier sources,
6,641 artifacts and 100 manifests remain unchanged. The 216-page manuscript
builds with all 64 existing proof blocks unchanged. No new Lean theorem or
unrestricted-SAT resource guarantee is claimed.

## 2026-11-18: reuse affine recognition beyond the native binary cell

[Affine completion](affine-completion.md) connects existing exact extraction to
the acquisition stream without family labels. Clause ownership, parity sign
patterns, row operations, a particular solution and the complete basis are
checked. A small total free dimension enables an explicit candidate walk over
all affine solutions, with leftover clauses retained. A successful model must
satisfy the whole raw target. No source or coupling is dropped.

The bridge adds nine fresh positive publications, while seventeen calls expose
no equations. Three fresh negative analyses are retained but not published:
one linear contradiction and two exhausted spaces. Their 51 native fallback
nodes are the next direct publication opportunity. Forty-one saved contexts
preserve all preceding cases; only eight positive coupled targets change native
acquisition. Small exhaustive and adversarial checks support correctness, not
complete efficient classification of arbitrary CNF.

The fresh base discovery agrees on all 49 locally unfamiliar queries across
the two policies. Eleven neighbour queries become known after preparation;
neighbour case 4 remains unfamiliar behind two checked guards and adds ten
nodes in every policy. This is a shared control miss, not an affine regression.
Random three-CNF still adds 169 nodes / 28,452 acquisition propagation visits.
Fresh graph case 47 retains incomplete covers with two missing conditions per
candidate clause, beyond the one-extra-probe rule. These misses are preserved
alongside the negative affine publication target.

All **1,169 tests**, 24 focused tests, 324 counter audits and independent
reconstruction pass. Resume `experiments/results/cnf-affine-completion/checkpoint.json`:
**26,743 native keys**, preserving all 26,279 prior payloads, with 264 new
composed records alongside 4,719 inherited records, 2,957 ordinary decisions
and six projections. The union uses 82,378,752 database bytes / 6,217,639
compressed bytes. Twenty-six roots have alternate certificates in 67 retained
evidence occurrences. Ready/pending banks remain 132/38, 141/66, 87/89 and
87/116, with no new support activation. Original structural coverage remains
17/24 and supplemental positive coverage 24/24. All 539 prior sources,
6,871 artifacts and 101 manifests remain unchanged. The 217-page manuscript
builds with all 64 existing proof blocks unchanged. No new Lean theorem,
native proof kind or unrestricted-SAT resource guarantee is claimed.


## 2026-11-18: Checked negative affine cells can now be published

See [negative affine publication](affine-negative-publication.md). An optional
source-bound certificate now checks either a contradictory Gaussian row or every
point of a complete affine space with at most eight free coordinates. Each
point has a falsified leftover-clause witness. Direct Gray-coordinate checking
is independent of the discovery walk. The versioned extension table and guarded
chain reader leave native search and all old native payloads unchanged.

Seven selected negative prefixes replace 134 native nodes / 175,449 bytes with
seven certificates / 21,561 bytes, avoiding 20,949 propagation visits. Six
controls retain 47 native nodes. Across all thirteen cases and two opposite
orders, combined new payload falls 229,996 -> 76,108 bytes; summed query time
falls 0.13998 -> 0.05627 seconds, with both complete-arm deltas negative. This is
a retrospective mechanism pilot, not a fresh-stream coverage estimate. Full
historical replay is separate from per-arm timing; peak RSS was not measured.

All 26,743 prior native payloads remain. The extended archive adds 45,056 SQLite
bytes / 4,627 compressed bytes and preserves native alternatives. Its seven
cold extension-chain checks also read 134 native nodes because the current view
prefers native alternatives. Automatic discovery/checkpoint adoption, certificate
choice, a newly excluded stream and complete projection onto leftover variables
remain open. No-equation targets and large free dimension retain fallback.
The checkpoint explicitly identifies its extension reader; the previous ordinary
production checkpoint remains valid. No new Lean theorem or unrestricted-SAT
resource bound is claimed.


## 2026-11-18: resumable affine negatives on fresh inputs

[The new session](affine-session-reuse.md) checks exact-target negative lookup
before local discovery and persists new versioned refutations. Versioned chain
replay uses its checked extension terminal directly; native search cannot read
extension proofs. Guarded conclusions are indexed in a checked source-bound bank.

A newly excluded sixty-query stream returns 37 SAT / 23 UNSAT in both policies.
Three negatives replace 67 native nodes with three certificates; nine coupled
models remain. Combined additions fall 344 -> 280 certificates and payload
460,091 -> 384,362 bytes. Query time falls 7.76%, complete time only 0.45% on
average, with both orders improving. Sixty lookup misses cost about 0.00579
seconds; there are no fresh extension hits. All discovery traces/counters match.
Full historical replay remains about thirteen seconds. Trial storage and RSS
fall, but the preservation union adds 344 native keys and three extensions
because comparator proofs remain available: 888,832 SQLite / 95,921 compressed
bytes of growth, to 27,087 native keys and ten extension certificates.

Independent validation checks 240 chronological queries, six new-negative
publication-counter records, exhaustive truth for 48 family cases, warm answers
and full historical cold replay. The extension phase loads no native alternative
proofs. Largest remaining acquisition: random three-CNF, 140 expanded nodes /
27,761 propagation visits (start with case 56). Graph discovery pays 25,375
visits and has unresolved cases 47/35. Hidden/no-equation structures, large free
dimension, exact projection and extension-aware internal support remain open.
No unrestricted-SAT resource guarantee follows from these finite measurements.


## 2026-11-18: binary-subset refutation during native expansion

[The optional native rule](binary-subset-refutation.md) checks a mixed residual's
binary clauses for contradictory implication paths. Original source indices let
the unchanged checker validate the result. A satisfiable binary core is
inconclusive. Unit, pure-binary and uniform-core filters avoid redundant SCCs.

On sixty new queries, eight refutation leaves remove 22 native nodes / 16,393
payload bytes across random three-CNF and graph colouring. Discovery is unchanged.
The policy pays 76 failed SCCs; paired query timings have mixed signs and mean
complete-worker time rises 0.82%. This is a deterministic search/storage reduction,
with no established runtime dominance. The checkpoint preserves 27,087 old native
payloads and ten extensions, reaching 27,368 / thirteen. Alternative native
proofs remain in the trial archives; the union preserves first payloads.

The next cases are new random-three 56/44 (5,159/5,117 propagation visits), whose
remaining interaction is not refuted by their binary cores. Repeated binary
graphs, wide-clause compatibility, failed-recognition overhead and earlier graph
cover admission remain open. Full historical replay still costs about 13.5 s.
All 240 chronological queries, twelve publication-counter records, 48 exhaustive
family truths and full historical replay validate. This supplies no new Lean
or unrestricted-SAT resource guarantee.


## 2026-11-18: cover wider clauses through a satisfiable binary core

[The bounded cover rule](binary-clause-cover.md) shares implication reachability
between source-clause literals and checks that the core forces every literal
false. Retained paths, source clauses and native split/unit proofs preserve
exactness; the final pair reuses a contradiction cycle without new SCC work.
The earlier compiler with larger proof spines remains a rejected diagnostic.

On sixty new queries, three covers in two random-three-CNF cases replace eight
search expansions with six compiled children: native additions **226 -> 224**,
payload **293,179 -> 291,005 bytes**. Query and complete-worker means improve
1.27% / 0.40%, with both orders improving; peak RSS rises about 9.53 MB. All prior
discovery evidence matches. The policy stays optional. The union preserves every
old payload and reaches 27,600 native keys / eighteen extensions.

Next investigate partial binary backbones in new cases 32/40/52, rather than
requiring a whole covered clause. Check whether a forced literal avoids a costly
branch after charging recognition, proof children and persistence. Graph discovery
and historical replay remain larger costs. All 240 chronological queries, twenty
affine-publication counter records, 48 family truth tables and full cold history
validate. No new Lean or unrestricted-SAT resource bound follows.


## 2026-11-18: partial backbones with direct excluded-branch proofs

[The new optional policies](binary-backbone-reuse.md) reuse successful implication
paths from otherwise unresolved clause-cover searches. A surviving SAT cofactor
lifts a model; an UNSAT cofactor combines with a directly transported unit proof
of the excluded branch. The original native checker validates both outcomes.

On sixty fresh queries, first adds five native nodes despite less propagation.
The frequency gate saves two nodes / 1,767 bytes and improves query time 3.04%,
with both orders improving. Complete-worker timing stays mixed and its mean rises
0.02%. All earlier discovery evidence matches. The three-policy union preserves
all old payloads and reaches 27,888 native keys / twenty-two extensions.

The next target is selective recognition: six stored ordinary split nodes have
forced split variables omitted by cover-oriented candidate selection. Test a
bounded targeted implication query with full cost accounting. Seventy-five mixed
binary cores in the stored-node census have no forced literals; this method alone
cannot resolve them. Validation covers 360 chronological queries, 24 publication
counter records, 48 family truths and full historical replay. No new Lean or
unrestricted-SAT resource guarantee is claimed.


## 2026-11-18: targeted split-variable implication discovery

[The targeted policy](targeted-backbone-discovery.md) adds at most one implication
root after the unchanged whole-cover budget, with completed searches reused.
It recognizes all fourteen saved forced-variable misses, including six split
nodes. On sixty new queries, native additions fall 252 -> 250 and propagation
visits 29,008 -> 27,154, with twelve selected backbones instead of two. Fifty-six
new root searches, ranking, checking and five excluded children remain charged.
Timing varies substantially in unchanged preparation and cold replay; there is
no established end-to-end speedup. The policy remains optional.

The new diagnostic has twenty binary-equivalence sources with no forced literal,
including eleven ordinary split nodes. Exact full-source substitution with native
certificates is the next coverage target, reusing earlier probe-equivalence logic
where justified. The saved random-three case 56 is among them; it still pays
4,866 propagation visits. This is a measured discovery opportunity, not yet an
implemented speedup. No uniformly efficient arbitrary-CNF expansion follows.

All 1,212 tests, 43 focused tests, 240 chronological query audits, sixteen
publication counter audits, 48 family truth tables and full cold replay pass.
The new checkpoint preserves all old payloads and reaches 28,145 native keys /
twenty-six extensions. Previous defaults and proof formats remain unchanged.


## 2026-11-18: binary equivalence acquisition and its cost regression

[The quotient pilot](binary-equivalence-acquisition.md) implements full-source
substitution, checked signed model lifts and explicit negative dependencies.
Two shared implication trees use `2(k-1)` edges for a `k`-literal block. Old native
proof formats and recursive search remain unchanged; this top-level API requires
an explicit extension reader and is not yet in the prepared production pipeline.

On 68 reconstruction/edit/control inputs, propagation falls 16.57%, but combined
certificates grow 420 -> 440 and payload 525,136 -> 534,611 bytes. Complete time
regresses in both orders. All selected blocks merge one variable. The regression
is retained, and the policy remains optional. The next strongest compression
target is the 41,208 bytes of duplicated source/child formula fields in the new
negative payloads; reconstructing them from exact keys and checked substitution
must be measured. Twenty-two binary cores repeat, and twelve inputs have an
unused second equivalence block. Neither is yet a measured saving.

All 1,220 tests, 51 focused tests, 272 chronological audits, 68 exhaustive truth
tables and full historical/new replay pass. The checkpoint preserves prior results
and reaches 28,691 native keys, twenty-six affine and forty-two explicit equivalence
records. Native recursive integration, prepared admission, compact arbitrary
interaction and uniformly efficient expansion remain open.


## 2026-11-18: compact equivalence records with exact reconstruction

[Version-two certificates](compact-equivalence-certificates.md) omit duplicated
source/child formulas. The full canonical source key and checked substitution
reconstruct both identities before requiring the native UNSAT child. Old records
remain byte-identical and readable; native search never consults the extensions.

The same 68-input, empty-archive comparison retains identical native acquisitions
and source results. Equivalence storage falls 68,878 -> 26,998 bytes, combined
payload to 492,731 bytes: 6.17% below the native control. The certificate count
remains higher, and paired complete timing is mixed. Query time is still 3.93%
above the control. Keep the API optional; no new structural coverage is claimed.

The next target is reuse of 22 repeated binary cores among 56 eligible queries,
with binary-local indices, checked full-source transport, edit invalidation and
charged cache/cold costs. Multiple blocks and production integration remain open.
All 1,228 tests, 59 focused tests, 408 chronological audits, 68 exhaustive truths
and full old/new replay pass. The union preserves 28,691 native, twenty-six affine
and forty-two v1 records, adding forty-two v2 alternatives without replacing them.

## 2026-11-18: exact binary-core discovery reuse

[Binary-core discovery reuse](binary-core-discovery-reuse.md) implements the 22
repeated-core opportunities on the unchanged 68-input pilot. Binary-local trees
are translated to current source indices and checked before substitution; binary
or coordinate edits miss the exact key. Null discovery outcomes are never SAT
answers. Native and compact proof payloads match byte-for-byte.

Acquisition graph/SCC work falls **44.53%**: constructed edges 4,276 -> 2,372 and
SCC visits 8,552 -> 4,744. The 34 entries use **11,906 serialized / 25,887 Python
object bytes**. Persistent mode adds 36,864 SQLite / 3,618 trial gzip bytes and
recomputes every entry at cold validation. Acquisition plus cold discovery thus
rises **10.94%** above the uncached control. Memory-mode complete timings have
mixed signs; persistent total gains are only 0.00091 / 0.00254 seconds with mixed
query timing. Keep both modes optional; this is no established production speedup.

**Next:** multi-block substitution on the twelve diagnosed sources with a second
disjoint block. Child solving still costs 51,326 propagation visits / 358 expansions.
Price proof size and child acquisition before claiming broader gains. Sharing the
other recognizers' graph construction remains a separate target: 8,344 subset
edges, 6,772 cover edges and 171 subset SCC calls are unchanged.

Resume `experiments/results/cnf-binary-core-cache/checkpoint.json`: all **28,691
native / 26 affine / 42 v1 / 42 v2** records unchanged, plus 34 discovery entries.
Old/new histories, 408 chronological queries and 68 exhaustive truths validate.
All 591 prior sources / 7,683 artifacts / 110 manifests are preserved. No new
coverage, Lean theorem or unrestricted-SAT resource bound follows.

All **1,236 full / 67 focused tests** pass, with 44 pre-existing SQLite warnings
in the full suite and none in the focused suite. The **223-page manuscript**
builds cleanly and all **64 previous proof blocks** are unchanged. Final source
ledger: **596**. New manifest: **39 artifacts**. Next preservation audit:
**7,722 artifacts / 111 manifests**.

## 2026-11-18: simultaneous blocks expose quotient-choice cost

[Multiple-block equivalence](multiblock-equivalence.md) checks disjoint supports,
unions signed maps and substitutes every source clause once. Single-block
negatives retain v2; multiple-block negatives use compact v3 with native negative
dependencies. Twelve pilot inputs now use two blocks. All cached/uncached
all-block acquisitions match, and old formats remain readable.

On the unchanged 68-source pilot, applied merges rise **45 -> 57** and propagation
falls **51,326 -> 51,059 (0.52%)**. But native expansions rise **358 -> 366**, native
certificates **398 -> 408**, and combined payload **492,731 -> 496,214 bytes**.
SQLite grows 4,096 / gzip 2,114 bytes. Query time falls in both orders; complete
cached deltas **-0.03893 / +0.00438 seconds** remain mixed. Keep this optional and
retain the measured storage regression; more substitution is not less acquisition.

**Next highest-value target: choose an already known quotient.** At actual query
prefixes 7 and 34, both streams already contain the one-block quotient while the
all-block quotient is new. Ignoring it costs five and three extra native records;
two other later queries add one record each after their history changes. Compare
the exact one/all quotient keys before fresh solving, with checked recomposition
and charged second-quotient construction, lookup, verification and storage. The
diagnosis is not an implemented saving or a search for the globally optimal subset.

Resume `experiments/results/cnf-multiblock-equivalence/checkpoint.json`: all
**28,691 native / 26 affine / 42 v1 / 42 v2 / 34 discovery records** preserved;
45 new native keys and eleven v3 records added. Native union: **28,736**.
Union growth is 81,920 SQLite / 6,918 compressed bytes. Old/new histories, 408
chronological queries and 68 source truths validate, with both quotient truths
checked on the twelve affected sources. All 596 prior sources / 7,722 artifacts /
111 manifests remain unchanged. No new Lean or unrestricted-SAT bound follows.

The **224-page manuscript** builds cleanly with all **64 earlier proof blocks**
unchanged. All **1,245 full / 76 focused tests** pass (44 pre-existing SQLite
warnings in the full suite, none in focused tests). Final executable source
ledger: **601**. New manifest: **39 artifacts**. Next preservation audit:
**7,761 artifacts / 112 manifests**.

## 2026-11-18: checked known-quotient choice and normalization cost

[Known-quotient selection](known-quotient-selection.md) checks the complete native
target, then the first-block target only on a miss, before fresh acquisition.
Correct canonical-name transport and the selected source evidence retain existing
SAT models and v2/v3 proof authorities. At most two alternatives are considered.

The 68-query pilot plus 36 excluded fresh sources recover **eight native nodes**
versus all-block acquisition (560 -> 552), saving **3,406 payload / 28,672 SQLite /
2,938 gzip bytes**. All eight native savings occur on the original pilot; the fresh
segment has the same 152 native additions under every policy. Four first-target
hits include SAT and UNSAT. Thirty-eight lookups and fourteen extra transforms
are charged. Mean complete time rises 1.00% versus all blocks, with mixed paired
deltas, and 2.47% versus single block. Keep the policy optional.

**Next highest-value structural reuse target: per-query normalization results.**
A separate identical-output solve profile places normalization and individual
SQLite commits ahead of propagation in elapsed cost. An exact census finds 505
repeats among 1,715 normalization calls; 469 repeats occur within one query and
cover 96.39% of repeated input literals. Peak per-query encoded input/result state
is 73,860 bytes versus 1,448,226 for the full stream. Test a bounded immutable cache
of the CNF/name-map/key triple; charge validation, copying, hashing, lookup,
objects and eviction. Reject booleans/floats before hits. These are opportunities,
not implemented savings. Transaction batching remains a separate durability task.

Resume `experiments/results/cnf-known-quotient/checkpoint.json`: all prior **28,736
native / 26 affine / 42 v1 / 42 v2 / 11 v3 / 34 discovery records** preserved; union
now **28,886 native / 53 v2 / 22 v3**. Full histories, 624 chronological queries,
104 truths, 36 fresh exclusions and both orders of all known choices validate.
The failed benchmark dispatch and profile-comparison setups are retained. All
601 previous sources / 7,761 artifacts / 112 manifests are unchanged. No new
Lean or unrestricted-SAT resource bound follows.

The **225-page manuscript** builds cleanly with all **64 earlier proof blocks**
unchanged. All **1,253 full / 84 focused tests** pass. Final executable source
ledger: **607**. New manifest: **46 artifacts**, including the retained failed
setups and posthoc profile. Next preservation audit:
**7,807 artifacts / 113 manifests**.


## 2026-11-18 checkpoint: avoid rediscovering already validated canonical results

[Bounded query-local normalization reuse](query-canonicalization-reuse.md) now
implements the previous repeat opportunity with exact CNF/name-map/key triples,
strict pre-lookup literal validation, conservative object charging, FIFO eviction
and unconditional query-end clearing. Both 128 KiB and 8 KiB arms preserve all
answers, models, quotient choices, ordinary acquisition counters and certificates.

On the same 104 replayed inputs, 128 KiB saves **19.57% of normalization visits /
19.55% of serialized key bytes**, with **368 hits / 470 evictions** and a peak
**131,018 charged bytes / 20 entries**. Yet mean complete time rises **3.65%**,
with positive deltas in both orders. At 8 KiB it rises **8.44%**, with only fourteen
hits and 1,295 oversized skips. Every lookup adds validation/copying/hash work.
Warm streams have zero cache hits and regress. Keep the optional experiment and
its negative result; no production/default change or storage saving is claimed.

**Next highest-value target: reuse validated canonical results directly along
native verification and child visitation.** The separate control profile assigns
552 calls / 0.08700 inclusive seconds to `_verify`, and 546 / 0.08263 seconds to
`_visit`. The cache increases both costs. Investigate passing exact immutable
triples between appropriate callers or cheaper explicit canonical-form recognition,
while preserving external-input validation and all proof checks. Charge warm-path
cost and identity transport; increasing the general cache size is not the next
default step. The 605 individual SQLite commits remain a separate durability task.

Resume `experiments/results/cnf-query-canonical-cache/checkpoint.json`. Its parent
archive is referenced unchanged: **28,886 native / 26 affine / 42 v1 / 53 v2 /
22 v3 / 34 discovery records**, all 5,650 composed and 444 pilot decisions.
Validation covers 832 chronological queries, 416 exact cache/control comparisons,
104 exhaustive truths, 144 choice checks and 84 known hits. All **607 prior sources /
7,807 artifacts / 113 manifests** remain unchanged. Two validator setup errors are
preserved; timing workers and solver results were unaffected. All **1,262 full /
93 focused tests** pass, with 44 pre-existing SQLite warnings in the full suite and
none in focused tests. No new coverage, Lean theorem or unrestricted SAT bound.

The **225-page manuscript** builds cleanly with all **64 earlier proof blocks**
unchanged. Final executable source ledger: **613**. The new manifest binds **52
artifacts**. Next preservation audit: **7,859 artifacts / 114 manifests**.

## 2026-11-18 checkpoint: batch verified publication without losing durable results

[Direct canonical verification](direct-canonical-verification.md) now recognizes
stored normalizer fixed points without sorting/renaming, then passes the checked
immutable CNF/name-map/key triple once to the original verifier. Every key, SAT
model, negative proof rule and child dependency remains checked. Acquisition and
cold replay share this optional recognizer; no canonical cache is retained.

On the same 104-source stream, **552 normalization calls / 55,601 literal visits**
are replaced by explicit canonical-form checks. Normalization-only visits fall
**31.75%**; total input validation is not removed. Mean query time falls **5.79%**,
cold replay **18.12%**, and complete time **6.63%**. Both paired query/cold/complete
deltas improve; warm deltas remain mixed. All answers, models, quotient choices,
ordinary proof/acquisition counters, 552 native / 53 extension payloads and
1,179,648 SQLite bytes remain identical. No general speedup or new coverage claim.

**Next highest-value target: bounded publication transactions.** The posthoc
identical-output profile leaves **605 SQLite transaction exits / 0.12607 exclusive
seconds**, now the largest exclusive site, plus 1,591 SQL executions. A separate
census finds only **45 visitation opportunities / 8,011 literal units** that equal
an earlier normalized output in the same query; direct transport remains a smaller
secondary target. Test batching with explicit dependency-closure durability,
partial-query visibility, memory limits, rollback/invalidation and injected
failures. Preserve committed history and commit a returned answer's dependencies
before success. This is a next design investigation, not an implemented saving.

Resume `experiments/results/cnf-canonical-verify/checkpoint.json`. Parent archive
and all decisions are referenced unchanged: **28,886 native / 26 affine / 42 v1 /
53 v2 / 22 v3 / 34 discovery records**, all **5,650 composed / 444 pilot decisions**.
Both readers validate every native record; all 28,886 formulas match the original
normalizer, and 4,961 representation mutations match its acceptance criterion.
The audit also covers 624 chronological queries, 416 exact alternative/control
comparisons, 104 exhaustive truths, 144 choices and 84 known hits. All **613 prior
sources / 7,859 artifacts / 114 manifests** remain unchanged. A test-generator
setup error is preserved. All **1,271 full / 102 focused tests** pass, with 43
SQLite warnings at pre-existing sites in the full suite and none in focused tests. The
**226-page manuscript** builds cleanly with all **64 prior proof blocks** unchanged.
No production-default change, new Lean theorem or unrestricted SAT bound follows.

Final executable source ledger: **619**. The new manifest binds **45 artifacts**;
next preservation audit: **7,904 artifacts / 115 manifests**.

## 2026-11-18 checkpoint: reuse repeated residual construction and normalization

[Bounded publication batches](bounded-publication-batches.md) group the unchanged
verified INSERT stream, flushing before a successful answer. Failed queries roll
back the pending suffix and evict its checked aliases; committed prefixes remain.
Uncertain rollback poisons the instance until reopening. Exclusive ownership is
required. The optional policy changes partial-query visibility, with no proof
format or journal/synchronous-setting change.

On the same 104 sources, **605 commits fall to 104**. Mean query time falls
**35.55%** versus direct verification and **36.30%** versus a one-record adapter,
with gains in both orders. Observed complete reductions are 26.87% / 24.24%, but
an unusually slow first control cold sample must not be attributed to batching.
Every non-batch counter, answer, model, certificate and storage byte count matches.
The timed 32-record / 256-KiB policy peaks at **27 records / 39,747 payload bytes /
17,086 charged pending-key object bytes**; neither limit is reached here. Separate
tests exercise cuts and oversized records. Journal sampling rises **49,760 ->
103,112 bytes**; process RSS also rises. These limits do not cap SQLite journals,
whole-solver RAM or lock duration. Completed results remain durable; unfinished
batches may be lost on failure.

**Next highest-value target: repeated residual construction and canonicalization
across acquisition and proof checking.** The posthoc profile leaves **1,163
normalizer calls / 0.07401 exclusive / 0.18230 inclusive seconds** as the largest
exclusive site,
while 104 commits take 0.03340 seconds. Restriction still costs 780 calls / 0.06973
inclusive seconds. Count exact raw repeats, including noncompact name maps, at
those call sites before selecting transport/reuse. Keep source/conditioning
identity, variable maps, full keys and independent proof checks bound. The earlier
already-normalized-output census found only 45 visitation opportunities; do not
claim additional savings yet or reinstate the regressing general cache.

Resume `experiments/results/cnf-publication-batches/checkpoint.json`. The parent
archive and decisions are referenced unchanged: **28,886 native / 26 affine /
42 v1 / 53 v2 / 22 v3 / 34 discovery records**, all **5,650 composed / 444 pilot
results**. Validation covers 624 chronological queries, 416 alternative/control
comparisons, 104 exhaustive truths, 144 choices and 84 known hits. An independent
replay certifies every externally visible archive after **104 batch commits**.
Full old histories/readers and all 28,886 canonical fixed points remain valid.
All **619 prior sources / 7,904 artifacts / 115 manifests** remain unchanged.
All **1,283 full / 114 focused tests** pass, including process-exit recovery and
rollback tests; 43 pre-existing-site SQLite warnings remain in the full suite,
none in focused tests. The **227-page manuscript** builds with all **64 prior
proof blocks** unchanged. No new structural coverage, Lean theorem or unrestricted
SAT resource bound follows.

Final executable source ledger: **625**. The new manifest binds **43 artifacts**;
next preservation audit: **7,947 artifacts / 116 manifests**.

## 2026-11-18: targeted acquisition-to-proof normalization reuse

[Targeted proof-normalization reuse](proof-normalization-reuse.md) now retains
`_visit` results only for `_negative_child` checks. Exact raw inputs bind the
immutable CNF, name map and key; the original child-key and checked-UNSAT tests
still run. Invalid equal-hash literals are rejected before lookup. Query-local
FIFO state clears on success/failure and adds no persisted proof authority.

On the same 104 inputs, the 128-KiB cap avoids **262 of 311** negative-child
normalizations, reducing normalization visits **21.31%**. Mean query time improves
**3.88%**, with both orders improving, but mean complete time improves only 2.07%
and its second paired delta **regresses 1.86 ms**. The 32-KiB arm also regresses
in its second query measurement. Keep this optional; there is no robust general
speedup claim. All decisions, proofs, expansions, publication counters and final
storage remain identical. Peak retained charge is **131,020 bytes / 13 entries**;
an independent graph walk measures 83,489 bytes. The cap excludes transients,
allocator overhead and full-solver memory. Persistent storage does not shrink.

**Next highest-value target: preserve local clause order during residual
normalization.** The census finds **501/546 producer inputs / 47,894 literal units**
with sorted, distinct, tautology-free literals. Restrictions preserve that local
property, but not global clause order, duplicates or compact names. Prove and
check those boundaries before bypassing any sorting or renaming. Memo128 still
spends 901 normalization calls / **0.14642 inclusive profiled seconds**, compared
with 780 restrictions / 0.07031 seconds. Its admission sizing alone costs
0.02845 seconds; shorter-lived direct transport is the second candidate. Profile
times overlap and are separate from matched wall times. No new pattern coverage
or unrestricted SAT bound follows from this supporting optimization.

Resume `experiments/results/cnf-proof-normalization-reuse/checkpoint.json`.
The parent union and **5,650 composed / 444 pilot results** remain unchanged.
Validation covers **624 queries / 416 exact comparisons / 104 truths / 104 visible
committed prefixes**, both old readers, all **28,886 fixed points / 4,961 mutations**.
All **625 prior sources / 7,947 artifacts / 116 manifests** are preserved. Nine
new tests cover proof authority, name maps, invalid literals, capacity and failure
cleanup. All **1,292 full / 123 focused tests** pass. The full suite emits 44 SQLite
ResourceWarnings versus 43 in the parent, at unchanged source/stdlib files;
focused tests emit none. The **227-page manuscript / 64 prior proof blocks**
remain valid. Final source ledger: **632**; details are in `checks.json`.

## 2026-11-18: exact normalization from local clause order

[Ordered residual normalization](ordered-residual-normalization.md) checks local
literal order and uses a two-pointer tautology test; unordered/duplicate-literal
clauses keep the original fallback. Signed compact renaming preserves order, so
the mapped clause needs no second sort. Global deduplication/sorting, support,
name maps, exact keys and every proof check remain unchanged. Empty clauses do
not bypass validation of the remaining input. This exact transformation applies
to valid CNFs generally but adds no tractable SAT category.

On the same 104 sources, the optional path avoids **96,099 sort calls**. Mean query
time falls **2.17%** and complete time **1.68%** against batching, with both orders
improving. It is still **1.19% slower than the 128-KiB memo** on query time, and
warm time **regresses 2.95%**. It adds no retained normalization cache, but measured
RSS does not fall. Answers, models, all ordinary counters, proofs and persistent
storage match batching exactly. Keep both alternatives optional; do not promote
small measured gains into a general runtime claim.

**Next highest-value gap: representative cost and discovery evidence on a larger
held-out mixture stream.** Ordered normalization remains the largest exclusive
site here (1,163 calls / 0.07034 exclusive / 0.14104 inclusive profiled seconds);
restriction costs 780 calls / 0.06935 inclusive seconds. After several optimizations
on the same 104 small sources, another local reduction needs stronger evidence.
Freeze larger novel/mixed/edited CNFs and deterministic budgets, measure
recognition outcomes and unresolved interactions alongside acquisition, runtime
and retained proof state, then choose the dominant bottleneck. Compare the three
preserved variants. Direct invariant transport and combining ordering with reuse
are candidates only; broader structure discovery remains the main objective.

Resume `experiments/results/cnf-ordered-normalization/checkpoint.json`.
All **632 prior sources / 7,990 artifacts / 117 manifests** and the full proof/decision
union remain unchanged. Validation covers **624 chronological queries / 416 exact
comparisons / 104 truths / 104 committed prefixes**, both old readers, and ordered
normalization agreement on **28,886 archived CNFs / 4,961 mutations**. Eight new
tests add exhaustive small clauses/formulas, adversarial inputs, failure recovery
and full-key/model/proof comparisons. All **1,300 full / 131 focused tests** pass. The full suite retains 44 SQLite
ResourceWarnings at unchanged files; focused tests emit none. The **228-page
manuscript** builds without warnings and preserves **64 earlier proof blocks**.
Final source ledger: **638**; build and suite details are in `checks.json`.

## 2026-11-19: larger mixtures and checked witness recovery

[The larger-mixture study](larger-mixture-expansion-costs.md) freezes **108 queries /
72 new canonical roots**, with scales 24/48/72, six designs, edits and exact-root
repeats. Plain batching now wins mean query time: the memo regresses **1.49%** and
ordered normalization **1.09%**, in both orders. Keep all timings and alternatives;
the earlier small-catalog improvements did not generalize to this designed stream.

All variants initially return **70 SAT / 36 UNSAT / 2 unresolved attempts** under
256 native expansions per attempt. Budget stops are not UNSAT. Both preserve
256 committed records, rolling back 20/13 pending records. A later repeat solves
one stopped base using the accumulated archive. **Random 3-CNF consumes 58.48% of
query time**, parity mixtures 21.54%. Edits need **1,013 expansions / 1,055 records**,
nearly matching bases' 1,041 / 1,086. New acquisition across edits is the main
reuse gap. Normalization remains the largest profiled exclusive routine; avoiding
whole acquisitions can avoid its work together with restriction and propagation.

The timed archive grows to **2,259 records / 12.13 MB encoded payload / 22.85 MB
SQLite**, with **53.93 MB** in checked Python cache objects. Cohort measurements
are cumulative observations, not asymptotic bounds. Worker RSS includes benchmark
metadata and cold replay. The separate bounded inventory closes only **18/108**
family decompositions, despite 106 completed decisions. Every root has the same
coarse syntax vector; unresolved interactions remain explicit. Its 624 checked
nodes and 108 source bindings are persisted separately.

**Concrete recovery:** a fully checked later donor model also satisfies the one
root still unresolved at stream end. The new optional helper validates the full
target and publishes **one SAT certificate / 7,895 payload bytes / zero expansions**.
Both readers now certify **48 SAT / 24 UNSAT distinct roots**. This post-timing
recovery preserves both original budget-stop observations; candidate selection
was supplied, so it is not yet a general retrieval algorithm or complexity result.

**Next highest-value implementation target: bounded, label-free candidate retrieval
for SAT witnesses**, with complete checks, misses and persistence charged. A
posthoc check finds **21/23 available parent models** also satisfy their edits;
those edits incurred 225 expansions, but their work is not an additive guaranteed
saving. The hardest remaining mechanism is partial negative-search reuse across
clause edits; witness reuse does not solve UNSAT cases. Preserve a fresh evaluation
split before tuning on this now-exposed stream. Compact proof state and better
recognition of mixed/shared interactions remain open.

Resume `experiments/results/cnf-larger-mixtures/checkpoint.json`. All **638 prior
sources / 8,032 artifacts / 118 manifests** are unchanged. The union now contains
**31,141 native** records, with all old affine/equivalence/discovery records and
**5,650 composed / 444 pilot decisions** intact. The failed inventory audit's
incomplete expected configuration is preserved and corrected. All **1,311 full / 142 focused tests** pass; 44 existing-site SQLite warnings
remain in the full suite, none in focused tests. The **228-page manuscript**
builds without warnings with **64 prior proof blocks** unchanged. Final source
ledger: **647**; details are in `checks.json`.


## 2026-11-19: bounded automatic witness retrieval

The [new study](bounded-witness-pool.md) removes supplied donor relationships from
SAT model reuse. A 64-vector pool tries at most four same-count compact-rank
assignments, validates the entire target, and publishes through the original
native witness verifier. Misses never certify UNSAT. This applies as a proposal
mechanism across categories; it adds no semantic family closure.

Eight serial workers on exposed and separately frozen size-holdout streams show
2.97% / 8.27% lower mean query time and 4.36% / 9.06% lower complete worker time.
Holdout edit expansions fall 1,342 to 955; native records fall 3,292 to 2,873.
Two capped attempts remain in each arm/split. Parity receives zero hits and incurs
extra probe work. Cold seeding from a 64-row tail yields zero exposed candidates
and 33 holdout candidates, exposing the need for selective durable retention.

Both old readers verify all proof records. The append-only union now has 34,426
native records, retaining earlier authoritative bytes when another trial yields
a different valid witness. All prior sources/artifacts and earlier composed,
pilot, larger-stream and inventory observations are preserved. Validation covers
864 chronological attempts, 512 exhaustive two-variable formulas, 1,319 full and
150 focused tests. The 229-page manuscript builds with all 64 proof blocks
unchanged. Forty-four existing-site SQLite warnings remain in the full suite.
The first audit used an incorrect nested key for the preceding recovery result;
its source/log are preserved, and the corrected audit passes.

Resume `experiments/results/cnf-witness-pool/checkpoint.json`. Priorities are
negative proof dependencies across edits, a bounded durable SAT candidate index,
and cheaper failed-probe selection. Candidate caps bound proposals only;
residual count, cumulative proof size and arbitrary-SAT expansion remain unbounded
by a polynomial guarantee. The fresh split shares the same six synthetic designs,
so external representative workloads remain necessary.


## 2026-11-19: on-demand negative support reuse and its acquisition cost

The [new optional policy](on-demand-negative-edit-reuse.md) retrieves recent checked
UNSAT roots, discovers a causal support only after a near-edit match, and emits
ordinary core/subset proofs only after containment. It finds ten negative transfers
per stream without supplied donor labels. All new results are independently checked.

Exposed/holdout native expansions fall 1,961 to 1,579 / 3,159 to 2,781, but query
time rises 2.40% / 5.81% in both orders. Materialization adds 650 / 740 smaller
proof records. SQLite bytes fall 15.30% / 9.37%; cold replay improves, while warm
time regresses. Outcome and family closure coverage are unchanged. Keep this as
a space/replay tradeoff and retain the previous witness pool as the latency baseline.

Next: reuse a bounded, exact derivation plan between support discovery and checked
materialization, which now repeat causal traversal and coordinate reconstruction.
Holdout visits 994 support nodes in discovery and another 488 in materialization.
Six failed supports need a deleted clause; alternative surviving supports remain
a distinct coverage gap. Negative proposals and candidate order are not restored
on reopening. Budgeted extraction is not a total time/space or arbitrary-SAT bound.

Resume `experiments/results/cnf-negative-edit-pool/checkpoint.json`. All 652 prior
sources and 8,141 artifacts across 120 manifests remain unchanged. The union now
contains 39,211 native records; old payloads remain authoritative and all trial
alternatives are preserved. Both readers recheck earlier composed/pilot decisions,
864 witness-pool observations, larger-stream results/recovery and inventory.
All 1,327 full / 188 focused tests and 512 exhaustive two-variable checks pass.
The 230-page manuscript builds cleanly with 64 proof blocks unchanged. Forty-four
SQLite warnings remain at unchanged full-suite sites. The first profiler's
JSON-versus-integer model-key comparison failure is preserved; corrected comparison
matches all semantic fields, counters and native digests. Timed runs are unchanged.


## 2026-11-19: share causal derivations and expose an affine integration gap

[Shared support derivations](shared-support-derivations.md) remove repeated
support selection during proof emission. The query-local plan keeps exact source
choices under a 4 MiB retained charge; all output uses the unchanged native
verifier. The cap excludes encoding/decoding transients and emission workspace.
Capacity fallback and failed/rolled-back queries discard their plans safely.

Twelve frozen serial workers compare witness-only retrieval, negative edit reuse
and shared plans on exposed 24/48/72 and fresh 42/66/90 scales. Mean query time
falls 6.45% / 2.62% against negative reuse, in both orders; complete time falls
3.14% / 1.02%. Plans eliminate 415 / 518 repeated support-node visits. Proof bytes,
expansions, outcomes and permanent storage match negative reuse exactly. Accepted
plan charges peak at 711,610 / 1,378,956 bytes. Holdout query time still exceeds
witness-only search by 0.87% on the mean, with mixed paired signs. Memory and
mean warm/cold replay costs rise slightly against negative reuse.

Decision and family closure coverage do not increase: exposed outcomes remain
70 SAT / 36 UNSAT / 2 unresolved attempts, holdout 57 SAT / 41 UNSAT / 10 unresolved.
Random 3-CNF and parity mixtures consume 79.16% of first-order holdout query time.
The ten stops commit 2,622 checked negative residuals, whose conditions cannot be
silently dropped during reuse. Six distinct source roots remain absent at stream
end; query stops are not counts of permanently unresolved distinct roots.

A posthoc label-free screen applies the existing affine-negative checker to all
108 holdout inputs. It preserves 14 checked negative observations, including
stopped cases 42 and 43; case 43 is still absent at native stream end. Screen time
is 0.099 seconds before publication/persistence/replay. Native observations are
unchanged and the screen certificates remain separate from the SQLite union.
Consistent extracted subsystems give no verdict for leftover clauses. Next:
integrate a bounded source-checked affine probe with all costs measured on a fresh
split, then address transport of conditioned residuals and surviving supports.

Resume `experiments/results/cnf-support-plan/checkpoint.json`. All 658 prior
sources and 8,197 artifacts across 121 manifests are unchanged. Both readers
verify the union of 45,061 native records and all earlier extensions/observations.
The audit checks 1,296 chronological attempts, 432 exact plan/negative comparisons,
and 512 exhaustive formulas. All 1,336 full / 197 focused tests pass. Final build,
64 unchanged proof blocks and the 664-source ledger are recorded in `checks.json`.
No uniform polynomial expansion or arbitrary-SAT result is established.


## 2026-11-19: bounded affine probing and the remaining partial-search gap

[The bounded affine probe](bounded-affine-probe.md) integrates the existing
source-checked negative authority before native acquisition. It accepts only
contradictions; consistent/incomplete or budget-stopped subsystems fall back.
No native certificate acquires an affine dependency. The public input adapter
snapshots finite outer/inner iterables after review exposed consumption before
fallback in the first kernel. Both twelve-worker runs and exact comparisons are
preserved; final timings include copying, checking, persistence and cold replay.

On exposed 42/66/90 and fresh 96/108/120 streams, mean query time falls 20.25% /
41.87% against planned reuse and 19.93% / 42.96% against witness-only retrieval.
Holdout native expansions fall 8,261 to 4,982, SQLite bytes 133,857,280 to
77,430,784, and checked objects 368,606,936 to 210,148,243. Complete time improves
in both orders. Holdout outcomes change from 50 SAT / 32 UNSAT / 26 unresolved to
50 SAT / 43 UNSAT / 15 unresolved attempts, with no newly stopped completed case.
Seven additional distinct roots are available at stream end, leaving nine absent.
All eighteen parity attempts use affine certificates without native expansion.

Retain the warm regression: on matched completed cohorts, warm solve time rises
89.44% exposed / 93.27% holdout against planned reuse. Discovery limits exclude
input copying, canonicalization, stored-proof checking, publication, native
fallback and full archive/cache growth. These designed workloads and fixed budgets
do not establish representative performance or unrestricted SAT closure.

Next: bounded support/containment reuse from committed partial searches. Random
3-CNF and shared mixtures consume 92.46% of holdout query time. Fifteen stops
consume 9.335 of 12.187 seconds and commit 3,820 checked negative residuals;
all fit the current 4,096-literal origin limit. The negative pool currently admits
completed query roots only, while exact residual memoization already exists.
Conditional refutations need checked source/assumption transport or containment
in the current residual before broader reuse. Charge selection, extraction,
checking, invalidation and cold reconstruction. Every remaining stopped source
has affine rank zero; no low-free-dimension completion shortcut applies directly.

Resume `experiments/results/cnf-affine-probe-safe/checkpoint.json`. The union has
54,418 native and 47 affine-negative records plus unchanged prior extension
records. All 664 previous sources, 8,275 previous artifacts and 57 preserved
first-run artifacts remain intact. The audit checks 1,296 chronological attempts,
1,296 exact first-run comparisons, 512 exhaustive formulas and all earlier
observations. All 1,347 full / 208 focused tests pass. The 232-page manuscript
builds without warnings and keeps all 64 proof blocks. Final source ledger: 672.
Initial fixture failures, the corrected input boundary, regressions and remaining
SQLite warning sites are recorded; old authoritative bytes remain unchanged.


## 2026-11-19: partial-residual retrieval fails the total-cost comparison

[The bounded residual pool](partial-residual-retrieval.md) admits committed
nonterminal negative proofs, including proofs left by stopped searches. It caps
retained pool/index charge at 512 KiB, probes at 32 per query, candidates at four
per probe, and causal support planning at one bounded attempt per query. The
original native checker validates every origin/core and target containment.
Conditional refutations cannot become unconditional source verdicts. Cold tail
seeding is supported; exact pool-order and source-map restoration are not.

On exposed 96/108/120 and fresh 126/132/138 streams, mean query time **increases
5.88% / 4.27%** and complete time **3.08% / 2.13%**, in both orders. Outcomes and
recorded expansion counts are unchanged: holdout remains 42 SAT / 39 UNSAT /
27 unresolved attempts. Holdout SQLite bytes fall only 0.034%, while compressed
storage and checked-object space grow. Keep the input-safe affine policy as the
performance baseline; this optional experiment does not widen certified coverage.

Holdout yields one hit from 1,346 probes and 37 candidates, after 28.15 MB of tail
reads, 993 admissions and 985 evictions. An instrumented replay reproduces all
query counters, results and native/affine digests; admission costs 1.863 seconds
versus 0.341 for retrieval, with repeated size charging a large component. These
profile times overlap and are diagnostic. Total bounds exclude transient decode,
prerequisite checking, full checked state, publication and fallback.

A separate checked counterexample shows literal anchors in separately compacted
coordinates missing a core that the unchanged subset checker accepts under a
supplied injective map. The map is not automatically discovered; frequency and
savings on the timed streams remain unknown. Next: retain bounded source-variable
correspondence for residuals across same-source branches and edits, recheck
transported containment, and charge map admission, maintenance and cold restart.
Selective admission and incremental size accounting are supporting work once
useful transport is demonstrated. Random/shared mixtures still consume 86.02% of
holdout query time, and stopped attempts 19.463 of 23.074 seconds.

Resume `experiments/results/cnf-partial-residual-pool/checkpoint.json` for the
preserved evidence union. All 672 preceding sources and 8,402 artifacts across
124 manifests are checked unchanged; earlier proofs and observations remain
authoritative. The audit covers 864 chronological attempts, both independent
readers and old histories, plus 512 exhaustive formulas. All 1,355 full / 216
focused tests pass; the 233-page manuscript builds without warnings and preserves
64 proof blocks. The final source ledger has 678 entries. Full-suite SQLite
warning sites and the prefreeze policy revision are retained. Detailed union
counts and evidence bindings are in `checks.json`. No arbitrary-SAT resource bound
or complete efficient classification follows from this experiment.


## 2026-11-19: retain residual variable maps; locate multi-clause reuse gaps

[Source-variable transport](residual-variable-transport.md) composes existing
normalization maps along native visits, stages bounded negative hints, admits
only committed origins, and restores hint metadata after restart. Exact target
subset identity and the original native proof checker remain authority. A
conditional residual never refutes its unconditioned source by itself. Stable
external IDs supply the proposal; arbitrary renaming discovery remains open.

Three policies run in two opposite orders on twelve serial workers: affine
baseline, compact-coordinate ablation and mapped matching. The diagnostic finds
five mapped transfers versus none compact, reducing recorded expansions 17 to 16,
but mapped runtime stays above baseline. On the fresh 144/150/156 holdout, all
arms preserve identical native/affine proof digests, 10,249 expansions and
33 SAT / 38 UNSAT / 37 unresolved attempts. Mean mapped query time **rises 5.26%**
against baseline and 1.56% against compact, in both orders. Complete time rises
2.09% against baseline. SQLite grows 0.024%; checked objects grow 0.087%. Retain
the affine baseline. Separate stage/pool/map limits do not cap total computation.

Mapped matching produces 1,758 candidates versus 31, but no holdout transfer.
A posthoc census reproduces every result, counter and native/affine digest.
All candidates miss 7–220 clauses (median 89). Bounded causal support extraction
on eighteen closest proposals gives six budget stops and twelve supports still
missing 3–19 clauses, with no new refutation. The old one-missing-clause policy
therefore cannot help these observed candidates. The exact residuals, origins,
maps, counterexamples and trial costs remain preserved.

Next: price the existing guarded/first-false composition rules on transported
supports with small gaps, starting with the selected residual from case 61
(30 support clauses, three missing), then cases 25/31 (five missing). Reconstruct
and check the core and bind the target before screening or acquisition. The
augmented target contains the UNSAT core; only the all-true region of the missing
clauses is excluded. Other regions need checked branches, and SAT branches must
lift correctly. Preserve historical partition regressions and follow the pilot
with fresh inputs. Random/shared mixtures consume 81.26% of holdout query time;
stops consume 27.627 of 30.091 seconds. No arbitrary-SAT bound follows.

Resume `experiments/results/cnf-residual-transport/checkpoint.json`. Its proof
union contains 73,835 native / 71 affine-negative records plus all previous
extensions. All 678 preceding sources and 8,462 artifacts across 125 manifests
are unchanged; previous authoritative bytes remain intact. The mapped trial's
hint state has a separate resume archive. Validation checks 720 chronological
attempts, independent readers, old histories and 512 exhaustive formulas.
All 1,366 full / 227 focused tests pass. The 234-page manuscript builds without
warnings and preserves all 64 proof blocks. Final source ledger: 684. Initial
fixture failure, full-suite SQLite warning sites and all regressions are retained.
