# Clause messages for exact Boolean separators

The full-Boolean separator route covers every valid CNF syntax, but explicit
relations consume most of its cost on unresolved inputs. This experiment changes
the message representation to CNF while keeping exactly the same source graph,
clause ownership, elimination order proposal and ordering budget. It reuses the
existential-resolution identity already studied in
[variable elimination](variable-elimination.md) inside the newer separator
plan. This is an implementation and representation comparison, not a new
tractability theorem or a replacement for the earlier routes.

## Exact local projection

At a variable x, conjoin its owned source clauses and all incoming messages.
Partition those clauses into neutral clauses N, positive clauses x OR P_i, and
negative clauses NOT x OR Q_j. The outgoing message consists of N and every
non-tautological P_i OR Q_j, with exact duplicates removed. An empty clause makes
the message false; an empty list of clauses makes it true. No arbitrary resolvent
may be omitted just because one model satisfies it.

For a fixed separator assignment satisfying this message, if every P_i holds,
choose x false. Otherwise some P_i fails, so all Q_j must hold by the pairwise
resolvents, and x true works. The reverse implication follows directly from the
source clauses. Thus the message equals the existential projection of the entire
bucket. The earlier source-bound bags account for every original clause and
incoming message scope; induction gives exact recomposition for any finite CNF.
Pure variables, positive interactions requiring several true literals, empty
clauses, tautologies and disconnected components retain their Boolean meanings.

The checker independently enumerates all opposing pairs and compares the whole
canonical output, including neutral clauses. It does not call the producer's
partition or projection routine. Missing or added clauses, changed sources,
foreign variables and noncanonical payloads are rejected. A checked empty clause
in any prefix proves UNSAT. A nonempty incomplete prefix remains unknown even
if further reasoning could refute it. Complete non-refuting messages reconstruct
a model in reverse order and check every raw clause and variable.

The old per-bag truth-table states are replaced by an explicit resolution work
allowance: 2,000,000 reserved input/output units, at most 65,536 opposing pairs in
a message, and at most 200,000 retained clause/literal units. A clause contributes
one unit plus its literal count. Before construction, reservation counts every
candidate resolvent, even ones later discarded as tautologies or duplicates.
This conservative bound can stop an otherwise compact result. The inherited
minimum-fill planner still has its 1,000,000 pair-test cap. These are different
units from the table route's assignment caps, not equal CPU budgets.

Preparation, graph construction, ordering, independent verification, copying,
serialization and cumulative storage remain explicit additional costs. Clause
messages can grow exponentially, just as truth tables can. True messages over a
wide separator can be tiny in CNF; other relations favor tables. No cross-edit
cache, mixed representation dispatcher, subsumption rule or production default
is introduced here. The earlier checked elimination and subsumption experiments
remain intact and are not rerun by this comparison.

## Frozen comparison

All 110 previous inputs remain exposed. Sixteen new signed sparse controls are
generated after freezing the four scientific files and protocol, without outcome
filtering. Sizes are 12, 24, 36 and 48 variables. Each size has paired wide clauses,
a unit-refuted wide pair, mixed-sign window clauses with a positive wide edit,
and unconditioned random 3-CNF with four clauses per variable. Clause and literal
orders are shuffled; algorithms receive no labels. These are designed controls,
not a representative external sample. The exposed external panel still consists
of 25 originals and twelve derived cases.

Two fresh construction processes per route run in opposite orders; four further
fresh replay processes disable discovery and message construction. OS caches are
not flushed. Discovery includes internal checking; extra checking, JSON/gzip/write,
process wall time and RSS are separate. Unknown markers and incomplete exact
messages count in storage, not decision coverage. Earlier acquisition/storage,
panel generation and independent audits cost extra. Observed unions do not
measure a combined dispatcher.

## Results and remaining gaps

| Stratum | Table SAT / UNSAT / unknown | Clause SAT / UNSAT / unknown | Shared / clause-only / table-only / neither |
|---|---:|---:|---:|
| Exposed external panel (37) | 5 / 1 / 31 | 0 / 0 / 37 | 0 / 0 / 6 / 31 |
| Nonclique path (1) | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 / 0 |
| Earlier controls (40) | 23 / 17 / 0 | 23 / 17 / 0 | 40 / 0 / 0 / 0 |
| Previous interface controls (16) | 16 / 0 / 0 | 16 / 0 / 0 | 16 / 0 / 0 / 0 |
| Previous Boolean controls (16) | 9 / 4 / 3 | 11 / 4 / 1 | 13 / 2 / 0 / 1 |
| Fresh clause controls (16) | 3 / 1 / 12 | 9 / 4 / 3 | 4 / 9 / 0 / 3 |

Tables answer **80/126**, clauses **85/126**, with **91/126 in their observed
union**: 74 shared, eleven clause-only, six table-only and 35 jointly unresolved.
The new route does not replace the old one. It supplies exact compact descriptions
for eleven cases that tables cannot complete, but loses all six externally sourced
table answers. Five of those are SAT (e002, e003, e016, e018, e033); e034 is UNSAT.
Their separators have maximum sizes 9–15, yet four stop at the opposing-pair cap
and two at the conservative message reservation. Smaller scope does not imply
that this unsimplified clause representation will be smaller.

Fresh designed controls improve **4/16 → 13/16** under the clause route. Nine new
answers are the wide-pair, wide-refutation and window-edit cases at 24, 36 and 48
variables. These include three UNSAT answers; this is not just a pure-literal SAT
shortcut. Successful clause plans reach separator size 47. The random 3-CNFs at
24, 36 and 48 variables remain unresolved by both routes. The twelve-variable
random case is shared. On the previous Boolean controls, the 24- and 48-variable
single wide clauses now close; the 72-variable single clause still hits the
inherited ordering limit, despite being trivially satisfiable.

All **41 clause-route unknowns** are accounted for: **18 pair-limit, 15
message-limit and eight ordering stops**. None rejects valid input syntax. The
six table-only cases preserve a concrete counterexample to replacing relations
with CNF messages everywhere. Conversely, the wide-clause cases refute using
primal width alone to reject a symbolic representation.

On the old 110-input panel, retaining the earlier choice route alongside both
Boolean representations still gives **84/110**, unchanged from the parent. The
two additional old Boolean answers were already handled by choices. The 26
jointly unresolved cases of the earlier choice/table comparison remain unresolved
here. Thus this checkpoint improves representation coverage and the fresh-control
comparison, but does not increase that historical portfolio union or claim new
external benchmark decisions. Choice results for this union are reused from the
verified parent; no new three-way dispatcher was timed.

Mean costs over the two opposite-order trials, all 126 inputs:

| Route | Discovery (s) | Extra checking (s) | Encoding + gzip + write (s) | Process wall (s) | Cold worker / process (s) | JSON / gzip bytes | Construction / replay peak RSS (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Table | 14.91948 | 6.35921 | 7.16612 | 28.54912 | 6.78467 / 6.88969 | 57,116,554 / 2,121,083 | 113,770,496 / 95,289,344 |
| Clause | 4.08163 | 1.14481 | 0.43420 | 5.77313 | 1.27133 / 1.37108 | 4,945,560 / 585,129 | 51,462,144 / 50,561,024 |

Different budgets and different answer sets limit these comparisons. A posthoc
slice of the **74 shared answers**, without changing policy, gives discovery
**0.68299 → 0.40970 s**, extra checking **0.25600 → 0.13044 s**, JSON
**2,697,205 → 479,526 bytes**, and gzip **115,723 → 67,615 bytes**. These sums
of recorded phases establish a local saving on the shared cases, not a universal
speedup or a deployment result. Unknown clause prefixes still dominate their
route: **3.28087/4.08163 s discovery** and **4,386,278/4,945,560 JSON bytes**.
The earlier table-prefix cost problem has shrunk on this panel, not disappeared.

**Next:** test mixed exact messages under a common charged policy. Use compact
clauses where their projected output stays small, and tables where a small
separator makes clause growth wasteful. Every conversion must retain the same
existential relation and pay for recognition, conversion, checking and storage.
The six table-only external cases and wide clause-only controls are mandatory
regressions. Also test conservative reservation versus actual redundant output;
existing retained-clause subsumption proofs may help, but their earlier failed
cost/coverage results must not be forgotten. Ordering failures, cross-edit reuse,
broader distributions, cumulative preprocessing and efficient unrestricted SAT
remain open. Raising every limit is not the next experiment.

## Verification

All **2,771 full and 16 focused tests pass** (full suite: 289.809 seconds).
Existing unclosed-SQLite ResourceWarnings remain in the successful log. Independent audits reproduce
**4,008 small CNFs, 19,630 raw-clause subtree projections, 26,410 message prefixes
and 8,016 capped outcomes**. Every complete small result agrees with exhaustive
Boolean truth. Cases include positive interactions, neutral clauses, tautological
resolvents, sparse signs, disconnected components, early refutations and malformed
or altered certificates. Four cold replays disable construction. Both arms use
identical checked elimination orders; all prior 110 table results, counters and
diagnostics exactly reproduce.

Validation preserves **259 prior manifests, 86,581 artifact entries, all 1,400
previous scientific sources, all 96 existing proof blocks and three publication
snapshots**. The source ledger grows to 1,404 with the four frozen files. The
manuscript records the new evidence and applies its existing elimination identity;
no additional theorem or Lean/Python refinement is claimed.


## Reproduction

Resume `experiments/results/cnf-clause-separator/checkpoint.json`, key
`clause_separator`. From the repository root:

```sh
python3 -m unittest solver.test_cnf_clause_separator
python3 -m unittest discover -s solver
python3 experiments/validate_cnf_clause_separator.py semantic experiments/results/cnf-clause-separator semantic-audit-reproduced.json
python3 experiments/validate_cnf_clause_separator.py validate experiments/results/cnf-clause-separator
```

Use a new output directory for a new freeze/panel/measurement run; never replace
an earlier protocol, input, certificate, counterexample or publication snapshot.
