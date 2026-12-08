# F94: certificates and one-command replay for the fourteenth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F92.

* **Base revision:** `7d085363`.
* **Part 1, new certificates:** `python3 -m experiments.claude_f94_new_certificates`.
  * Code: [`experiments/claude_f94_new_certificates.py`](../../experiments/claude_f94_new_certificates.py).
  * Output: [`run.json`](../../experiments/results/claude-f94-new-certificates/run.json),
    [`certificates.json`](../../experiments/results/claude-f94-new-certificates/certificates.json).
* **Part 2, reviewer command (about 36 min, 2,170 CPU s):**
  `python3 -m experiments.claude_f94_certificate_replay`.
  * Code: [`experiments/claude_f94_certificate_replay.py`](../../experiments/claude_f94_certificate_replay.py).
  * Output: [`run.json`](../../experiments/results/claude-f94-certificate-replay/run.json).

## Part 1: new certificates

F93 adds 20 split refutations that no earlier certificate covers:

* the 18 g = 10 UNSAT inputs;
* family 2's f2_g6_17 and f2_g7_23.

Each got F85's class-representative certificate, made and checked under
`F42.both_sides()`.

* **Accepted: 20 / 20.**
* **Check cost:** 762.9 CPU s in total, at most 107.2 s (the family-2
  inputs with the most surviving covers).
* **Forgery rejected.** It maps a cover to a representative with a
  different signature.

## Part 2: one-command replay

```
F35|accepted: 26  (15.9 CPU s)
F38|accepted: 17  (0.0 CPU s)
F45|accepted: 4  (0.1 CPU s)
F49|accepted: 120  (398.2 CPU s)
F53|accepted: 11  (186.6 CPU s)
F57|accepted: 12  (465.7 CPU s)
F74|accepted: 10  (170.7 CPU s)
F77|accepted: 27  (1.1 CPU s)
F85|accepted: 9  (231.1 CPU s)
F94|accepted: 20  (699.2 CPU s)
unsat_verdicts 256, checked 256, accepted 256, missing []
```

**All 256 UNSAT verdicts of the fourteenth union (F93) replay from saved
artifacts with one command.** F99 has the same verdicts as F93 (0 changes),
so the same artifacts certify F99.
