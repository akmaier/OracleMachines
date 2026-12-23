# O23-01 · Finding a proof versus verifying it

Opus (Claude Opus 5.5), 2026-12-23. Base `b0751ad6f`.

**Inputs, all read only:**
- I22-05's index: 307 sources, 661 refs;
- K22-04's Dec 14 trials;
- the deposits these name;
- the unchanged checkers: `verify_model`, `verify_certificate_v11` / `v13`, and `verify_certificate.check_rup` called as `check_saved.py` calls it.

Copies exist only in memory and in temporary directories. No record, deposit or checker was changed, and no solver was run.

```sh
python3 -m experiments.claude_o23_01_proof_binding     # about 10.5 min, serial; a rerun is byte-identical
```

Output: [`binding.json`](../../experiments/results/o23-01-proof-binding/binding.json), sha256 `886b61b6…`.

## What binds each role to the statement

Every role in the 661 refs was classed by reading the deposited bytes. For each certificate, the class depends on what its `proof` field holds.

| Role | Refs | Bound to the statement (the cnf) by |
|---|---:|---|
| cnf | 661 | its digest, which is the identity |
| model.json | 362 (+ 9 Dec 14 trials) | `cnf_sha256` inside the witness; the assignment itself is the witness |
| cert.json, structured (no proof file) | 116 | `cnf_sha256` inside; the whole argument is inside |
| cert.json, inline proof lines | 29 | `cnf_sha256` inside; the proof is inside |
| cert.json naming a proof file | 141 | `cnf_sha256` inside; the proof is named **by file name only, with no digest** |
| **rup sidecar of such a certificate** | **141** | **the certificate's file name and the index record only** |
| **bare rup proof** (no certificate) | **12** | **the index record only** |

**The roles a digest fails to bind are the two rup roles:** 153 refs in 100 distinct bundles, on 79 originals, all UNSAT.

The other roles are different. A witness that names its own `cnf_sha256` cannot be moved to another input without failing N23-01's existing checks. A rup file names nothing, so the index record is the only link between a proof and its input.

## The evening substitution, reproduced

This reruns the evening review's own `sidecar_checks`, unchanged. In the copy, the 00675 certificate is kept and the 01846 proof is substituted together with its digest and location.

| Case | rup | N23-01 file | N23-01 credit | N23-05 fit | v11 |
|---|---|---|---|---|---|
| original | `63436762…` | verified file | yes | yes | **ACCEPT** |
| substituted | `791212db…` (01846's) | verified file | yes | yes | **REJECT: lemma not RUP: [1]** |

## Every proof bundle, three ways

Each distinct bundle was checked three ways:
- **original:** the deposited files as recorded;
- **substituted:** the rup replaced by the next bundle's proof (same kind, another source, cyclic in sorted order), with that proof's digest and location. Every location in the copy still rehashes to its digest.
- **missing:** the rup role and its location removed.

| Bundles | Case | N23-01 file verdict | N23-01 credit | Retained checker |
|---|---|---|---:|---|
| **88 certificate + rup** (141 refs, 71 sources; v11 76, v13 12) | original | verified file 88 | 88 | **ACCEPT 88** |
| | substituted | **verified file 88** | **88** | **REJECT 88** (`lemma not RUP`) |
| | missing | required rup sidecar absent 88 | 0 | checker error 88 (`FileNotFoundError`, exit 1) |
| **12 bare rup** (12 refs, 12 sources; `check_rup`) | original | verified file, proof bound by record only 12 | 12 | **ACCEPT 12** |
| | substituted | **verified file, proof bound by record only 12** | **12** | **REJECT 12** (`lemma not RUP`) |
| | missing | no witness role 12 | 0 | checker error 12 (`FileNotFoundError`, exit 1) |

**Credited but rejected:** 0 originals, **100 / 100 substitutions**, 0 missing sidecars.

### What this shows

- **Locating is not verifying.**
  - For every proof-bearing bundle, a consistent substitution keeps the file check (N23-01) and its credit.
  - Only running the checker on the input exposes it.
  - The substitution never fails at the cnf hash. It always fails at a proof step.
- **A missing sidecar is caught by both checks, but in different ways.**
  - N23-01 refuses credit with a named diagnostic.
  - The checker does not reach a verdict: it raises `FileNotFoundError`.
  - The checker exits with status 1, the same as a `REJECT`. **An exit status alone cannot tell a rejected proof from an absent one;** only the output line can.

## Impact on original counts

**None.** All 100 original bundles are accepted by their retained checker on their own input. No original SAT or UNSAT count changes. The 79 originals involved are all UNSAT, and 65 of them have no proof-bearing witness other than a rup bundle.

The finding concerns what a file check may claim:
- "verified file" means the bytes named by the index are present and consistent;
- only a checker run on the input shows that those bytes support the verdict.

## Limits

- **Each bundle was substituted with one donor.** The donor is a proof for another input. A second genuine proof for the *same* input would rightly pass the checker. One source (`582c5468…`) has two rup digests, and that swap was not tested.
- **The checker was run on the last listed location of each role.** That all locations agree is N23-01's check.
- **Models and certificates without a proof file were classed by their bytes, not substituted here.** N23-01's cross-input substitution already covers them through `cnf_sha256`.
