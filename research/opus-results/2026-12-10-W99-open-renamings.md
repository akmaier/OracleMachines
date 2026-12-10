# W99: the 7 renamings W98 left open

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W99.

* **Code:**
  * [`experiments/claude_w99_open_renamings.py`](../../experiments/claude_w99_open_renamings.py);
  * the W98 worker, with a `--pigeon-first` flag.
* **Command:** `python3 -m experiments.claude_w99_open_renamings W94WORKDIR`
* **Output:** [`run.json`](../../experiments/results/w99-open-renamings/run.json)

## Attempts

There are two attempts per input. Each certificate is checked by the
standalone verifier on the original renamed bytes.

* **blind_pigeon.** W98's cold worker (fresh process, 10 s), with W84's
  pigeon-first orientation tried **before** W52's. It uses no knowledge of
  the generator.
* **explicit (generator-assisted).** The family's explicit certificate for
  the unrenamed instance (W76 / W82 / W89), mapped onto the renaming by
  W98's un-flip.
  * V88.rename only negates a set of variables that can be reproduced from
    its key, so this map is exact.
  * **This uses knowledge of the generator** and is reported separately.

## Results

| input | blind_pigeon | explicit (verify CPU) |
|---|---|---|
| mixed n = 16 | **certified** (0.9 s) | verified (0.03 s) |
| mixed n = 32 | **certified** (1.0 s) | verified (0.17 s) |
| mixed n = 64 | **certified** (3.4 s) | verified (1.2 s) |
| binary_xor n = 64 | timeout | verified (22.8 s) |
| adder k = 2, n = 64 | timeout | verified (7.9 s) |
| adder k = 3, n = 32 | timeout | verified (4.9 s) |
| adder k = 3, n = 64 | timeout | verified (20.9 s) |

* **Blind: 3 of 7.** All three are the mixed-PHP renamings, which W98 lost
  on W52's slow copy.
* **Explicit: 7 of 7.**
* **The adder at k = 2, 3 and large n stays open blind.** V74's capacity
  search on the oriented copy exceeds 10 s.
* **Two explicit certificates take longer than 10 s to verify:**
  binary_xor n = 64 (22.8 s, O(m²) lines) and adder k = 3, n = 64
  (20.9 s). Both are verified, but outside a 10 s window.

## Totals over W94's 64 signed renamings

| | certified |
|---|---|
| W94 cold union | 11 |
| W98 un-flip | 57 |
| **+ W99 blind (pigeon-first first)** | **60** |
| + W99 explicit (generator-assisted) | **64** |

## Recommendation

* **Order:** in the un-flip worker, and in W67's route, which already has
  the pigeon step after W52's, prefer pigeon-first orientation when the
  longest clauses form a disjoint family.
