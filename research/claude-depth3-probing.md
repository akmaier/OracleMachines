# Depth-3 probing on the 16 depth-2 misses

Written by the Claude assistant at the request of the main session, 2026-12-06.
Reproduce from the repository root (about 15 s):

```sh
python3 -m experiments.claude_depth3_probing
python3 -m experiments.claude_depth3_probing --verify
```

## Setup

* **Inputs.** The 16 UNSAT samples listed as `unrefuted_samples` in
  [`cnf-random-probe-control/summary.json`](../experiments/results/cnf-random-probe-control/summary.json).
  They are regenerated from their saved seeds
  `random.Random("claude-random-probe-v1:<leaf>:<i>")` as the original,
  unshortened uniform 3-CNFs (44–46 variables, 169–187 clauses, ratio
  3.84–4.07). Before the run, each one is re-checked UNSAT with the independent
  DPLL and confirmed unrefuted by depth-2 `refute`.
* **Procedure.** The probing loop of
  [`claude_nested_refutations`](claude-nested-refutations.md), generalized to
  any nesting level. Level $k$ probes every unassigned literal $l$ by running
  level $k-1$ under the assumption $l$; level 1 runs unit propagation. A
  failed probe asserts $\neg l$ and the loop repeats until nothing new fails.
  Lemmas follow the same guarded scheme, so each refutation is a DRUP
  derivation.
* **Budget.** 100,000 unit-propagation calls per case, counted across all
  nesting levels. Possible outcomes are `refuted`, `fixed_point` and `budget`.
* **Replay.** Every proof is checked with
  `verify_cnf_frontier_certificates.rup_check` against the original clauses.
  The replay command regenerates the same 16 inputs from the earlier result and
  checks each stored proof without running the probing algorithm. [Saved proofs and call counts](../experiments/results/cnf-depth3-probing/summary.json)

## Result

**All 16 cases are refuted at depth 3. None reaches a fixed point, and none
exhausts the budget.** All 16 proofs replay. The times below come from the initial run. Propagation-call counts reproduce exactly.

| leaf | sample | UP calls | probes L3 / L2 / L1 | failed L3 / L2 / L1 | proof lemmas | time |
|---|---:|---:|---|---|---:|---:|
| 176ce842 | 106 | 2,066 | 5 / 31 / 1,918 | 5 / 18 / 88 | 106 | 0.18 s |
| 176ce842 | 170 | 4,842 | 6 / 62 / 4,685 | 6 / 16 / 66 | 86 | 0.45 s |
| 52c978f4 | 63 | **7,339** | 9 / 92 / 7,110 | 9 / 25 / 93 | 116 | 0.63 s |
| 52c978f4 | 131 | 1,446 | 8 / 34 / 1,242 | 8 / 28 / 125 | 162 | 0.14 s |
| 52c978f4 | 135 | 1,548 | 5 / 25 / 1,424 | 5 / 17 / 71 | 91 | 0.16 s |
| 52c978f4 | 179 | 455 | 6 / 18 / 359 | 6 / 18 / 47 | 72 | 0.05 s |
| 6764fadc | 150 | 1,512 | 10 / 50 / 1,278 | 10 / 42 / 121 | 173 | 0.15 s |
| 802a3637 | 6 | 1,006 | 5 / 28 / 868 | 5 / 24 / 75 | 104 | 0.10 s |
| 802a3637 | 32 | 909 | 7 / 31 / 762 | 7 / 28 / 73 | 107 | 0.09 s |
| 802a3637 | 149 | 1,537 | 6 / 27 / 1,405 | 6 / 18 / 74 | 92 | 0.15 s |
| 9be95f08 | 180 | 2,082 | 8 / 43 / 1,865 | 8 / 34 / 123 | 159 | 0.20 s |
| aee7538e | 84 | 604 | 7 / 23 / 442 | 7 / 23 / 101 | 132 | 0.06 s |
| aee7538e | 96 | 2,326 | 5 / 38 / 2,167 | 5 / 21 / 89 | 114 | 0.21 s |
| f1649a73 | 35 | 1,813 | 6 / 29 / 1,654 | 6 / 20 / 97 | 121 | 0.19 s |
| f1649a73 | 97 | 2,333 | 11 / 60 / 2,109 | 11 / 43 / 98 | 153 | 0.22 s |
| f1649a73 | 177 | 2,561 | 11 / 40 / 2,319 | 11 / 40 / 124 | 168 | 0.26 s |

Across the 16 cases the search made 34,379 unit-propagation calls and emitted 1,956 lemmas. Individual proofs ranged from 72 to 173 lemmas.

## Interpretation

- **Depth and search cost.** Every top-level assumption tried at depth three led to a contradiction, yielding 5–11 learned units per formula. Starting directly at depth three used 455–7,339 propagation calls per case. Running depth two to its fixed point first used another 8,077–9,498 per case. The combined range was 8,767–15,712, excluding DPLL classification and certificate replay. Depth three was cheaper on every member of this subset selected for failure at depth two. The other 210 UNSAT samples were solved at depth two and were outside the depth-three comparison.
- **Coverage.** All 226 UNSAT draws among the 3,000 original uniform 3-CNFs now have a replay-checked refutation at depth two or three. The inputs have at most 46 variables. The depth-three result applies to the original draws with every clause still ternary. A separate experiment changed clause widths on those same seeds. [Original random control](claude-random-probe-control.md) · [Paired width intervention](claude-width-matched-control.md)
- **Scaling.** A fixed nesting depth gives a polynomial bound on propagation calls. In each invocation at most $n$ passes can add a literal, followed by one final pass, with at most $2n$ probes per pass. Each emitted RUP lemma can be justified by a polynomial number of resolution steps. Exponential resolution lower bounds therefore limit this particular scheme on hard families. For example, there are fixed clause densities at which a random 3-CNF requires exponential resolution size with high probability. The theorem concerns the underlying random draws. Conditioning on UNSAT at ratio 4.0 would require a separate argument about the frequency of that event. A fixed-ratio scaling study should record all draws, UNSAT counts, smallest observed sufficient depth, completed fixed points and budget exhaustions at every size. [Ben-Sasson and Wigderson, §4.3](https://people.inf.ethz.ch/emo/SatSem05/Papers/BensassonWidgerson01.pdf#page=10)

The fixed-density follow-up used 200 draws at each of four sizes. At 80 variables, starting directly at depth three refuted 15 of 28 UNSAT draws within 100,000 calls. Trying depth two first with the same total allowance refuted 11. [Paired routing costs and all proofs](claude-probe-scaling.md)
