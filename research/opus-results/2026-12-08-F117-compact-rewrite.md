# F117: compact forms of F85's and F94's certificates

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F111.

* **Base revision:** `ea70ff7d`.
* **Replay command (~20 CPU min):** `python3 -m experiments.claude_f117_compact_rewrite`
* **Code:** [`experiments/claude_f117_compact_rewrite.py`](../../experiments/claude_f117_compact_rewrite.py).
* **Output:** [`run.json`](../../experiments/results/claude-f117-compact-rewrite/run.json),
  [`f85-compact-certificates.json`](../../experiments/results/claude-f117-compact-rewrite/f85-compact-certificates.json),
  [`f94-compact-certificates.json`](../../experiments/results/claude-f117-compact-rewrite/f94-compact-certificates.json).

## Setup

* **The rewrite.** Each class-representative certificate drops its
  `covers` list ([F111](2026-12-08-F111-compact-certificates.md)) and is
  checked with F111's compact checker under F42's both-sides rule.
* **F107's 33** were already rewritten by F111, so F117 covers F85's 9 and
  F94's 20.
* **Sources** are looked up by hash in F114's inputs.
* **Forgery.** One per source file: a cover mapped to a representative with
  a different signature.

## Results

| source | certificates | accepted | forgery | bytes before → after | check CPU |
|---|---:|---:|---|---|---:|
| F85 (family 2) | 9 | **9** | rejected (representative with a different signature) | 12.2 MB → **0.61 MB** (19.9×) | 247.9 s |
| F94 (assembled-split inputs) | 20 | **20** | rejected (same) | 6.1 MB → **1.45 MB** (4.2×) | 864.4 s |

* **All 29 compact certificates are accepted, and both forgeries are
  rejected.**
* **Check cost** matches the original checks (F108: F85 238.6 s, F94
  745.1 s) within load noise. The checker re-derives the covers anyway.
* **All class-representative certificates now exist in compact form:**
  F85 0.61 MB, F94 1.45 MB, F107 2.7 MB (F111), F113 2.7 MB. The original
  files total 40 MB.
