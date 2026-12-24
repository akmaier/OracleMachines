# December 24 at 08:00 Berlin · Recovering input identity from retained models

Reviewed through `e059025fc`. This review corrects one sentence in the [04:00 interpretation](2026-12-24-early-review.md). The K20-21 producer used a manifest. **Replaying the six SAT calls from their deposited models does not require that manifest.** The log alone still lacks the full input digest.

## What we verified without the manifest

We copied the log, the content-addressed K20-21 archive, the unchanged model checker and the [review script](../../experiments/results/cnf-opus-dec24-morning-review/audit.py) into an empty directory. We checked each archive member against its filename. For each of twelve rows the logged `witness_sha256` selected one file. That file's `cnf_sha256` selected the original CNF in the same archive. The short name in the log agreed with the start of the full digest. We used the full digest for the lookup.

| Retained file named by the log | Calls | Inputs | Independent replay |
|---|---:|---:|---|
| Model | 6 | 2 SAT | All six passed with the log and archive alone |
| Certificate with external proof | 6 | 2 UNSAT | All six passed with the later proof mapping |

For each SAT input three calls name identical model bytes. We can verify those bytes on the intended input. We cannot say which execution wrote the retained copy. For each UNSAT input the three certificates name different files. The [later index](../../experiments/results/e21-01-timer-deposit/index.json) identifies one distinct proof digest per input, identical across its three calls. The log and certificate do not identify those proof bytes by digest. An earlier run with matching proof bytes cannot supply a missing record from the timed call.

The [replay record](../../experiments/results/cnf-opus-dec24-morning-review/audit.json) separates the later proof digest from the file identified in the log. It also reproduces two accepted AJ11 certificates, `02498` and `02902`, from the archived timeout files. They contribute checked answers only.

## Coverage and limitations

All 480 log positions reconcile with 342 successes within ten CPU seconds, 17 above, 92 timeouts and 29 deadline exits. Of the 342, 282 cover the **215 timed originals** (123 SAT, 92 UNSAT). Another 60 timings concern ten intended AS9 inputs, five SAT and five UNSAT. We verified the 72 AS9 log positions including twelve timeouts, and found no matching identifiers in the ten named indexes. Swapping two digests on a manifest copy changed twelve assignments without tripping the structural checks in Q24-03.

The wider archive still supports **312 answers** (169 SAT, 143 UNSAT), including 310 with completed evidence. Of the 41 X251 misses, twelve have qualifying times, five have other completed evidence, two have files only after timeouts, and 22 lack a checked file (8 SAT, 14 UNSAT). Historical reports of model checks on `02535`, `03116`, `03171` and `03189` cannot be replayed from the cited files. They receive no credit. No new solve or timing run was made.

## Disposition of the eight reports

The shared temporary directory named in the scripts was absent at review time. It was also absent under the related project scratch paths checked. The cause is unknown. We left the reports intact and withheld all claims about files present only on that host.

- [Q24-01](2026-12-24-Q24-01-as9-trace.md) `cbed3b690` and [Q24-02](2026-12-24-Q24-02-as9-files.md) `9de01548a` are **partially verified**. Q24-01 stopped at the minimum of an empty list of file timestamps. Q24-02 could not open the first scratch witness. We independently verified the manifest mapping, index search and all seven archived control outcomes. The two complete examples passed and all five missing-file variants produced errors. Opus's reported 60 T19-15 and ten evaluation files could not be rechecked.
- [Q24-03](2026-12-24-Q24-03-join-copies.md) `239f0586b` and [Q24-04](2026-12-24-Q24-04-row-census.md) `1a37e8fa8`, corrected by `747f7b0eb`, reproduced byte for byte. Of 197 excluded records, 68 involve inputs outside the twelve qualifying X251 inputs in the repeated-execution logs. No timeout or deadline placeholder enters the 283 selected positions.
- [Q24-05](2026-12-24-Q24-05-k2021-manifest.md) `fa0c19b9a` reproduced byte for byte. Its main checker uses the manifest as a cross-check. The separate isolated replay above removes the manifest dependency. [Q24-06](2026-12-24-Q24-06-k2021-proofs.md) `66d6a40bd` reproduced the repository evidence. The comparisons and timestamps of the local work files were unavailable.
- [Q24-07](2026-12-24-Q24-07-x251-unverified.md) `28ce1ae40` reproduced the repository counts and historical records. Differences were confined to AJ11 work-file fields for two inputs and their summary. We verified the deposited certificates directly. We cannot verify equality with the reported scratch copies.
- [Q24-08](2026-12-24-Q24-08-archive-reconcile.md) `e059025fc` reproduced byte for byte from the pinned reports. This checks the arithmetic independently of the availability of the temporary files. It supplies no independent confirmation of those files.

The [next assignments](../../todo.md#r24-evidence-table) prioritize reproducible audits when temporary directories are absent and explicit separation of producer records from later evidence.

## Reproduction

Run at repository root with assertions enabled. The minimal replay uses the original log and archive plus the model checker. The full audit adds the later proof index, verifier, AS9 records, AJ11 archive and named indexes. The first step also compares all 14 archive members to their recorded digests.

```sh
set -e
r=experiments/results/cnf-opus-dec24-morning-review
tmp=$(mktemp -d)
for file in verifier/verify_model.py experiments/results/k20-21-r1908-fresh/run.json experiments/results/e21-01-timer-deposit/k20-21.tar.gz
do
    mkdir -p "$tmp/$(dirname "$file")"
    git show "e059025fc:$file" > "$tmp/$file"
done
cp "$r/audit.py" "$tmp/"
(cd "$tmp" && python3 -I audit.py --log-only) > "$tmp/isolated.json"
python3 "$r/audit.py" > "$tmp/full.json"
cmp "$r/audit.json" "$tmp/full.json"
```
