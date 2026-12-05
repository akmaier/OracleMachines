# Clause-overlap rule on the Horn-renaming frontier

Written by the Claude assistant at the request of the main session, 2026-12-05.
Reproduce from the repository root (about 1.6 s):

```sh
python3 -m experiments.claude_overlap_frontier
```

Input: the `polarity` mode of
[`experiments/results/cnf-polarity-horn/report.json`](../experiments/results/cnf-polarity-horn/report.json)
(SHA-256 `12881ee6…dc325`, read only). The rule is the committed
[pairwise overlap rule](claude-clause-overlap.md): normalize, build the
clause-compatibility graph, decline on a triangle, otherwise count models by
inclusion–exclusion truncated at pairs.

## Result

| group | inputs | SAT / UNSAT | accepted | declined (triangle verified) | gains |
|---|---:|---:|---:|---:|---:|
| unresolved original sources | 87 | 73 / 14 | 1 (SAT) | 86 | **1** |
| distinct unresolved selected leaves | 106 | 81 / 25 | 1 (SAT) | 105 | **1** |

Both gains belong to **one original source**, case 742 (`projection_variant`).
Its 132 original clauses on 14 variables have **4,096 models**. Normalization
leaves 129 clauses of widths 7 and 12 on 13 variables. Variable 9999 occurs
only in the tautology `(9999, -9999)`, so each of the **2,048 normalized
models** has two extensions. The compatibility graph has 2,050 edges and no
triangle. Replaying the saved planner options reproduces the archived root
hash and finds one selected unresolved leaf, `c577ac8b…`. Its 49 clauses
on 11 variables have 513 edges and **512 models**. Complete truth tables
check each count in its own variable universe.

So the rule adds one source decision (87 → 86 unresolved) and one leaf
(106 → 105), and it does not reach any of the 14 UNSAT sources or 25 UNSAT
leaves.

## Checks

* All 87 sources and 106 leaves are accounted for (asserted counts, distinct
  case indices and leaf hashes).
* Independent verdicts come from a separate DPLL with unit propagation in the
  script; it agrees with the archived answer on all 87 sources.
* For each acceptance, the script checks the SAT verdict against DPLL and
  counts assignments independently on the original and normalized input.
* Each decline: the three reported clauses are distinct members of the
  normalized input and contain no complementary pair, so one assignment
  falsifies all three. 86 + 105 declines checked.

## Recognition cost, including failed attempts

| group | pair tests | pair literal visit bound | triangle visit bound (total / max / median) | rule time total / max |
|---|---:|---:|---:|---:|
| sources | 1,419,667 | 4,296,409 | 78,863 / 65,540 / 181 | 0.72 s / 33 ms |
| leaves | 839,259 | 2,434,100 | 18,027 / 8,209 / 125 | 0.40 s / 8 ms |

The implementation builds the whole graph before searching for a triangle, so
every decline pays the full $\binom m2$ pair tests. The maxima in the triangle
column are the two accepted inputs, which must visit every edge. The counters
charge a full clause or the smaller adjacency set even when a search stops
early. The medians cover all inputs and do not measure where an incremental
graph builder would first encounter a triangle. Times are from one run and
exclude the independent verdict, truth table and planner checks.

## Interpretation

On **all 86 declined original sources**, either the all-false assignment or
the all-true assignment falsifies at least six distinct normalized clauses.
Those clauses form a clique. Raising the maximum permitted number of jointly
falsifiable clauses from two to three, four or five therefore yields **zero
additional direct source decisions** on this archive. Two linear scans give
these lower bounds without building the graph. The same check excludes 86 of
the 105 declined residuals at order five, leaving 19 for further investigation.
These are bounds for a specific recognition rule on a fixed corpus. They do
not give the maximum clique sizes or decide the rejected formulas.
