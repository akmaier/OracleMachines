# AE8 (still open): A proof-order search, with each mapped sinz clause checked against the bubble hole, v4's counter and all earlier mapped lines, reproduces AD11's k = 2 maps (n = 20 / 48, lifted proofs checked, capacity k ± 1 rejected). It finds no k = 3 map. Greedy gets stuck early. Local repair (up to 71 candidate swaps) stops at the ternary clause tying a(i−1, j−1), v_i and a(i, j), e.g. (¬v_2 ∨ ¬a(1,1) ∨ a(2,2)) at n = 20, although 10 equal-function candidates exist for a(2,2). Neither search is exhaustive, so this is not a proof that no map exists

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE8.

## Method (`experiments/claude_ae8_bubble_sequential.py`, base `94bb2e6e8`)

**Candidates.** As in AD11, every sinz auxiliary a(i, j) ("≥ j + 1 of v_0 … v_i") gets the bubble auxiliaries with the same least-model function (fingerprints on 800 seeded inputs). Two exceptions:
* impossible counts map to bubble's forced-false variable;
* a(0, 0) maps to v_0.

**Two searches.** Both check the mapped sinz local clauses in proof order, which is how the lifted proof is verified. Each line must be RUP against the hole's local clauses, plus v4's sequential counter, plus all earlier mapped lines.

| search | how it chooses |
|---|---|
| greedy | for each clause introducing unmapped auxiliaries, take the first candidate combination that makes the line RUP; no backtracking |
| repair | start from AD11's tie-break map (the candidate directly implied by φ(a(i − 1, j)) first); at the first failing line, try the other candidates of that line's auxiliaries; keep a change if the first failure moves later; at most 200 trials |

**A complete map** is then checked as AC7 does: all mapped local lines plus the mapped sinz proof, by RUP against local + counter, then claimed again at capacity k ± 1.

**An intermediate version** checked without the counter clauses. It was too strict: it also failed the k = 2 controls, so the counter is part of the check here.

**Results file:** `run.json` `4f46afe2…`.

## Result

| k | n | greedy | repair | lifted proof | claimed at k − 1 / k + 1 |
|---|---|---|---|---|---|
| 2 | 20 | stuck at line 11 | **map found** (0 repairs: AD11's map) | ✓ 320 lines, 20 ms | rejected / rejected |
| 2 | 48 | stuck at line 10 | **map found** (0 repairs) | ✓ 768 lines, 78 ms | rejected / rejected |
| 3 | 20 | stuck at line 14 | stuck at line 14 after 9 trials: (¬v_2 ∨ ¬a(1,1) ∨ a(2,2)) | — | — |
| 3 | 48 | stuck at line 13 | stuck at line 23 after 71 trials: (¬v_4 ∨ ¬a(·, 2) …) | — | — |

**Why greedy fails even at k = 2.** It commits to the first candidate of each auxiliary. Lines that later mention only mapped variables (sinz's at-most clauses) then are not RUP, and nothing can be changed afterwards.

**Where k = 3 breaks.** The failing lines are sinz's "two levels up" ternaries (¬v_i ∨ ¬a(i − 1, j − 1) ∨ a(i, j)) with j = 2. Bubble computes "≥ 3 of a prefix" as a second-pass running maximum over first-pass minima. A candidate with the right least-model function exists, but unit propagation from v_i and the image of a(i − 1, 1) does not reach it. The image of a(i − 1, 1) is a first-pass minimum, which reaches the second pass only through a comparator chain that UP does not traverse from this side.

## Reading

* **For bubble at k = 3, the question stays open.** No map was found by the greedy or the local-repair search, and no obstruction was proved. AD11's exact necessary condition holds at every position. A complete answer needs either an exhaustive search over the candidate product per pass (feasible at n = 20, where each a(i, j) has ≤ 10 candidates, with propagation-based pruning), or an argument that bubble's pass structure forbids a one-literal image of a(i, 1) usable at level 2.
* **Practical consequence:** bubble holes at k ≥ 3 keep needing CDCL class proofs (X216) or a bubble-aligned counter, as AE2 proposes for commander.

## Files

* Code: `experiments/claude_ae8_bubble_sequential.py`
* Results: `experiments/results/ae8-bubble-sequential/run.json`
