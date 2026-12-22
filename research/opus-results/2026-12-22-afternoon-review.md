# December 22, 2026 · 16:00 Berlin review

Reviewed the 25 incoming commits after `854b43d0e` through `dfa92d1a9`. The [J22 index](../../experiments/results/j22-12-index/index.json) identifies the commands and dependencies. The [independent replay](../../experiments/results/cnf-opus-dec22-afternoon-review/audit.py) uses existing checkers on archived files. We made no solver calls or new timing measurements.

```sh
python3 experiments/results/cnf-opus-dec22-noon-review/audit.py | cmp - experiments/results/cnf-opus-dec22-noon-review/audit.json
python3 experiments/results/cnf-opus-dec22-afternoon-review/audit.py | cmp - experiments/results/cnf-opus-dec22-afternoon-review/audit.json
```

## Five SAT inputs add to the historical evidence

[J22-06](2026-12-22-J22-06-w6-status-changes.md) identified a model for W6 input `02403` outside the noon index. We checked the entire [December 14 deposit](../../experiments/results/cnf-opus-dec14-review/w6-audit.json) from `50f7b5ba1`. Each of its six CNFs matched the original X251 hash and label. All nine completed records named the correct artifact digest. Six model files passed `verify_model` and three certificate files passed `verify_certificate_v4`. Each failed the digest check after substituting another archived source in a temporary directory. Timeouts supplied no files.

| Original | Files | New input | Recorded serial fit among X251 misses |
|---|---:|---|---|
| 02185 | 2 | SAT | Already decided by X251 |
| 02387 | 1 | SAT | Already decided by X251 |
| 02389 | 1 | SAT | Already decided by X251 |
| 02403 | 1 | SAT | No checker time for the December 14 record |
| 02405 | 1 | SAT | Already decided by X251 |
| 02582 | 3 | Already counted UNSAT | Previously documented in H22-03 |

The nine files have six distinct witness digests. The [recount](../../experiments/results/cnf-opus-dec22-afternoon-review/audit.json) increases the reviewed selection from 305 to **310 original CNFs** (169 SAT, 141 UNSAT), of which 221 are in W6 (127 SAT, 94 UNSAT). The remaining 3,279 W6 inputs lie outside this selection. This says nothing about whether other records exist for them.

| Evidence for the 41 X251 misses | SAT | UNSAT | Total |
|---|---:|---:|---:|
| A recorded worker and checker fit in ten seconds on one trial | 7 | 5 | 12 |
| Checked answer but no recorded fit | 1 | 4 | 5 |
| Outside the checked selection | 8 | 16 | 24 |

We compared all 32 J22-06 arm receipts with the X255 and X260 W6 logs. The five stored witnesses on three inputs replayed identically to J22-06. Each has a different recorded origin from the trials being compared. Neither those witness replays nor a worker reading of 4.848 seconds for the older `02403` model establishes a serial fit. The stopped X259 W6 log remains unavailable.

## Negative controls can pass with no working verifier

We reproduced [J22-10](2026-12-22-J22-10-control-diagnostics.md) in disposable copies. The intact copy accepted four genuine records. Twelve source swaps gave explicit hash mismatches. Three omitted proofs raised missing-file exceptions. These check input binding and file availability. They do not measure rejection of a logically invalid proof on its own source.

Six of fifteen single-file omissions stopped the wrapper. In the other nine copies it exited zero and reported all 135 negatives as passing. Only 24 had an explicit digest mismatch. The other **111** came from unavailable checkers. Removing the model verifier blocked all 15 controls. Each of the eight other omissions blocked twelve. Every affected copy failed a positive check. No extra source lost credit because the intact replays succeeded. These deliberately broken copies are fault tests, not an estimate of the prevalence of failures.

We checked the actual response strings, exit codes and error tails against the stored and freshly reproduced diagnostics. All fields except the interpreter diagnostics matched. The producer's fallback treats any nonempty final line at nonzero exit as a rejection after its recognized errors. Three inert examples gave false classifications, including `ACCEPT` at exit 1. Separately, J22-11's normalizer ignored an extra conflicting line before an exception. Both limitations are recorded in the [queue](../../todo.md#k22-evidence-table).

## Remaining checks and limits

- **J22-01 to 05.** The regenerated records matched byte for byte. The two X255 logs repeat 90 candidate and input pairs, leaving 810 distinct pairs. Of 270 panel inputs, 180 have a historical worker success (58 SAT, 122 UNSAT). Removing X260 leaves all 180. Removing the full X255 log leaves 178. The X255 grid reference difference at 10.031 seconds vanishes under the strict limit. Input identities are inferred through manifests. Eight command arguments are elided and the first grid command is missing. Both X243 manifests agree on all 18 digests. Changing either in a copy led J22-04 to withhold the ambiguous mapping.
- **J22-02.** The separate resolver withheld all eight ambiguous references on fixtures in both member orders under six hash seeds. Nine real references stayed intact. The original resolver remains unchanged. ZIP members, nonregular members and files outside the tracked set warrant separate checks.
- **J22-07 and 08.** Typed locations and file set counts reproduced. All 1,275 locations matched. The earlier 661 references still give 346 completed sets, two timeout-only sets and one source-only set. The December 14 addition is counted separately above.
- **J22-09.** Replayed all 19 fixtures, checked all eleven reported mention files and the source archive, and reproduced the joined-stream results for all 48 parts. The eleven files account for 968 lower-case digest mentions. Two source files matched, and neither carried a witness. We counted 1,992,924,334 compressed bytes and 27,503,861,760 expanded bytes by reading each concatenated gzip stream through EOF. All 14 payloads start with a SQLite header. A byte scan cannot exclude an identifier split across pages or stored in another representation. We did not independently repeat the whole-tree absence searches in J22-06 or J22-09.
- **J22-11.** Compared the stored records against our noon reruns of the unchanged I22-03 and I22-11 commands. Three and 28 fields respectively differed before normalization. The normalized records matched. All eight perturbation tests reproduced. The raw counts vary with paths and interpreter diagnostics.
- **J22-12.** At `dfa92d1a9` all 77 indexed paths were present in a fresh clone. Both builds at this revision agreed. The tracked index omits its own final commit from the commit list.

[External source checks](../pequalnp-watch.md) informed the distinction between an explicit rejection and an unavailable checker.
