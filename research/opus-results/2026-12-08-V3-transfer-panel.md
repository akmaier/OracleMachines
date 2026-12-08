# V3: a fresh transfer panel, frozen before inspection

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V3.

* **Base revision:** `750d6bfb`.
* **Freeze commit:** `8d38a81d`, holding
  [`manifest.json`](../../experiments/results/claude-v3-transfer-panel/manifest.json).
  The manifest records the design, seeds, input hashes, route-file hashes
  and budget. It was committed before any answer was computed.
* **Replay command (~25 min):** `python3 -m experiments.claude_v3_transfer_panel`
* **Code:** [`experiments/claude_v3_transfer_panel.py`](../../experiments/claude_v3_transfer_panel.py).
* **Output:** [`run.json`](../../experiments/results/claude-v3-transfer-panel/run.json),
  [`run.jsonl`](../../experiments/results/claude-v3-transfer-panel/run.jsonl).
* **Load average:** 5.4–7.1.

## Design (as frozen)

* **Comparator.** F106's frozen route against F114's. Both route-file sets
  are asserted against their manifests. Each route runs through `trial()`
  with the 10 CPU s budget, so every verdict and SAT model is checked.
* **Truth.** Z3 on the original clauses, sharing no code with either route.
* **Generators.** Written for this task; no code from F18, F80 or F101 is
  reused.

  | family | construction |
  |---|---|
  | `sepchain_k{4,8}` | k blocks in a path, each with 10 private variables, consecutive blocks sharing 2 variables (separator width 2); round(r·v) random 3-clauses per block, r ∈ {3.8, 4.4} |
  | `portstar_g{4,6}` | g groups of 6 private variables, each owning 2 hub ports; round(8r) random 3-clauses per group over its variables and ports; 2g random 3-clauses over the ports only |
  | `*_perturbed` | the same source plus k (or g) random 3-clauses, each spanning private variables of three different blocks or groups. This destroys the separator / port-locality invariant. |
  | controls | uniform random 3-CNF with n = 60 at ratios 3.5 and 5.0; planted 3-CNF with n = 60 at ratio 4.26; PHP(5,4) and PHP(6,5) |

* **Presentations.** Every base is also given in one signed shuffle and
  logged as isomorphic to its base. Unique sources are counted by base.
* **Size.** 116 bases and 232 presentations. **0 excluded:** no hash equals
  one of F114's 1,489 training hashes or another base's hash.

## Results

### F106 against F114

**The two routes are identical on all 232 presentations: 0 gains, 0 losses,
the same steps, 0 budget stops.**

This zero is informative. F114's changes (the UP pre-check and cap 3,072)
act only inside the multi-group split, and no fresh family reaches the
split.

### Unique sources (F114 = F106)

Each cell counts unique sources decided in both presentations / one / none.

| family | SAT both / one / none | UNSAT both / one / none | deciding step |
|---|---|---|---|
| sepchain_k4 | 1 / 0 / 0 | 11 / 0 / 0 | r1_separator |
| sepchain_k4_perturbed | 0 / 0 / **1** | 11 / 0 / 0 | cycle_repair_router |
| sepchain_k8 | – | 12 / 0 / 0 | r1_separator |
| sepchain_k8_perturbed | – | 12 / 0 / 0 | cycle_repair_router (max 7.55 s) |
| portstar_g4 | 3 / 0 / 0 | 9 / 0 / 0 | r1_separator |
| portstar_g4_perturbed | 2 / **1** / 0 | 7 / 0 / **2** | cycle_repair_router |
| portstar_g6 | 3 / 0 / 0 | 9 / 0 / 0 | r1_separator |
| portstar_g6_perturbed | 0 / 0 / **2** | 9 / 0 / **1** | cycle_repair_router (2 by R1) |
| control random 3.5 | 3 / **2** / 1 | – | cycle_repair_router |
| control random 5.0 | – | 0 / 0 / 6 | – |
| control planted 4.26 | 0 / **4** / 2 | – | cycle_repair_router |
| control PHP | – | 0 / 0 / 2 | – |
| **all (116)** | **12 / 7 / 6** | **80 / 0 / 11** | |

## Reading

* **Transfer of the separator rule.** Every unperturbed sepchain and
  portstar source is decided by `r1_separator`, in both presentations:
  48 / 48 sources, max 2.3 s. This family was constructed independently.
* **The perturbation removes R1's decisions but not the UNSAT verdicts.**
  * After perturbation, only 2 of 48 sources are still decided by R1.
  * The cycle-repair router decides 41 of the 43 perturbed UNSAT sources.
    The inputs (≤ 94 variables) are small enough for its search.
  * The misses concentrate on perturbed SAT: 3 of 6 SAT sources undecided
    and 1 decided in one presentation only.
  * The invariant matters for which step decides, and for SAT, but at this
    size it does not decide coverage of UNSAT.
* **Presentation sensitivity (new).** Seven unique sources are decided in
  one presentation and not in its signed shuffle. All seven are SAT and all
  go through the cycle-repair router:
  * 4 planted controls;
  * 2 random 3.5 controls;
  * 1 perturbed portstar.

  The router's search depends on variable labels and order. Counting
  presentations instead of unique sources would overstate coverage, as
  would counting a source decided in one presentation as decided.
* **Controls.**
  * Random 5.0 (6 sources) and PHP (2 sources) are all declined.
  * Random 3.5 and planted SAT are decided in 9 of 24 presentations.
  * These match the known residue (F65) and V8's PHP result.
* **Limitation of the design, kept as frozen.** The sepchain ratios were
  too high for 12–14-variable blocks. One UNSAT block makes the whole chain
  UNSAT, so only 3 of 48 sepchain sources are SAT. A follow-up panel should
  tune each block to the threshold with a new seed, frozen again.
* **V7** (warm against cold component caching) can now use this frozen
  panel and its shuffled mates.
