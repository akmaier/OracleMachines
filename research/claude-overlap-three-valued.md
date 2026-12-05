# Three-valued replay of the open polarity plans, with and without overlap

Written by the Claude assistant at the request of the main session, 2026-12-05.
Reproduce from the repository root (about 48 s, mostly plan replay):

```sh
python3 -m experiments.claude_overlap_three_valued
```

Input: the 87 unresolved `polarity` sources of
[`experiments/results/cnf-polarity-horn/report.json`](../experiments/results/cnf-polarity-horn/report.json)
(SHA-256 `12881ee6…dc325`, read only). Each source's selected plan is replayed
with the saved options and the archived root hash is reproduced.

## Evaluation

Each selected node gets a value in {SAT, UNSAT, UNKNOWN}:

| node | value |
|---|---|
| family leaf | its SAT value (recognized families are decidable in polynomial time; computed here with DPLL) |
| unresolved leaf | baseline: UNKNOWN. Overlap mode: the overlap rule's verdict (order 2, otherwise order ≤ 5 by exact clique number), UNKNOWN if it declines |
| `and` (independent components) | UNSAT if any child is UNSAT, SAT if all are SAT, otherwise UNKNOWN |
| `or` (selected split $x=0$ / $x=1$) | SAT if either edge is SAT, UNSAT if both are, otherwise UNKNOWN |
| `project`, `simplify`, `probe`, `subsumption`, `polarity` | value of the single child (each rewrite preserves satisfiability) |

A source is decided when its root is not UNKNOWN. Every decided root agrees
with the archived answer (asserted).

## Result

| mode | SAT | UNSAT | UNKNOWN |
|---|---:|---:|---:|
| baseline (overlap disabled) | 56 | 0 | 31 |
| with overlap (orders 2–5) | **57** | 0 | 30 |

* **Overlap gain: one source, case 1484** (`implied_holdout3`, SAT). Its
  7-variable, 7-clause leaf `08a1ee1e…` has clique number 3, so the rule
  decides it at cap 3 with 16 models. That settles an `or` node as SAT even
  though two leaves elsewhere in the selected plan (17/30 and 15/31) stay UNKNOWN.
* Order 2 alone adds nothing. Case 742 is already SAT in the baseline
  three-valued replay, because a SAT family child settles an `or` above its
  open leaf. The direct order-2 decision of 742 is therefore not a gain
  under this criterion.
* The 30 sources still UNKNOWN comprise 16 SAT and **all 14 UNSAT** sources.
  No UNSAT source is decided in either mode. A disjunction needs refutations on both branches. A conjunction needs one refuted child. The overlap rule refuted no unresolved leaf.

## Work

Overlap mode, counted per source traversal (shared leaves are evaluated once
and cached): 1 order-2 accept, 1 order-3 accept, 86 declines by the
constant-assignment six-clause bound, 18 by an exact clique of size ≥ 6.
Node values with overlap: 104 unresolved leaf visits stay UNKNOWN; 2
become SAT. The `or` nodes visited are 136 SAT, 35 UNSAT, 85 UNKNOWN, against
134 / 35 / 87 in the baseline.

## Independent witness reconstruction and a size-matched control

A second replay starts from each raw source and constructs physical models through the selected plans. It uses forward unit propagation on Horn and dual-Horn leaves, the existing implication, matching and affine solvers where applicable, and direct constant assignments. At an OR it lifts through the split assumption and any recorded simplification on that edge. At an AND it joins the models of the disjoint components. Every intermediate model and every physical source model is checked against its clauses. The replay uses the archived answers only after constructing the witnesses. [Constructive replay](../experiments/verify_partial_plan_models.py)

For cap three, discovery stops at a four-clause compatible subset. Otherwise inclusion–exclusion counts models. Pinning one variable at a time and repeating the count produces a witness, since restrictions preserve the cap. The clique search has bounded depth and requires polynomial work for this fixed cap. The initial three-valued diagnostic used exact maximum clique and DPLL. The independent replay uses neither for generating a witness.

Case 1484 has 48 physical variables and 204 raw clauses. Each of the 16 models of its seven-variable leaf lifts to a distinct satisfying assignment of the original CNF. This gives a lower bound of 16 on the original model count. Other branches and other possible lifts can contribute more. A seven-variable truth table also recovers this case. It is the only one of the 106 distinct unresolved leaves with at most seven variables. The control was chosen after observing its size. It tests whether the measured gain requires structural counting on these particular plans.

The size control and order-three arm each visited 63 distinct unresolved nodes before early stopping. Across that traversal the size control inspected 22,589 literal occurrences to determine support sizes and tried two assignments. The order-three arm made 874 constant-assignment clause queries, 278 compatibility-pair tests and 59 inclusion–exclusion terms including witness construction. Shared discovery over the 87 inputs explored 2,560 split candidates and inserted 12,691 plan nodes. These work units describe this replay, with no measured runtime advantage assigned to either terminal.

The 56 baseline witnesses, the 57 cap-three witnesses, the 16 individual lifts and per-arm operation counts are preserved below. Each witness lists the raw labels set true, with every other appearing label false. The four constructive arms share one replay of the same checked planner and keep separate decision caches. Structural closure of every selected leaf and a decision at the root measure different outcomes. The remaining 16 satisfiable sources need witnesses. The 14 unsatisfiable sources need refutations. [Checked original models and work counts](../experiments/results/cnf-overlap-frontier/partial-plan-models.json) · [Three-valued replay output](../experiments/results/cnf-overlap-frontier/three-valued.json)

Run `python3 -m experiments.verify_partial_plan_models` to reproduce the witness file.
