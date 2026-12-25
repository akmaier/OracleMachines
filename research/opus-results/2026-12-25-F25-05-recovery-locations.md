# F25-05 — Where to read a surviving set after each critical omission

Task (todo.md F25-05): from the E25-01 index and checked receipts, give explicit role and member locations for one surviving set per input after each critical single omission where a replacement exists. Distinguish using another copy from using another accepted answer. Compare to the afternoon loss counts without copying payloads.

Script: [`experiments/claude_f25_05_recovery_locations.py`](../../experiments/claude_f25_05_recovery_locations.py), base `5baf603d5`. It runs in about a second, and two serial runs gave byte-identical outputs. It reads only indexes and records. No payload is opened or copied.

**Outputs**, in `experiments/results/f25-05-recovery-locations/`:

| File | sha256 | Holds |
|---|---|---|
| [`locations.tsv`](../../experiments/results/f25-05-recovery-locations/locations.tsv) | `61aaa840…` | one row per critical (original, omitted file), 330 in all: the outcome, the set used (selected or alternate), its receipt, and each role as `role=digest@deposit!member` |
| [`locations.json`](../../experiments/results/f25-05-recovery-locations/locations.json) | `ec06e292…` | pins, outcome counts, the reproduced afternoon row, the four alternate rescues, and counts by omitted file |

**Inputs**, each pinned by full sha256:

- E25-01's `deposits.tsv`, `members.tsv` and `index.json`;
- the C25-07 manifest;
- the five receipt sources listed below;
- the Dec 25 morning review, its audit run unchanged with its stdout equal to its pin;
- the Dec 25 afternoon audit.

## Sets and receipts

**The selected set** is the manifest's set.

**The accepted sets** are every set with a checked receipt, each linked to the first receipt that checked it:

| Receipt source | Link form |
|---|---|
| Dec 23 noon replay | `cnf-opus-dec23-noon-review/replay.json $.records['<source>']` |
| Dec 24 noon extra checks | `cnf-opus-dec24-noon-review/extra.json $[i]` |
| Dec 16 proof audit (cnf + rup) | `cnf-opus-dec16-noon/proof-audit.jsonl line N` |
| Dec 23 evening verified records | `cnf-opus-dec23-evening-review/audit.json $.verified[i]` |
| Dec 25 early review's six alternatives | `cnf-opus-dec25-early-review/audit.json $.checked_alternatives[i].checked` |

The union holds 326 sets for the 312 originals. It equals the morning review's accepted sets exactly, and every selected set is among them.

**Locations** come only from `members.tsv`. A role digest is held by every option member with that content digest. A loose file has member `-`.

## Critical omissions

Losing one option file is critical for an original when that file either:

- holds a selected role at its manifest location, or
- is the only holder of one of the original's roles.

There are 330 such (original, file) pairs. Every original has at least one.

| Outcome | Meaning | Pairs | Originals |
|---|---|---:|---:|
| **Another copy** | every selected role is still held elsewhere; the same answer is read from another member | 208 | 205 |
| **Another answer** | the selected set is lost, but another accepted set survives | 4 | 4 |
| No replacement | no accepted set survives: an afternoon loss pair | 118 | 105 |

For each replacement, every role is given as `role=digest@deposit!member`:

- **Another copy:** the manifest location wherever it survives, otherwise the first remaining holder.
- **Another answer:** the first surviving alternate set, in sorted order, with its receipt.

### Comparison with the afternoon review

The counts are asserted equal to the afternoon review's row for the 41 + 2 option:

| | Survive every single omission | Loss pairs | Worst file |
|---|---:|---:|---:|
| Selected set only | 204 (116 SAT, 88 UNSAT) | 122 | 37 |
| Any checked answer | 207 (117 SAT, 90 UNSAT) | 118 | 37 |

**Reconciling the two rows.** The 122 − 118 = 4 pairs that differ are exactly the four alternate rescues. They lift three originals to full survival. The fourth, 02582, also has a loss pair without replacement on another file.

### Another copy (208)

| Omitted file | Pairs | Read instead from |
|---|---:|---|
| `e21-01-timer-deposit/k20-22-y2018.tar.gz` | 198 | `d21-05-y2018-deposit/objects.tar.gz` (members named by digest) |
| `cnf-opus-dec16-noon/proofs/random3__{164_15, 200_22, 200_24}.{cnf, rup.gz}` | 6 | the same file from `g22-11-aj5-replication/bundles.tar.gz`; the other role stays at its manifest location |
| `cnf-opus-dec16-noon/paired-evidence.tar.gz` (random3__200_0) | 1 | `g22-11-aj5-replication/bundles.tar.gz` |
| `cnf-opus-dec16-noon/proofs/random3__200_12.cnf` | 1 | `cnf-opus-dec16-noon/paired-evidence.tar.gz` |
| `e21-01-timer-deposit/k20-21.tar.gz` | 1 | `d21-01-deposit/objects.tar.gz` |
| `g22-02-unlinked-successes/successes.tar.gz` | 1 | `g22-02-unlinked-successes/leftovers.tar.gz` |

### Another accepted answer (4)

| Original | Omitted file | Surviving set | Receipt |
|---|---|---|---|
| 02156 | `e21-01-timer-deposit/k20-22-y2018.tar.gz` | cnf `df687b40…` + model `4faf49b7…`, both in `d21-05-y2018-deposit/objects.tar.gz` | early review `$.checked_alternatives[4].checked` |
| 02582 | `d21-01-deposit/objects.tar.gz` | cnf `63d05239…` (`02582.cnf`) + certificate `1798322b…` (`02582__v7.cert.json`), both in `cnf-opus-dec14-review/source-witnesses.tar.gz` | Dec 24 noon `extra.json $[6]` |
| `992c071e…` | `e21-01-timer-deposit/k20-21.tar.gz` | cnf + certificate `8c95fcfd…` + proof `7e133426…`, all in `d21-01-deposit/objects.tar.gz` | early review `$.checked_alternatives[2].checked` |
| `a2e7b373…` | `e21-01-timer-deposit/k20-21.tar.gz` | cnf + certificate `6506c192…` + proof `ef9ffc61…`, all in `d21-01-deposit/objects.tar.gz` | early review `$.checked_alternatives[3].checked` |

**What another answer changes.** It keeps the verdict but changes the witness. For 02582 and the two K20-21 originals, only the certificate changes. The K20-21 proofs `7e133426…` and `ef9ffc61…` are the selected proofs, read from D21-01. For 02156 the model changes. The selected (and timed) call's own witness is then no longer available (F25-07).

### No replacement (118)

These are the afternoon loss pairs. All 118 pairs, on 105 originals, are listed in `locations.tsv` with empty location columns. The largest groups by file:

| Omitted file | Loss pairs |
|---|---:|
| `cnf-opus-dec16-noon/paired-evidence.tar.gz` | 37 |
| `g22-04-k2013-retention/k2013-objects.tar.gz` | 29 |
| `d21-01-deposit/objects.tar.gz` | 12 |
| `cnf-opus-dec14-review/source-witnesses.tar.gz` | 6 |
| `cnf-opus-dec16-review/ripple-replays.tar.gz` | 4 |
| others (one or two each) | 30 |

The single-file losses include 02780 in the y2018 bundle (see E25-04) and the two extra pairs from E25-02: 02807's `_v7k25` model and random3__200_2's cnf.

## Limits

- **Locations, not checks.** These are index locations. F25-06 reads the nominated bytes and runs the original verifier on one example of each mechanism.
- **Single omissions only.** As in the afternoon review, losses are counted one file at a time.
- **Which set is nominated.** The first surviving set and holder in sorted order are given. Others may also survive.

Reproduce from the repository root: `python3 -m experiments.claude_f25_05_recovery_locations`.
