# X103: a first-largest target cell halves the refinements of the canonical search (−49%, CPU −27%), same class counts

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X103 (growing-family bound, after X87 / X96 / Z1 / X108).

## What was left to measure

The row asked for two things.

* **(a) Orbit pruning with stored generators.** This is already in X87.
  * Children in the orbit of an explored child, under the found automorphisms fixing the path, are skipped before refining.
  * Back-jumps follow automorphisms found at leaves.
  * Z1 showed that on S_m one extra leaf per stabilizer level is necessary, so m leaves is a floor for any pruning by generators.
* **(b) A first-largest target cell.** This is new, and it is what was run.

## Setup (`experiments/claude_x103_target_cells.py`)

* **Search.** X108's search (X87's decisions, faster bookkeeping), with the target cell chosen by one of three rules on the current ordered partition:
  * **smallest:** X87 / X108; the smallest non-singleton literal cell, least start;
  * **first:** the non-singleton literal cell with the least start;
  * **first_largest:** the largest non-singleton literal cell, least start.
* **Why every rule is canonical.** Each rule depends only on the ordered partition, so each yields a canonical form. Different rules pick different canonical leaves, so they are compared by **class count** (`canon_signed` forms per instance), not by bytes.
* **Inputs, X108's:**
  * Z1's first holes, full search, no early exit (totalizer, adder, modulo totalizer, Sinz; n = 4–64);
  * renamed adders, k = 2, 3, n = 8–64, seeds 108108–108110, every hole ordered with the early-exit set.
* **Load.** The counts (refinements, leaves) do not depend on load. CPU was interleaved across rules at load about 20.
* **Run:**
  * **command:** `python3 -m experiments.claude_x103_target_cells`;
  * **base:** `2cadeb7c`.
* **Results files:**
  * `run.jsonl` sha256 `983dd177…c9f`;
  * `run.json` sha256 `eccbef56…3ac`.

## Result: class counts equal under all three rules on 44 / 44 inputs; 0 budget hits

| rule | refinements (total) | CPU (total) |
|---|---|---|
| smallest (X108) | 150,242 | 200.0 s |
| first | 89,011 (−41%) | 161.6 s (−19%) |
| **first_largest** | **76,143 (−49%)** | **145.7 s (−27%)** |

| input | m | smallest: refinements / leaves / CPU | first_largest: refinements / leaves / CPU |
|---|---|---|---|
| Z1 tree holes (totalizer = adder = mto counts) | 65 | 1,770 / 59 / 0.39–0.98 s | 1,264 / 59 / 0.29–0.88 s |
| Z1 tree holes | 129 | 7,503 / 122 / 2.5–7.1 s | 5,199 / 122 / 2.0–6.3 s |
| renamed adder k = 2, all holes | 65 | 3,599 / 59 / 2.5–3.8 s | 1,700–1,736 / 38–39 / 1.8–3.3 s |
| renamed adder k = 2, all holes | 129 | 15,189 / 122 / 16.9–17.2 s | 6,630–7,232 / 72–84 / 12.2–13.1 s |
| renamed adder k = 3, all holes | 97 | 3,782 / 61 / 6.0–6.2 s | 1,649–1,788 / 34–39 / 4.4–4.7 s |
| renamed adder k = 3, all holes | 193 | 15,562 / 124 / 33.2–33.9 s | 6,878–7,111 / 76–80 / 22.8–23.7 s |
| Sinz (control) | 9–129 | 1 / 1 | 1 / 1 |

* **On a single hole with full search (Z1),** the leaf count is unchanged (59 at m = 65, 122 at m = 129; about one leaf per stabilizer level, as Z1 predicts). Only the refinements per leaf fall, by about 30%: larger target cells finish more levels per individualization.
* **On whole renamed instances,** first_largest also reaches fewer leaves (34–84 instead of 59–124). The first leaf matches an earlier hole's canonical form sooner, so the early exit fires earlier.
* **CPU falls less than the refinement count,** because leaf emission plus `canon_signed` (unchanged per leaf) and the target-cell scan take a larger share.
* **first vs first_largest:** "first" is close on k = 2, but clearly worse on k = 3 (11,251–11,478 vs 6,878–7,111 refinements at m = 193).

## Consequence

* **Stored-generator pruning is not the lever.** X87 already has it, and Z1's floor of m leaves holds.
* **The target-cell rule is a cheap lever:** −49% refinements and −27% CPU on these inputs with identical class counts. One clock of ordering then reaches renamed adder k = 3, n = 32 (m = 97) in 4.4–4.7 s instead of 6.0–6.2 s.
* **Adoption needs a new policy version.** Changing the rule in v7d changes the emitted canonical forms (not the classes), and certificates depend on the emitted forms. It would need a v7e with its own frozen manifest and a paired run. This was not done here.

## Files

* Code: `experiments/claude_x103_target_cells.py`
* Results: `experiments/results/x103-target-cells/run.jsonl`, `run.json`
