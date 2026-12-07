# F8 — Depth ≤ 2 backdoors to renamable Horn on the 61 misses

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after R3.

* **Base revision:** `c6d83590`.
* **Command (1,254 s wall):** `python3 -m experiments.claude_f8_renamable_horn`.
* **Code:** [`experiments/claude_f8_renamable_horn.py`](../../experiments/claude_f8_renamable_horn.py).
  It uses R3's search, inputs, frozen ordering, unit propagation and ten CPU
  seconds per arm.
* **Output:** [`experiments/results/claude-f8-renamable-horn/run.jsonl`](../../experiments/results/claude-f8-renamable-horn/run.jsonl).

## Terminal

Each connected component of the residual is tested in turn.

* **Krom component:** decided by 2-SAT, as in R3.
* **Other component:** a Lewis renaming test. The requirement "at most one
  positive literal per clause after flipping" becomes a 2-CNF over flip
  variables.
  * If that 2-CNF is satisfiable, rename the component and compute the Horn
    minimal model (or a refutation), then rename back.
  * Otherwise the component is not terminal.

Plain Horn is the special case with no flips.

**Checks.** Every SAT model is checked on all original clauses. Every UNSAT
leaf would be Z3-checked, but none occurred.

## Results

| arm | SAT | UNSAT | declined | budget stops | largest search (leaves) |
|---|---:|---:|---:|---:|---:|
| depth1 | 0 | 0 | 61 | 0 | 201 |
| depth2 | **3** | 0 | 3 | 55 | 6,169 |
| weak_sat | 3 | 0 | 3 | 55 | 6,132 |

The decided sources, all SAT with checked models:

| source | sha256 | deciding leaf | residual | depth2 CPU | in R3? |
|---|---|---|---|---:|---|
| archive 978 | `c3c88bc40548` | x2 = 0, x22 = 1 | one binary clause | 0.56 s | yes |
| archive 1447 | `9934d96e7284` | x48 = 0, x28 = 0 | empty | 1.64 s | yes |
| **archive 1410** | `535d8e2569e1` | x1 = 0, x6 = 0 | after propagation: 41 of 48 assigned; **4 clauses in one component, renamable Horn but neither Horn nor Krom** | 0.99 s | **new** |

* **The renamable-Horn terminal adds one original-source decision,** archive
  1410, beyond R3's two. It still has the same character: two decisions plus
  unit propagation leave a four-clause residual. The renaming test closes a
  case that R3's Horn/Krom test missed by a narrow margin.
* **The test is more expensive.** Pair constraints are quadratic in clause
  width and are built per component, so 55 inputs now hit the ten-second
  budget at depth 2. R3 finished that search and declined them. No UNSAT tree
  closed within budget.
* **Overlap:** 978 and 1447 overlap with R3. Relative to the structural
  union, all three are new direct SAT decisions, but they come from search,
  not structure, and remain outside the dispatcher (as with R3).

## Limits

* Only one ordering is used, and terminals are tested per leaf without
  caching.
* The budget stops mean depth 2 was **not exhausted** on 55 inputs. A faster
  renaming test (an incremental 2-SAT) could change the counts.
* No UNSAT decisions were made, so no strong backdoor trees exist to report.
