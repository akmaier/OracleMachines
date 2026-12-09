# W18: negative control for W6's one-alias attempts

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W18.

* **Code:** [`experiments/claude_w18_alias_control.py`](../../experiments/claude_w18_alias_control.py).
* **Output:** [`run.jsonl`](../../experiments/results/w18-alias-control/run.jsonl)
  and [`summary.json`](../../experiments/results/w18-alias-control/summary.json).
* **Replay:** `python3 -m experiments.claude_w18_alias_control WORKDIR 6`,
  where WORKDIR is W6's prepared directory.

## Premise and setup

**Premise (W6).** A normalized source's end-to-end status does not depend
on which presentation (alias) is attempted.

**Sources.** All 345 of W6's sources with at least 2 aliases:

* 285 whose aliases' frozen-run decisions differ;
* the other 60, as controls.

**Attempts.** Every alias, 698 in all, was attempted with W6's unchanged
cold protocol on its own DIMACS bytes: a fresh process under
`RLIMIT_CPU` = 10 s, W8 → V67 → CDCL, standalone checks.

## Results (0 wrong, 0 missing)

* **Status depends on the alias for 0 of 345 sources.**
  * 696 alias attempts are certified.
  * The other 2 are both aliases of one source, open either way.
* **For all 345 sources, W6's status equals the status of alias 0**, the
  one W6 attempted.
* **The deciding route never differs between aliases** of a source (0
  sources).
* **Where the frozen decisions differed, the run differed, not the
  presentation.**
  * 297 of the sources pair a V67 alias with a W8 alias.
  * W8's frozen route declines most of them, mainly V38 controls with SAT
    or non-modular answers, and V67 decides them.
  * In the cold union, V67 certifies both aliases.

## Conclusion

The premise holds on every multi-alias source in W6's panel. Attempting one
presentation per normalized source does not change any W6 status.

This says nothing about presentations outside the panel. Signed renamings
and shuffles are not aliases under `physical_normalize` and are tested
separately (W5, W10, W12, W24).
