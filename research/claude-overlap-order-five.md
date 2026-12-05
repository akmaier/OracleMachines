# Overlap caps 3–5 on the 19 remaining frontier candidates

Written by the Claude assistant at the request of the main session, 2026-12-05.
Reproduce from the repository root (about 50 s, almost all of it replaying
the 87 saved planner runs):

```sh
python3 -m experiments.claude_overlap_order_five
```

Input: the `polarity` frontier of
[`experiments/results/cnf-polarity-horn/report.json`](../experiments/results/cnf-polarity-horn/report.json)
(SHA-256 `12881ee6…dc325`, read only). The 19 candidates are reproduced with the
filter in [the frontier experiment](claude-overlap-frontier.md): the 105 leaves
the pairwise rule declines, minus the 86 on which the all-false or all-true
assignment falsifies at least six normalized clauses.

The independent replay preserved the 18 six-clause witnesses, the newly
counted leaf and its source mapping. [Replay output](../experiments/results/cnf-overlap-frontier/order-five.json)

## Rule of order k

Two clauses are joined when one assignment falsifies both. Clashing is a
pairwise property, so a clause set is jointly falsifiable exactly when it is a
clique. If the clique number is at most $k$, no assignment lies in more than
$k$ falsifying sets. Inclusion–exclusion over the cliques of size at most $k$,
including the empty one, is then exact:
$\#\text{models}=\sum_{S}(-1)^{|S|}2^{\,n-|\bigcup S|}$.
For fixed $k$ this has $O(m^k)$ terms.

## Result

| cap | leaves accepted |
|---|---:|
| 3 | **1** |
| 4 | 0 |
| 5 | 0 |
| declined (clique number ≥ 6) | 18 |

The exact clique numbers of the 19 candidates are
3, 6, 6, 7, 7, 8, 9, 9, 9, 10, 10, 10, 10, 12, 12, 13, 13, 14, 17.

**Accepted leaf.** `08a1ee1e…` has 7 variables, 7 clauses and clique number 3.
Its smallest sufficient cap is 3. 21 inclusion–exclusion terms give **16
models**, so it is SAT. This matches a complete truth table and the
independent DPLL. A brute-force maximum of jointly falsified clauses over
all 128 assignments also equals 3.

**Declines.** For each of the other 18 leaves the script returns six distinct
normalized clauses from a maximum clique and one total assignment that
falsifies all six. Every literal of the six clauses is set false, and the
script checks that no variable is set both ways. The JSON lists each
certificate. All 18 declined leaves are SAT according to DPLL. No UNSAT leaf
is among the 19 candidates.

## Tracing to sources

The script replays the selected plan of all 87 unresolved sources with the
saved options. Each replay reproduces the archived root hash and the archived
number of unresolved leaves, and together they cover exactly the 106 frontier
leaves.

* The new leaf occurs in the plan of exactly one source: **case 1484**
  (`implied_holdout3`, SAT). That plan has three unresolved leaves, of shapes
  17/30, 7/7 and 15/31 (variables/clauses). Only the 7/7 leaf closes, so case
  1484 still has two open leaves under the all-leaves criterion.
* **Additional source closures: 0.** Treating every leaf decided by the
  overlap rule at order 2 (from the previous experiment) or orders 3–5 as
  closed, the only source whose whole selected plan closes is case 742.
  The rule already decides that source directly.
* **Direct source decisions:** still just case 742, from order 2. The
  previous note showed that orders 3–5 add none.

## Recognition work

| item | total | max per leaf |
|---|---:|---:|
| pair compatibility tests | 4,095 | — |
| Bron–Kerbosch calls (exact clique number) | 2,360 | 869 |
| inclusion–exclusion terms (accepted leaf) | 21 | 21 |
| rule time | 0.005 s | — |
| plan replay, 87 sources | 49.2 s | — |

These counters cover the 19 candidates. Candidate selection separately repeats
the order-two graph test on all 106 leaves and scans constant assignments on
the declines. The reported graph counters exclude this selection and the
independent decision checks. Exact maximum clique is an experimental
diagnostic. For a fixed cap of five, testing all six-clause subsets gives a
polynomial recognizer and can stop at the first witness.

## Interpretation

Raising the cap from 2 to 5 closes one additional frontier leaf and zero
additional whole plans. All 18 candidate declines have a satisfying assignment
and a separate assignment falsifying at least six clauses. A Boolean SAT
decision can sometimes propagate from one SAT child of a disjunction while
siblings remain open. This replay measures closure of all selected leaves.
