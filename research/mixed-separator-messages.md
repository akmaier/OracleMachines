# Mixed exact clause and table separator messages

The preceding experiment found complementary failures: clause messages handled
wide, simple relations cheaply but lost six exposed external answers retained by
truth tables. This implementation lets one source-bound elimination plan compose
both representations. It measures that local combination against an actual
whole-source sequence of clause discovery followed by table discovery after an
unknown result. All earlier routes, certificates and counterexamples remain intact.

## Recognition, exact interfaces and recomposition

Every valid CNF still has the full-Boolean factor description. Normalization,
source graph, complete variable order, clause ownership and child scopes are
rebuilt by the checker. No clause is silently assigned to an unsupported grammar.
Each outgoing separator relation is stored as either a canonical CNF or a complete
ordered list of live Boolean tuples. The representation tag cannot authorize a
SAT or UNSAT answer by itself.

A table parent evaluates owned clauses and incoming CNFs directly, and looks up
incoming tables. It tests both values of its eliminated variable for every
separator assignment. This composes CNF and table children without first expanding
CNFs into a separate stored truth table. Predicate/literal work is counted.

A clause parent needs all incoming relations in CNF. For a nonconstant table,
each missing tuple yields the unique clause falsified by exactly that tuple.
Their conjunction is exactly the table relation. A full live table becomes true
(the empty CNF); an empty live table becomes false (one empty clause). The checker
first validates the incoming table, then independently reconstructs the conversion
and every opposing resolution pair. There is no assumption that a separator is
independent of its children or that one selected model describes its whole relation.

The local existential-projection identity therefore remains unchanged across
both interfaces. Complete messages reconstruct a model in reverse order and check
every original clause and raw variable. A checked false message proves UNSAT even
on a proper prefix. A nonfalse incomplete prefix remains unknown. Empty clauses,
tautologies, positive interactions requiring several true variables and disconnected
components retain their original semantics.

## Charged selection and limits

At each bucket, the fixed policy estimates the clause route's input/output bound
and the table route's bag assignments. If both are admitted, it chooses clauses
only when their estimated bound is smaller; otherwise it chooses tables. If only
one is admitted it uses that one, and if neither is admitted it records an unknown
prefix. These are cheap heuristic scores in different units, not a prediction of
equal CPU time. Labels and expected answers never enter selection.

The per-representation limits are inherited: 200,000 total table assignments,
65,536 per table bag; 2,000,000 clause input/output units, 65,536 opposing pairs
per clause message, and 200,000 retained clause/literal units. Ordering retains
the 1,000,000 pair-test cap. A new 200,000-unit conversion cap reserves
`2^separator_size + dead_tuples * (1 + separator_size)` before enumerating a
nonconstant table's blocking clauses. Copied live-table cells, source scans,
selection, CNF predicate work and verification are separately counted; they are
not covered by this conversion reservation. Even conversions considered for an
ultimately unchosen clause proposal consume discovery's conversion allowance.

Conversion is exponential in separator size, and clause or table growth remains
unbounded in general. Failure to admit a conversion disables that bucket's clause
proposal, not the exact table option. Constants can be folded without enumerating
all tuples. In particular, a unary nonconstant table can pass its exact unit clause
to a much wider clause region; refusing every such transition would unnecessarily
lose that compact decomposition.

If an entire table plan fits its two assignment caps, the mixed route always has
the table option available: each table message uses a subset of that plan's charges.
This conditional observation does not imply dominance over early-refuting table
prefixes or over all clause plans. Earlier representation choices can make later
conversions or table bags too costly. Discovery, verification and lifetime storage
remain separate obligations; no efficient unrestricted-SAT bound follows.

## Frozen comparison

All 126 parent inputs remain exposed. Sixteen mixtures are generated after freezing
the four scientific files and protocol. Each combines a freshly sampled 16-variable
random 3-CNF core (four clauses per variable) with a wide clause on 24, 32, 40 or 48
new variables. Shapes are disjoint, one binary bridge, four shared binary interfaces,
and a bridged core with an inconsistent parity cycle. Signed sparse renaming and
shuffled clause/literal orders are applied without filtering any outcome. These
are designed controls, not a representative external sample. The old external
panel still contains 25 originals and twelve derived cases.

The sequential baseline runs the clause method first and the table method only
if clauses return unknown. It retains all attempted certificates and prefixes.
The mixed route shares one plan. Both receive the inherited per-representation
caps; mixed additionally has its explicit conversion budget. This is not an equal
CPU-budget experiment. Two opposite-order fresh construction trials and four
constructor-disabled fresh replays record discovery (including internal checking),
extra checking, selection/conversion counters, JSON/gzip/write, RSS and process wall
time. OS caches are not flushed. Earlier acquisition/storage, panel preparation
and independent audits cost extra. A union of these measured arms is still only
an observed comparison, not a third deployed dispatcher.

## Results and remaining gaps

| Stratum | Sequential SAT / UNSAT / unknown | Mixed SAT / UNSAT / unknown | Shared / mixed-only / sequential-only / neither |
|---|---:|---:|---:|
| Exposed external panel (37) | 5 / 1 / 31 | 9 / 1 / 27 | 6 / 4 / 0 / 27 |
| Nonclique path (1) | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 / 0 |
| Earlier controls (40) | 23 / 17 / 0 | 23 / 17 / 0 | 40 / 0 / 0 / 0 |
| Previous interface controls (16) | 16 / 0 / 0 | 16 / 0 / 0 | 16 / 0 / 0 / 0 |
| Previous Boolean controls (16) | 11 / 4 / 1 | 11 / 4 / 1 | 15 / 0 / 0 / 1 |
| Previous clause controls (16) | 9 / 4 / 3 | 10 / 4 / 2 | 13 / 1 / 0 / 2 |
| Fresh mixtures (16) | 0 / 0 / 16 | 10 / 6 / 0 | 0 / 16 / 0 / 0 |

The measured sequential baseline answers **91/142** and the mixed route
**112/142**, with **21 mixed-only answers, no sequential-only answer and 30
joint failures**. This is observed containment on this panel, not a general
dominance theorem. All six external answers lost by the earlier all-clause
route is retained, as are its eleven clause-only controls. Mixed adds the
24-variable random 3-CNF from the preceding controls.

All **sixteen fresh mixtures** now close: ten SAT and six UNSAT, versus no
answers from whole-source sequential attempts. These include three forms of
connected interaction as well as disconnected controls. The same exact source
clauses and planner are used; no generator label, hidden answer or omitted
component supplies a decision.

Four exposed external cases gain mixed explanations: **e000, e001, e025 and e026**.
The first two are SATLIB `uf20-01.cnf` and `uf20-010.cnf`; e025 is a signed
permutation of e000 and e026 is its edited control. These are two originals plus
two related controls, not four independent external observations. The retained
`cnf-choice-witness/baseline-0/report.json` already contains checked SAT models
for all four. The gain is a complete structural decomposition within this recent
route comparison, not a first historical SAT verdict. Their mixed certificates
use respectively **7/13, 5/15, 8/12 and 7/13 clause/table messages**, reserving only
**16,382, 65,534, 32,760 and 16,382 table assignments**. The first, third and fourth
had stopped at the pure-table total-state cap; e001 had stopped at its bag cap.

On the old 110-input comparison, preserving the compact choice route alongside
mixed messages gives **88/110**, up from the earlier **84/110**. Its unresolved
external interaction set falls from 26 to 22. The still-valid earlier historical
witnesses and other portfolio results are not overwritten or relabelled. On the
current 142 inputs, the mixed route itself still has **22 representation-limit
and eight ordering-limit stops**. No valid source syntax is rejected. An ordering
failure can still occur on an easy wide clause; representation failure does not
prove that no smaller or cheaper exact decomposition exists.

Mean costs over both opposite-order trials, all 142 cases:

| Route | Discovery (s) | Extra checking (s) | Encoding + gzip + write (s) | Process wall (s) | Cold worker / process (s) | JSON / gzip bytes | Construction / replay peak RSS (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sequential | 19.84706 | 7.81694 | 7.51564 | 35.30338 | 8.23310 / 8.36092 | 60,511,897 / 2,705,024 | 99,270,656 / 90,832,896 |
| Mixed | 14.13801 | 5.61156 | 0.71778 | 20.63860 | 5.78553 / 5.90039 | 7,834,623 / 649,150 | 53,428,224 / 50,380,800 |

There is no uniform per-case speedup. A posthoc slice of the **91 shared answers**,
with no policy changes, shows discovery **2.71700 → 2.83007 s** (slower), extra
checking **1.12541 → 1.09916 s**, JSON **3,302,879 → 1,506,173 bytes**, and gzip
**214,434 → 91,829 bytes**. Fresh mixtures cost **1.54356 → 1.60319 s discovery**
and **0.23354 → 0.48331 s extra checking**, buying sixteen complete answers.
Different answer sets, retained traces and the additional conversion allowance
limit conclusions from aggregate timing. The mixed implementation remains
experimental.

The posthoc cost census exposes a specific next gap: construction reserves
**2,391,213 table-to-CNF conversion units** across the panel, but checking the
accepted certificates reconstructs only **3,118 units**. Most proposed conversions
were therefore never used by a selected clause message. This compares structural
unit counts, not an inferred timing saving; discovery also copies live table cells
and pays selection costs. Unknown mixed prefixes still occupy **5,741,704 of
7,834,623 JSON bytes** and consume **4.91163 of 14.13801 discovery seconds**.
They are exact partial relations, but their future cross-edit reuse has not been
measured.

**Next:** separate conversion admission and representation selection from actual
blocking-clause construction, so rejected table-to-CNF proposals need not be
materialized. Preserve the unary-table/wide-clause interface, all six external
table regressions, the four new external explanations and all fresh mixtures.
Measure any saved conversion work against added selection overhead. Then return
to the 22 unresolved external interactions and the eight ordering stops; do not
substitute repeated polishing of solved controls for broader coverage. Exact
cross-edit reuse, cumulative preprocessing/storage and efficient unrestricted
SAT remain open.

## Verification

All **2,791 full and 20 focused tests pass** (full suite: 287.830 seconds).
Existing unclosed-SQLite ResourceWarnings remain in the successful log. Independent audits reproduce
**4,008 small CNFs, 39,260 raw-clause subtree projections, 52,820 message prefixes
and 8,016 capped outcomes**. Two reversed orders and both alternating representation
phases test **11,973 clause-to-table and 11,973 table-to-clause interfaces**.
Complete small results agree with exhaustive Boolean truth. Tests cover conversion
admission before enumeration, constant folding, positive semantics, malformed and
omitted relations, early refutations, source edits and constructor-disabled replay.

The producer and checker share conversion and local-predicate helpers; the
independent raw-clause truth audit checks their semantics across both interfaces.
Four fresh cold replays disable discovery, selection and message construction.
Both measured arms use identical source-derived orders. Every old 126-input
sequential decision, attempted certificate, diagnostic and discovery counter
reproduces the corresponding preserved clause/table runs. Validation preserves
**260 prior manifests, 87,108 artifact entries, all 1,404 prior scientific sources,
all 96 proof blocks and three publication snapshots**. Four frozen source files
bring the ledger to 1,408. The manuscript records the mixed implementation and its
limits without claiming a new tractability theorem or Lean/Python refinement.


## Reproduction

Resume `experiments/results/cnf-mixed-separator/checkpoint.json`, key
`mixed_separator`. From the repository root:

```sh
python3 -m unittest solver.test_cnf_mixed_separator
python3 -m unittest discover -s solver
python3 experiments/validate_cnf_mixed_separator.py semantic experiments/results/cnf-mixed-separator semantic-audit-reproduced.json
python3 experiments/validate_cnf_mixed_separator.py validate experiments/results/cnf-mixed-separator
```

New experiments require a new output directory. Retain earlier inputs, protocols,
proofs, failure cases and publication snapshots unchanged.
