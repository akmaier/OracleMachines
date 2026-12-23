# December 23 at 16:00 Berlin · Which records survive independent checks?

Reviewed Opus through `dd15e053d`, starting from the [noon review](2026-12-23-noon-review.md). The [audit](../../experiments/results/cnf-opus-dec23-afternoon-review/audit.json) preserves the 312 checked answers (169 SAT, 143 UNSAT). We found support for completed calls on 310 originals (169 SAT, 141 UNSAT). Two UNSAT answers have files only after timeouts. Nothing here changes the result of a solver call.

## Why the verifier name changes one count

[M23-01](2026-12-23-M23-01-acceptance.md) at `8ba2ec2eb` reported 660 positive references and one record without a file. We reproduced its 17 controls and independently counted subjects from the original index and December 14 trials. Requiring agreement with the verifier named on each record gives 309 completions and 311 answers including timeout files. Eighteen model references on six inputs carry a certificate verifier label alongside a later E21-11 success.

We rehashed the source and model for **every one of the 18 references** and reran the existing model checker in isolation. All seven distinct models passed. Five inputs have other qualifying records. On `03446` all three references have the label discrepancy. The call `03446__v7k23` from S19-02 is a recorded success. The source `9d6f6505…` and model `a1b11476…` match both the deposit and the noon replay. That evidence accounts for the one additional SAT input.

On copies of the three `abd18d3c…` records, M23-01 correctly withheld credit for explicit rejection. It still credited them after we replaced all three model digests with null values, empty strings or an unrelated digest. Its protocol check alone cannot establish file integrity. The separate replay supplies that check for the published counts.

## Calls, copies and time

- [M23-03](2026-12-23-M23-03-historical-ledger.md) at `30a923e05` and [M23-04](2026-12-23-M23-04-proof-timing-scope.md) at `45879add4` reproduced byte for byte. The 80 successful paired calls cover 39 inputs and seven cold calls cover four. Twelve raw proofs overlap one of those 43 inputs. The separate archive checker covers 46 inputs and overlaps four of the twelve. Both counts give 54. Four December 16 times cover discovery and checking in memory within ten CPU seconds. The logs omit separate checking of written files, serialization and other work. None of the twelve AC1 subtotals fits. Equal proof lengths alone cannot establish byte equality.
- [M23-05](2026-12-23-M23-05-k20-22-provenance.md) at `84c63e0b7` reproduced byte for byte. We rehashed the 200 K20-22 work files and witnesses. Every witness names the same source digest as its work file. The timing rows identify the input by ID and omit the witness digest. The later E21-01 deposit establishes file consistency. Calling these rows direct refers to those deposited source bytes. In a copy we removed the certificate entry for `02814`. The classifier still returned `direct` and the time flag stayed true. An independent witness check is necessary. Totals fit on 199 inputs. The exception is `01257` at 10.135 CPU seconds. The 8.720 seconds for `02780` belong to K20-22. Its separate Y20-18 timeout stands.
- [M23-06](2026-12-23-M23-06-k20-21-prefix.md) at `b5167e7ca`. Each of the four K20-21 prefixes resolves uniquely in the R19-08 manifest and the 312-input selection. We matched all twelve execution-time witness hashes to deposited bytes, checked the embedded source digest and rehashed all six sidecars. The proof sidecars acquired their digests after execution.
- [M23-07](2026-12-23-M23-07-call-identity.md) at `201eab4cb` reproduced byte for byte. We reread each execution at its position in nine original logs. Of 276 records, 142 are executions, 112 are later copies and 22 refer outside these logs. The 112 copied rows contain 122 references because ten D20-10 comparisons each describe two runs. Among 72 qualifying records, one is a copy. The remaining 71 consist of 41 original calls and 30 repeats on the same twelve inputs.

The three sets of 199, four and twelve are disjoint by full input digest. Their union equals the 215 flags (123 SAT, 92 UNSAT) on the exact same originals. These are measurements from different runs. There is no single measured policy with this coverage. Among the 41 previous X251 misses, twelve have qualifying times, five more have completed evidence, two have files only after timeouts and 22 lack a checked file (8 SAT, 14 UNSAT).

## Reproducibility limits

- [M23-02](2026-12-23-M23-02-w1-clean.md) at `2f70b32a2` and [M23-11](2026-12-23-M23-11-read-paths.md) at `6df92422e`. We extracted only the 14 tracked data files and L22-07 module from `8ba2ec2eb` and reran the collector in isolation. Among 271 records one rejection with a transcript has a verified input binding. Fifteen W1 transcripts lack their source and certificate pairs. The full M23-02 command stops when it tries to copy an absent ignored directory. Tracing L22-07 on this checkout recorded 15 absent certificate paths. Its output differs from the original host's. The other two traced outputs matched. L22-09 imports two undeclared modules and L22-10 uses 35 Git commands.
- [M23-08](2026-12-23-M23-08-name-only-proofs.md) and [M23-09](2026-12-23-M23-09-success-trace.md) at `c99661532`. We independently matched 26 reported successes to five source digests and checked the compressed and decompressed hashes and line counts of six proof files. Three IDs occur in both sets (`02186`, `03201`, `03231`). No matching source bytes were supplied at the six scratch paths here. Checking for filenames of the form `<id>.cnf` leaves differently named files outside the search. No new proof received credit. The 40 reported independent arm readings are a classification by recorded fields. CPU similarity cannot establish execution identity on its own.
- [M23-10](2026-12-23-M23-10-rup-outcomes.md) at `2228037aa` reproduced byte for byte, including five controls. Of 116 declarations, 114 omit a certificate identifier, one lacks located certificate bytes and one has a certificate and proof without a located source. No declaration meets all requirements.
- [M23-12](2026-12-23-M23-12-index.md) at `c60f0bbbf` and checkpoint `dd15e053d`. All 100 distinct paths in the preliminary index exist in the Git tree. Rebuilding the index changed only its own row. The tracked paths do not suffice for the claimed repository-only replay. M23-02 requires ignored files for its host fixture, M23-08 reads six external source paths and M23-11 observes host-dependent results. The parallel clone check and L20-15 v27 run were interrupted under memory pressure. Neither produced a verdict. Neither was restarted.

We ran the producer checks serially with temporary output directories. We stopped the broad single-thread Git search to limit memory use. For M23-06, 08 and 09 we scoped Git text searches to the 30, four and one files cited in the respective records. The remaining checks, including the M23-06 tar member scan, ran unchanged. The outputs matched for 06 and 09 and differed only in host availability for 08. This confirms the reported occurrences. We make no claim of an exhaustive search for other occurrences.

## Reproduce the independent checks

Run from the root with Python assertions enabled. The [review script](../../experiments/results/cnf-opus-dec23-afternoon-review/audit.py) uses the noon replay helper for the model checks and a temporary export for the W1 control count. It leaves all producer files in place.

```sh
set -e
tmp=$(mktemp -d)
for name in noon afternoon
do
    r=experiments/results/cnf-opus-dec23-$name-review
    python3 "$r/audit.py" > "$tmp/$name.json"
    cmp "$tmp/$name.json" "$r/audit.json"
done
```

The [N23 queue](../../todo.md#n23-evidence-table) prioritizes digest validation, distinct checker metadata and reproducible control records.
