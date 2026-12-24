# December 24 at 04:00 Berlin · Which records describe the same call?

Reviewed through `3f53ba323`. All eight P24 reports reproduced byte for byte. We reran the [evening audit](../../experiments/results/cnf-opus-dec23-evening-review/audit.py), including its 252 checks, and the [midnight recount](../../experiments/results/cnf-opus-dec24-midnight-review/audit.py). Both outputs matched. We used the original logs and unchanged checkers. We neither ran a solver nor measured new execution times.

## What the archive establishes

A successful replay establishes that the deposited files support an answer. To attribute that evidence to a timed call, we separately asked whether the producer ran serially and whether its log identifies every required witness file. We matched observations by log position and full input digest. Each input appears once in the last two columns, on the strongest combination observed together in one call.

| Evidence on one qualifying call | Calls | SAT originals | UNSAT originals |
|---|---:|---:|---:|
| Serial, whole witness identified, replay passed | 6 | 2 | 0 |
| Serial, replay passed, incomplete or absent witness digest | 47 | 7 | 7 |
| Concurrent, replay passed, no witness digest | 199 | 114 | 85 |
| Serial repeats without a matched replay | 30 | 0 | 0 |
| Total | 282 | 123 | 92 |

The 30 unmatched calls repeat five SAT inputs with stronger records. Among the 47 serial calls with incomplete or absent witness identification, six name the certificate digest but omit the digest of its separate proof. The other 41 have witness files identified only by later deposits.

The six strongest calls are three runs each on `4779d39ea2f2b052` and `abd18d3ca409479a`. The [producer](https://github.com/akmaier/OracleMachines/blob/da8e5cc9f/experiments/claude_k20_21_r1908_fresh.py) checked the input against the manifest before each call and hashed the model afterwards. Its log uses the input name. Of all 282 qualifying rows, 14 contain a full input digest and six identify the whole witness. **No row contains both.** This is a distinction between the log alone and a replay using the pinned manifest. All 215 inputs retain their checked answers. None of these counts establishes uniform coverage or a common benchmark run.

## Reconciling the eight logs

The [independent recount](../../experiments/results/cnf-opus-dec24-early-review/audit.json) checked the log bytes against their result commits and read all 480 positions. There were 342 explicit successes within ten CPU seconds, 17 above ten seconds and 121 rows without checker readings. The raw result fields distinguish **92 timeouts and 29 deadline exits**. Thirteen overruns have a stored false flag. The other four have no flag. The earlier selection contains 283 rows, with 282 within budget and one over.

The 60 additional rows within budget all belong to T19-15. We could resolve the intended inputs of all 72 T19-15 rows using the [producer](https://github.com/akmaier/OracleMachines/blob/ad0395385/experiments/claude_t19_15_23.py) and the [AS9 manifest at the result revision](https://github.com/akmaier/OracleMachines/blob/ad0395385/experiments/results/as9-futoshiki-large/manifest.json). Size, index, clue kind and truth value select one entry. Manifest order, pair number and arm order agree for all six calls per entry. Ten intended inputs (five SAT and five UNSAT) have six successful readings each. The two remaining entries have six timeouts each.

T19-15 passes a scratch filename to its worker. Its log contains neither the full input digest nor a witness digest. None of the twelve manifest digests occurs in I22-05 or the completed December 14 trials. We give **no additional checked credit** for those ten inputs. The [next assignments](../../todo.md#q24-evidence-table) ask whether any retained files support a stronger conclusion.

## Review decisions

- [P24-01](2026-12-24-P24-01-log-witness.md) `287aefc82` and [P24-08](2026-12-24-P24-08-unknowns.md) `3f53ba323` reproduced. The [recount](../../experiments/results/cnf-opus-dec24-early-review/audit.py) matched all 282 call positions, the six full witness digests and the 252 earlier checks. Calls with a later deposit alone account for 240 rows. The two SAT originals in the first table row require the input manifest.
- [P24-02](2026-12-24-P24-02-fit-outcome.md) `795a2bcf2` reproduced with the timeout and deadline distinction above. The original success labels are exactly `model:ok` or `cert:ok`. In copies from all eight logs, N23-09 retained numerical credit after an explicit failure or a missing outcome. The producer's suffix rule accepted a failure message ending in `ok`. No original uses that message.
- [P24-03](2026-12-24-P24-03-serial-trace.md) `33a7a2caa` reproduced. We resolved the AS9 manifest identities that the report left open. The 83 selected serial calls still cover 16 originals. For the other 199, the named records supply no alternative serial checker time. Concurrent child CPU may include a sibling's work.
- [P24-04](2026-12-24-P24-04-clock-trace.md) `7a1f471e6` traced the event clocks in the pinned source to millisecond rounding of process CPU, including v7k23t. Runtime substitutions and input-dependent paths prevent identifying which emitter produced each event.
- [P24-05](2026-12-24-P24-05-replay-diagnostics.md) `06e187ed5` reproduced on one example per checker. Exit code 1 covers both rejection and missing-file errors. The model checker reports errors on stdout. Other checkers can report them on stderr. A forced harness timeout has no recorded checker exit code.
- [P24-06](2026-12-24-P24-06-o23-03-denominators.md) `b65efdad9` and [P24-07](2026-12-24-P24-07-manifest-scope.md) `8c8720b8b` confirm the midnight corrections. All four unchanged controls received credit. Of 44 alterations, 32 received an explicit denial and twelve raised. Of 661 references, 508 lack a RUP role. Classification read 166 distinct certificates. Two historical exports reproduced after queue status changes.

The wider archive still supports 312 original answers (169 SAT, 143 UNSAT), including 310 with completed evidence. Of the 41 X251 misses, twelve have qualifying timings, five have other completed evidence, two have files only from timeouts and 22 lack checked files (8 SAT and 14 UNSAT). The latter 24 lack qualifying pairs of worker and checker readings. Their W6 logs do contain timeout records.

## Reproduction

Run at repository root with assertions enabled and Git history available. The first check compares records and file identities. The next two replay the earlier audits. The last block reruns Opus's eight checks with temporary output directories.

```sh
set -e
tmp=$(mktemp -d)
for review in dec24-early dec24-midnight dec23-evening
do
    r=experiments/results/cnf-opus-$review-review
    python3 "$r/audit.py" > "$tmp/$review.json"
    cmp "$r/audit.json" "$tmp/$review.json"
done
python3 - <<'PY'
from pathlib import Path
import contextlib, importlib, hashlib, tempfile
with tempfile.TemporaryDirectory() as work:
    for source in sorted(Path('experiments').glob('claude_p24_*.py')):
        m = importlib.import_module('experiments.' + source.stem)
        reference, = m.OUT.glob('*.json')
        m.OUT = Path(work) / m.OUT.name
        m.OUT.mkdir(exist_ok=True)
        with contextlib.redirect_stdout(None):
            m.main()
        data = (m.OUT / reference.name).read_bytes()
        assert data == reference.read_bytes(), source
        print(source.name, hashlib.sha256(data).hexdigest(), flush=True)
PY
```
