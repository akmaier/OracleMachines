# Failed-literal probing on the 15 required UNSAT leaves

Claude contributed the leaf refutations on 2026-12-05. The combined archive now has an independently checkable answer on each of its **87 previously open sources**. There are 73 SAT models and 14 UNSAT proofs. A standalone checker replays them against the original clauses without running the planner or probe search. [Original-source certificates](../experiments/results/cnf-nested-refutations/sources.json)

```sh
python3 -m experiments.verify_cnf_frontier_certificates
```

The leaf experiment takes the 14 sources and their exact required leaf hashes from the saved split analysis, then obtains the clauses from the polarity frontier. The saved results include every successful derivation and the negative controls. Reproduce them with `python3 -m experiments.claude_nested_refutations`. [Required leaves](../experiments/results/cnf-affine-overlap-tree/refutation-splits.json) · [Input archive](../experiments/results/cnf-polarity-horn/report.json) · [Leaf proofs and measured work](../experiments/results/cnf-nested-refutations/leaves.json)

## Procedures

| level | procedure |
|---|---|
| 0 | unit propagation (UP) from the empty assignment |
| 1 | repeated failed-literal probing: probe every unassigned literal $l$ with UP. On a conflict, assert $\neg l$, propagate, and repeat until nothing new fails. The leaf is refuted when UP conflicts. |
| 2 | the same loop, but each probe of $l$ runs level-1 probing under the assumption $l$ (one more nesting level) |

Probe order is deterministic: variables ascending, positive literal first.

**Derivations.** Each learned fact becomes a lemma clause. A top-level
failed literal gives the unit $\neg l$. A failure of $m$ nested under the
probe $l$ gives a clause containing $\neg l\vee\neg m$, guarded by the
negation of the current top-level state. Each lemma follows from the leaf
clauses and the earlier lemmas by reverse unit propagation (RUP). The list
ends with the empty clause, so it is a DRUP refutation. A separate RUP
checker replays every proof from the leaf clauses alone.

**Soundness controls.** Level-2 probing refutes none of the 81 SAT leaves of
the same frontier. The checker rejects the bare empty-clause proof on every
SAT leaf, and rejects the recorded example after removing its first lemma.

## Result

| level | leaves refuted (of 15) | sources closed (of 14) | UP calls | clause visits | time |
|---|---:|---:|---:|---:|---:|
| 0: unit propagation | 0 | 0 | 15 | 2,492 | <0.01 s |
| 1: repeated failed literals | **9** | **8** | 1,748 | 477,609 | 0.16 s |
| 2: one nested level | **15** | **14** | 2,280 | 746,219 | 0.24 s |

* **Level 1** refutes leaves `27effe7e`, `4ade1123`, `52c978f4`, `5b201b69`,
  `802a3637`, `aee7538e`, `bc4d2b6b`, `d6acf14a` and `f0861b1f`. It closes sources
  1058, 1193, 1338, 1340, 1408, 1412, 1478 and 1480. Case 1227 stays open:
  `52c978f4` is refuted, but `4600ff1e` is not. Work: 1,646 probes, 87 failed
  literals, proofs of 6–13 lemmas.
* **Level 2** refutes all 15 leaves and so **closes all 14 UNSAT sources**,
  including both leaves of 1227. Work: 87 outer probes (84 failed), 1,794
  inner probes (300 inner failures), proofs of 11–74 lemmas (the largest is
  `9be95f08`, case 1376).
* Work is reported for every attempt, including the 6 leaves on which
  level 1 reaches a fixpoint without refuting.

## What changed relative to the planner

The archived plans cap both `probe_limit` and `learn_limit` at four, with `max_depth=2`. The probe candidate list uses frequency in binary clauses. The new experiment examines all unassigned variables and repeats after learning. Level 2 also nests those probes. The comparison measures these changes together. [Archived options](../experiments/results/cnf-polarity-horn/report.json) · [Candidate selection](../experiments/cnf_failed_literal.py)

## Checking the original sources

There are two routes to the 14 UNSAT verdicts. Replaying the saved selected plans recovered their required leaf sets. Level 1 closes eight sources. Level 2 proves all 15 leaves, including both branches of case 1227, closing all 14 sources.

We also generated proofs directly on the original CNFs to make the verdicts verifiable without trusting those plans. The same level-2 procedure refuted 13 of 14 sources directly. On case 1227 it reached a fixpoint. Splitting on original variable 2 gave two level-2 refutations, with 30 and 54 additions respectively. To discharge each branch assumption, add its negation to every derived clause. The two terminal clauses now give opposite units, and one final empty clause finishes the 85-addition proof. Replay checks every addition against the original clauses and previously checked additions. The 14 source proofs contain 759 additions in total.

For the 73 SAT cases, the checker evaluates every original clause against the saved original-label model. For the 14 UNSAT cases, it checks the proof ending in the empty clause. It also checks the input archive digest, disjoint case IDs and exact coverage of the original 87 open polarity records. The archived answer is consulted only after evaluating a certificate. `python3 -m experiments.build_cnf_frontier_certificates` rebuilds the combined bundle. [Standalone checker](../experiments/verify_cnf_frontier_certificates.py) · [SAT witness comparison](propagated-weights-and-binary-blocks.md)

## Interpretation

This closes the finite benchmark. It leaves open how often shallow probing generalizes to other distributions and which uniform schemes cover growing inputs. At each probing level a context learns at most $n$ new top-level literals and makes at most $2n(n+1)$ probe attempts across successive scans. At a fixed nesting depth this gives a polynomial bound, including failed attempts. In a follow-up with 3,000 size-matched pure 3-CNFs, level 2 refuted 210 of 226 UNSAT samples. Level 1 cannot learn a first literal on this control because every clause starts with three distinct variables. [Control design, counts and remaining cases](claude-random-probe-control.md)
