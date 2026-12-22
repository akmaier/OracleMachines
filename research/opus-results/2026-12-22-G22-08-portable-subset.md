# G22-08: the 31-file portable subset reproduces the full replay exactly. A missing module is named by path; a missing evidence object is named only by the D20 unit it affects

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task G22-08.

- **Module:** `experiments/claude_g22_08_portable_subset.py`, frozen at the claim commit before the run.
- **Results:** `experiments/results/g22-08-portable-subset/run.json`. The full arm is a clone of `36d949ae3`.

## Setup

**The documented files** are G22-03's minimal portable set: 31 paths, `g22-03-offline-deps/joint.json`. Their sha256 equal G22-03's recorded digests (checked before running).

Every arm is a disposable directory (`git init` + one commit), with bytecode writes disabled:

| Arm | Contents |
|---|---|
| full | a fresh `git clone` of HEAD (100,934 tracked files) |
| portable | an empty directory with only the 31 documented files |
| two omitted arms | the 31 files minus one documented dependency |

E21-11 runs through a wrapper kept outside the arm. The wrapper captures the `summary.json` E21-11 writes into its temporary directory, which holds the per-input outcomes.

## Result

| | full | portable |
|---|---|---|
| E21-11 verdict | PASS | PASS |
| output summary digest | `008d9d6f…` = archived (`expected.json`) | `008d9d6f…` = archived |
| D21-01 bundle digest (manifest `bundle.sha256`) | `3efbca59…` = archived | `3efbca59…` = archived |
| D21-05 bundle digest (index `summary.bundle.sha256`) | `6cb69c18…` = archived | `6cb69c18…` = archived |
| outcomes | D20 90 accepted; Y20-18 199 accepted, 1 no file | same |
| **per-input outcomes (90 D20 units, 200 Y20-18 records)** | | **identical, 0 differing** |

## Deliberately omitted dependency

| Omitted file | E21-11 | Does the message name the path? |
|---|---|---|
| `experiments/claude_d21_03_child_cpu.py` (one of E21-11's 12 hashed inputs) | FAIL `input missing: experiments/claude_d21_03_child_cpu.py` | **yes** |
| `experiments/results/cnf-opus-dec17-review/evidence/99dd29fe….cnf.gz` (a recovery object read by `restore()`) | FAIL `D20: missing object(s) for R19-02/02401_p0_v7k23` | **no**: it names the D20 unit whose object is missing, not the file |

**Both omissions fail.** Only E21-11's own 12 inputs are reported by path. A missing recovery file is reported by the unit that needs it. Mapping it back to the file takes `replayed.json`'s `locations`, or G22-03's `deps.json`.

## Limits

- **The portable result covers E21-11's present code and these 31 files.** Python and its stdlib come from the host.

## Reproduce

```sh
python3 -m experiments.claude_g22_08_portable_subset   # repository only, ~4 min
```
