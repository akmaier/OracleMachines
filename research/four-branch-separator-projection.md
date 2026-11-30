# Four-branch elimination and a compact sixth projection

On e009, two selectors let the solver eliminate the original five target
variables within the existing cap. Of the next eight pivots, variable 14 can
consume the resulting relation. The original sixth pivot, 8, exposes a
representation gap. All 360 orders using canonical four-branch clause updates
exceed cumulative storage. Removing clauses implied by shorter clauses within
the same branch gives an independently checked six-variable projection whose
entire retained history occupies **137,263 of 200,000 units**. The packed constructor and checker below subsequently met the budget. A
parent-pair representation then certified the original seventh pivot and
extended nine of 29 fixed panel prefixes by one pivot.

## Four branches on the same boundary

Take a checked prefix of clause messages. Two distinct remaining variables
select four ordinary CNFs. A four-bit mask on each residual clause records the
selector assignments in which the clause is required, in false/false,
false/true, true/false and true/true order. Restricting a clause can eliminate
it in satisfied branches or shorten it in the others. Equal remaining tails
share their payload. The relation accepts a boundary assignment when at least
one of the four CNFs accepts that same assignment.

During elimination, group positive and negative parents by mask. Visit an
opposing pair once if its masks intersect. Its non-tautological resolvent
applies in their intersection. Neutral rows carry forward, and the new delta
stores only memberships absent from the neutral rows. Restricted to any bit,
this is ordinary existential resolution. Disjunction and existential
quantification commute, so the next pivot can use the same representation.
Interchanging the two selector names permutes the four bits and preserves
all sizes and admission counts. This leaves ten distinct selector pairs on
five target variables and fifteen on six.

Verification rebuilds the source-owned residual, restricts the two selector
values separately and checks every delta in each ordinary CNF. Four refuted
branches prove UNSAT. If a branch has no clauses, the checker reverses its
resolution history, restores the two selector values and lifts through the
shared prefix. The resulting model must satisfy the raw source. Other
nonrefuting partial relations yield unknown.

The limits are 65,536 compatible pairs per pivot, 2,000,000 units of
cumulative projection work and 200,000 retained payload units per path. Each
row costs one header, its literals and **two** mask units, each the size of
the earlier two-bit branch tag. Setup charges the prefix, the initial
restricted bank, the mode, two selector names and four branch descriptors.
Each delta includes its pivot. Work includes the inherited prefix, setup
scans, a live-bank scan, mask-group compatibility checks and a literal-length
bound for the compatible pairs. A storage overflow charges the full reserved
pair work. Search, verification, raw input, indexes, temporaries, allocation
and serialization have separate costs. Four finite branches do not give a
polynomial bound for unrestricted SAT.

## Fixed-order panel

The paired trials submit the next six original variables on the same cuts.
The first one or two variables become selectors. All others must be resolved
in order. Of 43 unresolved cases, 29 have an eligible cut, six have a
retained table and eight lack a complete order. Prior renamings and edits
remain in the panel. These are previously exposed inputs.

| Successful consecutive variables | 2 | 3 | 4 | 5 | 6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| One selector | 8 | 10 | 11 | 0 | 0 |
| Two selectors | 3 | 9 | 11 | 6 | 0 |

Thirteen cases gain a strict superset of their previously eliminated
variables and sixteen tie. Six reach the fifth original variable. On raw
replay the combined portfolio still gives **91 SAT, 37 UNSAT and 43 unknown**
on 171 inputs.

| Cost over eligible panel retries | One selector | Two selectors |
| --- | ---: | ---: |
| Charged work | 12,093,431 | 11,425,683 |
| Acquisition, seconds | 1.140 | 1.053 |
| Persistence, seconds | 0.562 | 0.549 |
| Distinct compressed step bytes within the arm | 766,354 | 777,935 |
| Cold certificate read and checking, seconds | 1.206 | 1.808 |
| Peak worker RSS, bytes | 58,343,424 | 58,867,712 |

The extra branches cost more to check independently. Times are single runs.
A fresh process checked the incumbent panel, 58 additional panel plans and
eight downstream trials in 11.37 seconds, peaking at 79,085,568 bytes.
Content-addressed persistence stores 109 distinct compressed steps totalling
1,565,951 bytes. An exhaustive check on a two-variable clause universe and
an edited sparse universe covers 1,024 formulas, 3,518 projection prefixes
and 33,992 branch-specific boundary assignments. Tests also check mask
tampering, malformed plans, budget stops and reuse of a parent after a
sibling attempt.

All 2,828 solver tests passed. Integrity checks covered 1,433 source
fingerprints, 96 manuscript proof blocks, 88,789 artifact entries in 272
manifests and three archived publication snapshots.

## Fixed sets and search cost on e009

Conditioning 1 and 3 and resolving 4, 5 and 7 in the original order costs
**76,739 retained units**. The 6,394 live clauses occupy 70,087 units. Across
these three pivots, sharing reduces 36,495 per-branch parent-pair occurrences
to 11,221 distinct compatible pairs. Resolving 14 next needs 16,585 pairs and
brings history to 144,259 units. The other seven candidates among the next
eight fail a pair or work gate. These alternative sixth variables have
different residuals from the original sixth-variable target.

Of the 60 selector-pair and resolution schedules on the original five
variables, 32 complete. The smallest cumulative storage among the successful
orders is **46,106 units**, selecting 1 and 7, then resolving 4, 5 and 3.
All 360 schedules on the original six variables (including 8) stop.
With only the storage gate active, 96 stop after three variables, 149 after
four and 115 after five. Thus speeding pair generation alone cannot finish
this set with this encoding and retained-history rule.

Search explores each successful prefix once and reuses it for its children.
The bounded six-variable search attempts 619 distinct edges and charges
101,314,552 work units across the entire search. Restarting each order from
the same cut would charge 154,707,665 under the same ledger. These are search
costs in addition to each individual path's admission limits. Independent
verification counts the union of compatible pairs by inclusion-exclusion
over the 15 nonempty subsets of the four branches, then projects ordinary
branch CNFs. At a storage stop it enumerates distinct required memberships
until their encoded row cost exceeds capacity. It reproduced all 144 edges
on the five-variable search and all 619 edges in each six-variable regime.
The three searches took 1.37, 5.46 and 11.13 seconds. Their independent
verification, including the truth audit, took 35.19 seconds.

## A smaller exact relation for original pivot 8

Before pivot 8, the natural five-variable relation has **365,272** compatible
opposing pairs. A longer clause may be removed in a branch containing a
strict subclause. To find these witnesses offline, process rows in
nondecreasing width. Index every retained witness under one of its literals
and remove only branch memberships covered by a shorter retained witness.
An empty clause is indexed separately. Every removed membership has a
retained subclause in that branch. Every retained membership occurred in
the original relation. Together these facts preserve both implications for
each boundary assignment.

Reduction leaves **2,205 rows and 19,730 units** before pivot 8. Resolving
these clauses needs **27,184** distinct compatible pairs, below the pair cap.
The raw output still occupies 219,330 units and its delta costs 203,920.
Minimizing each branch again leaves **4,355 distinct rows and 40,792 units**.
Keeping the entire earlier history, both full reduced snapshots and a header
for each costs **76,739 + 19,730 + 40,792 + 2 = 137,263 units**. The two
snapshots compress to 30,348 bytes.

A fresh verifier checks that each submitted membership came from the
corresponding ordinary CNF. For every omitted membership it searches the
submitted clauses for a signed subset. For every included membership it
excludes the row itself and checks that no smaller submitted clause covers
it. It independently recomputes the four ordinary pivot-8 projections,
including 44,334 per-branch pairs, and verifies both snapshots from the raw
source and the stored prefix. A second check relabelled variable v as
1009 + 37v, complemented odd-numbered variables, reversed clause and literal
order, and added a duplicate clause with a repeated literal and a tautology.
Both selector polarities flipped, so the transported masks reverse the four
branch bits. Both snapshots verified with the same 137,263-unit total.
These checks certify the exact projection through the original sixth
variable. The whole e009 instance remains unresolved.

The offline constructor retains **300,390 units** when it materializes the
unreduced delta with the previous history and input snapshot. Witness
discovery visits 812,644 posting entries before projection and 4,323,646 after
it. Construction took 0.99 seconds and replay 0.78 seconds during regression
testing, with peak RSS of 52,002,816 and 54,788,096 bytes. These timings and
payload sizes give no bounded-workspace implementation of the reduction.

**Next experiment.** Stream the 27,184 compatible pairs into a branch-aware
subsumption index. Charge retained rows, witness indexes, branch tags, work
and verification scratch. Handle a shorter witness arriving after a longer
row. Reproduce the two checked snapshots, then consume the compact
six-variable relation at the next original pivot. Retain both the 360-order
canonical obstruction and the stored compact relation as controls.

```sh
python3 -m unittest solver.test_cnf_four_branch_projection solver.test_cnf_branch_subsumption
python3 -m experiments.measure_cnf_four_branch_projection /tmp/new-four-branch
python3 -m experiments.audit_cnf_branch_subsumption /tmp/new-branch-subsumption
```

[Panel replay](../experiments/results/cnf-four-branch-projection/replay.json) ·
[Fixed-set verification](../experiments/results/cnf-four-branch-projection/verify.json) ·
[Snapshot costs](../experiments/results/cnf-branch-subsumption/measure.json) ·
[Cold snapshot verification](../experiments/results/cnf-branch-subsumption/replay.json) ·
[Resume checkpoint](../experiments/results/cnf-branch-subsumption/checkpoint.json).

## Bounded sixth projection and the seventh pivot

The e009 frontier has 30 live variables across its four branches. Assign two
signed bits to each variable in order of increasing clause frequency, breaking
ties by variable name. A clause and its four membership bits then fit in one
64-bit word. This encoding accepts sparse original names. A frontier with
more than 30 live variables needs a different encoding. The existing
classification can keep such a frontier unresolved.

During construction, stage each neutral row or non-tautological resolvent in
a block of 64 words indexed by clause width. Drain narrower widths first.
Index each retained clause by its first three signed bits, or by all its bits
if shorter. A query follows every matching anchor path and tests the full
signed subset at each posting. If a retained witness is contained in the
query, remove precisely its branch memberships. Merge the remaining bits
with previously retained occurrences of the same clause. Every possible
strict witness is shorter, so an arrival late in the resolution stream still
participates before any wider clause is finalized. The empty clause is a
root posting. Resolution within a branch existentially quantifies its pivot,
and subsumption preserves its boundary relation for every assignment.

The verifier reads one submitted snapshot at a time. It checks that no
submitted clause has a strict submitted subclause in a common branch. It
streams the parent candidates, marks exact support for every claimed bit,
and requires a submitted signed subset in every omitted branch. These tests
give both implications and branchwise minimality. Cold replay starts with
the raw source and the previously checked five-variable prefix. It shares
the packed pair generator with construction. A separate comparison matches
every membership against the earlier two snapshots verified using four
ordinary CNFs.

| Through original pivot 8 | Construction | Cold replay |
| --- | ---: | ---: |
| Compatible pairs at pivot 8 | 27,184 | 27,184 |
| Cumulative work units | 1,342,757 | 1,407,448 |
| Peak logical storage units | 186,313 | 189,220 |
| Retained history, including both snapshots | 137,263 | 137,263 |

The storage ledger charges the inherited 76,739 units, the live literal input
while it is needed, full literal payload for each retained snapshot, branch
groups, width blocks including their unused slots, trie nodes and edges,
posting slots, and the verifier's support map. It reserves 512 words for the
bounded alphabet, sorting and scalar frames. The work ledger carries 176,442
units for the prefix, the original literal-based resolution charge, and
counts suffix scans, posting and node visits, block initialization and
snapshot I/O. These are abstract record and word costs. Prefix reconstruction,
file hashing and the offline controls are outside the suffix bound. Measured
whole-process peaks were 45.5 MB for construction and 46.0 MB for cold replay.
The two streamable snapshots occupy 52,496 bytes. The measured sixth-stage
construction and checking times were 0.130 s and 0.136 s respectively.

**Remaining interaction.** The next original pivot, 10, has 154,407
compatible pairs against the 65,536 limit. Only pivot 14 among the next eight
positions passes that gate, with 28,588 pairs. A separate attempt from the
sixth snapshot at 14 stops when the next allocation would require 200,003
storage units. An offline audit counts what a stronger planner could skip.

| Pair class | Pivot 10 | Pivot 14 |
| --- | ---: | ---: |
| Tautological after removing the pivot | 68,900 | 12,374 |
| Fully covered by existing neutral clauses | 63,650 | 10,518 |
| Covered in some shared branches | 1,702 | 461 |
| Uncovered in every shared branch | 20,155 | 5,235 |
| **Pairs with any outstanding membership** | **21,857** | **5,696** |

For left tail A, right tail B and neutral witness D, the exact test is
D ⊆ A ∪ B if and only if D ∖ A ⊆ B. Intersecting right-parent postings
for the literals of D ∖ A counts a whole block at once. The audit unions
coverage separately in each of the four worlds, then counts distinct pairs.
It inspects 1,114,724 left-parent/neutral-row combinations at pivot 10.
Unrestricted packed projection and an independent four-CNF calculation agreed
on every membership of both seventh relations. Pivot 10 leaves 8,184 minimal
rows. Storing a third full literal snapshot would take the history to 219,373
units, so pruning pairs alone cannot bring this representation under budget.
Instead, inherit the previous neutral rows and record each changed row with
its new mask, using zero for deletion. Replaying all 5,126 replacements gives
the identical projection with 191,670 retained units. At pivot 14 the full
history costs 192,924 units and 1,939 replacements give 157,921. Both edit
counts and their recomposition were computed offline. The next experiment
must bound discovery of the exclusion blocks and construction and checking
of the replacement stream. E009 remains unresolved and the portfolio still
decides 128 of 171 whole inputs.

The regression checks cover all 512 normalized CNFs over two variables
in each world, every remaining truth assignment, a late shorter witness,
sparse names, duplicate and tautological input rows, corrupted snapshots
and rejected branches. An additional e009 frontier check permuted sparse
variable names and row order with seed 173, flipped the even variables,
reversed the literals and reversed the branch bits. The constructor reproduced
both transported snapshots under the same limits. To reproduce the checkpoint, run
`python3 -m experiments.measure_cnf_packed_branch_projection /tmp/new-packed-branch`
and `python3 -m unittest solver.test_cnf_packed_branch_projection`.

[Acquisition](../experiments/results/cnf-packed-branch-projection/measure.json) ·
[Cold replay](../experiments/results/cnf-packed-branch-projection/replay.json) ·
[Downstream controls](../experiments/results/cnf-packed-branch-projection/controls.json) ·
[Resume checkpoint](../experiments/results/cnf-packed-branch-projection/checkpoint.json).

## Whole groups of parent pairs at the seventh pivot

The seventh projection can inherit the neutral clauses and refer to the two
pivot-parent tails by their IDs. For each positive parent tail A and selector
world, a bitmap identifies the negative tails B for which the clause A ∪ B
is still required. Parent IDs are assigned in sorted order. A world with no
membership in A needs no bitmap. The certificate stores these bitmaps and
a header identifying the pivot, witness width and format. Its parent
snapshot supplies the tails and neutral clauses.

For a neutral clause D of width at most three, consider each split of D into
S and its complement T. Whenever S ⊆ A and T ⊆ B, D implies the resolvent
A ∪ B in every branch where D occurs. Conversely, if D ⊆ A ∪ B, the split
S = D ∩ A satisfies both tests. Discovery unions the postings for T by S
and world. It then excludes matching groups in one operation per bitmap
word. Separate signed-literal postings remove pairs whose tails contain
opposite literals. Longer neutral clauses remain in the inherited CNF.

The checker independently computes D ∖ A for each actual left parent and
short witness. It checks every surviving right ID and branch bit against
the file. Thus all omitted memberships have either a signed conflict or a
neutral witness in that branch. Alongside the inherited neutral clauses, the
survivors give ordinary existential projection for every boundary assignment.
To recover the eliminated pivot for a satisfying boundary, set it true if
any positive tail is false, and false otherwise. The resolvents ensure this
choice also satisfies all negative parents. The four selector worlds use
their previously checked recomposition.

### Acquisition and use on e009

At pivot 10, signed conflicts remove 68,900 of 154,407 compatible pairs.
The 21 neutral witnesses of width at most two leave 79,788 pairs. Adding the
137 width-three witnesses removes a further 22,605. The resulting **57,183**
pairs fit the 65,536 gate. The earlier ordinary planner charged every
compatible pair. This representation charges the distinct pairs still
represented and the word operations that exclude groups before expansion.

| E009, including checked sixth prefix | Construction | Cold verification |
| --- | ---: | ---: |
| Work through pivot 10 | 1,729,409 | 1,898,659 |
| Work after reading both restrictions at variable 11 | 1,806,254 | 1,975,504 |
| Peak logical storage | 189,220 | 189,220 |
| Resident units with the seventh relation | 146,639 | 146,639 |

Both processes rechecked the two sixth-stage snapshots from the raw source
and its historical prefix. The logical work ledger covers the inherited
charge, parent scans, sorting, witness splits, posting construction, bitmap
word visits and file transfer. Storage includes the history, parent IDs,
lookup tables, active and temporary bitmaps, and a fixed frame allowance.
The limits are 2,000,000 work units and 200,000 storage units. File hashing,
historical prefix reconstruction and independent offline controls have
separate time and process-memory measurements. The 7,632 bitmap words and
six-byte header occupy 61,062 bytes. Construction and persistence of the
new relation took 0.014 s together. Cold verification of that relation
took 0.029 s. Including prefix replay and both restrictions, the two
processes took about 0.30 s each with peak RSS of about 46 MB.

Ordinary expansion of the bitmap relation gives 53,609 distinct rows.
Branchwise minimization agrees on all 8,184 rows with unrestricted
four-CNF resolution. Under variable 11, the false and true cofactors have
43,865 and 47,566 distinct surviving parent pairs. Both inherit the same
34,248 pairs that omit variable 11. A cofactor drops satisfied rows and
deletes the falsified literal from the remaining rows when they are read.
The resulting minimal banks agree with ordinary conditioning in all four
worlds, with 5,060 and 5,358 rows respectively. Direct resolution of 11
from the explicit minimal seventh bank would consider 435,542 compatible
pairs. The bounded experiment reads both cofactors. Bounded recomposition
into a compact, reusable eighth relation is still open. Producing the
5,126 previously measured minimal mask replacements within budget also
remains open.

### Transfer to the fixed panel

The same filter and checker attempted the next original pivot at every one
of the 29 recorded four-branch stops. Each attempt includes its historical
acquisition charge and a live input copy. A one-word parent stores at most
30 variables plus its four-bit mask. Two words allow up to 62 variables.
The implementation charges the wider parent keys and operations separately
from the right-parent bitmap limbs.

| Outcome on 29 cuts | One-word parents | Up to two words |
| --- | ---: | ---: |
| One further pivot, cold-verified | 2 | 9 |
| Alphabet limit | 14 | 0 |
| Storage limit | 11 | 11 |
| Surviving-pair limit | 2 | 7 |
| Work limit | 0 | 2 |

The seven additional prefixes are e004, e006, e028, renamed-e009,
renamed-e011, renamed-e029 and edit-e009. Both arms also extend e021 and
the fresh 36-variable random 3-CNF. The dedicated e009 seventh result uses
its previously minimized sixth snapshot. The fixed panel uses each cut
as recorded. All nine successful pair counts were independently reproduced
from ordinary signed clauses. The broader portfolio still decides **128
of 171** whole inputs, with 43 unresolved.

Two fresh runs produced 12 byte-identical certificates, one for the target,
two for the one-word panel control and nine for the two-word panel. The
small-instance checks enumerate all 512 normalized two-variable CNFs in
each selector world and compare existential truth and both cofactors.
Other tests cover conflicts and partial coverage in high-order bits,
right-parent IDs on both sides of a 64-bit boundary, changed source
memberships, corrupt or truncated files, and budget exhaustion.

All eleven storage stops occur while reserving the literal input alongside
the inherited history. If a source-checked reader could produce packed
parents directly, the history, encoded input and fixed frame alone would
fit at seven of the eleven cuts. The remaining four exceed the cap even
at that stage. The next breadth experiment is to stream those seven inputs
and charge actual scratch, pair filtering and cold replay. The conditional
size estimate gives the number worth trying.

[Construction](../experiments/results/cnf-parent-blocks/target.json) ·
[Independent cold check](../experiments/results/cnf-parent-blocks/target-replay.json) ·
[Ordinary projection and cofactor controls](../experiments/results/cnf-parent-blocks/controls.json) ·
[Panel controls and input sizes](../experiments/results/cnf-parent-blocks/panel-controls.json) ·
[Resume checkpoint](../experiments/results/cnf-parent-blocks/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_parent_blocks` and
`python3 -m experiments.measure_cnf_parent_blocks /tmp/new-parent-blocks`.

## Streaming the history and suppressing shorter parent implications

The input at each recorded cut consists of a source-checked root and a
sequence of additive resolution deltas in four selector worlds. A row
survives precisely when it mentions none of the pivots eliminated so far.
Resolution removes both signs of its pivot and can never reintroduce an
earlier pivot. For a surviving row the bitwise union of its root and delta
memberships therefore recovers its exact worlds. Each run has unique
clause keys. The reader indexes surviving records from all but the largest
run, scans that run once, and releases a matching entry as soon as its union
is emitted. It then emits the remaining entries. This identity applies to
the checked additive format. A replacement or deletion of a neutral
membership would require different replay semantics.

In any one world, let a pivot clause be contained in another clause with
the same pivot sign. The smaller clause implies the larger. The new
constructor finds witnesses by deleting one nonpivot literal from each
parent and querying the original four-bit membership map. It removes just
the memberships for which a witness exists. If that witness is itself
suppressed, strict decrease in clause length reaches a retained witness
in the same world. All neutral clauses pass through. The checker traverses
in the other direction, adding each possible literal to the shorter
parent and marking the worlds it covers. The surviving parents and
neutrals have the same satisfying assignments as the incoming CNF in
each world. Ordinary resolution of the pivot, short-neutral exclusions
and the existing four-world recomposition thus preserve every assignment
on the remaining variables.

### Measured transfer

All arms start from the same original order and recorded prefix charge.
Each completion below includes an independent cold check of the written
certificate. The two reader controls run only on the eleven former
storage stops. The last two arms run on all 29 cuts. This panel guided the
choice of filter and includes renamings and edits of shared sources. The
counts measure extensions of these particular residuals.

| Method | Former storage stops extended (of 11) | All cuts extended (of 29) |
| --- | ---: | ---: |
| Earlier two-word input and cached intersections | 0 | 9 |
| Build a packed dictionary directly from history | 1 | — |
| Read history directly into the earlier constructor | 2 | — |
| Read history and write bitmaps as they are produced | 3 | 12 |
| Also suppress one-literal parent implications | 4 | **18** |

The writer charges the entire certificate as retained space and recomputes
right-parent posting intersections for each neutral-witness split. For
example, on e029, the direct reader with cached intersections requests
200,029 units. Incremental writing and recomputing those intersections
keep construction at 192,270 and cold checking at 149,789 for the same
45,362 pairs. Parent suppression then leaves 33,984 pairs.

The final method preserves all nine earlier extensions and adds e009,
e010, e022, e029, renamed-e021, renamed-e022, renamed-e030, edit-e029 and
edit-renamed-e029. These prefixes originally stopped four times on
storage, three on pairs and twice on work. Across the 18 completed cuts,
parent suppression reduces the sum of surviving pairs from 724,401 to
479,486. The e009 result here uses the fixed panel prefix. The separate
seventh-pivot experiment above uses its minimized sixth relation.

| Final method | Construction | Cold replay |
| --- | ---: | ---: |
| Inputs attempted in the process | 29 | 18 |
| Maximum cumulative work on a completion | 1,851,784 | 1,802,337 |
| Maximum logical storage on a completion | 179,722 | 166,148 |
| Total elapsed time (s) | 1.50 | 1.46 |
| Peak process RSS (decimal MB) | 61.9 | 61.8 |

The 18 certificates occupy 830,716 bytes in total. Two fresh runs
reproduced all 30 distinct files across the four arms byte for byte.
An independent raw-source replay validated all 29 input histories in
2.21 s with 70.8 MB peak RSS. Only the source, prefix and proof digest
plus counts survive in that validation record. Each timed arm reads the
original artifacts, checks their identity and rebuilds the specialized
root. Its suffix ledger carries forward the old storage and work and
charges new history scans, indexes, temporary bitmaps and retained
output. Historical source validation, decompression and hashing have
wall-clock and process-memory costs outside that logical suffix ledger.
Comparing the complete input maps, reduced memberships and pair counts to
ordinary literal-tuple controls, including the diagnostics below, took
9.03 s with 72.3 MB peak RSS. The small-instance test also checks all 512
subsets of a nine-clause template in each selector world against direct
truth evaluation on every boundary assignment.

### Remaining interaction

Six cuts still exhaust storage and five exceed 65,536 surviving pairs.
The table counts pairs after width-three neutral exclusions. The final two
columns are offline diagnostics. Their indexes and discovery costs have
yet to fit the acquisition and replay limits.

| Cut | First stop | One literal shorter | Up to two shorter | Any shorter parent |
| --- | --- | ---: | ---: | ---: |
| e005 | Storage | 200,094 | 120,912 | 79,823 |
| e007 | Pairs | 86,127 | 63,917 | 51,392 |
| e008 | Storage | 107,188 | 70,659 | 26,833 |
| e011 | Pairs | 115,875 | 71,486 | 36,864 |
| e027 | Storage | 559,018 | 231,048 | 81,880 |
| e030 | Storage | 107,653 | 70,848 | 26,120 |
| Fresh 48-variable random 3-CNF | Pairs | 105,114 | 60,836 | 28,852 |
| renamed-e006 | Pairs | 65,794 | 29,743 | 14,598 |
| renamed-e007 | Storage | 10,229 | 8,983 | 4,069 |
| renamed-e008 | Pairs | 84,281 | 44,467 | 24,337 |
| edit-e007 | Storage | 187,250 | 93,829 | 28,375 |

Allowing a second literal deletion puts four of the five pair stops
under the gate. Renamed-e007 already has few enough pairs and needs
less workspace. Full same-sign minimization still leaves e005 and e027
over the gate, which motivates a different exclusion or decomposition
on those two cuts. The whole-input portfolio remains at 128 decisions
on 171 inputs. Finishing the residuals, reconstructing models or
refutations, and bounding unrestricted discovery remain open.

[Protocol and source bindings](../experiments/results/cnf-streamed-parent-history/protocol.json) ·
[Construction](../experiments/results/cnf-streamed-parent-history/short-parent.json) ·
[Cold verification](../experiments/results/cnf-streamed-parent-history/short-parent-replay.json) ·
[Ordinary controls](../experiments/results/cnf-streamed-parent-history/controls.json) ·
[Resume checkpoint](../experiments/results/cnf-streamed-parent-history/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_streamed_parent_history`
and `python3 -m experiments.measure_cnf_streamed_parent_history /tmp/new-parent-history`.

## Same-sign parent containment at the fixed cuts

In one selector world, two clauses with the same pivot sign have the same
containment order as their tails. A strictly shorter contained tail
certifies that the longer clause is redundant in that world. The two-deletion
constructor indexes all original parents in the preceding two width buckets.
An original parent can witness a deletion even if it also has a witness.
The unrestricted constructor visits tails in increasing width and indexes
each surviving membership under a literal of its tail. A query examines
the postings for its own literals and tests actual containment. Every
nonempty witness has an indexed literal in the query. A pivot unit has
an empty tail and covers all longer parents of its sign in its worlds.
Strict descent terminates at a retained parent in each covered world. Thus
discarding covered memberships preserves the CNF under every assignment.

Cold verification uses a different index. It groups original parents by
sign and width, gives each an ordinal, and builds a bitmap of ordinals
for each literal. For a shorter witness it intersects the postings for all
its tail literals with the ordinal interval of admissible larger widths.
Exactly those larger parents contain the witness. The checker unions the
covered ordinals separately in each of its active worlds. The remaining
memberships, unchanged neutral clauses and the independently verified
opposing-parent bitmaps give the original existential projection. Source
normalization and the previously certified four-world recomposition are
inherited from the recorded cut.

### What extended under the original limits

| Method on the same 29 cuts | Persisted | Cold-verified | Gains / losses against one deletion |
| --- | ---: | ---: | ---: |
| One deletion, previous checkpoint | 18 | 18 | — |
| Up to two deletions | 20 | 20 | 4 / 2 |
| Any shorter same-sign parent | 25 | 24 | 8 / 2 |
| Choose by inherited work | 26 | **26** | 8 / 0 |

Two deletions recover e007, the fresh random 48-variable 3-CNF, renamed-e006
and renamed-e008 with 63,917, 60,836, 29,743 and 44,467 surviving pairs.
Allowing greater width differences also recovers e008, e011, e030 and
edit-e007 with 26,833, 36,864, 26,120 and 28,375 pairs. These eight
additions cover all five earlier pair stops and three of the six earlier
storage stops. The unrestricted constructor writes e022, but its independent
checker exhausts work. On renamed-e021 even construction exhausts work.

The final policy reads the inherited work counter before attempting the
pivot. At or above half the total work limit it uses the established
one-deletion constructor and checker. Below half it uses unrestricted
same-sign containment. The rule selects one deletion on e022 and
renamed-e021 and unrestricted containment on the other 27. The choice
costs one integer comparison and requires no failed trial or case label.
The choice of threshold was informed by this fixed panel, which contains
related renamings and edits. Its transfer to fresh residuals is open.

| Chosen policy | Construction | Cold replay |
| --- | ---: | ---: |
| Cuts attempted | 29 | 26 |
| Peak cumulative work on a completion | 1,851,785 | 1,834,275 |
| Peak logical storage on a completion | 189,605 | 182,380 |
| Wall time (s) | 1.64 | 1.68 |
| Peak process RSS (decimal MB) | 61.9 | 66.1 |

The 26 certificates occupy 530,140 bytes and represent 432,736 surviving
pairs across their distinct cuts. The historical work and storage charges
carry forward. Width buckets, indexes, postings, bitmap scratch, retained
file words and transfer are charged to the suffix. Raw-source validation,
hashing and historical reconstruction are separately accounted preprocessing.
An independent control reconstructed all 29 cuts from their source CNFs,
checked both parent maps in each world with literal-set methods and
checked pair totals. This control, including relaxed-limit diagnostics,
took 10.41 s with 72.1 MB peak RSS. Two fresh runs reproduced all 47 distinct
certificate files across the three policies. Small exhaustive tests check
truth on every boundary assignment, and additional fixtures cover suppressed
intermediate witnesses, sparse high variable IDs, multiple bitmap words,
changed membership masks, truncated files and budget stops.

### The last three cuts on this panel

* **Renamed-e007.** A full ordinary subsumption control leaves 4,069 pairs.
  Streaming the history alone peaks at 201,898 units. With the storage
  limit relaxed, the finished layout and wire cost 196,727 units including
  history. Construction peaks at 204,185 units and takes 1,422,615 work.
  Replay peaks at 203,736 and takes 1,846,288 work. Reducing merge and
  parent scratch would directly address the measured failure.
* **E005.** Even after full same-sign containment, width-three neutral
  witnesses leave 79,823 pairs. Using all 576 neutral clauses up to width
  four leaves 57,450. The offline audit visits 142,848 combinations of a
  left parent and a neutral witness. Discovery and cold verification with
  the new witness width still need bounded implementations.
* **E027.** The corresponding count falls from 81,880 to 49,420 using 286
  neutral clauses up to width four and 230,802 offline visits. The current
  parent layout needs 16,380 bitmap words regardless of how many of those
  bits are zero. History, frame and wire alone cost 200,459 units before
  including the layout or scratch. Reducing the pair count alone cannot
  make this representation fit the 200,000-unit limit.

These extensions advance one original pivot at each cut. The full portfolio
continues to decide 91 SAT and 37 UNSAT inputs, leaving 43 unresolved.
The fixed-panel certificates supply neither a bound on unrestricted SAT
nor a complete decision for the remaining residuals.

[Protocol and source bindings](../experiments/results/cnf-parent-containment/protocol.json) ·
[Budgeted construction](../experiments/results/cnf-parent-containment/budgeted.json) ·
[Cold replay](../experiments/results/cnf-parent-containment/budgeted-replay.json) ·
[Ordinary controls and relaxed costs](../experiments/results/cnf-parent-containment/controls.json) ·
[Resume checkpoint](../experiments/results/cnf-parent-containment/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_parent_containment` and
`python3 -m experiments.measure_cnf_parent_containment /tmp/new-parent-containment`.

## Joining only pivot parents

The checked additive format gives a stronger property than union of clause
masks. In a selector world, each delta adds exactly the resolvents missing
from the inherited neutral clauses. A row that survives to the current cut
mentions no eliminated pivot and has remained neutral since it first
appeared. A later delta therefore cannot add it again in the same world.
Different occurrences of that row carry disjoint masks. Across this panel
there were 13 more neutral records than distinct neutral clauses. A small
resolution fixture also exercises a parent and a long neutral that acquire
new memberships in a later delta.

The reader merges occurrences only for pivot parents, which require unique
IDs across worlds. It streams the short neutral witnesses and leaves every
neutral clause, including the long ones, accessible from the source-bound
history. As it reads neutrals it counts records by four-bit membership and
by the presence, sign or absence of the next variable. Disjointness makes
these counts additive in each world. After the scan, eight integers give
the surviving neutral memberships under both restrictions. Generic clause
expansion still reads all inherited neutrals from the original history.

The constructor compiles exclusions for one selector world at a time.
For each short witness, the same left-trigger and right-posting splits
identify exactly the covered pairs in that world. The constructor writes
each result to its canonical slot in the existing file format and releases
the exclusion table before proceeding to the next world. A per-left-parent
union charges each represented pair once across all worlds. Storage
includes the entire wire payload during construction. The independent
checker computes the literals missing from each left parent, checks every
bitmap, and binds the relation to its full neutral history. Every boundary
assignment thus has the same existential extension as under ordinary
resolution in its selector world.

### Measured extension and reuse

| Construction on the same 29 cuts | Constructed and cold-verified | Previously verified files reused |
| --- | ---: | ---: |
| Previous parent-containment policy | 26 | — |
| Selective reader with the previous bitmap writer | 26 | 26 |
| Selective reader with one world compiled at a time | **27** | 26 |

Renamed-e007 eliminates variable 20,907. The reader alone peaks at 196,426
units, down from 201,898. With the previous all-world writer the first
refused allocation would bring storage to 200,003. The one-world writer
and cold checker complete the step with 4,069 surviving parent pairs.
The file contains a six-byte header and 812 bitmap words. An unrestricted
run of the previous constructor produces the same 6,502 bytes.

| Renamed-e007, cumulative | Work units | Peak storage units |
| --- | ---: | ---: |
| Construction | 1,288,788 | 199,469 |
| Cold verification | 1,679,125 | 199,609 |
| Cold verification and both restriction counts | 1,686,423 | 199,609 |

The false and true restrictions at variable 21,354 retain 3,567 and 3,820
distinct parent pairs. Their intersection contains 3,318 pairs. These
counts precede deduplication of the resulting clauses. Independently
expanding all four CNFs gives 10,225, 10,467, 12,491 and 11,889 distinct
clauses. Both restricted clause sets also agree in each world.

All 27 cold replays complete both following restriction counts under the
same limits. The maximum cumulative work after those counts is 1,763,356.
Independent literal-set calculations agree on the pair and neutral counts
for each branch and each restriction. Across the 27 cuts there are
436,805 represented pairs and 536,642 certificate bytes. The checkpoint
references 530,140 already verified bytes by digest and stores the single
new file. Each writer still constructs and hashes its candidate bytes.
Two fresh runs matched all certificate digests and logical
measurements.

The one-world construction process took 1.92 s on all 29 cuts with
61.8 MB peak RSS. Cold replay and the following counts took 1.77 s on
the 27 completed cuts with 62.4 MB peak RSS. The independent controls
took 6.95 s with 84.0 MB peak RSS. Each suffix inherits the former
history and work charges. Historical validation, root reconstruction,
hashing and independent unrestricted controls have costs outside the
logical suffix ledger. The cases are the fixed research panel and include
related clause edits and renamings.

### Remaining interaction and storage

E005 exhausts work during parent containment, and e027 exhausts storage
while collecting parents. Width-four neutral witnesses would leave
57,450 and 49,420 pairs respectively after full same-sign minimization.
An offline count in canonical parent order compares two ways to omit zero
bitmap words. Both reserve one occupancy bit per 64-bit payload word and
round the occupancy map up to a whole word per active left-parent world.
The second encodes the XOR against the preceding active world for that
left parent, starting with zero. The decoder restores successive worlds
by applying the same XOR operation.

| Width-four offline layout | e005 | e027 |
| --- | ---: | ---: |
| Dense bitmap words | 13,560 | 16,380 |
| Nonzero words | 9,001 | 10,532 |
| Nonzero words after XOR | 9,398 | 8,728 |
| Occupancy words in either encoding | 678 | 2,340 |
| History, fixed frame, header and nonzero-word encoding | 151,471 | 196,951 |
| History, fixed frame, header and XOR encoding | 151,868 | 195,147 |

The better encoding differs between the cases. On e027 the smaller wire
estimate clears the dense layout's minimum storage barrier and leaves
4,853 units for everything else. Finding and checking the reduced parents,
width-four exclusions and encoded records within budget remains open.
Both residual formulas still require further elimination or another
decision procedure. The whole-input portfolio remains at 128 of 171.

[Construction](../experiments/results/cnf-parent-history-projection/worlds.json) ·
[Cold verification and restriction counts](../experiments/results/cnf-parent-history-projection/worlds-replay.json) ·
[Ordinary signed-clause controls](../experiments/results/cnf-parent-history-projection/controls.json) ·
[Resume checkpoint](../experiments/results/cnf-parent-history-projection/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_parent_history_projection`
and `python3 -m experiments.measure_cnf_parent_history_projection /tmp/new-parent-history-projection`.

## Reusing neutral clauses on the original input

E005 and e027 both admit models of their original CNFs. These models close
the two whole-input questions that motivated the search for cheaper
parent-pair projections. On the 29 frozen cuts, the experiment and its
comparison procedures add **ten SAT decisions and five UNSAT decisions**.
Together with the 128 earlier decisions this gives **143 of 171**. The
original-pivot projection experiment still has 27 certificates on 29 cuts.

### Why a later clause applies to an earlier input

Fix a selector world. The checked elimination history represents the
existential projection of its original cofactor. Any model of the source
in this world restricts to a model of that projection. A surviving clause
therefore holds in every such source model, including models assigning
variables that have already been eliminated. Its membership mask specifies
exactly which selector worlds authorize this inference.

The reader scans the historical root and additions, discards rows mentioning
an eliminated variable, and joins the memberships of neutral clauses of width
at most four. It excludes both signs of the pending pivot. For each signed
literal in each such clause of length $k$, its score receives the number of
active worlds times $2^{4-k}$. The method ranks variables by the product of
their positive and negative scores, breaking ties by identifier. The four
highest-ranked variables and two original selectors give 64 disjoint cells
on every panel input. One 64-bit word per literal carries its assignments
across all cells. Unit propagation yields conflicts and forced values. The
cold checker independently computes each clause's unit implications from
prefix and suffix intersections. An ordinary signed-literal implementation
also checks all cells against the fully reconstructed historical cofactors.

For each surviving cell, the constructor applies the proved literals to the
original CNF and tries up to three further binary choices per path, running
unit propagation at each node. It visits cells with the most assigned
boundary variables first. A complete model is checked against **every raw
source clause**. A refuted cell stores a binary decision tree. At replay,
each leaf must yield a contradiction by unit propagation on the source under
the cell facts and path choices. A partial tree with a depth-exhausted leaf
cannot certify a refutation.

These rules give exact recomposition. Every source model belongs to one
cell and satisfies all its forced literals. A conflict removes that cell.
A split covers both values of its variable. The disjunction of surviving
source restrictions, including their cell assignments, has the original
model set. One checked model suffices for SAT. Closing every cell suffices
for UNSAT. Open cells stay in the checkpoint.

### Coverage and cost on the fixed panel

| Search on 29 previous misses | SAT | UNSAT | Open or budget stop | Cells tried |
| --- | ---: | ---: | ---: | ---: |
| Historical cut with neutral propagation | 7 | 1 | 21 | 641 |
| Same cut with no propagation table | 7 | 1 | 21 | 1,581 |
| Six variables ranked on source clauses, then depth three | 7 | 4 | 18 | 1,647 |
| Unconditioned source, depth three | 0 | 0 | 29 | 29 |
| Unconditioned source, depth nine | 8 | 0 | 21 | 29 |

The first two searches decide the same eight cases. Neutral propagation
closes **1,083 of 1,856** cells before source search. Together with visiting
the most constrained cells first, it reduces cumulative discovery work
summed over the panel from 30,298,958 to 26,221,233 logical units. The
source-only searches together decide 14 distinct cases. The additional
historical-cut decision is the refutation of renamed-e029. The 15 decisions
are the union of independently checked routes. Choosing the cheapest
successful route on an unseen input remains open.

| Historical cut | Neutral clauses | Cells refuted by neutrals | Source cells tried with / without table | Discovery work with / without table | Cold table and model work |
| --- | ---: | ---: | ---: | ---: | ---: |
| e005 | 576 | 51 of 64 | 7 / 59 | 734,276 / 1,012,480 | 760,669 |
| e027 | 286 | 42 of 64 | 5 / 7 | 1,119,556 / 1,136,629 | 1,115,821 |

The historical route peaks at 148,610 and 187,794 logical storage units
on these two discoveries. Fresh source-ranked cuts also find both models,
at 169,041 and 214,168 work units respectively. An offline count on the
neutral-surviving cells removes strict same-sign supersets after applying
the proved literals. Summing the products of the remaining side sizes gives
32,196 on e005 and 144,080 on e027. These are cell-local upper bounds before
tautology and neutral exclusions. They measure remaining interaction in the pending projection.

The historical run on all 29 cuts took 1.34 s and 61.8 MB peak process RSS.
It persisted 89,599 bytes of certificates. Cold replay of all five routes'
saved evidence in one new process took 0.98 s and 62.1 MB. The independent
historical reconstruction, literal checks and parent census took 3.76 s and
75.0 MB. The 56 certificate files across the five routes total 131,160 bytes. A
second run in fresh processes reproduced every certificate byte, logical
count, open-cell ID and decision.
The history-based ledgers include each cut's former discovery work and stored
history. The fixed limits remain two million work units and 200,000 storage
units per case and route. This procedure generates no resolution-parent
pairs. Reading and validating the historical checkpoint, JSON I/O, hashing
and the unrestricted audit have separate costs. Python memory and timings
are process measurements. The raw-source bitset search accepts up to 64
variables. The historical reader retains its existing 62-live-variable limit.

### Which cells remain

The cold checker verified the neutral tables on all 29 inputs and selective
source refutations on 20 inputs. Those partial certificates close **359**
additional cells and identify 199 remaining cells across the 20. Several of
these inputs are independently decided by another route. Among still-open
inputs, edit-e029 has **one** remaining cell, number 33. Its neutral table
excludes 47 cells and source-tree replay closes 16 more. Renamed-e009 has
**two**, numbers 35 and 44, after 56 neutral exclusions and six source
refutations. E022 reaches the discovery work limit with all 64 cells
initially surviving. A work or depth stop supplies no verdict for that cell.

Fourteen of the 28 open portfolio inputs lie outside this historical panel.
The sampled cuts include related edits and renamings. Width four and depth
three were explored on e005 and e027 before the panel run. Wider kernels,
more decisions, preprocessing and producing complete UNSAT trees can all
be expensive. The finite results establish no uniform bound for arbitrary CNF.

[Protocol](../experiments/results/cnf-neutral-cut/protocol.json) ·
[Discovery](../experiments/results/cnf-neutral-cut/neutral.json) ·
[Cold replay and remaining cell IDs](../experiments/results/cnf-neutral-cut/replay.json) ·
[Independent controls and portfolio decisions](../experiments/results/cnf-neutral-cut/controls.json) ·
[Checkpoint](../experiments/results/cnf-neutral-cut/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_neutral_cut` and
`python3 -m experiments.measure_cnf_neutral_cut /tmp/new-neutral-cut`.

## Resuming verified cells and factoring the remaining clauses

The preceding experiment left 28 whole inputs open. Fourteen have saved
historical cuts. A new experiment decides **15 of the 28**, bringing the
portfolio to **107 SAT, 51 UNSAT and 13 open**. Both priority inputs,
edit-e029 and renamed-e009, have complete source refutations.

### How a continuation obtains a verdict

A continuation uses the signed original clauses, a source-bound cut, its
verified neutral implications and the previously stored trees. It removes
archived lanes from the search queue. For each remaining lane it substitutes
the known values, propagates units and sets literals that occur in only one
polarity to that satisfying value. It partitions the resulting clauses by
shared variables. A component with at most 64 variables can use the existing
one-word solver for up to nine binary choices per path. A wider or
depth-limited component stays open. A conflict in any independent component
still suffices to refute the cell.

Every residual component has disjoint variables from the others. Their models
can therefore be joined and extended with the assigned values. Pure-literal
elimination preserves existence of a model and supplies one such extension.
All original clauses and cell assumptions are checked on the resulting full
assignment. For a refutation the certificate stores only a binary split tree
from the conflicting component. At any leaf, a pure assignment deleted whole
satisfied clauses. Each surviving clause shortened only under assumptions or
unit consequences. Those units, and hence the leaf conflict, can be derived
on the original clauses under the same cell and path. The independent checker
actually derives every conflict there. To certify the entire input as UNSAT it
rebuilds the neutral implications, joins the archived and new trees by distinct
cell IDs, and verifies coverage of every live cell. Completed trees from a
budget stop can seed a later continuation.

### Acquisition, reuse and cold replay

| Procedure | Inputs | SAT | UNSAT | Open or stop | Cells tried | Discovery work including any inherited work |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Resume missing cells, simplify and split | 14 | 1 | 8 | 5 | 101 | 18,679,987 |
| Rescan all neutral-surviving cells, simplify and split | 14 | 1 | 8 | 5 | 285 | 21,725,945 |
| Resume missing cells on the raw source | 14 | 1 | 8 | 5 | 83 | 18,531,218 |
| Fresh source-ranked cut, simplify and split | 28 | 6 | 9 | 13 | 968 | 28,572,827 |
| Same fresh cut and depth on the raw source | 28 | 1 | 9 | 18 | 698 | 12,354,690 |
| Fresh source with simplification and no cut | 28 | 1 | 0 | 27 | 28 | 11,920,993 |

The three historical procedures reach the same nine decisions. The first two
carry 15,575,919 work units from earlier discovery across the 14 inputs.
Skipping archived proofs reduces new search work from 6,150,026 to 3,104,068
units and emits 96 new trees. Resuming the raw search emits 78. None of the
completed cells in the historical component run split into multiple groups.
E022 had one work unit left and could not start the continuation.

| Input | Missing cells | New work with reuse | Cumulative discovery | Full cold replay work | New certificate bytes | Fresh cut work, compiled / raw |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| edit-e029 | 33 | 46,782 | 640,439 | 383,953 | 520 | 749,818 / 424,405 |
| renamed-e009 | 35, 44 | 85,236 | 350,446 | 224,672 | 829 | 540,011 / 293,031 |

On both these inputs, a fresh raw search costs less than acquiring the
historical cut and then continuing it. Once the cut exists, its remaining
discovery cost is lower. The new certificate sizes are increments and depend
on the stored parent. Peak cumulative discovery storage is 65,298 and 33,128
logical units respectively. The corresponding cold peaks are 65,242 and
32,389.

Fresh source rankings use up to six variables occurring in clauses of width
four or less. The fresh component search recovers all 15 additions. The ten decisions it
shares with the matched fresh raw control include all nine refutations.
Of the five additional models, e012, e014, e031 and e032 each have 90 source
variables. The remaining model satisfies the unlabelled 72-literal wide
clause. That case also succeeds without a cut. The raw solver stops on all
14 inputs wider than its one-word representation. Compiling per component
moves the size restriction to the remaining interaction in each cell.

The discovery and cold ledgers each use the established limits of 2,000,000
work units and 200,000 logical storage units per case and procedure. The
continuation retains the inherited high-water mark and charges both a serialized
and a parsed parent receipt alongside the stored history. Pair generation is
zero for the new search. Process timings include input loading, hashing and
JSON I/O. Historical validation and diagnostic instrumentation also have real
costs. The 14-case continuation took 0.33 s at 61.5 MB peak RSS, and the
28-case fresh component cut took 1.92 s at 44.7 MB. Together the six procedures
persisted 75 certificates totaling 179,787 bytes. Cold replay took 1.79 s at
63.5 MB and the independent signed-clause and symmetry audit took 1.69 s at
101.5 MB. A second execution reproduced every certificate byte, logical
count, set of open cells and verified orbit. Process caches and timings
depend on the host.

### What remains on e015 and e013

Both inputs contain 30 disjoint positive triples. Sorting the identifiers
within each triple proposes three columns. Applying a common permutation of
these columns defines a candidate variable bijection. The audit checks it
against the complete multiset of signed original clauses and requires it to
preserve the boundary and the set of pending assignments. All six candidates
pass on both inputs. Under such a bijection every satisfying assignment maps
to a satisfying assignment of the image cell and the inverse recovers it.
A refutation can likewise be transported by renaming split literals and
checking the resulting tree under the image assumptions.

| Source | Verified cell refutations on its fresh cut | Equivalent open cells (zero-based IDs) | Largest component | Residual clauses per cell |
| --- | ---: | --- | ---: | ---: |
| e015 | 61 of 64 | 9, 18, 36 | 75 | 213 |
| e013 | 55 of 64 | 9, 18, 36 | 72 | 212 |
| e013 | same cut | 10, 12, 17, 20, 33, 34 | 66 | 193 |

The twelve open assignments therefore have three representative restrictions.
Their satisfiability remains unresolved. These symmetries were investigated
after observing the open cuts. E013 and e015 are the next candidates for
representative search with bounded further conditioning or a wider component
representation. The six remaining fresh-cut cells on renamed-e021 reach
the depth cap with all components within one word.
The other ten open inputs are e017, e019, e020, e021, e022, e023, e024, e035,
e036 and renamed-e022. The fixed corpus contains related renamings and edits.
Uniform selection costs, wide components and unrestricted search remain open.

[Protocol](../experiments/results/cnf-cell-continuation/protocol.json) ·
[Continued cuts](../experiments/results/cnf-cell-continuation/resume.json) ·
[Fresh cuts and residual components](../experiments/results/cnf-cell-continuation/fresh-cut.json) ·
[Cold replay](../experiments/results/cnf-cell-continuation/replay.json) ·
[Coverage and verified variable permutations](../experiments/results/cnf-cell-continuation/controls.json) ·
[Checkpoint](../experiments/results/cnf-cell-continuation/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_cell_continuation` and
`python3 -m experiments.measure_cnf_cell_continuation /tmp/new-cell-continuation`.
