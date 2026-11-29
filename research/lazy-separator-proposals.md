# Exact summaries before separator conversion

This follow-up to [mixed separator messages](mixed-separator-messages.md) delays
building a proposed CNF until selection actually chooses clauses. It preserves
the same exact interface, selector scores, caps, virtual conversion debits,
resource stops and certificate format. The old independent checker is unchanged.
This is a constructor cost improvement; it does not expand structural coverage.

## Why the summary is exact

Each nonconstant table on scope S contributes one full-scope blocking clause for
every tuple outside its live relation. For tables with the same scope, the union
of their blocking clauses is the complement of the intersection of their live
relations. Align tuple coordinates before intersecting. Distinct scopes cannot
produce identical full-scope clauses. Constant true and false tables retain the
old special treatment: no clauses and one empty clause respectively.

For an intersected live relation L on a scope of width k, there are 2^k - |L|
blocking clauses, each of length k. When the pivot belongs to that scope, count
positive-pivot clauses by subtracting the number of live pivot-false rows from
2^(k-1), and negative-pivot clauses by subtracting live pivot-true rows. Every
tail has length k-1. A scope without the pivot contributes only neutral clauses.
Owned clauses and incoming CNF messages are deduplicated explicitly. An explicit
clause is already in a table group precisely when its scope matches the group
and its unique falsifying tuple is outside L. This tests exact equality, not
subsumption; differently sized logically redundant clauses remain counted.

Let p,n be the positive/negative counts, P,N their summed tail lengths, Q the
neutral clause/literal units, and I the complete input clause/literal units.
The old proposal bounds are exactly:

- opposing pairs: p*n;
- output reservation: Q + p*n + n*P + p*N;
- work reservation: I plus the output reservation.

Even an empty intersection remains the full family of blocking clauses in these
counts. Replacing it by one empty clause would change the old policy. The
summary uses live rows, explicit clauses and integer counts without constructing
the forbidden complement. If clauses are selected, the old conversion is then
materialized and its statistics are asserted equal to the summary before exact
resolution. If tables are selected, the proposal is discarded without conversion.

Induction over the order proves policy equivalence: identical earlier messages
and spent budgets produce the same virtual conversion admission, exact scores,
representation choice and deterministic projected payload, then the same next
budgets. Stopping points, model reconstruction and raw-source checks therefore
remain identical. This argument assumes canonical internal clauses and valid,
unique table rows produced by the checked construction; the summary is not a
new public certificate validator. Invalid CNF inputs still use the old source
validation, and all persisted proofs use the old checker.

## Scope and accounting

All 142 preceding cases are exposed. After freezing four scientific files, add
sixteen generated mixtures: random 3-CNF cores of 10, 12, 14 and 16 variables at
four clauses per variable, each combined with a 32-variable wide clause, in
disjoint, bridged, four-interface and contradictory-parity shapes. Apply signed
sparse renaming and shuffling without outcome filtering. These are designed
controls, not a representative sample of external SAT instances.

Two construction trials run in opposite arm order. Four separate cold replays
disable both constructors, summary, selection, projection and ordering, leaving
only the old verifier. Discovery includes its internal verification, live-row
copying/intersection, explicit overlap checks and proposal work. Extra checking,
JSON/gzip/write, peak RSS and process startup are separate. OS caches are not
flushed. Earlier acquisition/storage, panel preparation and validation remain
additional costs.

The old conversion allowance is intentionally **still debited virtually** for
unused admitted proposals. Physical materialization is recorded separately. This
isolates saved work from policy or budget changes. It does not show what happens
if the unused allowance is reclaimed, and does not reduce accepted-certificate
verification or storage by construction.

## Measured result

Both arms answer **128/158** inputs (**91 SAT, 37 UNSAT, 30 unknown**), including
all sixteen fresh mixtures (**11 SAT, 5 UNSAT**). Every certificate is byte-identical,
every source result/model and old diagnostic matches, every verification counter
matches, and all 142 exposed eager runs reproduce the preceding mixed checkpoint.
The recent choice-plus-mixed union remains **88/110**, with **22 unresolved external
cases**. There is no new structural coverage or historical first verdict.

| Quantity, whole 158-input panel | Eager | Lazy |
| --- | ---: | ---: |
| Constructor materialized conversion units | 2,562,725 | 3,118 |
| Virtual conversion budget debit | 2,562,725 | 2,562,725 |
| Mean discovery seconds, including internal checking | 14.67922 | 14.40642 |
| Extra checking seconds | 5.71652 | 5.68619 |
| JSON/gzip/write seconds | 0.72642 | 0.73156 |
| Construction process wall seconds | 21.26174 | 20.98145 |
| Compact JSON bytes | 8,037,163 | 8,037,163 |
| Gzip bytes | 669,590 | 669,590 |
| Cold worker seconds | 5.91118 | 5.88515 |
| Cold process seconds | 6.02465 | 6.02184 |
| Construction peak RSS bytes | 53,280,768 | 51,462,144 |
| Cold replay peak RSS bytes | 55,721,984 | 52,183,040 |

Materialized proposal units fall **99.878%**, but mean discovery falls only
**1.86%** across two paired trials. Eager discovery times are 14.60426 and
14.75418 seconds; lazy times are 14.44194 and 14.37090 seconds. This is a small
observed improvement, not a robust general speedup estimate. Added summary work
and unchanged table projection, ordering and verification remain charged.
Discovery counters, which include internal checking, show blocking-output literal
counts falling **2,108,080 → 1,680**; lazy summaries additionally visit **340,732
live cells**, charge **920,886 explicit literals**, and perform **28 intersection
lookups**. These counters identify work, not interchangeable time units.

On the old 142 cases, materialized conversion units fall **2,391,213 → 3,118**;
discovery falls **13.95473 → 13.69949 s**. The fresh sixteen avoid all **171,512**
proposal units and cost **0.72449 → 0.70693 s**. Conversely, the thirty unresolved
prefixes become slightly slower (**4.81767 → 4.88013 s**) and still retain
**5,741,704 JSON / 505,492 gzip bytes**. The change has no demonstrated advantage
for that unresolved slice. Same payloads and checker counts mean checking, storage
and cold-replay differences are timing/RSS observations, not algorithmic savings.

## Validation and continuation

All **2,808 full and 17 focused tests pass**. Independent audits reproduce **4,008
CNFs, 39,260 raw-clause projections, 52,820 prefixes and 8,016 capped results**,
with identical default/capped eager certificates and diagnostics. Every projected
message also has its summary compared with explicit conversion. Another **16,384
synthetic summaries** exhaust all pairs of two-variable relations, sixteen explicit
clause subsets, reordered/shared/distinct scopes and neutral pivots; **49,152
synthetic budget checks** compare selection and conversion admission. The audit
runs twice with identical output. Four cold replays disable constructors/selection.

Validation retains **261 manifests, 87,701 artifact entries, 1,408 prior scientific
sources, all 96 proof blocks and three publication snapshots**. Four new frozen
scientific sources extend the ledger to **1,412**. Resume
`experiments/results/cnf-lazy-separator/checkpoint.json`, key `lazy_separator`.
Preserved paired timings are in `analysis.json` and `cohort-costs.json`; the
first-stop audit is `remaining-admissions.json` in that directory.

Reproduction:

```sh
python3 -m unittest solver.test_cnf_lazy_separator
python3 -m unittest discover -s solver
python3 experiments/compare_cnf_lazy_separator.py freeze /tmp/oracle-lazy-new
python3 experiments/compare_cnf_lazy_separator.py panel /tmp/oracle-lazy-new
python3 experiments/compare_cnf_lazy_separator.py run /tmp/oracle-lazy-new
python3 experiments/validate_cnf_lazy_separator.py semantic /tmp/oracle-lazy-new
python3 experiments/validate_cnf_lazy_separator.py semantic /tmp/oracle-lazy-new semantic-audit-reproduced.json
python3 experiments/validate_cnf_lazy_separator.py validate /tmp/oracle-lazy-new
```

## Remaining gaps

The first-stop audit sharpens the next choice. Among the **22 unresolved external
cases** in the recent choice-plus-mixed union, **seven stop in ordering**, while
**fifteen fail clause-storage reservation and table bag/total-state admission**.
Six also exceed the pair cap and five the work cap (overlapping failures).
**None is conversion-blocked at its current stopping point.** The two mixed
conversion-blocked external cases, e014/e015, are already covered by the compact
choice route; reclaiming conversion allowance is therefore not the leading gap.
There are **eight mixed ordering stops overall**, including one designed control.

**Next:** investigate bounded projection with actual retained-clause accounting
on the nine storage-only clause-admission failures: **e006, e007, e008, e009,
e011, e021, e022, e029, e030**. Keep pair/work costs and exact source-bound
recomposition explicit; measure duplicates/tautologies and actual storage before
assuming a conservative reservation can be relaxed. These are exposed targets,
not fresh holdouts. A failed bound is not a lower bound on necessary complexity,
and removing one rejection need not yield a complete certificate. Then address
ordering and the remaining pair/work failures. Cross-edit reuse, accumulated
preprocessing/storage and unrestricted-SAT complexity remain open.
