# Reconciling archived proofs and solving representative cells

The combined portfolio now certifies **112 SAT and 59 UNSAT inputs on the
fixed 171-input corpus**. The preceding 158-decision checkpoint tracked a
particular set of procedures. Eleven of its 13 open inputs already had
valid evidence in the older 37-input external experiment. All eleven
archived clause lists agree with the corresponding current inputs. Rechecking
five assignments and six capacity cores closes these records. Two other
inputs, renamed-e021 and renamed-e022, accept signed transports of the
capacity proofs for e021 and e022. These are new entries in the combined
coverage record. The underlying eleven external decisions predate this run.

### Signed rectangles give a reusable decision rule

Normalize duplicate literals, duplicate clauses and tautologies. Use all
clauses of width at least three as candidate demands. Require equal width
and disjoint variable sets covering the entire raw alphabet. Each demand
literal specifies a signed choice. Every other normalized clause must be
the negation of a pair of choices. Make each such pair an edge. Check that
every connected resource group is a complete clique and meets every demand
in exactly one literal. The implementation verifies neighborhood equality
for every member of each proposed clique. A missing edge, a cross-group
edge or an unclassified clause can invalidate this layout. A recognition
failure passes the source to the next procedure.

For a recognized matrix with $d$ demands and $r$ resources, every
satisfying assignment uses at least one choice in each demand and at most
one in each resource. If $d>r$, any $r+1$ demands and their columns form
a refuting capacity core. If $d\le r$, select a different column for each
row, set the corresponding signed literals true and set the remaining
choices false. This constructs a model, including the correct polarity of
each original variable. The criterion is exact on this class. Arity at
least three makes demand selection unambiguous in this recognizer.

A signed row-and-column correspondence between two recognized matrices of
the same dimensions maps the complete normalized clause set bijectively.
Ordering the recovered rows and columns supplies one such correspondence.
The search can reuse a proof by renaming its signed literals. For proof
authority the existing capacity checker still requires every demand and
every pairwise exclusion on the current source. A returned SAT model must
satisfy every raw clause. A source digest or a dimension match only
proposes evidence.

### What was reused and what was independently discovered

The catalog contains 23 complete models and six capacity cores from the
older choice-witness experiment. Five distinct matrix dimensions supply
templates. Eight other archive entries fall outside these two payload
types. Compilation reparses the archived inputs and checks each proof.
The index keys exact ordered clause lists by digest. New costs include
index construction, query lookup, classification on a miss, transporting
literals and verifying the proposed evidence. Prior acquisition costs are
recorded in the [external experiment](capacity-core-certificates.md).
Corpus names are used to reconcile the historical records and tabulate results.
The query procedures take clauses.

| Procedure | Inputs | SAT | UNSAT | Open | Discovery work |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact lookup, then signed template transfer | 171 | 23 | 8 | 140 | 1,348,028 |
| Fresh rectangular rule on earlier misses | 13 | 0 | 8 | 5 | 483,481 |
| Fresh depth-16 source search on earlier misses | 13 | 5 | 1 | 7 | 17,011,479 |
| Fresh rectangular rule, then depth-16 search under one budget | 171 | 106 | 56 | 9 | 46,590,383 |

The catalog's 31 decisions comprise 29 exact hits and two transfers. Eighteen
overlap the preceding portfolio. On the two signed transfers, direct
rectangle construction uses 14,833 and 22,415 work units compared with
16,968 and 25,675 for lookup and transport. Recognizing the full rectangle
already provides the information needed to build a small core.

The fixed source-only procedure first attempts rectangle recognition. On a
miss it removes satisfied clauses, propagates units, and satisfies pure
literals. It branches on a literal from a shortest remaining positive
clause when one exists, otherwise from a shortest residual clause. Opposite
occurrence counts break ties. Both signs are explored when needed. A split
tree is accepted only when its leaves give raw-source unit conflicts.
Every complete model is checked on the original clauses. Each case receives
two million work units and 200,000 logical storage units shared across
recognition, search and internal checking. Depth and work limits can leave
a formula unresolved.

This policy independently decides all 13 previous misses. Of its 162
whole-input decisions, the rectangle rule supplies four models and ten
refutations. The nine work stops are the six inputs beginning with
`32-blocked-path`, `32-cycle`, `32-k4-tail`, `32-k5-tail`,
`32-ternary-edit` and `32-two-triangles`, together with
`boolean-fresh-72-positive-edit`, `boolean-fresh-72-window` and
`fresh-32-mixed-domains`. Earlier procedures supply their verdicts.
The 171 total is a union on an exposed corpus. Preprocessing, procedure
selection and potentially exponential search remain relevant to new inputs.

### All live cells on e013 and e015

On e013 the older cut excluded 55 of 64 cells. On e015 it excluded 61 of
64. The new experiment reconstructed those exclusions, identified each
source-preserving column permutation and solved each remaining orbit
representative. **All twelve remaining cells are satisfiable.** E013 has
three same-column and six different-column assignments. E015 has three
same-column assignments. The independent cold process rebuilt the cut
cover, transported each representative assignment and checked every
original clause and every target cell assumption.

| Input and procedure | Searches | Search nodes | Discovery including the earlier cut | Cold verification work | Additional proof bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| e013, two orbit representatives | 2 | 20 | 439,709 | 160,960 | 6,145 |
| e013, individual cells | 9 | 92 | 722,770 | 41,250 | 26,606 |
| e015, one orbit representative | 1 | 14 | 315,147 | 132,178 | 3,222 |
| e015, individual cells | 3 | 32 | 308,715 | 23,192 | 9,068 |

Across both inputs, grouping saves 276,629 discovery units and 26,307
persisted bytes. It costs another 228,696 units per cold verification to
reconstruct the symmetry and validate its images. With one cold pass the
grouped route saves 47,933 units. With two such passes individual
certificates are cheaper on these measurements. E015 alone already costs
more to discover through symmetry. These figures compare characterizing
every live cell. For a whole-input SAT verdict, one verified model suffices.

Catalog compilation took 0.063 s and produced 90,665 bytes. The 171
lookups took 0.050 s with 44.7 MB peak process RSS. The source-only policy
took 3.84 s at 45.5 MB. Independent cold checking of all saved routes took
0.152 s at 45.4 MB. The six measured routes produced 211 certificates
totaling 369,633 bytes. The two historical continuations carry the earlier
cut acquisition work and high-water mark. Cold and discovery ledgers are
separate. Process times include their input and JSON I/O. Logical counts
measure charged record, literal and word operations, with hashing, archive
preparation and interpreter overhead also reflected in phase times.
The catalog compiler's logical counter covers recognition and proof checks.
It excludes the work originally spent finding its archived evidence. A second
run reproduced all 211 certificates byte for byte, the catalog, logical counts,
source-check results and all generated control outcomes. The full suite passed
2,871 tests. The preservation check verified all 280 research manifests, four
publication manifests and 96 historical manuscript proof blocks.

### The edit that still defeats the tested recognizers

Eighteen constructed controls use sparse, shuffled names, independent sign
flips and shuffled clauses. Nine complete rectangles have widths 3, 6 and
11 with one fewer, one more or two more demands than resources. Each has a
paired edit deleting one binary exclusion between two demands in the same
column. The decision after deletion has independent evidence. With one
excess demand, the two incident demands may take the same column while the
others take distinct remaining columns. With two excess demands, omitting
one incident demand leaves a full deficient submatrix. A previously feasible
diagonal also remains feasible after deleting a constraint.

All nine complete rectangles pass strict recognition. All nine edits fail
it. The fixed source-only policy decides **14 of 18** controls. The older
capacity and choice gates supply independently verified results on three
of the four misses under their own probe allowances. The remaining control
has **12 demands and 11 resources with one missing exclusion**. Its
constructive model validates on the current source. Recovering that
exception from unlabelled clauses and constructing the model within budget
is the next recognition task. The edited 13-by-11 UNSAT case prevents a
rule that treats any missing exclusion as sufficient for SAT. These
constructed controls test exact boundaries of the rule. Performance on
unrestricted input distributions requires separate evidence.

[Protocol](../experiments/results/cnf-signed-proof-transfer/protocol.json) ·
[Lookup and overlap records](../experiments/results/cnf-signed-proof-transfer/lookup.json) ·
[Fixed source-only results](../experiments/results/cnf-signed-proof-transfer/source-policy.json) ·
[Conditional searches](../experiments/results/cnf-signed-proof-transfer/representatives.json) ·
[Cold replay and portfolio](../experiments/results/cnf-signed-proof-transfer/replay.json) ·
[Generated controls](../experiments/results/cnf-signed-proof-transfer/controls.json) ·
[Checkpoint](../experiments/results/cnf-signed-proof-transfer/checkpoint.json).

Reproduce with `python3 -m unittest solver.test_cnf_signed_proof_transfer` and
`python3 -m experiments.measure_cnf_signed_proof_transfer /tmp/new-signed-proof-transfer`.
