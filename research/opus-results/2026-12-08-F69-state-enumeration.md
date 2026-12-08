# F69: worst-case joint-state enumeration before the split

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F64.

* **Base revision:** `6e4df8de`.
* **Replay command (~1 min):** `python3 -m experiments.claude_f69_state_enumeration`
* **Code:** [`experiments/claude_f69_state_enumeration.py`](../../experiments/claude_f69_state_enumeration.py).
* **Output:** [`run.json`](../../experiments/results/claude-f69-state-enumeration/run.json).

## Setup

* **What is recomputed.** For UNSAT inputs, the joint-state search of
  F16's group step (under F42's rule), exactly as the step does it:
  * the states per group (orientation × minimal cover, filtered by the
    intra-group tables);
  * the product size;
  * the combinations checked and the CPU of the enumeration.
* **Inputs.** F46's 11 g = 7, F55's 12 g = 8 and F62's 10 g = 9 split
  refutations.
* **Pairwise filter (arc consistency).** Also measured: a state of group i
  is dropped when some cross table touching only groups i and j is kept by
  no pair (that state, any surviving state of j). The filter is sound: a
  dropped state cannot be part of any combination that keeps every cross
  table. All cross tables here touch exactly two groups.

## Results

| set | inputs | states per group | combinations checked | enumeration CPU | joint state found | product after pairwise filter |
|---|---:|---|---:|---:|---:|---|
| g = 7 | 11 | 1, 4 × 6 | 4,096 | 0.042–0.068 s | 0 | **0 in 11 / 11** |
| g = 8 | 12 | 1, 4 × 7 | 16,384 | 0.167–0.304 s | 0 | **0 in 12 / 12** |
| g = 9 | 10 | 1, 4 × 8 | 65,536 | **0.828–1.323 s** | 0 | **0 in 7 / 10**; 65,536 (no reduction) in 3 |

## Reading

* **For UNSAT inputs the group step walks the whole product (4^(g−1))**
  before reaching the split. At g = 9 that is about 1 s, 10–13 % of the
  budget, and it grows 4× per group.
  * g9_39, F62's one budget stop (10.03 s), spends 1.27 s here.
* **The pairwise filter settles it in most cases.** It empties some
  group's state list, so no joint state exists, in all g = 7 and g = 8
  inputs and in 7 of 10 at g = 9. The step can go to the split at once.
* **Where the filter does not help.** In g9_17, g9_24 and g9_37 it removes
  nothing: every pair of states is locally consistent, and the
  contradiction only shows over three or more groups. There a backtracking
  search with forward checking on the cross tables would still beat the
  full product. Each cross table touches two groups, so it is a binary
  CSP over at most 4 values per group.
* **F70** is added: replace `product(*states)` with pairwise filtering
  followed by backtracking. Require identical verdicts, and the same joint
  state chosen on SAT inputs, or a documented change in which one is
  chosen.
