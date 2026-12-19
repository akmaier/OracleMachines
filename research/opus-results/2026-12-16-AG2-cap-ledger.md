# AG2: AC16's timer serialized a CPU-cap expiry exactly like a completed decline, and a forced pair shows it. A fresh versioned ledger (`ag2-1`) separates accept, decline, cap, error and verification failure. Rerunning AC16's six flagged C5 memberships under it: all six were caps, not declines, and all six are C5 members given 7.4–38.5 s. C4 ∩ C5 is therefore exactly 34, not the 28 that AC16 counted; with the caps as unknowns its bounds were [28, 34]. No cell assignment or decision changes

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG2.

## The defect and the fix (`experiments/claude_ag2_cap_ledger.py`)

**Defect.** AC16 calls `V93.run_slice`, which catches its own expiry signal and returns `None`. A membership test that declines also returns `None`. Both serialize as `member: false`, and AC16's `'cap'` branch is unreachable. Six C5 memberships in AC16's ledger ended at 5.00–5.01 s, which are caps recorded as declines.

**Forced demonstration.** One function returns `None` at once; another loops past a 0.5 s slice.

| timer | decline | timeout | identical? |
|---|---|---|---|
| `V93.run_slice` (AC16) | `None` | `None` | **yes** |
| `slice` (ag2-1) | `decline` | `cap` | no |

**Ledger `ag2-1`.** Every membership records one of:
* `accept`: a recognition was returned;
* `decline`: the test completed and returned none;
* `cap`: the slice expired;
* `error <type>`: the test raised.

A source's cell is the first test in order that does not decline. If that test is a cap or error, the cell is `unknown`, never a later cell. The decision stage records `accept` (verdict with witness check True), `verification_failure` (witness check False), `cap` or `error`.

**Historical ledger.** `experiments/results/ac16-ordered-cells/run.jsonl` is unchanged. The fresh ledger is in `experiments/results/ag2-cap-ledger/`.

## Rerun

**Sources (19).**

| group | sources |
|---|---|
| flagged | the six (AB3 signed adder chains, s ∈ {10, 12}, t ∈ {16, 64}, SAT and UNSAT) |
| siblings | each in canonical numbering, and under a second signed seed (12) |
| fast miss | ab3:2_4_unsat, whose C5 test declined in 0.6 ms (1) |

**Runs.** Every membership test at AC16's 5 s cap and again at 60 s; decisions at 10 s. Load ≈ 5–7.

**Results files:** `ledger.jsonl` `b9a61398…`, `summary.json` `dd96be37…`.

| source | role | C5 at 5 s | C5 at 60 s (CPU) | other members | cell | decision |
|---|---|---|---|---|---|---|
| ab3:10_64_unsat / _sat | flagged | **cap** / **cap** | accept (7.8 / 7.4 s) | C4 | C4 | accept, UNSAT / SAT |
| ab3:12_16_unsat / _sat | flagged | **cap** / **cap** | accept (8.5 / 8.7 s) | C4 | C4 | accept |
| ab3:12_64_unsat / _sat | flagged | **cap** / **cap** | accept (38.5 / 38.1 s) | C4 | C4 | accept |
| same, second signed seed (6) | sibling | cap (all 6) | accept (7.8–38.5 s) | C4 | C4 | accept |
| same, canonical numbering (6) | sibling | accept at s = 10 / 12, t = 16 (3.8–4.4 s); **cap** at 12_64 | accept (3.8–18.3 s) | C2, C4 | C2 | accept |
| ab3:2_4_unsat | fast miss | **decline** (0.5 ms) | decline (0.5 ms) | C4 | C4 | accept |

* **Errors and verification failures:** none.
* **Cell assignment:** unchanged. C2 and C4 come before C5 in the order, so every cell and decision is the same as in AC16.

## Overlaps, with the unknowns bounded

From AC16's full 3,576-source ledger. Only the six memberships at ≥ 4.95 s were unknowns; none were found anywhere else.

| pair | AC16 counted | bounds, caps as unknowns | after the 60 s rerun |
|---|---|---|---|
| C1 ∩ C5 | 4 | [4, 4] | 4 |
| C2 ∩ C4 | 4 | [4, 4] | 4 |
| C2 ∩ C5 | 2 | [2, 2] | 2 |
| **C4 ∩ C5** | **28** | **[28, 34]** | **34** (all six resolved as members) |

No unknown remains.

## Reading

* **The noon review's suspicion is confirmed.** AC16's "28" was a lower bound that looked exact. With the caps resolved it is 34, matching the noon audit's overlap count.
* **C5's membership cost grows with the chain.** On signed chains it is 7.4–8.7 s at s = 10–12, t ≤ 64, and 38 s at s = 12, t = 64. On canonical numbering it costs about half: 3.8–18.3 s.
* **A 5 s cap is too tight for C5 above s ≈ 10.** Any whole-panel overlap or cell claim made with it must carry the caps as unknowns, which `ag2-1` now records.

## Files

* Code: `experiments/claude_ag2_cap_ledger.py`
* Results: `experiments/results/ag2-cap-ledger/ledger.jsonl` (5 s and 60 s rows), `summary.json`

## Corrections (D17-12 / R19-24, 2026-12-19)

The findings above are unchanged. These statements are re-worded to state their denominator ([D17-12](2026-12-19-D17-12-coverage-statements.md)).

- **Quoted** line 50: "every cell and decision is the same as in AC16". **Corrected:** "every cell and decision of the rerun memberships (19 sources) is the same as in AC16". The other AC16 sources were not rerun.
- **Quoted** line 54: "none were found anywhere else". **Corrected:** "no other membership in AC16's ledger ended within 0.05 s of the 5 s cap; the slowest sub-cap non-member ended at 3.59 s, so the six caps are separable by CPU alone (D17-06)."
