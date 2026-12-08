# F115: one-command certificate replay for the seventeenth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F114.

* **Base revision:** `750d6bfb`.
* **Replay command (~95 CPU min):** `python3 -m experiments.claude_f115_certificate_replay`
* **Code:** [`experiments/claude_f115_certificate_replay.py`](../../experiments/claude_f115_certificate_replay.py),
  which is F108's replay pointed at F114. F113's three new certificates are
  checked by F111's compact checker.
* **Output:** [`run.json`](../../experiments/results/claude-f115-certificate-replay/run.json).

## Results

**Verdicts covered.** All UNSAT verdicts F114 returns directly: 255
direct-only plus 37 overlap = **292**. Each is keyed by (panel, name) and
matched by hash.

| source | accepted | CPU s |
|---|---:|---:|
| F35 (forced weak lane + DPLL) | 26 | 16.6 |
| F38 (c3 / r6 certificates + DPLL) | 17 | 0.0 |
| F45 (RUP, cycle-repair router) | 4 | 0.1 |
| F49 (F17, both-sides) | 120 | 424.8 |
| F53 (seven groups) | 11 | 176.9 |
| F57 (eight groups) | 12 | 481.0 |
| F74 (collapsed, g = 9) | 10 | 181.0 |
| F77 (RUP, R1 separator) | 27 | 1.0 |
| F85 (class-representative, family 2) | 9 | 241.4 |
| F94 (assembled-split inputs) | 20 | 705.7 |
| F107 (family 3, f2_g7_29) | 33 | 1,307.1 |
| **F113 (compact: f3d_g8_7, 23, 25)** | **3** | 1,289.0 |
| **total** | **292 / 292** | 4,824.6 |

* **292 checked, 292 accepted, 0 missing.**
* **Against F108.** The three verdicts F114 gained over F106 are covered by
  F113's compact certificates. Everything else matches F108's 289, by the
  same sources.
* **R1's 27 UNSAT verdicts** are covered by F77's RUP proofs, not by R1's
  own table checker, which V1 replaced.
