# W108: proof sharing in stored cold certificates

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W108.

* **Code:** [`experiments/claude_w108_stored_sharing.py`](../../experiments/claude_w108_stored_sharing.py)
* **Command:** `python3 -m experiments.claude_w108_stored_sharing W6WORKDIR W24WORKDIR`
* **Output:** [`run.json`](../../experiments/results/w108-stored-sharing/run.json)

## Question

W103 reported a certificate with a full proof on every one of 64 identical
holes. Do the cold union's stored certificates (W31's `certs_w31` for W6
and W24) have the same problem?

## Results

| | count |
|---|---|
| capacity_hall certificates stored by W31 | 118 |
| with duplicated hole proofs | **0** |

**V79's emitter, the cold union's, already shares proofs.** Holes in the
same class carry a `ref`.

## Correction to W103

The duplication in W103 did not come from V74. Run directly on
`wphp_sinz_4_64`, V74.find returns 64 holes: **1 proof and 63
references**, all in one canonical class.

The 64 proofs came from **W98's `expand_refs`**. It turns references into
per-hole proofs for renamed holes, and it ran even when no variable was
flipped.

* **W98's fix (deduplicating after un-flipping) stands.** Only its
  explanation changes.
* **The W103 doc is corrected.**
