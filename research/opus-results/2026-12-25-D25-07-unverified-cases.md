# D25-07 — The unverified cases against the portable list

Task (todo.md D25-07): reconcile the 41 X251 misses and the ten AS9 inputs to exact manifest entries or explicit missing fields. Use existing identifiers and digests only. Account for the 22 unchecked X251 cases and the two timeout answers. Test a swapped label and an absent digest.

Script: `experiments/claude_d25_07_unverified_cases.py`, base `3669920ee`. Output: `experiments/results/d25-07-unverified-cases/unverified_cases.json` (sha256 `2f47a44b…`, identical on rerun; about 3 s). The output holds one record per case.

**Inputs, all pinned:**

- D21-10's 41 miss rows: id, name, truth and full input digest;
- the S24-08 and U24-08 categories;
- Q24-07's record of the 24 cases without completed evidence;
- R24-01's twelve AS9 entries;
- C25-06's timeout trace;
- the C25-07 manifest;
- the contents of the 45 I22-05 deposits, from the unchanged Dec 25 morning-review module.

**Matching rule.** A case matches the manifest by **full input digest** only. The id must then agree. A missing digest is never replaced by an id match. Nothing is run.

## The 41 X251 misses

| Category (S24-08 / U24-08 / Q24-07) | SAT | UNSAT | Manifest | Timed / timeout-only in the manifest |
|---|---:|---:|---|---|
| Qualifying timing (in the 215) | 7 | 5 | **12 exact entries** | timed: all 12 |
| Other completed evidence | 1 | 4 | **5 exact entries** | untimed, not timeout-only |
| Files only after timeouts | 0 | 2 | **2 exact entries** (02498, 02902) | timeout-only: both |
| Unavailable (no checked file) | 8 | 14 | **no entry**: 22 | — |
| **Total** | 16 | 25 | 19 entries + 22 explicit gaps | |

**The 19 manifest entries.** Every one has the same id, and its verdict equals D21-10's truth label (asserted):

- 02401, 02583, 02807, 02871, 02895, 02903 and 03446 are SAT, checked by `verify_model.py`.
- 02582, 02774, 02776, 02830 and 02910 are UNSAT, checked by v11.
- 02403 (SAT) and 02298, 02798, 02870 and 02894 (UNSAT) have other completed evidence.

Each entry's receipt is in the Dec 23 noon replay. The per-entry role digests and receipt paths are in the output. The per-category counts equal S24-08 (asserted).

### The 22 unchecked cases: explicit missing fields

For each of the 22, the record lists:

- the D21-10 digest;
- the missing fields **manifest entry, deposited input bytes, checked witness and receipt**;
- what Q24-07 found instead.

None of the 22 input digests occurs in any of the 45 deposits.

| What exists (Q24-07) | Cases |
|---|---|
| Nothing beyond timeouts | 9: 02502, 02532, 02534, 02806, 02838 (UNSAT); 03080, 03118, 03172, 03190 (SAT) |
| An unchecked z3 verdict `UNSAT (z3, unchecked)`, no file written | 6: 02186, 02188, 02189, 02235, 03201, 03231 |
| A "matching complete" route result (not a verdict) | 3: 02524, 02526, 02542 (UNSAT) |
| A model checked at the time by `verify_model` (z3 offline), with no file in the archive | 3: 03116, 03171, 03189 (SAT) |
| Models checked at the time on two routes, with no file in the archive | 1: 02535 (SAT, X238-only) |

These remain unverified. A historical "checked at the time" note is not a checkable file, so none of the 22 gains a manifest entry.

### The two timeout answers

| Original | Manifest certificate | C25-06 | Q24-07 | Manifest flags |
|---|---|---|---|---|
| 02498 (UNSAT) | `daf0edaa…` | one distinct certificate | 3 AJ11 timeout leftovers (v7k23, v7k23t, v7k25), all with this certificate | timeout-only, untimed |
| 02902 (UNSAT) | `01eb01e7…` | one distinct certificate | 1 AJ11 timeout leftover (v7k23) | timeout-only, untimed |

Each answer is checkable. Neither earns timing credit.

## The AS9 inputs

R24-01 lists twelve AS9 manifest entries. Ten have certified T19-15 calls: 6 each, 60 in all (5 SAT, 5 UNSAT). Two have timeouts only: edf510065f9b96a6 (SAT) and 01a1c56c61c8b698 (UNSAT).

For each entry:

- its name is the 16-hex prefix of its full digest (asserted);
- **neither the full nor the canonical digest has a manifest entry**;
- **neither digest occurs in any of the 45 deposits**.

| Certified AS9 input (name) | Truth | Missing |
|---|---|---|
| 6a7669fa5b44eb88, 6493de880ff695ef, 2340648fac2be24b, cd79e5ee15a82eca, bb1d467fa78cfbda | SAT | manifest entry, deposited input bytes, checked witness, receipt |
| d550010639050966, be9eaa6a9af8fb8b, 7b3c2002d72012e1, bb3b5ece7ed72097, c533fb216ca2b876 | UNSAT | the same |

So the AS9 identifiers are digests recorded in the AS9 manifest, but no original input bytes or witness files are deposited under them. They stay outside the 312 with no replay credit, as U24-08 records.

## Controls (temporary copies)

| Control | Change in the copy | Result |
|---|---|---|
| Swapped label | Manifest copy with the verdicts of 02401 (SAT) and 02298 (UNSAT) exchanged | both flagged: `label: D21-10 SAT, manifest UNSAT` for 02401 and the converse for 02298 |
| Absent digest | D21-10 copy with 02298's `hash` removed | 02298 becomes `input digest absent`, with all fields listed as missing, and is flagged `manifest has this id, but no digest to match it by`. It is **not** matched by id, and the count of exact entries drops by one |

## Limits

- **The 22 categories are Q24-07's.** This task only checked that none of the 22 has a manifest entry or deposited input bytes.
- **The AS9 digests were checked against the 45 I22-05 deposits only.** No host or scratch path was searched.

Reproduce from the repository root: `python3 -m experiments.claude_d25_07_unverified_cases`.
