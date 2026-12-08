# F107: certificates for family 3 and f2_g7_29

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F105.

* **Base revision:** `c12442b3`.
* **Replay command (~45 min):** `python3 -m experiments.claude_f107_family3_certificates`
* **Code:** [`experiments/claude_f107_family3_certificates.py`](../../experiments/claude_f107_family3_certificates.py),
  which is F94's code with these inputs.
* **Output:** [`run.json`](../../experiments/results/claude-f107-family3-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f107-family3-certificates/certificates.json).
* **File size:** the certificates file is **22 MB**, because F17's format
  lists every joint minimal cover (up to 32,768 per input). See F88 on
  repository size; a compact cover encoding would shrink it if needed.

## Inputs

* F101's 6 and F102's 26 decided family-3 split refutations.
* Family 2's f2_g7_29, which is decided at cap 1,536 (F105).

## Results

* **Accepted: 33 / 33.** Each is an F85 class-representative certificate,
  made and checked under `F42.both_sides()`.
* **Forgery rejected:** a cover mapped to a representative with a different
  signature.
* **Check cost:** 1,333 CPU s in total. The maximum is 181 s, for f2_g7_29
  (8,192 joint covers, 1,120 representative kernels).

With F94, every split refutation that F106 can make is covered:

* F49, F53, F57 and F74 for F18's family;
* F85 and F94 for family 2 and g = 10;
* F107 for family 3 and f2_g7_29.

F108 replays them all with one command.
