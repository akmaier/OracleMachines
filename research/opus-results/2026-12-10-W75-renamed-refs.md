# W75: certificates with renamed references

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W75.

* **New checker:** [`verifier/verify_certificate_v2.py`](../../verifier/verify_certificate_v2.py)
  (format `oracle-cert-2`). `verify_certificate.py` is unchanged.
* **Experiment:** [`experiments/claude_w75_renamed_refs.py`](../../experiments/claude_w75_renamed_refs.py)
* **Command:** `python3 -m experiments.claude_w75_renamed_refs`
* **Output:** [`run.json`](../../experiments/results/w75-renamed-refs/run.json)

## Format and soundness

In `oracle-cert-2`, a `capacity_hall` hole may reference a proof-carrying
hole i by a renaming instead of listing its clauses. There are two forms:

* `"aux_offset": d`: hole i's literal variables map position by position
  to this hole's; every other variable v maps to v + d.
* `"rename_to": [...]`: the image of each of hole i's local variables, in
  increasing order.

**How it is checked.** The checker builds the image of hole i's clauses
under the map and then calls **v1's unchanged `check_capacity`** on the
expanded certificate. v1 then requires that:

* every clause is in the source;
* both holes have the same canonical form: hole literals numbered in
  order, other variables by first occurrence.

A map that is not a renaming, merges variables, misaligns the hole
literals or leaves the source is therefore rejected by v1's own code.
**Soundness is that of `oracle-cert-1`.** The format only saves bytes.

## Results

* **Certificates:** 47 in all.
  * W70 decision-list commander certificates: k = 2–4, n = 8–128.
  * W63 explicit commander certificates: n ≤ 64.
  * W66 binary, product, bimander and Sinz certificates: n = 8–128.
* **Both formats verify for all 47.**
* **Every reference took the `aux_offset` form.** The generators allocate
  each hole's auxiliaries as one shifted block.

| | v1 | **v2** |
|---|---|---|
| total bytes (47 certificates) | 87.1 MB | **11.7 MB** (7.5× smaller) |
| total verify CPU | 36.9 s | 36.5 s |

| certificate | v1 bytes | v2 bytes |
|---|---|---|
| W70 commander k = 4, n = 128 | 28.6 MB | **1.4 MB** (20×) |
| W70 commander k = 4, n = 64 | 6.7 MB | 0.46 MB |
| W63 commander k = 4, n = 64 | 8.8 MB | 2.5 MB |
| W66 binary n = 128 | 2.5 MB | 0.29 MB |
| W66 Sinz n = 128 | 1.1 MB | 0.28 MB |

* **Verify time is unchanged.** The expanded clauses are checked as
  before, so only storage and transfer shrink.
* With W70's short proofs, a certificate is now dominated by the source's
  pigeon clauses plus one hole: 1.4 MB for an 894k-clause CNF.

## Mutations

All mutations were applied to W70's commander k = 2, n = 8.

| mutant | result |
|---|---|
| control, `rename_to` form | verified |
| control, `aux_offset` form | verified |
| two `rename_to` targets swapped | **rejected** |
| non-injective `rename_to` (two variables to one) | **rejected** |
| `aux_offset` one too large | **rejected** |
| a target outside the source | **rejected** |

* All four mutants were rejected with "local clause not in source": the
  renamed clauses left the source before the canonical-form comparison
  ran.
* **A renaming that stays inside the source but breaks isomorphism was
  not constructed.** The canonical-form comparison is v1's existing ref
  check, but it was not exercised by a v2 mutant here.
