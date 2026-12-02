# Two exceptional components can share a binary residual

The solver decides all 24 previously open two-exception formulas within the existing two-million-operation and 200,000-word caps. Sixteen have satisfying placements and eight are unsatisfiable. They complete the preceding 48-case panel. [Query ledger](../experiments/results/cnf-paired-columns/build.json) · [Independent replay](../experiments/results/cnf-paired-columns/replay.json).

## Which columns can share a proof

At tight capacity, every connected component of the row-sharing graph must occupy one column. An exception is either a component with more than two eligible columns, or an isolated row that appears in a cross-column exclusion. Suppose there are exactly two exceptions. Each remaining nontrivial component supplies a fixed or binary choice, and all remaining isolated rows can fill spare columns freely. [Component bound](sharing-rank.md) · [One-exception reduction](conditioned-component-columns.md).

For each candidate column of either exception, record the binary choices it forbids. A binary group may be forbidden from using the same physical column, or a signed exclusion can rule out a different column. Columns with equal sets of forbidden choices form a class. A unit contradiction can eliminate the entire class.

To test a pair of surviving classes, retain their physical column masks. For each column on the left, its blocked mask contains that same column and every right column forbidden by a signed exclusion between the exceptions. Subtract the blocked mask from the right class. A surviving bit supplies an actual pair of columns. Several signed clauses that block the same physical pair set the same bit. If the class pair has a physical representative, the solver adds the union of its restrictions to the shared binary clauses. It can reuse a checked contradiction for an identical union in the same query. [Projection, mask check and lift](../experiments/cnf_component_choices.py).

Every source placement selects a legal physical pair and satisfies the associated binary clauses. Conversely, every model of these clauses extends using the retained pair and a bijection from unrestricted isolated rows to spare columns. The checker verifies the final placement against the signed exclusions. Exhausting the class pairs proves UNSAT. This gives a polynomial-time decision procedure on the verified tight-capacity family with two exceptions. The cost of discovering its signed coordinates is included in the measured queries.

## Coverage and cost

| Shuffled two-exception formulas | Cases | Decisions with one exception supported | Decisions with two supported | Class pairs tested | Physical pairs tested with matched pruning |
|---|---:|---:|---:|---:|---:|
| Previously open cases | 24 | 0 | 16 SAT, 8 UNSAT | 26 | 90 |
| Fresh wide group and isolated row | 12 | 2 | 8 SAT, 4 UNSAT | 12 | 64 |
| Fresh pair of isolated rows | 12 | 6 | 8 SAT, 4 UNSAT | 12 | 34 |
| Fresh wide groups with shared binary constraints | 12 | 0 | 8 SAT, 4 UNSAT | 70 | 2,536 |

Both paired methods decided all 60 cases and each made 52 binary solver calls. Grouping reduced the total number of pair tests from 2,724 to 120. It reduced end-to-end metered work from 118,049,877 to 117,983,933 operations across the panel. Most of the work went into recovering and verifying the signed structure. On each of the four fresh critical edits with shared binary constraints, grouping tested 9 class pairs against 361 physical pairs and saved 9,412 operations. On 16 cases direct enumeration used fewer operations. The maximum measured cost of a grouped query was 1,999,263 operations and 191,726 words of peak storage. [Per-query costs](../experiments/results/cnf-paired-columns/build.json).

Across all 356 formulas the solver decided 190 SAT and 142 UNSAT, gaining 52 decisions over the preceding policy. It preserved the verdict, work and peak storage on the other 284 archived formulas and all 168 triangle-free controls. The 24 open cases fall into two groups. Twelve older formulas have spare sharing capacity, which lets a connected group split across columns. Twelve fresh formulas have three wide groups at tight capacity. [Remaining gaps](structural-reuse-priorities.md).

## Reproduction

Two complete runs produced byte-identical protocols, query ledgers, saved proofs, replays and checkpoints. All 332 recorded decisions passed cold replay, with maxima of 1,743,773 operations and 136,689 words. Rerunning the preceding one-exception experiment reproduced its archived query ledger, proofs and replay byte for byte.

Run `python3 -m experiments.measure_cnf_paired_columns /tmp/paired-columns-run` with a new destination. Discovery receives the source clauses and the existing 5,284-word catalog. The comparison enumerates surviving physical pairs directly, retaining the same individual unit pruning, shared binary clauses, and cache of failed residuals. Replay checks the recovered partitions and SAT placements against the source, independently enumerates constrained group assignments on all 24 targets and all 48 fresh cases, and enumerates one literal per demand on the twelve small controls. [Protocol](../experiments/results/cnf-paired-columns/protocol.json) · [Checkpoint](../experiments/results/cnf-paired-columns/checkpoint.json) · [Regression tests](../solver/test_cnf_paired_columns.py).
