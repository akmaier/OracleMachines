# Conditioning one pivot and sharing clauses between branches

On e009, conditioning variable 1 lets us eliminate the same four variables
that exceeded the canonical clause budget in every order. The original order
uses **51,834 of 200,000 retained units** including the shared prefix, setup
and all updates. The resulting relation can also eliminate pivot 14 within
70,909 units. The original next pivot, 7, still exceeds the budget.

## The relation and its certificate

Start at a checked, nondeciding prefix of clause messages. At this cut, the
unread source clauses and messages whose first parent lies past the cut form
a CNF for exactly the extendible assignments. A completed disconnected
component contributes true because the prefix checker has excluded an empty
message. Flatten these active factors, deduplicate their clauses, and choose
one remaining variable as a selector. Its false and true restrictions give
two CNFs on the same remaining variables. An assignment to that common
boundary extends through the selector precisely when at least one branch
accepts it.

Store each distinct residual clause once. A two-bit mask marks the branches
where it applies. A satisfied input clause disappears in that branch and a
falsified selector literal is removed. Identical tails merge by taking the
union of their branch masks. The unsplit control uses the same literal-based
ownership and neutral-clause sharing, with a single CNF and no mask charge.

For each subsequent pivot, neutral clauses stay in place. Two opposing parent
clauses can resolve in exactly the branches in the intersection of their masks.
An empty intersection requires no pair visit. A pair common to both branches
produces its resolvent once. Discard tautologies, merge equal resolvents and
record only branch memberships missing from the neutral clauses. The update
stores the pivot and a sorted list of those additions. The next bank contains
the neutral rows and the additions. An explicit empty clause refutes the
branch in which it appears.

For any fixed boundary assignment and selector value, this update is ordinary
existential resolution. The neutral clauses hold regardless of the pivot.
If neither pivot value extends the assignment, there are opposite parents
whose tails are both false. Their non-tautological resolvent is false.
Conversely, a false resolvent excludes both pivot values. Applying the
argument at each step and taking the disjunction of the two resulting CNFs
gives the claimed relation. Both branches must be evaluated on the *same*
boundary assignment. A later existential projection distributes over the
disjunction, so downstream buckets can operate on both branches without
expanding their disjunction into a single CNF.

Discovery reconstructs the cut with structural factors. The independent
checker instead takes source-owned future buckets and child messages from
the original elimination plan. It restricts the two branches separately,
enumerates their opposing parents and requires every submitted delta to equal
the exact per-branch difference from neutral rows. Two refuted branches prove
UNSAT. An empty feasible CNF supplies a SAT extension by reversing its
eliminations, restoring the selector, and lifting through the original prefix.
The checker validates the resulting model against the raw source. All other
partial outcomes remain unknown.

## Fixed-order panel

The experiment takes all 43 unresolved inputs in the previous 171-input panel.
It reuses the earlier rollback of two canonical messages. Eight cases have
no complete order and six have tables in the retained prefix. Both trials
attempt the next five original variables of every eligible input. The split
trial conditions on the first and resolves the rest. Input names and expected
answers play no role in that choice.

| Number of consecutive target variables eliminated | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: |
| Unsplit, 29 cases | 28 | 1 | 0 | 0 |
| One selector, 29 cases | 8 | 10 | 11 | 0 |

In 21 paired cases, the split trial eliminates a strict superset of the
control's variables. Eight tie. This improves certified partial coverage even
under the requirement to eliminate the *same ordered variables*. No complete
verdict changes. Cold replay gives **91 SAT, 37 UNSAT and 43 unknown** over all
171 inputs, including the eight cases without order certificates. The panel
contains earlier signed renamings and clause edits. The inputs were exposed
during prior experiments.

| Cost over 29 retries | Unsplit | One selector |
| --- | ---: | ---: |
| Charged projection and setup work | 16,648,630 | 12,093,431 |
| Acquisition, seconds | 1.348 | 1.094 |
| Persistence, seconds | 0.645 | 0.531 |
| Distinct gzip step payload bytes per arm | 949,267 | 766,354 |
| Independent semantic checks during cold replay, seconds | 1.196 | 1.094 |
| Peak worker RSS, bytes | 57,999,360 | 56,950,784 |

These timings are single process runs per arm, conditional on the inherited
order and certificates. The 65,536-pair limit applies per pivot across all
compatible mask groups. Both branches together have a 2,000,000-unit
cumulative work allowance, including inherited work, conditioning scans, bank
scans and the tail-length bound on accepted pair loops. A rejected pair/work
proposal charges its bank scan. Storage-stopped projections charge the full
reserved pair work.

The 200,000-unit limit counts inherited clause payloads, the entire initial
bank, mode and selector, each projected pivot, and each new clause with one
unit per literal, one header and one mask in split mode. Neutral rows need no
new payload. Charging a row again in a later delta can overcount physical
sharing. The limits govern retained representation and projection proposals.
Python maps, sorting, source normalization, prefix verification, temporary
indexes, copying and model reconstruction have additional costs. The persisted
JSON also includes framing. The selector keeps two branch states and can
increase subsequent work. Generalizing to arbitrarily many selectors could
require exponentially many branches.

## The fixed e009 interaction and its next boundary

After the original fifteen pivots, the earlier minimum over all 24 canonical
orders of variables 1, 3, 4 and 5 was **289,371 units for the final clause
message alone**. In the new matched comparison, **0 of 24** unsplit orders
finish this block and **21 of 24** orders with a selector finish it. All six
orders work for each of selectors 1, 3 and 4. Three of six work for selector
5. Choosing the first variable and keeping the original order already works.

Choosing 1 and resolving 3, 4 and 5 visits 6,332 distinct compatible parent
pairs. Of these, 5,296 apply in both branches and require only one visit each.
The final branch sizes are 3,830 and 4,021 clauses. Their intersection contains
3,611 clauses, giving 4,240 distinct rows and 45,205 live units. Including
history costs 51,834 units. Scanning all 24 split choices separately charges
10,759,832 work units including rejected next-pivot scans. The natural choice
can be used directly without that search.

The first eight candidates after the block are 7, 8, 10, 11, 12, 14, 16 and
17. Only 12 and 14 fit after the natural split. They respectively require
18,782 and 3,110 compatible pairs, bringing retained storage to 136,062 and
70,909 units. These are alternative fifth variables. Neither completes the
original five-variable set including 7.

At pivot 7 the natural split has 163,072 compatible pairs, including 140,592
common to both branches. An offline run that lifts all caps generates a
639,876-unit delta, bringing history to **691,710** units. We also tested
all **120** choices of a selector and order for the *same five variables*.
Even with the pair and work gates lifted, twelve stop after two variables,
42 after three and 66 after four. An independent checker reconstructs each
accepted prefix and enumerates distinct required clause additions until their
encoded size exceeds the remaining capacity. It reproduces every storage stop
and the full natural-order delta. The audit measured 11.50 seconds for the
paired capped and relaxed runs and 8.88 seconds for independent verification
during regression testing. Peak process RSS was 80,019,456 and 65,830,912
bytes. This obstruction applies when conditioning at this cut on one of the five
variables, resolving the other four without interleaving outside pivots, and
retaining canonical per-branch deltas under this storage rule.

## Validation and next comparison

A fresh process with construction disabled replayed 58 panel certificates and
56 target trials, including repeated plans, together with the 171 incumbent
outcomes in 12.29 seconds at 73,203,712 bytes peak RSS. There are 181 distinct
compressed step payloads occupying 2,382,151 bytes across the three runs.
Small-case enumeration compares the branch relation with raw truth assignments
on 768 formulas, including sparse signs, duplicates and tautologies. It checks
3,501 projection prefixes and 30,784 boundary assignments with selector values
held fixed. Additional tests reject altered branch masks, missing and foreign
rows, reordered deltas and changed source clauses.

All 2,823 solver tests passed. Integrity checks covered 1,428 source hashes,
96 manuscript proof blocks, 88,668 artifact entries in 270 manifests, and the
three archived publication snapshots.

The next comparison should keep 1, 3, 4, 5 and 7 fixed. Test a second selector
while sharing clauses and opposing pairs across all four branches. Require
one further **resolved** pivot, preserving the same five-variable projection,
to measure whether the four-branch representation can be consumed cheaply.
Charge all branch metadata, discovery, output updates and replay. Existing
table-bearing cuts and the original order failures remain separate gaps.

```sh
python3 -m unittest solver.test_cnf_conditioned_projection
python3 -m experiments.measure_cnf_conditioned_projection /tmp/new-conditioned-projection
python3 -m experiments.audit_cnf_conditioned_frontier /tmp/new-conditioned-frontier
```

[Panel measurements](../experiments/results/cnf-conditioned-projection/analysis.json) ·
[Independent replay](../experiments/results/cnf-conditioned-projection/replay.json) ·
[Five-variable storage witnesses](../experiments/results/cnf-conditioned-frontier/verify.json) ·
[Resume checkpoint](../experiments/results/cnf-conditioned-frontier/checkpoint.json).
