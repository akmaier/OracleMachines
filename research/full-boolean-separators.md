# Full-Boolean separators: complete syntax, explicit width limits

This extends the exact separator method beyond the signed-choice grammar.
Every valid CNF has a uniform factor description: one Boolean domain per active
variable and one factor per normalized clause. Any complete variable order yields
an exact finite elimination decomposition. This is representation coverage, not
complete decision coverage under the experiment's resource caps or an efficient
algorithm for unrestricted SAT. The underlying elimination principle is standard.

## Clause coverage and exact recomposition

The graph connects every pair of variables sharing a clause. The checker rebuilds
elimination bags from that source graph and the supplied order; it does not trust
stored bags or a structural label. Each clause is assigned exactly once, to its
earliest-eliminated variable. Its full scope must be contained in that variable's
bag. Incoming-message scopes must also fit their receiving bags. Fill edges give
running intersection and preserve every shared-variable interaction.

For every assignment of a bag's separator, a message records whether either
Boolean value of the eliminated variable satisfies all owned clauses and incoming
messages. The checker tests present and absent tuples, not only retained rows.
Existential elimination preserves the active conjunction for every prefix. An
empty checked message proves UNSAT even before later buckets are processed.
A nonempty incomplete prefix is unknown. Complete nonempty messages reconstruct
a Boolean model in reverse order, and every original clause and raw variable is
checked. Empty clauses, the empty formula, duplicates and tautology-only variables
are handled explicitly; malformed encodings are rejected.

Unlike the earlier choice normalization, this preserves full Boolean projection
semantics. `(a OR b) AND a AND b` is a useful counterexample: it is satisfiable,
but forcing exactly one of a,b true loses every model. Arbitrary positive source
interactions therefore cannot inherit a single-representative restriction.

The same minimum-fill planner is reused, with the same 200,000 total reserved
bag assignments, 65,536 per bag and 1,000,000 ordering pair tests. Each bag has
2^(separator_size+1) assignments. Large bags can stop construction even for easy
formulas. Graph construction already expands a wide clause into quadratically
many pairs. Ordering, source preparation, verification, persistence and transient
memory have separate costs; these are not total lifetime bounds. Omitted tuples
must be verified too, so a small stored relation does not imply cheap checking.

## Frozen comparison and evidence

All 94 preceding inputs remain, labelled exposed, and sixteen fresh controls are
generated only after freezing the four scientific files and protocol. They use
12/24/48/72 variables: mixed-sign clauses in overlapping four-variable windows,
inconsistent parity rings mixed with window clauses, positive edits requiring
multiple true literals, and single wide clauses. Signed sparse renaming and
clause/literal shuffling are applied. No outcome is filtered. The old external
panel contains 25 originals plus twelve derived controls; these are not 37
independent fresh external observations.

The choice and Boolean routes each run in two new processes in opposite orders,
with identical inherited limits and no fallback. Four further process-cold replays
disable construction and ordering discovery. OS caches are not flushed. Discovery
includes the producer's internal check; extra checking, JSON/gzip/write time,
width, reserved assignments, retained rows, RSS and process startup are recorded
separately. Old acquisition/storage, panel generation and independent audits remain
additional. Comparing the union does not measure a combined dispatcher.

| Stratum | Choice SAT / UNSAT / unknown | Boolean SAT / UNSAT / unknown | Shared / Boolean-only / choice-only / neither |
|---|---:|---:|---:|
| Exposed external panel (37) | 5 / 0 / 32 | 5 / 1 / 31 | 0 / 6 / 5 / 26 |
| Nonclique path (1) | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 / 0 |
| Earlier controls (40) | 19 / 17 / 4 | 23 / 17 / 0 | 36 / 4 / 0 / 0 |
| Previous interface controls (16) | 12 / 0 / 4 | 16 / 0 / 0 | 12 / 4 / 0 / 0 |
| Fresh Boolean controls (16) | 4 / 0 / 12 | 9 / 4 / 3 | 1 / 12 / 3 / 0 |

Choice answers 58/110, Boolean answers 76/110; the observed union is 84/110.
There are 50 shared, 26 Boolean-only, eight choice-only and 26 jointly unresolved
cases. The last group is entirely in the exposed external panel. These are gaps
of this comparison, not evidence that previous portfolio certificates were lost.
The six Boolean-only external results are five SAT (e002, e003, e016, e018, e033)
and one UNSAT (e034). All five retained cyclic-choice sources remain choice-only.
All eight formerly unsupported ternary controls now have checked Boolean models.

Fresh controls yield nine Boolean SAT and four Boolean UNSAT results. The wide
clauses at 24/48/72 variables are the three choice-only controls; the twelve-variable
wide clause is shared. Thus the fresh union covers all sixteen designed inputs,
without implying efficient coverage of an arbitrary SAT distribution. No clause
or input was omitted because its outcome or cost was inconvenient.

The Boolean route has 34 unknowns: four total-state, 22 per-bag and eight ordering
stops. Every valid input has its clause syntax covered; no grammar-failure state
remains. This does not prove that a small enough order exists, that minimum fill
finds one, or that stored partial messages suffice for an answer. The five
choice-only cyclic cases illustrate the cost of replacing three-valued choice
domains with individual Boolean variables. The easy wide clauses demonstrate
that large primal width can arise from representation alone.

Mean costs over all 110 inputs in two opposite-order trials:

| Route | Discovery (s) | Extra checking (s) | Encoding + gzip + write (s) | Process wall (s) | Cold worker / process (s) | JSON / gzip bytes | Construction / replay peak RSS (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Choice | 1.60071 | 0.77507 | 0.07435 | 2.55625 | 0.80096 / 0.88157 | 754,898 / 113,005 | 46,776,320 / 44,924,928 |
| Boolean | 13.65116 | 5.84142 | 6.63869 | 26.24331 | 6.02679 / 6.11259 | 50,815,508 / 1,880,780 | 102,465,536 / 93,421,568 |

Equal assignment/order caps are not equal CPU budgets: preparation and predicates
differ. More coverage costs more here; no speedup or replacement claim follows.
Persistence includes null unknown markers and exact incomplete message prefixes.
They do not count as SAT/UNSAT answers. A posthoc census, with no policy changes,
separates the Boolean route's work by outcome:

| Outcome | Cases | Discovery (s) | Extra checking (s) | Gzip (s) | JSON / gzip bytes |
|---|---:|---:|---:|---:|---:|
| sat | 54 | 2.21617 | 1.02798 | 0.44172 | 4,224,160 / 160,144 |
| unsat | 22 | 0.16694 | 0.04977 | 0.01495 | 228,562 / 17,607 |
| unknown | 34 | 11.26805 | 4.76368 | 5.98604 | 46,362,786 / 1,703,029 |

Unknown prefixes dominate construction, checking, compression and storage. They
remain exact partial relations, but their future reuse value has not been measured.
Next-stage admission must preserve useful early empty-message refutations; simply
skipping every plan with an oversized later bag would discard such proofs.


## Remaining gaps and next experiment

The source grammar is no longer a barrier for the Boolean representation, but
ordering and table width remain substantial. A width failure can reflect an
inefficient representation of an easy clause or the limitations of a heuristic
order; it is not a SAT hardness certificate. Existing choice, capacity and witness
routes remain valid and can be much more compact. The bounded Boolean route must
not replace them indiscriminately.

Next: use the observed overlap and failures to test an input-driven choice of
representation or a mixed decomposition, with all recognition and dispatch costs
charged. Preserve full clause semantics at interfaces and audit wide-clause cases
before making broader efficiency claims. Reusing checked messages across edits,
controlling accumulated storage, broader distributions, preprocessing and efficient
unrestricted expansion remain open. A complete finite decomposition scheme does
not prove a polynomial bound on all resulting classes.

## Verification and reproduction

Sixteen focused tests cover higher-arity clauses, positive interactions requiring
multiple true choices, early refutations before oversized bags, all stop modes,
source additions/deletions, clause-scope coverage, disconnected inputs, sparse
signs, tautologies, malformed rows/orders and constructor-disabled replay.
Independent audits reproduce 4,008 small CNFs: every two-variable clause set,
three-variable sets of at most three clauses, 64 signed sparse mixtures, and
128 mixed-width formulas on four to six variables. They check 19,630 messages
against brute-force existential projection of their raw-clause subtrees,
26,410 message prefixes and 8,016 budget-limited outcomes, using two reversed
orders. Every complete small-input result agrees with Boolean truth.

All **2,755 full and 16 focused tests pass** (full suite: 292.582 seconds).
Existing unclosed-SQLite ResourceWarnings are retained. Every paired proof,
outcome, counter and fresh-panel generation reproduces; the choice baseline
exactly repeats its previous results and counters on all original 94 inputs.
Validation checks **258 prior manifests and 86,118 artifact entries**,
preserving all **1,396 previous scientific files**. Four frozen scientific files
bring the ledger to 1,400. All **95 previous proof blocks** and **3 publication
snapshots** remain intact; the manuscript adds one proposition/proof (96 total).


Resume `experiments/results/cnf-boolean-separator/checkpoint.json`, key
`boolean_separator`. From the repository root:

```sh
python3 -m unittest solver.test_cnf_boolean_separator
python3 -m unittest discover -s solver
python3 experiments/validate_cnf_boolean_separator.py semantic experiments/results/cnf-boolean-separator semantic-audit-reproduced.json
python3 experiments/validate_cnf_boolean_separator.py validate experiments/results/cnf-boolean-separator
```

Use a new output directory for a new freeze/panel/measurement run. Earlier inputs,
certificates, counterexamples and publication snapshots remain preserved.
