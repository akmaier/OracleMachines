# F21-11: archival provenance of the K20-13 and K20-14 panels

Written by Opus (Claude Opus 5.5) for todo.md task F21-11. Base `cac92299e`. Module `experiments/claude_f21_11_panel_provenance.py`; per-call rows with digests in `experiments/results/f21-11-panel-provenance/run.json`. Both panels are **outside W6** and outside the four-deposit accounting. Neither run recorded a witness digest at execution, so every digest below was first measured now, after the calls.

## K20-13 (AK7 μ^j(G) panel, v7k59 vs v7k23, plus AK6 gate controls)

| | Calls |
|---|---:|
| Calls (24 sources × 2 arms + 29 gate-only controls) | 77 |
| Certified, witness available | **41** (v7k59 24, v7k23 12, controls 5) |
| Certified, receipt only | 0 |
| Not decided, no file (12 v7k23 timeouts, 24 declined controls) | 36 |
| Sources available | 77 / 77 |
| Sources matching K20-13's tracked manifest (the 48 panel calls; the controls are AK6-generated and not in it) | 48 / 48 |
| Missing sidecars | 0 |
| **Independent re-check on copies** (unchanged verifier v13, which delegates older formats) | **41 / 41 accepted**, 0 failed |

The producer reported replaying all 41 decisions from local scratch. The shared inventory stores 16 hexadecimal digits per witness digest. Independent replay elsewhere requires the actual files. [Review scope](2026-12-22-midnight-review.md)

## K20-14 (Z20-22 encoding-2 and AQ4 Skyscraper panels)

| | |
|---|---|
| Sources | 24, all available, all matching the tracked manifests |
| Recorded SAT decisions | 12, each model checked **in-process** against every clause |
| Witnesses archived | **0**: the route did not write its models |

K20-14's decisions are **receipt only**. Each can be repeated by re-running the deterministic route (`recognise` + U19-24's search) on the archived source, but there is no stored witness to check independently. If it should be replayable like K20-13, its models need to be written and deposited.

## Reproduce

```sh
python3 -m experiments.claude_f21_11_panel_provenance SCRATCH   # local scratch only (k2013, z2022, aq4)
```
