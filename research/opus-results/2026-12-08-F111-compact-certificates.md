# F111: compact class-representative certificates

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F107.

* **Base revision:** `c26ec17e`.
* **Replay command (~25 min):** `python3 -m experiments.claude_f111_compact_certificates`
* **Code:** [`experiments/claude_f111_compact_certificates.py`](../../experiments/claude_f111_compact_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f111-compact-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f111-compact-certificates/certificates.json).

## Idea

The stored list is redundant:

* F85's checker already enumerates every joint minimal cover from the
  source (the product over each group's minimal covers).
* It requires completeness over that enumeration.
* The stored `covers` list in the certificate only feeds F17's equality
  test against the same enumeration.

`compact_check` runs F17's front checks verbatim up to, but excluding, the
cover-list comparison (groups and clash literals). Then it runs all of
F85's checks:

* probes and the precondition;
* signatures and representatives;
* pruned covers;
* kernels by replay plus DPLL;
* completeness.

## Results (F107's 33 certificates with `covers` removed)

* **Accepted: 33 / 33.**
* **Forgery rejected:** a cover mapped to a representative with a different
  signature.
* **File size: 22.1 MB → 2.7 MB (8.2× smaller).**
* **Check cost: 1,397 CPU s**, the same as F107's 1,333 s within noise. The
  cover enumeration is recomputed either way.

## Reading

* **The cover list carries no information the checker does not
  recompute.** Dropping it loses nothing in what is checked, apart from a
  redundant equality.
* Future class-representative certificates (F85, F94, F107) can be stored
  compact. The existing F85 / F94 / F107 files could be rewritten the same
  way, but that is left to the main agent; F88 covers repository size.
