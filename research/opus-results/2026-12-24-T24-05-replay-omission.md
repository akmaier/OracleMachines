# T24-05 — How the E21-02 replays were left out

Task (todo.md T24-05): follow E21-02 to I22-05 and L22-04 for 02780 and abd18d3ca409479a. Check all 312 labels for the same omission. Report the first supported replay date per affected id, preserving the original labels and checking 02186 as a negative.

Script: `experiments/claude_t24_05_replay_omission.py`. Output: `experiments/results/t24-05-replay-omission/omission.json` (sha256 `c1f5a5ae…`, identical on rerun).

**Inputs, all read only:**

- the code of each stage at the commit of its result, with snippets asserted;
- I22-05's index and L22-04's selection, both pinned and kept unchanged;
- E21-02's record;
- E21-06's ledger and the two replays it carried (D21-06 for Y20-18, E21-03 for D20);
- W6 and R19-08 for the sources.

No producer, solver or checker was run.

**Verdict:**

- **The check was lost at H22-02.** H22-02 took a fresh result only from E21-06's ledger, which covers D20 and Y20-18, and wrote "recorded success" for every other call. No stage after E21-02 reads E21-02.
- **All 212 K20-21 and K20-22 references carry "recorded success",** although E21-02 had accepted each one's witness, with the same digest, on Dec 21 at 17:18.
- **The loss touches 204 originals but changes only two labels.** 202 of the 204 are already `replayed` through another reference. Only 02780 and abd18d3ca409479a, which have no other replayed reference, became "in-run check only". Under L22-04's own rule, with the E21-02 check admitted, both are `replayed`.

## The chain

| Stage | Result commit | What it takes as a replay result | Reads E21-02? |
|---|---|---|---|
| **E21-02** | `738cc5742` Dec 21 17:18 | replays both E21-01 bundles (200 K20-22, 12 K20-21) in a separate process: 200 + 12 accepted | (source) |
| E21-06 | `7e5df9814` Dec 21 17:25 | fresh results: "E21-03's wrapper for D20 units, D21-06's audit for Y20-18 records". No K20-21 or K20-22 row. | no |
| F21-04 | `d23495934` Dec 21 20:30 | lists the K20-21 and K20-22 trials from E21-01's bundles | no |
| **H22-02** | `b079998ed` Dec 22 04:17 | `led = {… e21-06-evidence-ledger/ledger.json …}`; `verdict=(e['fresh_result'] + ' (E21-11 fresh)') if e else 'recorded success'` | **no** |
| I22-05 | `655097d9c` Dec 22 08:45 | copies H22-02's verdict into each reference's `result` | no |
| L22-04 | `ada6b8493` Dec 22 21:23 | `REPLAY = ('accepted', 'rc 0 ACCEPT', …)`; `verified = 'replayed' if rep else 'in-run check only' if inrun else 'none'` | no |

The omission is a missing input, not a wrong rule. L22-04 would have counted an E21-02 acceptance as a replay, but by the time the data reached L22-04 the acceptance had become "recorded success".

## All 312 labels

| L22-04 label as published | With E21-02 admitted | Some reference lost an E21-02 check | Originals |
|---|---|---|---:|
| replayed | replayed | no | 108 |
| replayed | replayed | yes | 202 |
| **in-run check only** | **replayed** | yes | **2** |

The published labels are kept unchanged in L22-04's pinned file. The script derives the second column alongside them.

## First supported replay per affected original

"Supported" means a committed record of an independent replay that accepted the deposited witness. The candidates are E21-02, D21-06 (`4b2e90830`, Dec 21 16:11, Y20-18 files) and E21-03 (`70d4a6b71`, Dec 21 17:19, D20 units).

| First replay | Published label | Originals |
|---|---|---:|
| D21-06, Dec 21 16:11 (the Y20-18 file of the same input) | replayed | 199 |
| E21-02, Dec 21 17:18 | replayed | 3 (K20-21 sources `4779d39e…`, `992c071e…`, `a2e7b373…`; E21-03 followed at 17:19) |
| **E21-02, Dec 21 17:18** | **in-run check only** | **2** |

## The two changed labels

| | 02780 (UNSAT) | abd18d3ca409479a (SAT) |
|---|---|---|
| Timing call | `k20-22-replay-cpu/run.json $.y2018.rows[175]`, committed Dec 20 15:11 | `k20-21-r1908-fresh/run.json $.rows[0]`, `[7]`, `[10]`, committed Dec 20 15:27 |
| First independent replay | E21-02 `738cc5742`, Dec 21 17:18 (K20-22 02780) | E21-02, Dec 21 17:18 (K20-21 `abd18d3ca409479a_0/_1/_2`) |
| No other replayed reference, because | its Y20-18 call timed out and left no file | no other run's reference has a witness |
| L22-04 label | "in-run check only", Dec 22 21:23 | the same |
| With E21-02 admitted | replayed | replayed |

**The replay dates sit between the timing calls and the label.** Both replays are dated after their timing calls (Dec 20) and before the label (Dec 22). They confirm the deposited answer. They do not date or move the timing, which stays with the Dec 20 rows. This agrees with S24-07.

## Negative: 02186

02186 (`9b8fc9a6…`) is absent from L22-04's 312 and from I22-05. It also appears in none of the three replay records: E21-02, D21-06 and E21-03. No first-replay date exists for it, and the method assigns none.

No count changes: 312 checked originals and 215 timed. Admitting E21-02 changes two labels from "in-run check only" to `replayed`. The noon review has already made that correction.

Reproduce from the repository root: `python3 -m experiments.claude_t24_05_replay_omission`.
