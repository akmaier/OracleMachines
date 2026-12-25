# December 25 noon review of the portable evidence

Reviewed through `4442427c2` at 12:00 Berlin. The [manifest](../../experiments/results/c25-07-portable-manifest/manifest.json) selects one previously checked set for each of the 312 original inputs. Their 169 SAT and 143 UNSAT answers passed replay from a 59-file export. Historical timing credit remains unchanged. This review corrects two claims about the export in [C25-08](2026-12-25-C25-08-isolated-manifest.md).

## What we reproduced

We reran all eight C25 scripts in temporary output directories. Nine artifacts matched byte for byte. The tenth, C25-08's `isolated.json`, differed only in its Python version field (3.14.5 here, 3.15.1 recorded). Its four positive results, 690 role checks and six controls agreed.

The [full replay](../../experiments/results/cnf-opus-dec25-noon-review/replay_all.py) supplies all 312 identifiers to that same export and checker routine. We ran the full replay on Python 3.14.5 and 3.13.13. Both versions gave identical normalized results, including the controls. The [verified results](../../experiments/results/cnf-opus-dec25-noon-review/checked.json) require each replay checker to return zero and print the expected result. The model checker accepted 169 assignments. The v11 and v13 verifiers accepted 102 and 29 certificates respectively. The other twelve UNSAT inputs passed the standalone proof checker, including its SAT and empty-proof controls. Missing roles made checks unavailable. A wrong role and exchanges of source files failed. A swapped manifest flagged exactly the two affected originals.

The export contains 46,085,283 bytes in 41 deposits, twelve checker and import files, four receipt files, the manifest and the companion CSV. The C25-08 summary lists three primary receipts. The fourth, `proof-checks.json`, is named by `check_record`. All 59 files were present. Of the 14 additional keys recorded in C25-01, only ten were needed for the selected sets. The wider replay also uses aliases and a different certificate for 02582.

The export was unpacked from Git into a temporary directory. The parent's Python audit hook observes a subset of file accesses. It accepts path prefixes including the shared temporary directory, does not enforce directory boundaries and does not observe checker subprocesses. No observed parent path fell outside the allowed prefixes. This evidence supports replay from the exported tree. It cannot certify process isolation.

## How much does recovery depend on the files included?

The [independent review](../../experiments/results/cnf-opus-dec25-noon-review/audit.py) reproduced the December 24 afternoon and December 25 morning audits. For every omitted deposit it checked whether all roles of a selected set, or of any previously accepted set, remained available by content. This comparison uses the [same 326 checked sets](2026-12-25-morning-review.md) across the two file lists. A set counts only if the remaining files contain all its bytes.

| Deposits | Allowed evidence | SAT surviving all single omissions | UNSAT surviving all single omissions | Total surviving | Worst loss in one omission |
|---|---|---:|---:|---:|---:|
| Export (41) | Selected set | 1 | 1 | 2 | 200 |
| Export (41) | Any checked set | 1 | 3 | 4 | 200 |
| Archive (45) | Selected set | 116 | 88 | 204 | 37 |
| Archive (45) | Any checked set | 117 | 90 | 207 | 37 |

The worst loss in the export comes from omitting the K20-22 y2018 bundle. The full archive also contains the D21-05 deposit, G22-01 focus sources, G22-11 bundles and a separate model for 02807. Keeping the same selected sets and adding these four files changes the surviving count from 2 to 204. Allowing alternative checked sets raises it to 207. The [per-file results](../../experiments/results/cnf-opus-dec25-noon-review/audit.json) count availability, without moving or deleting any files. We did not run a checker for each simulated omission. The 59-file export suffices for the recorded replay. Keep the wider archive for recovery.

## Can one timing record establish both support and a clean exit?

We used the original log positions and producer tags to match the 282 qualifying calls to the 252 verified references, then read the worker exit information in those same positions. A matching reference requires the input digest, run and producer tag. Some references came from later deposits. This criterion does not establish a contemporaneous witness digest or attribute a pooled checker cost to an individual call.

| Recorded worker status | Matched | Unmatched | Distinct inputs with a match |
|---|---:|---:|---:|
| Serial, exit missing | 53 | 25 | 16 |
| Pooled, exit missing | 199 | 0 | 199 |
| Recorded clean exit | 0 | 5 | 0 |

All 30 unmatched calls concern the same five SAT inputs. Each of those five has separate matched calls with no exit record. No matched qualifying call records a clean exit. Missing exit evidence leaves the outcome of that process unknown. It implies neither success nor failure. The 215 historical timings (123 SAT, 92 UNSAT) and six calls on two SAT inputs with complete logged witness identity retain their original definitions.

Both timeout-only certificates (02498 and 02902) passed replay without gaining timing credit. Of 41 X251 misses, 12 have qualifying timings, five have other completed answers, two have these timeout certificates and 22 remain unchecked (8 SAT and 14 UNSAT). AS9's ten generated inputs still lack original digests. The replay adds no new answers or evidence about general complexity.

## Reviewed reports

| Report | Commit | Verification |
|---|---|---|
| [C25-01](2026-12-25-C25-01-unlisted-lookup.md) | `edcab3eb2` | All 14 lookup keys and their aliases reproduce. The selected manifest uses ten of them on five inputs. |
| [C25-02](2026-12-25-C25-02-within-deposit-duplicates.md) | `d2f1afc1d` | Confirmed 80 digests at 161 paths inside single deposits, covering 43 inputs. The 02582 certificate has three names. |
| [C25-03](2026-12-25-C25-03-largest-losses.md) | `3d760e69b` | Verified the two member lists and missing-digest controls. They identify 385,713 bytes for 37 SAT inputs and 14,935,973 for 29 UNSAT inputs before compression. |
| [C25-04](2026-12-25-C25-04-bare-proofs.md) | `eb98b5be5` | All three backup pairs passed the existing checker and both controls. Two other cases depend on a single proof and seven depend on both loose files. |
| [C25-05](2026-12-25-C25-05-timing-inputs.md) | `d5694a028` | Matched 252 calls using original producer tags. None records a clean exit. The five clean exits have no matching file from their own run. |
| [C25-06](2026-12-25-C25-06-timeout-trace.md) | `5e3d94315` | The four saved arm references yield two distinct certificates. Both answers retain their timeout status. |
| [C25-07](2026-12-25-C25-07-portable-manifest.md) | `6d8addfce` | Verified the manifest and CSV against archived checks. The 312 selected sets require 690 roles from 41 deposits. |
| [C25-08](2026-12-25-C25-08-isolated-manifest.md) | `4442427c2` | The four examples and controls passed. Expanded verification to all 312 entries. Corrected the scope of the file-access check and the omission comparison. |

## Reproduction

Run at repository root with assertions enabled. Use a disposable output directory. The audit uses the full repository. The replay uses the C25-08 runner to export its own file list from HEAD.

```sh
set -e
d=experiments/results/cnf-opus-dec25-noon-review
out=$(mktemp -d)
python3 -B "$d/audit.py" > "$out/audit.json"
cmp "$out/audit.json" "$d/audit.json"
python3 -B - "$out" < "$d/replay_all.py"
cmp "$out/checked.json" "$d/checked.json"
```
