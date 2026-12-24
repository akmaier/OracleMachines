# R24-03 — K20-21 and AJ11 deposit checks without work files

Task (todo.md R24-03): reproduce the repository portions of Q24-06 and Q24-07 from an empty scratch root. List each omitted host field and justify each exclusion. Compare input and witness digests for every deposited file. Keep the distinction between timeout evidence and a completed run.

Script: `experiments/claude_r24_03_deposit_portable.py`. Output: `experiments/results/r24-03-deposit-portable/deposits.json` (sha256 `3c97af2e…`, identical on rerun).

How it was run:

- Q24-06's and Q24-07's `main()` ran unchanged, each with a fresh empty directory as the scratch root.
- Their output went to a temporary directory. The historical `proofs.json` (`a553df95…`) and `unverified.json` (`23e7eebc…`) were asserted byte-identical before and after.
- The unchanged `verify_model.py` and `verify_certificate_v11.py` ran serially in temporary directories. No solver or producer was run.

**Verdict:**

- With an empty scratch root, **every repository field of both reports reproduces**: 168 leaves for Q24-06 and 758 for Q24-07.
- The only differences lie in the twelve listed host fields.
- All 38 deposited files match their recorded digests: 30 for the twelve K20-21 rows and 8 for the four AJ11 references. Every witness names its deposited input.
- The checkers accept all 10 distinct bundles.
- The twelve K20-21 rows are completed calls. The four AJ11 references are files left by killed calls.

## Reruns from an empty scratch root

| Report | Repository leaves equal | Host leaves excluded | Of those, differing |
|---|---:|---:|---:|
| Q24-06 | 168 | 69 | 69 |
| Q24-07 | 758 | 83 | 36 |

Every leaf outside the host fields was asserted equal; none differs. The excluded host fields, with the reason for each:

| Report | Field | Leaves (differing) | Why it is excluded |
|---|---|---:|---|
| Q24-06 | `rows[*].certificate.work_file` | 24 (24) | Size, digest and mtime of `SCRATCH/k2021/<tag>.cert.json`, a host file |
| Q24-06 | `rows[*].certificate.work_equals_logged` | 6 (6) | Compares that host file with the log |
| Q24-06 | `rows[*].proof.work_file` | 24 (24) | Size, digest and mtime of `SCRATCH/k2021/<tag>.rup`, a host file |
| Q24-06 | `rows[*].proof.work_equals_deposit` | 6 (6) | Compares that host file with the deposit |
| Q24-06 | `summary.certificate_equality.work_file_equals_logged` | 1 (1) | Count of the host comparison |
| Q24-06 | `summary.proof_equality.deposit_equals_work_file` | 1 (1) | Count of the host comparison |
| Q24-06 | `summary.proof_equality.work_file_mtimes` | 7 (7) | mtimes of the host files |
| Q24-07 | `inputs[*].aj11_work_files` | 56 (34) | Listing, digests and index membership of `SCRATCH/aj11/<id>__<arm>.*`, host files |
| Q24-07 | `summary.aj11_work_files` | 1 (1) | Count of those host files |
| Q24-07 | `summary.aj11_work_files_in_index` | 1 (1) | Count of host files equal to an indexed digest |
| Q24-07 | `inputs[*].w6_cert_files` | 24 (0) | Listing of `SCRATCH/w6/certs*/<id>*`; it was already empty historically |
| Q24-07 | `summary.w6_cert_files` | 1 (0) | Count of that listing (0 then and now) |

Q24-06's certificate equality with the log, its proof equality with E21-01, and its six v11 acceptances are repository results, and they reproduce. Only the comparison with the work files and their times needs the host.

## Deposited files

| Set | Records | Files | Digest = recorded = member name | Witness `cnf_sha256` = input | Other checks | Checker |
|---|---:|---:|---:|---|---|---|
| K20-21 (E21-01 `k20-21.tar.gz`) | 12 rows: 6 model, 6 certificate | 30 | 30 / 30 | 12 / 12 | The log's `witness_sha256` equals the deposited witness, 12 / 12. Each certificate names `<tag>.rup`, and E21-01 deposits it (binding: "digest first measured after the call"). | 2 models + 6 certificate bundles: all accepted |
| AJ11 (G22-02 `leftovers.tar.gz`, via I22-05) | 4 references on 02498 (3) and 02902 (1) | 8 | 8 / 8 | 4 / 4 | `oracle-cert-4` `capacity_hall` certificates that name no proof. | 2 distinct bundles, v11: `ACCEPT` |

## Completed run versus timeout evidence

| Set | Status | Count |
|---|---|---:|
| K20-21 | Completed call: the log result is `certified`, and the replay is recorded | 12 |
| AJ11 | Timeout leftover: a file left by a killed call, no credit (index stage `excluded: timeout only`) | 4 references, 2 inputs |

A deposited and accepted AJ11 certificate is a checked answer for its input. It is not a completed run. The K20-21 proofs remain bound only by the later E21-01 measurement, as Q24-06 found.

No count changes.

Reproduce from the repository root: `python3 -m experiments.claude_r24_03_deposit_portable`.
