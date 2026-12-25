# F25-07 — What changes between the compact and complete recovery options

Task (todo.md F25-07): reconcile the 118 versus 116 losses by status, input, role and original timing class. Report both the number of affected originals and the number of loss pairs. Check whether an alternate set can preserve a verdict without preserving the chosen call's evidence. Keep these questions separate.

Script: [`experiments/claude_f25_07_option_vs_archive.py`](../../experiments/claude_f25_07_option_vs_archive.py), base `22cfd39c3`. It runs in about a second, and two serial runs gave byte-identical outputs. No payload is copied and no checker is run.

**Outputs**, in `experiments/results/f25-07-option-vs-archive/`:

| File | sha256 | Holds |
|---|---|---|
| [`loss_pairs.tsv`](../../experiments/results/f25-07-option-vs-archive/loss_pairs.tsv) | `0ac2765e…` | the 118 option loss pairs: file, original, verdict, timing class, the roles the file alone held, and whether the pair is also lost in the archive |
| [`option_vs_archive.json`](../../experiments/results/f25-07-option-vs-archive/option_vs_archive.json) | `9f2a3e4e…` | pins, both afternoon rows, the breakdowns, the two option-only pairs, and the cases where a verdict survives without the chosen evidence |

**Inputs**, each pinned by full sha256:

- E25-01's `deposits.tsv` and `members.tsv`;
- the C25-07 manifest;
- E25-05's `timing_companion.csv` and `positions.csv`;
- the Dec 23 evening verified records;
- the Dec 25 morning review, its audit run unchanged with its stdout equal to its pin;
- the Dec 25 afternoon audit.

**File sets.** The option is the 43 deposits. The archive is the morning review's 45 deposits, which add `g22-01-aj5-witnesses/focus-sources.tar.gz` and 02807's loose `_v7k23.model.json.gz`. On the 43 shared deposits, the option's copy index from `members.tsv` equals the morning review's.

Both afternoon rows are reproduced exactly. The same originals survive every single omission in both file sets:

| | Selected set: survive / pairs | Any checked answer: survive / pairs / worst |
|---|---|---|
| Option (43) | 204 / 122 | 207 / 118 / 37 |
| Archive (45) | 204 / 121 | 207 / 116 / 37 |

## Question 1: the losses

A loss pair is (file, original) such that, once that file is omitted, no accepted set of the original survives.

| | Option (43) | Archive (45) |
|---|---:|---:|
| **Loss pairs** | **118** | **116** |
| **Affected originals** | **105** | **105** |
| Originals with 1 / 2 loss pairs | 92 / 13 | 94 / 11 |

**By verdict:**

| | Pairs: option | Pairs: archive | Originals: both |
|---|---:|---:|---:|
| SAT | 55 | 54 | 52 |
| UNSAT | 63 | 62 | 53 |

**By timing class** (the E25-05 match class, or untimed):

| | Pairs: option | Pairs: archive | Originals: both |
|---|---:|---:|---:|
| Untimed | 101 | 100 | 91 |
| Timed, exact | 15 | 14 | 12 |
| Timed, equal bytes in another run (02582, 02830) | 2 | 2 | 2 |

**By the roles the omitted file alone held:**

| Roles | Option | Archive |
|---|---:|---:|
| cnf + model | 49 | 49 |
| cnf + certificate | 27 | 27 |
| cnf + certificate + rup | 14 | 14 |
| cnf | 14 | 13 |
| rup | 9 | 9 |
| model | 3 | 2 |
| certificate | 2 | 2 |

All 116 archive pairs are also option pairs, with the same roles. The difference is exactly two pairs, on two originals. Each of those originals has another loss pair in both file sets, so the 105 affected originals are the same:

| Original | Verdict | Timing | Omitted file | Role lost | What protects it in the archive |
|---|---|---|---|---|---|
| random3__200_2 | UNSAT | untimed | `cnf-opus-dec16-noon/proofs/random3__200_2.cnf` | cnf | **another copy**: the same selected set, with the cnf from `g22-01-aj5-witnesses/focus-sources.tar.gz` |
| 02807 | SAT | timed, exact | `…_v7k25.model.json.gz` | model | **another answer**: the cnf with the `_v7k23` model (the second file outside the option) |

**Where the 118 − 116 comes from.** One pair gains protection from a second copy of the same bytes. The other gains it only from a different answer.

## Question 2: a verdict without the chosen call's evidence

**The chosen call's evidence.** For every timed original, the chosen call's retained record holds exactly the selected set; this is asserted for all 215. So the selected set *is* that evidence.

**Rescues.** When an omission removes the selected set but another accepted set survives, the verdict is kept and the chosen call's evidence is not.

| Original | Timing | Omitted file | Chosen role lost | Surviving set changes | Surviving set has a qualifying timed position | Option | Archive |
|---|---|---|---|---|---|---|---|
| 02156 | timed, exact | `e21-01-timer-deposit/k20-22-y2018.tar.gz` | model | model | no | yes | yes |
| 02582 | timed, equal bytes in another run | `d21-01-deposit/objects.tar.gz` | certificate | certificate (Dec 14) | no | yes | yes |
| `992c071e…` | timed, exact | `e21-01-timer-deposit/k20-21.tar.gz` | certificate | certificate (same proof) | no | yes | yes |
| `a2e7b373…` | timed, exact | `e21-01-timer-deposit/k20-21.tar.gz` | certificate | certificate (same proof) | no | yes | yes |
| 02807 | timed, exact | `…_v7k25.model.json.gz` | model | model (`_v7k23`, S19-07) | no | — | yes |

**Count.** These are the 122 − 118 = 4 option pairs and the 121 − 116 = 5 archive pairs that a non-selected answer rescues. In each case exactly one surviving set exists. It replaces the chosen witness and keeps the input, and for the two K20-21 certificates also the proof.

**Timing.** None of the surviving sets belongs to any of the 282 qualifying timed positions. For 02807 the `_v7k23` set was checked in S19-07, which is not among the eight timing logs. Each rescue keeps a checked verdict, but not the timing evidence of the chosen call. An alternate set carries a timing only if it has a qualifying position of its own, and none here does.

**Effect on the comparison.** The archive restores the selected files for `random3__200_2`, which is untimed. For 02807 it restores only the verdict. The [midnight review](2026-12-26-midnight-review.md) found that 201 of 215 timed originals retain some checked answer under every single omission and 198 retain the evidence from a qualifying call. Only one of the latter has a serial reading.

## Limits

- **Single omissions only**, as in the afternoon review.
- **Locations, not checks.** F25-05 lists the member locations, and F25-06 checks the bytes with the original verifiers.
- **Historical timings.** Every timing referred to here is a historical reading. None was redone.

Reproduce from the repository root: `python3 -m experiments.claude_f25_07_option_vs_archive`.
