# D20-12 — in a fresh clone at `17370c1d9`, the D20-05 bundle replays fully **given the archived objects**: 90 / 90 units ACCEPT, both negative controls rejected, 25.6 s user. Without the objects nothing replays, and the verify step crashes in its negative-control phase. The archive itself is not deposited: it exists only on this host. Coverage is limited to D17-01 / D17-02 / S19-02 / R19-01 / R19-02 / S19-07 / T19-24

Task (todo.md D20-12): test the deposited bundle in a fresh checkout. Record the exact commit, commands, dependency versions, accepted and rejected controls, missing objects and the archive's coverage of each panel. Keep historical CPU separate from replay CPU.

## Commands (run on this host, December 20 about 14:30)

```sh
git clone -q --no-hardlinks /Users/maier/Documents/code/OracleMachines $SCRATCH/d2012clone
cd $SCRATCH/d2012clone && git checkout -q 17370c1d9
python3 -m experiments.claude_d20_05_replay_index verify /Users/maier/Documents/code/OracleMachines/archive/d20-01
# objects removed: an empty archive directory
python3 -m experiments.claude_d20_05_replay_index verify $SCRATCH/d2012empty
```

## Environment

- **Interpreter:** Python 3.15.1 (system `python3`; the scratch venv is the same version).
- **Dependencies:** the verifiers (`verify_certificate_v11.py`, `verify_certificate.py`, `verify_model.py`, and v10 imported by v11) use only the standard library: `collections`, `itertools`, `pathlib`, `hashlib`, `json`, `sys`, `time`. No third-party package is needed for the replay.
- **Clone contents:** `archive/` is absent, because it is untracked and excluded in `.git/info/exclude`. The index (`experiments/results/d20-05-replay-index/index.json`) and the December 17 evidence archive (`cnf-opus-dec17-review/evidence/*.gz`) are present.

## Results

| Run | Units | Accepted | Rejected | Negative controls | Replay CPU (this run) |
|---|---|---|---|---|---|
| with `archive/d20-01` (53 objects) | 90 (32 distinct checks) | **90** | 0 | **both rejected**: missing `.rup` → v11 exits with `FileNotFoundError`; mismatched input → `REJECT: cnf hash mismatch` | **25.6 s user**, 28.0 s wall, for the whole verify |
| with an empty archive | 90 | 0 (every unit fails to materialise its objects) | — | **crash**: the negative-control step raises `FileNotFoundError` instead of reporting | — |

**Historical CPU** (worker and checker times of the original runs) is not replayed and is not comparable to the replay CPU above. It stays in each run's `runs.jsonl` and in D20-06's table.

**Missing objects in a fresh checkout:** all 53 digests that the index lists under `archive/d20-01/objects/`. The only replay inputs tracked in git are the D17-01 sources (December 17 evidence), and their witnesses (D20-03) are themselves archive objects. So **0 units are replayable from tracked files alone**.

**Archive coverage by panel.**

| Panel / run | Units in the index | Replayable with the archive |
|---|---|---|
| D17-02 | 9 | 9 |
| S19-02 | 36 | 36 |
| R19-02 | 9 | 9 |
| D17-01 | 8 | 8 |
| R19-01 | 9 | 9 |
| S19-07 (original) | 8 | 8 |
| T19-24 S19-07 rerun | 8 | 8 |
| T19-24 R19-08 rerun | 3 | 3 |
| R19-08 original | 0 (witnesses overwritten, D20-10) | — |
| W20 targeted calls | 0 (no witnesses, D20-15) | — |
| Y20-18 | not in the D20-05 index (archived by D20-15, 30 MB) | — |

**Gaps.**

1. The archive is **not deposited** anywhere durable or shared. It lives in this host's untracked `archive/` directory (about 100 MB including D20-15's objects). A reviewer's fresh checkout cannot replay anything until it is published, for example as a release asset or external store keyed by sha256.
2. `claude_d20_05_replay_index verify` should report missing objects per unit and skip the negative controls, instead of crashing.
3. Y20-18's 199 witnesses (D20-15) are archived but not yet indexed.

**Answer.** With the archived objects, a fresh checkout at `17370c1d9` replays the whole bundle, 90 / 90 with both controls rejected, using standard-library verifiers. Without them, nothing replays. The deposit step is the missing piece.
