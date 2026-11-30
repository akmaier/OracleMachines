# Reusing a checked prefix across elimination orders

On e009, the smallest canonical final message across all 24 orders of the same
four pivots occupies **289,371 units**. Each unit is one clause header or one
literal. The single message already exceeds the 200,000-unit capacity, even
if every preceding message is free. This is an exact minimum for a specified
prefix, set of pivots and clause representation.

## What can be reused

The input is a raw CNF and a previously checked separator certificate. We take
the canonical prefix preceding any streamed suffix, then rewind its last two
messages (or all messages if it is shorter). A retry whose retained prefix
consists of clauses can reuse those messages and change the remaining order.
The original certificate stays available as an alternative. The construction
skips a retained table because its column order depends on the separator order.

An active factor carries a CNF and its structural scope. Initially each
normalized source clause carries the variables it mentions. Eliminating a pivot
consumes exactly the factors whose scopes contain it. Their conjunction is
projected by resolving all opposing parents and retaining neutral clauses.
Duplicate and tautological resolvents disappear. Opposite units or a neutral
empty clause give the canonical contradiction. The new scope is the union of
the consumed scopes minus the pivot, including variables that disappear from
the payload. Keeping that scope preserves the filled graph even for a constant
message. Every other factor passes through intact.

This gives the ownership rule by induction. A source clause enters the bucket
of its earliest variable. A projected factor enters the first later bucket
whose pivot is in its scope. The conjunction of the remaining factors describes
exactly the assignments extendible through the eliminated variables. When two
orders start with the same pivots, the retained clause rows and their scope
sets agree even if a message will subsequently have a different parent. The
existing checker rebuilds the entire order, source buckets, separators and
child edges, and independently checks each projected relation. A contradiction
certifies UNSAT. A complete feasible plan reconstructs and checks a raw model.
A feasible partial prefix yields unknown.

## Comparing two retries

Both retries start from the same retained prefix and use canonical clause
messages. The fixed arm follows the original order. The local arm considers
the next eight remaining variables. Each factor caches positive and negative
occurrence counts and sums of tail lengths per literal. Adding the counts
across the candidate's bucket gives a conservative work estimate because
rows shared between factors may occur twice. We prefer a candidate whose
estimated opposing pairs and cumulative work fit. Within either group we pick
the lowest work estimate, breaking ties by the original order. After selection
the constructor deduplicates the actual bucket and charges its exact work
bound. An oversize projection ends that retry.

The per-retry limits are 65,536 opposing pairs per bucket, 2,000,000 cumulative
projection work units, 200,000 retained clause units and 2,000,000 candidate
scope tests. The shared prefix debits work and storage. Failed projections
debit work too. Input parsing, source and factor indexes, scratch space,
verification and seed acquisition have additional costs. Whole-process RSS
captures implementation memory. The logical storage limit covers message
payloads. The prior streamed extension had a different workspace accounting
rule. The paired control here isolates ordering using the same projector.

We retried **all 43 unresolved inputs** of the existing 171-input panel,
including its prior signed renamings and edits. Eight lack a complete order
and six contain a table in the retained prefix. Of the 29 eligible inputs,
**21** have a deeper local prefix, **8** tie and none becomes shallower. In
every one of the 21 deeper cases, the local arm leaves at least one variable
that the fixed arm eliminated. Seventeen of 29 end with fewer active clause
units, including eleven of the 21 deeper cases. Active units sum payloads
across remaining factors and can include the same clause in two factors.
Cumulative retained storage also includes messages already consumed.

| Measure over the 43 unresolved inputs | Fixed order | Eight candidates |
| --- | ---: | ---: |
| Pair or cumulative work stops | 23 | 14 |
| Actual storage stops | 6 | 15 |
| Candidate scope tests | 7,160 | 75,976 |
| Clause units indexed, including shared-prefix reconstruction | 3,078,277 | 2,920,826 |
| Seed file loading, mean seconds | 0.173 | 0.175 |
| Discovery including seed and new-prefix checks, mean seconds | 7.971 | 8.010 |
| Suffix persistence, mean seconds | 0.758 | 0.727 |
| Additional compressed payload bytes | 1,116,700 | 1,184,848 |
| Cold read and check of additional prefixes, seconds | 2.896 | 3.108 |
| Maximum worker RSS, bytes | 65,077,248 | 64,946,176 |

Two runs in opposite arm order produced identical certificates and
diagnostics. The artifact stores the new order, cut and suffix, and binds the
earlier panel and source certificates by hash. Cold replay with the order
selector and constructors disabled rechecked the 171 incumbent outcomes and
58 additional prefixes in 14.151 seconds, at 72,630,272 bytes peak RSS.
For the eight order failures the frozen record supplies no proof and replay
returns unknown. The
combined outcomes are **91 SAT, 37 UNSAT and 43 unknown**. Tests compare both
routes with raw truth tables on 1,024 two-variable or edited sparse formulas.
These were development inputs and existing panel controls. Timing is
conditional on having acquired the seed.

All 2,820 solver tests passed. Verification reproduced all 1,424 source
fingerprints, 96 manuscript proof-block hashes, and 88,476 artifact entries
across 268 manifests in the retained lineage, including this run. All three
existing publication snapshots matched their manifests.

## The same four pivots on e009

Both retries retain 15 messages costing 4,112 clause units. The fixed retry
eliminates 1 and 3, then stops at 4, leaving 33 variables and 30,133 active
units. The eight-candidate retry eliminates 5, 12, 14 and 3, then stops at 1,
leaving 31 variables and 24,233 active units. The earlier streamed certificate
had eliminated 1, 3 and 4 after the same shared prefix. All three certificates
can be replayed.

To hold the target fixed, we enumerated every permutation of **1, 3, 4 and
5**, immediately following the shared prefix. The bounded search shares
successful subpaths and checks their messages against the source. It attempted
59 distinct edges and charged 8,190,641 work units across the search, beyond
the shared-prefix debit. This is the cost of exploring alternative orders,
each with its own budget. Five orders exceeded storage at the third pivot.
The other 19 exceeded the pair allowance at the fourth pivot, twelve of them
also exceeding cumulative work. Separate per-order replay using source-owned
buckets and fully materialized projections reproduced all 59 stopping or
acceptance records and all 24 outcomes.

A follow-up removed the pair, work and payload caps to measure the cost of
finishing the block. The fourth output was the largest in every order. The
unique order **5, 1, 4, 3** minimizes both the largest message and cumulative
storage. Its four outputs occupy **3,074, 22,329, 48,834 and 289,371** units.
Together with the shared prefix they need **367,720 units**. The final output
alone contains 23,787 clauses. Acquisition visited 3,259,930 opposing pairs
across the 24 per-order runs in 5.46 seconds. Fresh-process replay rebuilt
the factors and reproduced all **96** message sizes, scopes, pair counts, work
bounds and payload digests in 5.73 seconds. Peak RSS was 47,841,280 and
49,872,896 bytes, respectively. The uncapped timings were taken during
regression testing and serve as cost records only.

The minimum applies to canonical resolution retaining all distinct
non-tautological clauses after these fifteen pivots, with this set of four
eliminated immediately afterward. Short-witness subsumption already gave a
different size for pivot 4 in the older streamed route. The measured minimum
leaves room for a different exact representation and for earlier order changes.

## Next experiment and reproduction

Keep the four-pivot target fixed and condition on one member. Carry factors
independent of the condition once and project the other three variables under
each truth value. Recompose the two residual relations by disjunction. An
experiment needs to check both branches on the same boundary assignment,
charge their construction and sharing, and continue at least one downstream
bucket to measure the cost of consuming that representation. This hypothesis
makes no polynomial bound on arbitrary CNFs.

Run from the repository root with a new output directory for the paired
experiment. The follow-up uses the checked-in primary result as its parent.

```sh
python3 -m unittest solver.test_cnf_local_order
python3 -m experiments.measure_cnf_local_order /tmp/new-local-order
python3 -m experiments.audit_cnf_local_order_storage /tmp/new-local-order-storage
```

[Paired trials](../experiments/results/cnf-local-order/analysis.json) ·
[Bounded block audit](../experiments/results/cnf-local-order/block.json) ·
[Uncapped costs by order](../experiments/results/cnf-local-order-storage/measure.json) ·
[Resume checkpoint](../experiments/results/cnf-local-order-storage/checkpoint.json).
