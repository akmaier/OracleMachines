# Four-branch elimination and a compact sixth projection

On e009, two selectors let the solver eliminate the original five target
variables within the existing cap. Of the next eight pivots, variable 14 can
consume the resulting relation. The original sixth pivot, 8, exposes a
representation gap. All 360 orders using canonical four-branch clause updates
exceed cumulative storage. Removing clauses implied by shorter clauses within
the same branch gives an independently checked six-variable projection whose
entire retained history occupies **137,263 of 200,000 units**. The offline
constructor exceeds the budget before it obtains this compact result.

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
