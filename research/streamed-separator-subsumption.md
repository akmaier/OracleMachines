# Streaming the e009 separator

The previous audit showed that e009's full 155,244-unit clause message could
be shortened to 135,302 units after building it. At the blocked bucket for
pivot 4, all eleven short clauses used to justify those deletions are neutral
inputs. They survive elimination because they already omit the pivot. This
lets the solver discard redundant resolvents as it generates them.

## Construction and checking

The new experimental route extends an existing checked prefix after actual
clause storage overflows. It accepts clause inputs from the owned bucket and
its children. A table child stops this extension. Discovery keeps the original
failed attempt's work debit and pays again for any attempted projection. Each
bucket indexes references to the pivot-positive, pivot-negative and neutral
inputs. It selects the first at most 32 neutral clauses of width one to three,
in input traversal order. Selection uses the unlabelled source and prefix.

Let P be the full projected CNF, including neutral clauses and every
non-tautological opposing resolvent. The constructor keeps every short clause.
For a candidate of width greater than three it can skip insertion if a selected
neutral clause is a signed-literal subset. Each such witness remains in the
output. Consequently every model of the retained clauses satisfies every
omitted clause, and every model of P satisfies the retained subset. A neutral
empty clause or a pair of opposite units produces the canonical empty-clause
refutation.

Cold verification enumerates the projection from the checked source and
previous messages. It marks each submitted row it encounters, rejects an
unjustified row, and requires an included short witness for every missing
non-tautological candidate. This checks both directions of the relation. The
checker and constructor share the resolution candidate generator. Independent
truth-table tests evaluate the raw existential projection. Subsequent buckets
can use the checked clause relation directly. Reverse reconstruction checks a
full SAT model against the raw input, and an incomplete nonrefuting plan
returns unknown.

The same logical capacity charges earlier clause payloads, the developing
message at one unit per clause and literal, one additional reference or checking
mark per retained row, partition and witness references, and a width-based
scratch allowance. With m existing messages and maximum input width w, the
fixed workspace bound counts one reference per input occurrence and per input
group, 32 witness slots, 3(m+1) reference slots and 16(1+w) scratch units.
Candidates are visited in nested loops. The constructor transfers accepted
rows out of the set before sorting. The checker uses binary search on sorted
submitted rows and one mark per row. No deletion witness list is persisted.

These units describe the suffix's logical data structures for construction
and replay of the emitted certificates. Malformed payload validation and
decoding can incur additional work and scratch space. The raw source,
plan, existing table relations, base algorithm/checker, Python object and
allocator overhead, file decoding, and whole-process RSS have separate costs.
Each proposed witness test debits one plus its width, with a separate
2,000,000-unit ceiling per suffix construction and per verification. Discovery
retains the original 65,536-pair per-bucket and 2,000,000 cumulative clause-work
caps. Lookup, ordering, timing, and memory measures have different units.

## What fits on e009

Both construction and replay accept 12,139 distinct clauses at pivot 4. The
accounting sums to **198,135 of 200,000 logical units**:

| Charged item | Units |
| --- | ---: |
| Prior clause payload | 46,880 |
| Retained clause and literal units in this message | 135,302 |
| Sort references or checking marks | 12,139 |
| Input references, witness references and scratch | 3,814 |

The constructor visits all 51,614 opposing pairs, finds 37,092 tautologies and
omits 2,333 covered occurrences, including duplicates. It spends 598,456
witness lookup units. Replay needs 64,824 such units because it can first look
up the submitted row. No full set of 155,244 projected units is constructed in
the suffix. The old bounded attempt, the retry, and the earlier prefix have
consumed 1,746,508 clause-work units when this message is accepted.

The next pivot is 5. Its 93 positive and 864 negative parents produce 80,352
candidate pairs. The current policy stops there. A post hoc diagnostic builds
a mask of negative parent indices for each tail literal. For a positive tail,
the union of masks for complementary literals identifies exactly the tautological
partners. Direct signed-set intersection cross-checks all 80,352 bits. Of the
pairs, 49,538 are tautological and 30,814 survive. At the old tail-length rate,
charging only survivors would give 557,728 pair units, plus 124,367 neutral and
135,498 input units, or **817,593 before indexing costs**. The retry leaves
253,492 units. The index uses 62 masks of 864 bits and 801 mask unions.

Storage gives an independent obstruction. After current short-witness
subsumption, 10,415 distinct neutral clauses alone use 113,872 units. Even
granting them free sharing, the audit encountered 1,468 distinct, novel
non-tautological resolvents costing 17,826 units, above the remaining 17,818.
It stopped recording new clauses as soon as their cost crossed the limit.
This lower bound applies to the current pivot, retained history and short
witness rule. A different order, stronger reduction or different message
representation could change it.

**Next experiment.** Change the local elimination order before the 135,302-unit
message and recompute the affected ownership and separator scopes from the
source. Compare the checked prefix and total cost with the current order.
Pair filtering alone cannot address the demonstrated storage excess. For a
fixed-order alternative, measure stronger clause implication or a compact
representation of novel resolvents, including discovery and replay costs.


## Panel and validation

Two opposite-order trials compare the previous storage constructor with the
streamed extension on 171 inputs. The panel contains the prior 167 and four
deterministic signed renamings of its actual-storage failures. They are related
controls. Both routes give 91 SAT, 37 UNSAT and 43 unknown. The extension
advances e009 by one exact relation. Five other attempted extensions run out
of workspace, including a newly renamed e009. The other inputs keep the
baseline prefix. The old 88/110 structural union and its 22 unresolved external
cases still apply.

| Whole panel | Previous storage | Stream extension |
| --- | ---: | ---: |
| Mean discovery, including base discovery and its internal check (s) | 18.304 | 18.575 |
| Mean separate checking (s) | 7.694 | 7.849 |
| Mean prefix validation, encoding and persistence (s) | 0.317 | 0.344 |
| Total gzip payload bytes across inputs | 1,620,385 | 1,665,875 |
| Peak worker RSS (bytes) | 56,754,176 | 55,263,232 |

The incremental suffix occupies 45,490 gzip bytes. The benchmark reuses and
checks the saved prefix hash and persists the suffix separately. A fresh process
reads both bindings, disables construction and rechecks all 171 results in
8.160 seconds with 59,408,384 bytes peak RSS. Timing and RSS are observations
from these runs. Mask diagnostics and exhaustive audits are additional work.

Independent truth evaluation checks 1,024 buckets and 9,216 separator
assignments, including short and wide overlapping clauses and exact-capacity
boundaries. Focused tests also cover removal of required rows and witnesses,
unjustified extras, malformed rows, budget exhaustion, and SAT/UNSAT
recomposition. Each target certificate and its checker counters reproduce in
both trials and cold replay.

All 2,816 solver tests passed in 281.212 seconds. The streamed e009 output
matches every one of the 12,139 survivor clauses from the prior independent
offline reduction. The integrity check covered 88,405 artifact entries across
266 manifests, 1,420 scientific source fingerprints, all 96 prior proof blocks
and three publication snapshots. The manuscript built in two passes without
warnings.

The measured run is in `experiments/results/cnf-stream-subsumption`. Resume
from `experiments/results/cnf-stream-interaction/checkpoint.json`, which binds
the post hoc obstruction to the measured prefix and suffix. From the repository
root, these commands reproduce both stages in new directories.

```sh
python3 -m unittest solver.test_cnf_stream_subsumption
python3 -m experiments.measure_cnf_stream_subsumption /tmp/oracle-stream-run
python3 -m experiments.audit_cnf_stream_interaction /tmp/oracle-stream-run /tmp/oracle-stream-interaction
```
