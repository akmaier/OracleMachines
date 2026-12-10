# W73: decision-list lemmas beyond V72's commander group size

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W73.

* **Code:** [`experiments/claude_w73_commander_groups.py`](../../experiments/claude_w73_commander_groups.py)
* **Command:** `python3 -m experiments.claude_w73_commander_groups`
* **Output:** [`run.json`](../../experiments/results/w73-commander-groups/run.json).
  The certificates regenerate deterministically and are not committed.

## Construction

* This is W46's commander-with-registers encoding with the group size g
  as a parameter.
  * Each group gets commanders c_i for i = 1 … min(k + 1, |G|), with all
    subset clauses.
  * The register chain and the final unit are unchanged.
* **Sanity check:** with g = k + 2 the encoding equals W46's (V72's)
  clause for clause, checked for k = 2 and k = 3.
* **Instances:** weak PHP(kn + 1, n) with k = 2–4, g = 2 … k + 4 and
  n = 8–64: 72 configurations.
* Depending on m mod g, the last group has 1 to g literals. A single-literal
  last group occurs in 28 configurations.
* **Proof:** W70's generator, applied unchanged.
* **Checking:** the standalone verifier (`verify_certificate.py`,
  unchanged).

## Results

**All 72 certificates verify. None is rejected.**

| k | g | lines at n = 8 / 16 / 32 / 64 | lines per hole literal (n = 64) | max verify CPU |
|---|---|---|---|---|
| 2 | 2 | 44 / 84 / 164 / 324 | 2.5 | 0.29 s |
| 2 | 4 (V72) | 52 / 100 / 196 / 388 | 3.0 | 0.33 s |
| 2 | 6 | 64 / 124 / 248 / 492 | 3.8 | 0.61 s |
| 3 | 2 | 89 / 173 / 341 / 677 | 3.5 | 0.65 s |
| 3 | 5 (V72) | 161 / 309 / 616 / 1,229 | 6.4 | 1.07 s |
| 3 | 7 | 237 / 505 / 986 / 1,965 | 10.2 | 2.27 s |
| 4 | 2 | 150 / 294 / 582 / 1,158 | 4.5 | 1.11 s |
| 4 | 6 (V72) | 417 / 849 / 1,697 / 3,409 | 13.3 | 2.86 s |
| 4 | 8 | 810 / 1,614 / 3,222 / 6,438 | 25.1 | 9.0 s |

All 18 (k, g) pairs are in `run.json`.

* **For every k and g, lines grow linearly in n.**
* **Lines per hole literal grow with g**, roughly with the number of
  prefix assignments having at most l true literals (Σ_l Σ_d C(d−1, ≤ l−1)).
  The smallest groups give the shortest proofs.
* **g = 2 < k + 1 is accepted.** In those groups c_{l+1} does not exist
  for l ≥ 2. W70's argument uses c_{l+1} only when j = l true literals are
  already in the prefix, and that needs l ≤ |G|. For larger l the
  decision list has no node with j = l, so this is consistent.

## Not done

* A two-level commander (commanders of commanders) was not built.
* The repository has no bimander-style at-most-k encoding, so none was
  tested.
* The register chain is the same in every variant, so this checks the
  group-size dependence of W70's argument, not other chain shapes.
