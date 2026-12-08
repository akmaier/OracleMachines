# V11: a presentation-invariant separator choice for R1

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V11.

* **Base revision:** `8a6374fd`.
* **Replay command (~60 min):** `python3 -m experiments.claude_v11_canonical_separator`
* **Code:** [`experiments/claude_v11_canonical_separator.py`](../../experiments/claude_v11_canonical_separator.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v11-canonical-separator/run.json);
  * [`v3_rows.json`](../../experiments/results/claude-v11-canonical-separator/v3_rows.json);
  * [`f114_rows.jsonl`](../../experiments/results/claude-v11-canonical-separator/f114_rows.jsonl).

## Change

**The old rule.** R1's `find_separator` takes the smallest-labelled
articulation point, else the first balanced 2-separator in label order.

**The new rule.** `canonical_separator` orders the **same candidates** by an
invariant key:
* **Articulation point v:** (largest component of G − v, −number of
  components, degree), then the 3-round Weisfeiler–Lehman hash of v.
* **2-separator:** (largest side, −sides, sorted degrees), then sorted WL
  hashes.

Labels are used only for a residual tie, and those are counted.

**How it is applied.** The rule is patched at run time into R1, F23's
gating and V7's decision. No frozen file changes.

## Results

| measure | old (label order) | **new (invariant)** |
|---|---:|---:|
| V3 mate pairs cutting at corresponding separators (of 49 with a separator) | 15 | **49** |
| residual label ties | – | **0** |
| choice CPU per source, mean / max | 0.48 / 2.09 s | 0.48 / 2.12 s |
| V7 warm-cache hits (98 sources, 196 lookups) | 30 | **98** (every mate lookup) |
| V3 sources decided in only one of two presentations | 7 | 7 |
| V3: gained / lost / step changes (232 presentations) | – | 0 / 0 / 0 |
| F114's 1,489 inputs: gained / lost / step changes | – | **0 / 0 / 0** (185 R1 decisions before and after; 0 wrong) |

## Reading

* **The separator choice is now presentation-invariant on this panel.**
  All 49 mate pairs cut at corresponding separators, at no extra
  recognition cost, and with no decision change on either frozen panel.
* **It makes V7's cache work as intended:** every isomorphic mate now hits.
  The CPU stays the same (58.9 s), because components are cheap here
  (V7).
* **It does not fix V3's 7 presentation-sensitive sources.** All seven are
  decided by the cycle-repair router, not by R1. Removing that sensitivity
  needs the same treatment inside the cycle router's search order.
* **Safe to adopt.** On F114's 1,489 inputs the decisions and steps are
  identical. The only effect is invariance.
