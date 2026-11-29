# Actual storage at a blocked separator

A clause message can fit even when its reservation exceeds the remaining
storage allowance. The reservation counts every opposing pair and the lengths
of both tails. Resolution can discard a tautology, merge repeated literals or
produce a clause already present. The relevant question for the retained proof
is how many distinct clause and literal units survive.

The experiment starts with the existing lazy mixed selector on unlabelled CNF.
It tries bounded resolution only at a bucket where both representations would
stop and the conversion, pair and cumulative work limits still admit clauses.
It reserves the full work bound before the attempt, including attempts that
overflow. The table assignment limits and cumulative 200,000-unit clause
storage limit also apply. Source normalization, ordering, conversion and the
old proof checker enter the measured pipeline.

The projector first tests the two ways this bucket can produce an empty clause:
a neutral empty clause, or two complementary pivot units. Either gives the
checker's canonical one-unit refutation. Otherwise the output set grows
monotonically. The projector visits the neutral clauses and opposing pairs,
skips tautologies, and charges each distinct clause once at one unit plus its
literal count. Before inserting a new clause it compares the total with the
remaining allowance. The first excess proves that the canonical message cannot
fit. The failed attempt contributes work and zero persistent clauses. On
success, every required clause appears in canonical order. The original mixed
checker independently reconstructs the entire projection from the source. A
checked false message proves UNSAT. A complete nonrefuting plan reconstructs
a model. A nonrefuting prefix leaves the source undecided.

This limit covers persistent clause and literal units. Inputs, tuple conversions,
pair scratch space, Python set overhead, sorting, serialization and checking
also consume memory. Logical storage counters and peak process RSS measure
different costs. Arbitrary CNFs can still require large orders, interactions
or exact projections.

## Nine previous storage stops

Seven of the nine exposed external targets produce a longer checked prefix. The ten
additional messages lead to six pair and cumulative work stops and one further
storage overflow, on e029. All nine remain unresolved by this decomposition.
The independent diagnostic materialized the complete canonical message even on
the two rejected inputs and obtained the following first-bucket sizes.

| Input | Conservative reservation | Exact units | Available units | Messages gained |
| --- | ---: | ---: | ---: | ---: |
| e006 | 130,189 | 88,035 | 96,510 | 1 |
| e007 | 587,808 | 276,693 | 182,013 | 0 |
| e008 | 215,463 | 135,222 | 186,092 | 2 |
| e009 | 806,175 | 155,244 | 153,120 | 0 |
| e011 | 185,789 | 96,493 | 144,457 | 1 |
| e021 | 405,265 | 65,495 | 178,040 | 1 |
| e022 | 1,292,718 | 97,273 | 174,208 | 1 |
| e029 | 215,463 | 135,222 | 186,092 | 2 |
| e030 | 215,339 | 135,741 | 186,743 | 2 |

For e022, 56,072 opposing pairs produced 6,282 distinct clauses. The next
pivot requires 2,073,258 pairs against the 65,536 cap. Conversely the bounded
attempt rejected e007 after 30,888 of 47,232 pairs, and e009 after 51,168 of
51,614. The original 158 cases generated eleven probes including one constructed
control. They visited 266,587 pairs, skipped 101,596 tautologies and encountered
68,996 duplicate clauses. The cumulative work debits include every failed probe.

## Coverage and cost

The baseline and extended route each decide 128/167 inputs (91 SAT, 37 UNSAT).
The panel consists of 158 exposed inputs and nine dependent signed renamings,
one per target. Five renamings gain checked messages. Every baseline decision
and preceding message matches. The recent choice-plus-mixed comparison still
covers 88/110 with 22 external cases unresolved. This experiment changes the
amount of verified structure in the unknown prefixes.

| Across the 167 inputs | Prior lazy selector | Actual storage at a stop |
| --- | ---: | ---: |
| Mean discovery, including internal verification (s) | 16.016 | 18.813 |
| Extra verification (s) | 6.186 | 7.851 |
| Encoding, gzip, hash and persistence (s) | 0.856 | 1.281 |
| Sum of gzip payload sizes (bytes) | 864,788 | 1,407,093 |
| Peak worker RSS (bytes) | 55,214,080 | 53,526,528 |

These are two trials in opposite orders. Existing identical certificate files
are reused after encoding and hashing. The payload totals count each input.
Fresh-process replay of the 167 extended results took 8.940 seconds including
loading, with 52,527,104 bytes peak RSS. Extra checking and persistence costs
rise with the larger prefixes. An initial replay comparison exposed integer
model keys in memory versus string keys on disk. The final harness compares
their JSON representations, and both timed trials and replay were rerun.

Exhaustive testing covered every subset of the nine normalized two-variable
clauses (including the empty clause). Each of the 512 inputs ran under five
storage budgets with tables disabled. Of 2,560 formula–budget comparisons, 334
yielded additional truth-checked decisions. The 400 accepted and 445 overflowing
attempts are counts across repeated budget settings. Separate boundary tests
compare bounded output with the full canonical projection at and around its
actual size.

## A shorter equivalent message for e009

The e009 message needs 155,244 units with 153,120 available. A post hoc audit
found **246 clauses** each containing a strict subclause that survives all
deletions. Removing them saves **2,127 units**, leaving **153,117**, three units
below the limit. Each witness is checked by direct signed-literal inclusion
against the canonical projection. Any assignment satisfying the retained
subclause already satisfies its superset, so the simultaneous deletions preserve
the exact separator relation.

The first scan stopped once the message fit, after 345,120 subset lookups.
Completing the same search against retained subclauses of length at most three
took 2,980,627 lookups and found **1,585 deletions saving 19,942 units**.
The equivalent output uses **135,302 units**, leaving **17,818** available before
accounting for witnesses. Both audits built the entire oversized projection
offline. Their index pairs refer to the canonical full output and take space. The current checker requires
the full canonical message, so this diagnostic establishes a fitting equivalent
relation only. The next experiment is to construct and verify it within charged
working space and verification costs, then resume the source decomposition.
The eight full-panel ordering stops and the six subsequent pair/work failures
also remain open.

Validation passed all 2,812 solver tests in 302.098 seconds. The preservation
check verified 88,357 artifact entries across 262 prior manifests, three
publication snapshots, all 96 prior proof blocks and 1,416 current source
hashes. The manuscript built in two passes without warnings.

## Reproduction

From the repository root, run the following with a new output directory.

```sh
python3 -m unittest solver.test_cnf_storage_separator
python3 -m experiments.measure_cnf_storage_separator /tmp/oracle-storage-run
python3 -m experiments.audit_cnf_storage_subsumption /tmp/oracle-storage-subclauses
```

The driver binds the predecessor checkpoint, its manifest, the input panel,
the target list and the three experimental sources. It keeps old certificates
by hash and stores new payloads once. Two trials run in opposite arm orders.
A fresh process loads and verifies every resulting prefix or complete proof.
A separate diagnostic computes the full output at the nine designated first
stops, even where that output exceeds the solver's storage cap. That extra
audit and earlier acquisition are outside the timed solver.

The subclause audit reads the preserved storage run. Its continuation checkpoint is
`experiments/results/cnf-storage-subsumption/checkpoint.json`. The measured
constructor checkpoint is `experiments/results/cnf-storage-separator/checkpoint.json`.
