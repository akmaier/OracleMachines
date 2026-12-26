# I26-04 — The explicit pairs across all 480 positions

Task (todo.md I26-04): after I26-01, identify a pair by log, section, source and pair index. Reconcile repeated arms, missing costs, default values, load and worker exits. Report pairs on checked originals separately from pairs outside that set. Test a copied time and a cross-section collision. Keep unavailable costs missing.

**Module and base.** [`experiments/claude_i26_04_explicit_pairs.py`](../../experiments/claude_i26_04_explicit_pairs.py) (`d8a3c81f…`), base `4fc17e19a`. It runs in about 1 s, and two runs gave byte-identical outputs.

**Inputs.**

- **Positions:** I26-01 `positions.csv` (`fdb35a9c…`), for each position's digest, class and printed values.
- **Archive:** U24-08 `archive_table.json` (`f3596690…`).
- **The eight logs:** re-read at their history-pinned blobs with I26-01's `history()`, `loads()` and `row_lists()`. The I26-01 module is imported unchanged, with its sha256 pinned (`1c57e3e4…`).

## Which rows are paired

A row is in an explicit pair when it prints a `pair` field. Only three sections do:

| Section | Paired rows | Pairs | Arms | Other pairing fields |
|---|---:|---:|---|---|
| D17-01 (lines) | 32 | 16 | v7k23, v7k25 | `order` (AB/BA), `position` (0/1) |
| R19-02 (lines) | 16 | 8 | v7k23, v7k25 | `order`, `position` |
| T19-15-23 `T19-15` | 72 | 36 | v7k23, v7k27 | none |
| **Total** | **120** | **60** | | |

The other 360 rows have no `pair` field.

- **Pair key.** A pair is keyed by (log, section, input digest, pair index), with the digest taken from I26-01.
- **Two rows, two arms.** Every pair has exactly two rows and two different arms.
- **Order matches position.** Where `order` and `position` are printed, the two rows share one `order`, and position 0 is that order's first arm.

## Pairs on checked originals and outside them

| | Pairs | Inputs | Outcomes | Qualifying |
|---|---:|---:|---|---:|
| **On the 312** (D17-01, R19-02) | **24** (SAT 16, UNSAT 8) | 4: 02401, 02807, 02870, 02903 | fit / timeout 9; over / timeout 4; timeout / timeout 11 | **0** |
| **Outside the 312** (T19-15, AS9 inputs) | **36** | 12 | fit / fit 30; timeout / timeout 6 | **0** |

**The 24 pairs on checked originals.** Clock and checker are printed only on certified rows; "timeout" rows keep both empty.

| Original | Log | Pairs | First arm → second arm per pair |
|---|---|---:|---|
| 02903 SAT | D17-01 | 4 | each pair: v7k25 fit (5.542–5.807 + 0.882–0.970), v7k23 timeout |
| 02807 SAT | D17-01 | 4 | each pair: v7k25 fit (4.616–4.808 + 0.560–0.611), v7k23 timeout |
| 02870 UNSAT | D17-01 | 4 | both arms timeout in all four |
| 02401 SAT | D17-01 | 4 | both arms timeout in all four |
| 02870 UNSAT | R19-02 | 4 | each pair: v7k23 over (7.64 + 3.207 to 8.31 + 3.445), v7k25 timeout |
| 02401 SAT | R19-02 | 4 | pair 0: v7k23 fit 4.845 + 0.057, v7k25 timeout; pairs 1–3: both timeout |

**No pair has two certified sides on a checked original.** Every pair on the 312 has at least one unfinished arm. The 30 pairs with two certified sides are all T19-15 pairs on AS9 inputs outside the 312.

## Reconciliation

| Item | Finding |
|---|---|
| **Repeated arms** | Within a pair, never. Across the pairs of one input, the two arms repeat in AB/BA order (D17-01, R19-02), or as v7k27/v7k23 in three pairs (T19-15), as designed. |
| **Missing costs** | Every unfinished side (47 rows in 30 pairs, including both sides of the 17 double-timeout pairs) has no checker cost. It stays **missing** in `pairs.csv` and `rows.csv`, never 0. Writing a cost onto an unfinished row is rejected (control). |
| **Default values** | Every unfinished paired row prints clock 10.0 with route and answer null. These are listed as placeholders; the 10.0 is kept only in `printed_clock`, and the `clock` column is empty. |
| **Load** | Every paired row prints a load. D17-01 and R19-02 print [before, after], and the after value of each row equals the before value of the next, except once: R19-02 line 12 → 13 (6.82 → 6.75, between pairs 1 and 2 of 02870). T19-15 prints a single value. |
| **Worker exits** | **None of the 120 paired rows records an exit.** The only exits in the 480 rows are in K20-20, which has no pair field. |
| **`ag1` labels** | D17-01 and R19-02 print an `ag1` result label. It is constant for each (input, arm) across all pairs (8 combinations), so it describes another run and is not an observation of this pair. |
| **Copied times** | No pair has identical clock + checker on both arms. Across all 480 positions, no certified (clock, checker) value is printed at two positions of the same input. |

**Qualifying pairs: none.** Under H26-07's rule, a pair qualifies only with explicit pairing, clock, result, load, a checker for each certified side, and an exit on both sides. All 60 pairs lack the exit. The 24 on checked originals also each have an unfinished side whose 10.0 is a placeholder.

## Controls

Each control runs the same check on an in-memory copy of the rows with one change:

| Case | Problems | First problem reported |
|---|---:|---|
| positive: unchanged rows | 0 | none (60 pairs) |
| **copied time**: T19-15[1] given T19-15[0]'s clock and checker | 1 | `copied time: identical clock and checker on both arms` |
| **cross-section collision**: T19-15[0] copied into T19-23 (same input, pair 0) | 1 | T19-23 pair 0 on that input: `1 rows` |
| cross-section collision, key without the section: same copy | 1 | `3 rows; repeated arm v7k27` |
| **natural collision**, key without log and section | 8 | 02401 pair 0: `4 rows; repeated arm v7k23,v7k25`. D17-01 and R19-02 share inputs and pair indices. |
| repeated arm: D17-01 line 2 relabelled v7k23 | 1 | `repeated arm v7k23` |
| missing cost filled: checker 0 on an unfinished row | 1 | `unfinished row prints a checker cost 0` |
| third row in a pair: D17-01 line 1 repeated | 2 | `position appears 2 times`, then `3 rows` |

**The full key is needed.** The natural-collision control shows that keying a pair by input and pair index alone merges eight D17-01 pairs with the R19-02 pairs on the same inputs. The pair key therefore includes log and section.

## Outputs

In `experiments/results/i26-04-explicit-pairs/`:

| File | sha256 | Holds |
|---|---|---|
| [`pairs.csv`](../../experiments/results/i26-04-explicit-pairs/pairs.csv) | `c496f335…` | the 60 pairs: key, original and verdict or outside, order, both sides (position, arm, class, clock, checker, load), outcome, missing costs, placeholders, exits, `ag1` labels, qualifying |
| [`rows.csv`](../../experiments/results/i26-04-explicit-pairs/rows.csv) | `f3f138a0…` | the 120 paired rows, with the printed clock kept apart from the usable clock |
| [`controls.json`](../../experiments/results/i26-04-explicit-pairs/controls.json) | `8fd5da14…` | the eight controls |
| [`pairs.json`](../../experiments/results/i26-04-explicit-pairs/pairs.json) | `403d81c7…` | totals, load-chain breaks, copied-time checks, arms per section, file digests |

## Limits

- **Historical records only.** Nothing was solved or timed. A timeout's 10.0 is never used as a time.
- **The T19-15 pairs rest on the AS9 manifest** (I26-01, I26-03). They are on inputs outside the 312, so they are not comparisons on checked originals.

Reproduce from the repository root: `python3 -B -m experiments.claude_i26_04_explicit_pairs`.
