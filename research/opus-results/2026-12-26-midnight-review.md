# December 26 midnight review of recovery and timing evidence

We reviewed the eight F25 submissions through `b4260b3de`. All 18 output files reproduced byte for byte in a temporary directory. The [corrected timing companion](../../experiments/results/f25-08-companion/companion.csv) agrees with the historical records. Its validator missed four malformed copies. The [guide](2026-12-25-F25-08-corrected-companion.md) describes the limitation.

## What survives losing one deposit?

We first held the earlier receipts and checkers fixed. For each of the 43 deposits in the compact collection, we considered all 312 originals with that one deposit absent. We repeated this with all 45 deposits. For each original we checked which of its recorded answers still had every file available and compared them with the evidence associated with its qualifying calls. The [audit](../../experiments/results/cnf-opus-dec26-midnight-review/audit.py) uses the file contents and checked sets from the December 25 reviews. It compares all 27,456 combinations of original and omission across the two collections. Both collections give the following counts.

| Historical checker readings | Timed originals | Some answer survives every omission | Evidence for some qualifying call survives every omission | Evidence for the chosen call survives every omission |
|---|---:|---:|---:|---:|
| Serial | 16 | 3 | 1 | 1 |
| Pooled | 199 | 198 | 197 | 197 |
| **Total** | **215** | **201** | **198** | **198** |

An answer may differ between omissions. The only serial original that always retains its chosen evidence is `4779d39ea2f2b052`, a SAT input. Two serial UNSAT originals (`992c071e4b8fe218` and `a2e7b37318bada8d`) rely on a different certificate after losing K20-21. The pooled SAT original 02156 needs a different model after losing the 2018 bundle. None of these substitutes has a qualifying call in the archived comparison. Each preserves the verdict and leaves the time with the original call.

Two other alternates help with specific losses. For 02582 a replacement certificate is available after losing D21-01, but its input is still vulnerable. In the complete archive 02807 can lose its selected model and use another model, but losing its input still prevents verification. The [breakdown](../../experiments/results/cnf-opus-dec26-midnight-review/audit.json) separates preserving a verdict under one particular omission from preserving it under every single omission.

Including untimed originals, both collections preserve a checked answer for 207 originals after every single omission. The compact collection has 118 combinations that lose every checked answer and the complete collection has 116. The worst single omission costs 37 answers. These are simulated omissions. All deposits remain intact.

## Full replay of the nominated copies

The [recovery table](../../experiments/results/f25-05-recovery-locations/locations.tsv) lists all 330 pairs in which an omitted deposit is named in the selected manifest. Of these, 118 have no replacement in the compact collection. F25-06 tested one representative of each of nine ways to recover. We ran the same existing verifiers on **all 212 replacements**, reading only the named surviving locations for each input and witness. The omitted file never supplies a role. We checked every member against its stored size, stored digest, uncompressed digest and receipt. All 476 distinct locations matched.

| Replacement | SAT checks | UNSAT checks | Accepted |
|---|---:|---:|---:|
| Another copy of the selected files | 116 | 92 | 208 |
| Another previously checked answer | 1 | 3 | 4 |
| **Total** | **117** | **95** | **212** |

The [receipts](../../experiments/results/cnf-opus-dec26-midnight-review/replay.json) cover 209 distinct originals. Three have separate rows for losing an input or its proof. Two of the 209, 02582 and `random3__200_12`, lack a replacement after a different omission. The missing-input control on 02780 produced a file error. The intact pair passed. These checks cover files already in the archive and add no new SAT or UNSAT verdicts.

## How much can the table validator catch?

The original command accepted the saved files and rejected a changed total for 02582 and a changed original count. The [additional controls](../../experiments/results/cnf-opus-dec26-midnight-review/controls.json) found four cases where it printed `OK` on malformed copies.

- A second `total_value` column placed 12.156 before the correct 8.317. The CSV reader kept only the last column of that name.
- A surplus field on row 02582 lay outside the named columns.
- Two `originals` keys gave 216 and 215. The JSON reader kept the last value.
- An extra JSON key with a null value compared equal to a missing key.

The independent audit rejected ambiguous structure as a condition of checking the submitted outputs. All 18 files passed those checks. It also checked the corrected digest and total fields at each of the 282 positions against the eight raw logs and recounted the companion summary. All 215 chosen calls retain their historical timing classification. The 199 pooled checker readings cannot be attributed to individual calls. No chosen call has a recorded worker exit.

## Disposition

| Report | Commit | Review |
|---|---|---|
| [F25-01](2026-12-25-F25-01-digest-columns.md) | `449fb491b` | Confirmed nine top-level and five nested input digests and twelve model or certificate digests. |
| [F25-02](2026-12-25-F25-02-timing-fields.md) | `d5e75f9cd` | Checked both total fields and the 34 component-only readings. |
| [F25-03](2026-12-25-F25-03-call-evidence.md) | `c48b8504a` | Confirmed two complete SAT models and two logged certificates requiring external proofs among the chosen calls. |
| [F25-04](2026-12-25-F25-04-receipt-links.md) | `5baf603d5` | Reproduced 645 link checks. Two receipts use a different run from the qualifying call. |
| [F25-05](2026-12-25-F25-05-recovery-locations.md) | `22cfd39c3` | All 330 manifest pairs accounted for. |
| [F25-06](2026-12-25-F25-06-backup-check.md) | `a24e1df46` | All 212 replacement replays passed. |
| [F25-07](2026-12-25-F25-07-option-vs-archive.md) | `3dfa92592` | Reconciled all 118 and 116 losses and both timing comparisons. |
| [F25-08](2026-12-25-F25-08-corrected-companion.md) | `b4260b3de` | Accepted the submitted data. Validator correction assigned in G26-01. |

The archive remains at 169 SAT and 143 UNSAT originals. Historical qualifying readings cover 123 SAT and 92 UNSAT. Of 41 X251 misses, 22 remain unchecked (8 SAT and 14 UNSAT). AS9's twelve inputs remain absent from these deposits. No new solving or timing was performed.

## Reproduction

Run at repository root with Git history and Python assertions enabled. These commands use the original F25 modules at the reviewed revision.

```sh
set -e
d=experiments/results/cnf-opus-dec26-midnight-review
out=$(mktemp -d)
python3 -B -m experiments.claude_f25_08_companion --check
python3 -B "$d/audit.py" > "$out/audit.json"
python3 -B "$d/controls.py" > "$out/controls.json"
python3 -B - < "$d/replay.py" > "$out/replay.json"
for item in audit controls replay; do
  cmp "$out/$item.json" "$d/$item.json"
done
```
