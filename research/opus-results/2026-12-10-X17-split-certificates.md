# X17: split certificates in the verifier

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X17 (measured alternative after X7 / X15).

## The new kind (`verifier/verify_certificate_v3.py`; v1 and v2 unchanged)

**Format.**

* oracle-cert-3 adds `kind: "split"`:
  * `sep`: distinct source variables, at most 16;
  * `cases`: one entry per σ, each with `sigma` (one literal per sep variable, in sep order), `clauses` (0-based indices into the source's DIMACS clause list) and `sub` (a certificate of any oracle-cert-1 kind, with RUP lines inline).
* Every other format and kind is handed to v2, which hands oracle-cert-1 to v1.

**Rule.**

* The sigmas must be exactly the 2^s assignments of sep, each once.
* Each case's sub-certificate must refute the listed source clauses plus σ's units, under v1's own check for its kind.
* Nested splits are rejected.

**Soundness.**

* Each sub-CNF is contained in F ∧ σ. So a refutation of it shows that F ∧ σ is unsatisfiable.
* Any total assignment satisfying F agrees with exactly one σ on sep, and would then satisfy that case's sub-CNF. That is a contradiction.
* The checker reads only the hash-checked source bytes and the certificate.

## Part 1: tamper suite (X7 composition: Tseitin mod 3, v = 6, ⋈ mto PHP(7, 3), s = 2; seed 17017)

| edit | accepted | reason |
|---|---|---|
| none (valid split certificate) | **yes** | — |
| drop a case | no | sigmas cover 3 of 4 assignments |
| duplicate a case (replacing another) | no | repeated sigma |
| swap two cases' sub-proofs | no | lemma not RUP |
| keep only half of a case's clause list | no | lemma not RUP (the proof needs dropped clauses) |
| clause index out of range | no | index out of range |
| sigma out of sep order | no | sigma does not assign sep in order |
| nested split | no | nested split |
| sep variable not in source | no | sep variable not in source |
| one literal of one proof line flipped | no | lemma not RUP |
| reorder cases (harmless) | **yes** | — |
| every case lists all of F's clauses (harmless) | **yes** | — |

* **9 / 9 harmful edits are rejected, each at the rule meant to catch it, and 2 / 2 harmless edits are accepted.**
* The clause-dropping edit would be sound to accept, because the proof is checked against the reduced sub-CNF. Here it was rejected, because the proof uses dropped clauses.

## Part 2: X15's streams with split certificates (seed 15015, 40 queries each)

* **Strategies**, run in the same process:
  * **split:** compiled cache; for an UNSAT query, a split certificate referencing the cached per-σ RUP proofs, with no lifting;
  * **compiled:** X15's lifted whole-source RUP;
  * **direct:** CDCL on F.
* Every answer is checked on F's bytes, and all verdicts agreed in all four streams.
* W74's load test was running on the machine at the same time. The three strategies are interleaved per query, so they share the load.

| A size, stream | split | compiled (lifted) | direct | split's checking CPU |
|---|---|---|---|---|
| v = 8, reusable | **1.93 s** | 2.42 s | 2.17 s | 1.24 s |
| v = 8, fresh (no reuse) | 11.9 s | 12.7 s | **4.41 s** | 2.04 s |
| v = 12, reusable | 4.19 s | 5.69 s | **3.55 s** | 3.32 s |
| v = 12, fresh | 14.8 s | 16.5 s | **5.13 s** | 3.53 s |

## Findings

* **Splitting removes the lifting overhead.**
  * It is 20–26 % cheaper than X15's lifted closure on reusable streams, and about 10 % cheaper on fresh streams.
  * Its checking costs 1.2–3.5 s over 40 queries.
* **First crossing against direct CDCL.** At v = 8 on the reusable stream, compiled-plus-split is cheaper than CDCL on F (1.93 vs 2.17 s), which X15's lifted closure never achieved.
  * At v = 12 it still trails (4.19 vs 3.55 s). The cost is now dominated by checking the cached per-σ RUP proofs, whose total length exceeds CDCL's own trace on F.
  * The next step is to use the components' **structural** certificates as sub-certificates: `linear_modq` for Tseitin, `capacity_hall` for the totalizer, both verified per conditioned component in X7. That replaces the long RUP proofs. v3 already accepts any v1 kind as a sub-certificate.
* **Without reuse, split equals cold rebuilding**, and direct CDCL remains about 3× cheaper.

## Files

* Verifier: `verifier/verify_certificate_v3.py`
* Code: `experiments/claude_x17_split_certificates.py`
* Result: `experiments/results/x17-split-certificates/run.json`
