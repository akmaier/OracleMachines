# F49: certificates for F43's split refutations under the both-sides rule

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F43.

* **Base revision:** `370055e0`.
* **Replay command (24 min):** `python3 -m experiments.claude_f49_both_sides_certificates`
* **Code:** [`experiments/claude_f49_both_sides_certificates.py`](../../experiments/claude_f49_both_sides_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f49-both-sides-certificates/run.json)
  and [`certificates.json`](../../experiments/results/claude-f49-both-sides-certificates/certificates.json)
  (120 certificates).

## Setup

* **Inputs.** Every input F43 decided with the split (`new_step ==
  'f16_split'`): 120 UNSAT, with hashes asserted against F43's rows.
* **Certificates.** F17's `make_certificate` and `check`, unchanged, both run
  inside `F42.both_sides()`, the template rule F43 used. The checker works
  from the original clauses and does the following:
  * recaptures the groups;
  * requires a clash literal in the original demand rows for every
    + type / − type pair;
  * requires the cover list to equal all joint minimal covers;
  * rebuilds every strong kernel, matches its hash, and refutes it with the
    independent DPLL (not Z3, not the router).
* **Mismatch test.** Every both-sides certificate is checked again under
  F21's `tie_break`, the rule F23 used.
* **Forgery.** For the first source in each panel, one cover is dropped.

## Results

| panel | inputs | accepted | covers per input |
|---|---:|---:|---|
| two_group_unsat | 32 | 32 | 4 |
| many_groups (F18) | 47 | 47 | 8–32 |
| six_groups (F25) | 13 | 13 | 64 |
| six_groups_clean (F32) | 22 | 22 | 64 |
| six_groups_hit (F32) | 6 | 6 | 64 |
| **all** | **120** | **120** | |

* **All 120 certificates are accepted.** This includes g6_45 and the 6 hit-set
  inputs, the refutations F43 gained under the both-sides rule.
* **Forgeries.** Dropping a cover is rejected in all 5 panels ("cover list
  differs from all joint minimal covers").
* **Check cost.** 355 CPU s in total, with a maximum of 7.10 s (hit_0, 64
  kernels).

## Mismatch test (checking under F21's rule)

| per-group covers under the two rules | inputs | result of checking under F21 |
|---|---:|---|
| identical | 110 | accepted |
| different | 10 | rejected: "clash pairs incomplete" |

* **The 10 inputs where the rules differ.**
  * Three come from F18: g4_7, g5_19 and g5_51.
  * The other seven are g6_45 and hit_0/2/3/11/12/15.
  * In each, exactly one group has 3 or 4 covers under F21's rule and 2
    under the both-sides rule. This matches F44: the anchor moves only on
    hit groups.
* **Why the checker rejects at the clash-pair stage.** Under F21's rule the
  recaptured group has a different anchor, so its +/− type orientation
  differs. The certificate's pair list then no longer matches, and the
  checker rejects before it compares covers.
* **Where the rules agree, the certificate is valid under both.** That
  covers 110 inputs, including all of F28's previously certified ones that
  have no hit group.
* **Consequence.** A split certificate is tied to the template rule used to
  capture the groups. A replay must therefore record that rule; F43's
  manifest does, through its `dispatch` field.

## Certification status of F43's UNSAT verdicts

* **Split, 120:** this task.
* **Forced joint state, 26:** F35. The steps are unchanged from F29.
* **R1:** refutation tables.
* **C3 / R6, 17:** implication-cycle certificates (F38).
* **Cycle-repair router, 4:** RUP proofs (F45).

F43 changed no step against F29 except g6_45, so the non-split
certificates carry over by hash.
