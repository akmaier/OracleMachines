# X127: on a third locked holdout, v7j (v7g + gated probSAT) beats v7 148 vs 116 (+32 −0), 0 wrong; rule met

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X127 (test on untouched inputs, after X124 / X125).

## Protocol, frozen before generation (`experiments/claude_x127_third_holdout.py`, derived from X107)

* **Candidate v7j:** X125's v7i, used unchanged with its frozen manifest. It is v7g's routes (v7d → v7e → v7f → v7g: X108's search, first-largest target cell, X122's pigeon walk, shape route first on mixed classes) plus X125's gated probSAT slice.
* **Comparator: v7 (X105),** the last baseline adopted on a locked holdout (X13).
* **Freezing.** `experiments/results/x127-third-holdout/protocol.json` was committed (`dabc888d`) before any input existed. `run` checks the module hash and both manifests.
* **Holdout (164 inputs), truth withheld from the workers:**
  * **mixes (144):** three X58 mixes not used by any earlier panel: H1 totalizer/commander, H2 adder/bubble/totalizer, H3 order/adder/commander. k = 2, 3 and n = 16, 24, 32, UNSAT and SAT siblings, so 36 bases, each as base bytes plus X75's transform at three seeds (127127 + 10 b + t);
  * **random (20):** uniform random 3-SAT, n = 200, m = 852 (ratio 4.26), base bytes only. Truth is unknown, so these are not scored for "wrong", but every answer is still checked by the verifiers.
* **Acceptance rule, X13's, with the arms renamed:** keep v7j iff (a) 0 wrong and 0 rejected in both arms, and (b) v7j-only ≥ v7-only certified presentations.
* **Run:** one cold process per arm per input, RLIMIT_CPU = 10 s, alternating order, 3 jobs, load about 20, about 30 min.
* **Results files:**
  * `run.jsonl` sha256 `20cd19e2…be86`;
  * `run.json` sha256 `30c8c6ec…ddcd`.

## Result: the rule is met, so v7j is kept

| | v7j | v7 |
|---|---|---|
| certified (164) | **148** | 116 |
| only this arm | **32** | 0 |
| wrong / rejected / errors | 0 / 0 / 0 | 0 / 0 / 0 |
| timeouts | 16 | 48 |
| SAT mixes (72) | 72 | 72 |
| UNSAT mixes (72) | **66** | 38 |
| random 3-SAT (20) | **10** (7 by probSAT, 3 by v67) | 6 (4 v67, 2 CDCL) |
| bases certified on the first presentation (56) | **46** | 38 |
| bases certified on all presentations (56) | **44** | 32 |

The sign test is p = 5 × 10⁻¹⁰ (32 : 0).

* **The 28 UNSAT gains on the mixes:**
  * H1 at k = 3, n = 24 and n = 32 (all four presentations each);
  * H2 / H3 at k = 3, n = 16 (all four) and n = 24 (the three transforms);
  * H2 / H3 at k = 2, n = 32 (the three transforms).
  * Every one is certified by `shape_first` / `shape_first+canon`.
* **The 4 gains on random 3-SAT:** v7j certifies 10 of 20, all SAT, and v7 certifies 6.
* **The residual (16):**
  * the 6 renamed H2 / H3 transforms at k = 3, n = 32;
  * 10 random instances. Some are presumably UNSAT at this ratio, which neither arm refutes in 10 s.
* **On every SAT mix both arms certify by pair-first.**

## Consequence

* **The v7d → v7j chain holds on unseen mixes.** It doubles v7's UNSAT coverage of renamed mixes there (38 → 66 of 72) and adds random-family SAT witnesses, with no losses and no wrong answers.
* **The same frontier as X124.** Renamed mixed k = 3 instances at n = 32 remain open (X130 profiles them).
* **v7j becomes the baseline,** to be adopted in place of v7 by the review. Its whole lineage is frozen:
  * manifests X113 / X115 / X123 / X124 / X116 / X125;
  * holdout protocols X13 / X107 / X127.

## Files

* Code: `experiments/claude_x127_third_holdout.py`
* Protocol: `experiments/results/x127-third-holdout/protocol.json`
* Results: `experiments/results/x127-third-holdout/run.jsonl`, `run.json`
