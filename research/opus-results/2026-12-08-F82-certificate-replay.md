# F82: one-command certificate replay for the twelfth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F77.

* **Base revision:** `85beac76` (fix in this commit).
* **Reviewer command (about 20 min, 1,175 CPU s):**
  `python3 -m experiments.claude_f82_certificate_replay`
* **Code:** [`experiments/claude_f82_certificate_replay.py`](../../experiments/claude_f82_certificate_replay.py).
* **Output:** [`run.json`](../../experiments/results/claude-f82-certificate-replay/run.json).

## What it does

It loads the saved certificates and checks each one against the F75 source
with the same hash:

| step | certificates | checker |
|---|---|---|
| split, g = 2–6 / 7 / 8 | F49 / F53 / F57 `certificates.json` | F17's `check` under `F42.both_sides()` |
| split, g = 9 | F74 `certificates.json` | F74's check (pruned + collapsed) |
| cycle-repair router | F45's saved RUP proofs | F45's RUP checker |
| r1_separator | F77's saved RUP proofs | F45's RUP checker |
| c3 / r6_parity | re-run | F38's check (route certificate plus independent DPLL on the source) |
| f7_states | re-run | F35's check (forced weak lane rebuilt and refuted by the independent DPLL) |

Every UNSAT verdict of F75 must be matched by an accepted check.

**Bug found and fixed on the first run.** Verdicts are keyed by
(panel, name), not by hash. Two pairs of selector inputs
(`c1_opposite_00_11_unsat_*`, `c3_codex_00_11_unsat_*`) normalize to
identical sources. A check of a source therefore covers each verdict with
that hash and step.

## Output

```
F35|accepted: 26  (14.9 CPU s)
F38|accepted: 17  (0.0 CPU s)
F45|accepted: 4  (0.1 CPU s)
F49|accepted: 120  (389.8 CPU s)
F53|accepted: 11  (176.3 CPU s)
F57|accepted: 12  (440.4 CPU s)
F74|accepted: 10  (152.7 CPU s)
F77|accepted: 27  (1.1 CPU s)
unsat_verdicts 227, checked 227, accepted 227, missing []
```

**All 227 UNSAT verdicts of the twelfth union replay from saved artifacts
with one command.** The split certificates take most of the time (1,159 of
1,175 CPU s). The g = 8 F17 certificates are the most expensive, because
they rebuild every kernel without pruning.
