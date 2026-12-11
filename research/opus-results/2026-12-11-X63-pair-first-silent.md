# X63: pair-first stays silent on UNSAT siblings

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X63 (negative control, after X53 / X57).

## Design

* **Stages.** X57's first two stages only, with no fallback:
  1. the sat-shape test;
  2. X53 pair-first: seed mode `pair` (5.5 s slice), then `any` (1.0 s).
* **Clock and checking.** Each input runs in a cold process with RLIMIT_CPU = 10 s. Any model would be written and checked by `verify_model`.
* **UNSAT inputs:**
  * **capacity (24):** tight siblings (m = k·n) whose hole 0 is encoded at most k − 1, so the total capacity is k·n − 1 < m. Six encodings, k = 2 and 3, n = 16 and 32.
  * **x24 (4):** X24's UNSAT perturbed adder siblings.
  * **extra (6):** tight siblings with one extra pigeon clause (m = k·n + 1), k = 2, n = 16.
* **Command:** `python3 -m experiments.claude_x63_pair_first_silent`

## Result

| class | inputs | pass sat-shape | models emitted | give-up CPU (process total) |
|---|---|---|---|---|
| capacity | 24 | 24 | **0** | 0.5–3.1 s |
| x24 UNSAT | 4 | 4 | **0** | 0.7–5.3 s |
| extra pigeon | 6 | 0 (declined) | **0** | 0.4 s |

* **No model on any of the 34 UNSAT inputs.** Every input that passed the sat-shape test (28) went through both seed modes, and each ended with a pigeon unplaced, with no timeouts.
  * Pair-first can only return an assignment that its per-hole oracles accept. The model check on the bytes would reject anything else.
  * So the silence is structural. This run confirms that the route also gives up quickly, instead of consuming the clock.
* **Give-up cost** is 0.5–3.1 s on the capacity siblings and at most 5.3 s on X24's n = 64 UNSAT. In X57's policy, that time comes out of the fallback's budget for such sources.
* **The extra-pigeon siblings (m = k·n + 1) fail sat-shape** as intended: their count of length-n clauses is not a multiple of n. They go straight to the UNSAT routes.

## Files

* Code: `experiments/claude_x63_pair_first_silent.py`
* Result: `experiments/results/x63-pair-first-silent/run.json`
