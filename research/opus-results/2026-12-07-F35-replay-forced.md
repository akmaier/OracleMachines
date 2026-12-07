# F35: the forced-state and g = 6 split UNSAT verdicts replay

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F34.

* **Base revision:** `07d9d8ce`.
* **Command (551 s wall, mostly input generation):** `python3 -m experiments.claude_f35_replay_forced`
* **Code:** [`experiments/claude_f35_replay_forced.py`](../../experiments/claude_f35_replay_forced.py).
* **Output:** [`experiments/results/claude-f35-replay-forced/run.json`](../../experiments/results/claude-f35-replay-forced/run.json).

## (a) 26 repair-panel UNSAT verdicts under a forced joint state

### Soundness argument

* **Where `layer_route` says UNSAT.** It answers UNSAT only when the
  final **weak** kernel is refuted, or the strong kernel when strong =
  weak on every layer
  ([`cnf_two_center_router.py`](../../experiments/cnf_two_center_router.py),
  `layer_route`).
* **Why the weak kernel suffices.** D1 and the cycle-repair result
  establish that the weak lane is a relaxation of the original for **any**
  exclusion set that replay's bound checks accept.
* **What the forcing changes.** Forcing a joint state only chooses which
  types the repair sets aside, which is a choice of exclusion set. So a
  weak refutation under any accepted forcing refutes the source. It does
  not matter whether the forced state was the "right" one.

### Replay

* **Capture.** F29's dispatcher runs with `R.layer_route` wrapped to
  capture the forced port set of the joint state.
* **Rebuild.** Under that forcing, the weak lane is rebuilt from the
  original clauses with `discover` + `replay`, whose checks must pass.
* **Refute.** The final weak CNF is refuted by an independent DPLL
  (`claude_b2_separator_decide.dpll_model`). The DPLL is not the router's
  `selector_route` and not Z3.

### Result

**26 / 26 are refuted.** Each needs 1 weak layer, with final weak kernels
of 28–56 clauses and forced port sets of 1–7 ports.

The 26 are both presentations (canonical and 909) of 13 sources:

* guarded star and star k = 7;
* paired r = 2, 5, 8;
* prism r = 2, 4;
* coupled k = 1, 2, 3, plain and swap.

## (b) F29's 12 g = 6 split refutations

**12 / 12 are accepted** by F17's checker, each with 64 joint covers. The
checker requires:

* the clash literals in the original demand rows;
* the full joint-cover list;
* every strong kernel rebuilt, hash-matched and refuted by the independent
  DPLL.

## Coverage of F29's 165 UNSAT verdicts

| step | UNSAT | replay |
|---|---:|---|
| clash-certified split | 91 | **91 / 91** (F28: 79; this task: 12) |
| joint state + router | 26 | **26 / 26** (this task) |
| R1 separator | 27 | refutation tables (R1 replay) |
| C3 / R6 exact front | 17 | F38 |
| cycle-repair router | 4 | F38 |
