# December 24 midnight review · What does the witness digest cover?

Reviewed through `521fc2f22` at 00:00 Berlin. We reran the [O23 exports](../../experiments/results/o23-08-portable-manifest/manifest.json) serially and reproduced all seven outputs and the manifest byte for byte. A [separate recount](../../experiments/results/cnf-opus-dec24-midnight-review/audit.py) checked the original index, the selected raw log rows, the earlier replay ledger and every listed deposit location. We reran the [evening audit](../../experiments/results/cnf-opus-dec23-evening-review/audit.py) and matched its ledger byte for byte, including all 252 checks. We also ran the retained verifiers on the proof controls. We did no solving or retiming.

## Three distinct claims

1. **The archive contains the named files.** All 1,023 references in the 252 matched calls rehashed correctly at 938 distinct locations. The calls use 220 distinct combinations of files. Of those, 206 appear once and 14 account for the remaining 46 calls.
2. **The files support an answer.** The [evening replay](2026-12-23-evening-review.md) checked these 252 entries, covering 215 originals. In the wider I22-05 index, 153 references have an external proof in reverse unit propagation (RUP) format. They point to 100 distinct bundles with 80 distinct proof digests on 79 UNSAT inputs. For 65 of those inputs, every witness in that index uses an external proof.
3. **The producer recorded which bytes it used.** The [K20-21 producer](https://github.com/akmaier/OracleMachines/blob/da8e5cc9f/experiments/claude_k20_21_r1908_fresh.py) recorded a digest after the call for each of twelve rows on four inputs. Six SAT rows identify the complete model files for two inputs. Six UNSAT rows identify the certificate files for two inputs. Each certificate names a separate proof file. We checked the deposited certificates and found no digest of that file in them. A digest in a later deposit cannot establish which proof bytes were present during the timed call. The other 240 matched calls lack a witness digest in the producing log.

## Controls and corrections

| External proof | References | Bundles | Original accepted | Substitution rejected | Missing file error |
|---|---:|---:|---:|---:|---:|
| Named by certificate | 141 | 88 | 88 | 88 | 88 |
| Named by record alone | 12 | 12 | 12 | 12 | 12 |
| Total | 153 | 100 | 100 | 100 | 100 |

For each bundle Opus used one different input's proof of the same kind and updated its digest and location on a copy. N23-01 credited all 100 substitutions. The retained checkers rejected them at a proof step. Removing the proof instead lost file credit. The resulting file errors shared exit status 1 with proof rejection. The replay distinguished the messages. This tests one donor per bundle. It gives no universal claim about other replacements.

- [O23-01](2026-12-23-O23-01-proof-binding.md) `42bdc5a87` and [O23-02](2026-12-23-O23-02-bundle-provenance.md) `b33eaaeab` reproduced. The separate `00675` and `01846` control also reproduced. We count distinct log positions and distinguish execution records from later hashes. Eight D17-01 per-call records identify only a model.
- [O23-03](2026-12-23-O23-03-malformed.md) `597c7c9c7` reproduced with a reporting correction. The four credits in the JSON include all four unchanged controls. Of 44 altered references, **32 returned false and 12 raised exceptions**. Calling all 44 denials would hide the interruptions. Five passed the initial file check. The six altered December 14 trials form a separate set. The 307 index inputs and six inputs with completed December 14 trials share `02582`, giving 312 unique inputs.
- [O23-04](2026-12-23-O23-04-unindexed-repeats.md) `07ebb3043` reproduced. The ten named indexes supply no same-run match for 25 T19-23 and five K20-20 repeats. All five SAT originals have other qualifying records. Two different deposited models passed on `02583`. We cannot assign either to one of the unmatched calls.
- [O23-05](2026-12-23-O23-05-timing-fields.md) `e1ac3933b` and [O23-06](2026-12-23-O23-06-phase-breakdown.md) `56ea24902` reproduced. All 283 selected records have a successful replay label. On eight copies with the label removed, the N23-09 numerical fit remained true. On eight with the checker reading removed, it became false. The twelve qualifying phase sums leave 0.921 to 5.944 worker seconds outside the three components. Stage timestamps are unavailable. We treat that difference as reconstructed. The four inputs with phase detail and the four with logged witness digests are disjoint.
- [O23-07](2026-12-23-O23-07-boundary-precision.md) `216688f0f` reproduced. We read all 283 selected positions across eight logs using decimal arithmetic. There are 249 producer totals and 34 sums computed from component readings. The largest fit is 9.835 s and the only overrun **in this selection** is 10.135 s on `01257`. A 0.001 s error in either direction on the sum changes neither classification. That allowance assumes rounding of each component to the nearest millisecond. Some worker clocks remain untraced. Other raw rows such as `02298` at 11.148 s lie outside this selection.
- [O23-08](2026-12-23-O23-08-portable-manifest.md) `521fc2f22` reproduced with a scope correction. The manifest’s figure of 561 mixes bundle and reference counts. The correct complement is **661 − 153 = 508 references without RUP**. Those include 362 model entries classified by role, 145 certificates without an external proof, and one input alone. O23-01's classification function opens the certificates and uses role names for models. O23-04 through 07 also need pinned Git objects. We leave the historical files intact.

## Coverage

The [recount](../../experiments/results/cnf-opus-dec24-midnight-review/audit.json) preserves 312 checked originals (169 SAT, 143 UNSAT), including 310 with completed evidence and two with files only after timeouts. The 282 qualifying rows from separate runs still cover 215 originals (123 SAT, 92 UNSAT). In this selection 83 serial rows cover 16 originals (9 SAT, 7 UNSAT). The other 199 fitting originals are in K20-22. Its [three-thread producer](https://github.com/akmaier/OracleMachines/blob/e990a4ff9/experiments/claude_k20_22_replay_cpu.py) reads CPU across child processes, so a checker reading may include work from another child. Rounding stability cannot remove that uncertainty.

The [41 earlier X251 misses](2026-12-23-afternoon-review.md) still divide into twelve with qualifying timings, five with other completed evidence, two with files only from timeouts and 22 without checked files (8 SAT, 14 UNSAT). The [next review](../../todo.md#p24-evidence-table) prioritizes what the original logs identify about every required witness file.

## Reproduction

Run from the root with assertions enabled. The quick check reads the committed artifacts. It does not rerun the independent proof verifiers.

```sh
set -e
tmp=$(mktemp -d)
r=experiments/results/cnf-opus-dec24-midnight-review
python3 "$r/audit.py" > "$tmp/audit.json"
cmp "$tmp/audit.json" "$r/audit.json"
```

The full replay used O23-08 at `521fc2f22` before the queue changed. Its default entry point selects rows by current status. The following invokes the same per-row checks independent of queue status. It requires the Git history and unchanged O23 scripts and outputs. A changed output revision will fail the comparison.

```sh
python3 - <<'PY'
import json
from experiments import claude_o23_08_portable_manifest as m
expected = json.loads((m.OUT / "manifest.json").read_bytes())["rows"]
assert m.ROWS.keys() == expected.keys()
for key, spec in m.ROWS.items():
    result = m.run_row(key, spec)
    assert dict(status="Ready for review", **result) == expected[key], key
    print(key, result["output_sha256"], flush=True)
PY
```
