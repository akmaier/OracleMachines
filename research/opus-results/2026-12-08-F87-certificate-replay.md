# F87: one-command certificate replay for the thirteenth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F85.

* **Base revision:** `407e13f8`.
* **Reviewer command (~25 min, about 1,460 CPU s):**
  `python3 -m experiments.claude_f87_certificate_replay`
* **Code:** [`experiments/claude_f87_certificate_replay.py`](../../experiments/claude_f87_certificate_replay.py),
  which is F82's code pointed at F84, plus F85's checker for family 2.
* **Output:** [`run.json`](../../experiments/results/claude-f87-certificate-replay/run.json).

## Output

```
F35|accepted: 26  (15.5 CPU s)
F38|accepted: 17  (0.0 CPU s)
F45|accepted: 4  (0.1 CPU s)
F49|accepted: 120  (408.0 CPU s)
F53|accepted: 11  (179.6 CPU s)
F57|accepted: 12  (461.5 CPU s)
F74|accepted: 10  (166.3 CPU s)
F77|accepted: 27  (1.1 CPU s)
F85|accepted: 9  (230.7 CPU s)
unsat_verdicts 236, checked 236, accepted 236, missing []
```

**All 236 UNSAT verdicts of the thirteenth union (F84) replay from saved
artifacts with one command.** That is F75's 227 plus family 2's 9 split
refutations, certified by F85's class-representative certificates.
