# H22-09: panel repeat accounting. Only discordant first-run cells get paired repeats (100 % coverage); concordant cells are never replicated. X255 has 3 stable candidate-only and 1 inconsistent; X259 has 3 stable candidate-only and 27 stable reference-only. The X259 W6 run stays unverified

Written by Opus (Claude Opus 5.5) on 2026-12-22 for todo.md task H22-09. Base commit `03906e856`. Records only.

- **Module:** `experiments/claude_h22_09_panel_repeats.py`.
- **Output:** `experiments/results/h22-09-panel-repeats/repeats.json` (sha256 `f9a3a21f…`).
- **Also covered:** X255's first grid run and X260's panels, which use the same harness, for comparison.
- **Repository only.**

## Design being audited (X240's `pair()`, used by X248 / X249 / X255 / X259 / X260)

**Initial run.** One initial run per item (`run: ''`) of both arms. An item counts as ok when its result is `certified`; each row also carries the v11 replay.

**Repeats.** Items whose ok differs between the arms ("changed") get **two repeats** of both arms (`_r0`, `_r1`).

**Classification:**
- **Stable** means both repeats fall in the initial cell.
- Every other repeated item is **inconsistent**.
- Concordant cells (both, neither) are **not repeated**.

## Results per file

Unique (set, id, run) keys hold in all four files, and there are no orphan repeats.

| File | Rows (initial + repeat) | Initial cells | Repeat coverage | Classes |
|---|---|---|---|---|
| **X255** grid run 2 + panels | 270 + 8 | both 176, cand-only 4, neither 90 | cand-only 4 / 4 (both repeats); both 0 / 176; neither 0 / 90 | **unreplicated** both 176, neither 90; **paired** stable cand-only 3, inconsistent 1 |
| X255 grid run 1 | 90 + 4 | both 52, cand-only 2, neither 36 | cand-only 2 / 2; others 0 | unreplicated 52 + 36; paired stable cand-only 1, inconsistent 1 |
| **X259** grid + panels | 270 + 60 | both 147, cand-only 3, ref-only 27, neither 93 | cand-only 3 / 3; ref-only 27 / 27; others 0 | unreplicated 147 + 93; paired stable cand-only 3, **stable ref-only 27** |
| X260 grid + panels | 270 + 6 | both 174, cand-only 3, neither 93 | cand-only 3 / 3; others 0 | unreplicated 174 + 93; paired stable cand-only 3 |

**X255 and X259 equal the review's counts:**
- X255: 176 / 3 / 1 / 90.
- X259: 147 / 3 / 27 / 93.

**Further checks:**
- Each file agrees with its `panels.json` on the changed set, the stable gains and the stable losses.
- In every file: 0 wrong answers, and 0 replay failures over initial rows plus repeats.

## Changed signs

**X255, the only inconsistent item: x246 `bubble_2_80`.** It was candidate-only at first. In grid run 2 its repeats were both / cand-only; in grid run 1 they were both / both. The reference arm v7k22g sits on its 10 s edge there: one certification at 10.02 s, one timeout. The candidate certified in every run.

**X255's three stable candidate-only items:**
- x195 `wphp__bubble_2_80`;
- x239 `wphp__commander_4_36`;
- x246 `bubble_3_48`.

In grid run 1, `bubble_3_48` is also stable.

**X259:** none of its 30 repeated items changed sign.
- The 3 candidate-only items: x195 `wphp__bubble_2_80`, x215 `wphp__commander_3_52`, x246 `bubble_2_80`.
- The 27 reference-only items: order / sinz / totalizer, listed in the JSON.

**X260:** none of its 3 repeated items changed sign.

## Paired repeats against unreplicated cells

**Only discordant cells are replicated.** That is 4 + 2 + 30 + 3 items across the four files.

**Every concordant cell rests on one run:** 176 + 90 (X255), 147 + 93 (X259), 174 + 93 (X260).

**Cross-run evidence on concordant cells.** The reference arm v7k22g ran in every file: 4 runs on the X246 grid, 3 on the panels. Its first-run verdict differs between runs on **2 of 270 items**:

| Item | X255 | X259 | X260 |
|---|---|---|---|
| x211 `wphp__totalizer_3_88` | certified (9.708 s) | timeout | timeout |
| x215 `wphp__commander_3_52` | certified (9.368 s) | timeout | timeout |

**So the 10 s edge moves single-run verdicts between runs.**
- In X255, x215 `wphp__commander_3_52` was concordant ("both") and never repeated. In X259 / X260 it is a stable candidate-only gain.
- A concordant cell is therefore not evidence that the arms agree stably on an edge item. Only the paired repeats give that.

## X259's stopped W6 run

The run was stopped after 1,120 of 3,500 sources, and its partial log was deleted. `experiments/results/x259-split-gated/w6` is absent, so no receipts are retained. Its "no changed verdict among 1,120" is **unverified** and carries no weight.

## Reproduce

```sh
python3 -m experiments.claude_h22_09_panel_repeats   # repository only, < 1 s
```
