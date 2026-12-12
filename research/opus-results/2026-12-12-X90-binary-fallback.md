# X90: blind binary-value lemmas certify every PHP adder in W94 and W6, 7 of them open under v3

Written by Opus (Claude Opus 5.5) on 2026-12-12 for todo.md task X90 (measured alternative, after W116 / W92 / X86).

## Method (`experiments/claude_x90_binary_fallback.py`; W116, W92 and the verifier unchanged)

W116's lemma search is monotone first. Adder sum bits are not monotone, so it fails and falls back to `full`, which tests every output state under R_N[v] by a dry branching run and then shrinks it greedily. The profile on adder_k3_16 shows 6,350 lines, 542 k UP checks and 1,316 dry runs: 60 s under cProfile, a timeout cold.

W92 avoids search, but only with the generator's binary weights. Here the weights are found blind:

* **Value tables by forward simulation.**
  * A leaf's output is its literal (value 1 when true).
  * For each pair of child values and output patterns, unit propagation over the node's own clauses sets the node's output pattern S. Its value is the sum.
  * A conflict marks the pair unreachable.
  * An unset output, or one pattern for two values, declines.
* **Lemmas.** For each register v and each pattern P of value u < v, the target is (¬R_N[v] ∨ S_N ≠ P).
  * It is emitted on the node's gadget by W116's UP-guided branching. The gadget is the node's own clauses, the children's lemmas, the verifier's tree clauses and the root unit.
  * There are no dry runs and no shrinking. The root closes as in W116.
* **Replay, recovery, order, classes and the certificate** are W116's (oracle-cert-4, checked by `verify_certificate_v4.py`).
* **Protocol:**
  * cold process, RLIMIT_CPU = 10 s;
  * each source paired with W116's frozen worker, alternating which runs first;
  * one job, load about 20.
* **Inputs (bytes unchanged):**
  * all 24 W94 adder sources;
  * the 74 W6 sources whose name or group contains "adder". These are 12 UNSAT `wphp_adder`, their 12 SAT siblings, and 50 sched / ladder / q-noise sources that the name filter also caught.
* **Comparator:** v3 (X85) on the same bytes.
* **Command:** `python3 -m experiments.claude_x90_binary_fallback W94DIR W6DIR`
* **Base:** `f3449c56`.
* **Cost:** about 10 min.
* **Results files:**
  * `run.jsonl` sha256 `ae19f815…f943f`;
  * `run.json` sha256 `c151790d…3b11`.

## Result: 0 wrong, 0 rejected

| panel | binary (X90) | W116 | v3 |
|---|---|---|---|
| W94 adders (24) | **24** | 15 | 21 |
| W6 `wphp_adder` UNSAT (12) | **12** | 5 | 8 |
| W6 others (62: SAT siblings, sched, ladder, q-noise) | declined at structure | declined at structure | 60 |

| source | X90 lines / CPU | W116 lines / CPU |
|---|---|---|
| w68_adder_32 / 64 | 643 / 0.67 s; 1,423 / 1.5 s | 1,142 / 2.1–2.6 s; 3,084 / 8.0 s or timeout |
| adder_k2_16 / 32 / 64 | 1,138 / 0.59 s; 2,578 / 1.1 s; 5,778 / 3.2 s | 1,986 / 2.8–3.4 s; timeout; timeout |
| adder_k3_8 / 16 / 32 / 64 | 1,222 / 0.52 s; 2,938 / 0.81 s; 6,914 / 1.9 s; 16,030 / 6.0 s | 2,088 / 1.6–1.9 s; 6,350 / 7.1–8.8 s; timeout; timeout |
| wphp_adder_4_8 / 16 / 32 / 64 | 2,412 / 0.65 s; 5,680 / 1.2 s; 13,068 / 3.1 s; 29,624 / **9.8 s** | 3,831 / 5.4 s; timeouts |

* **Certified sources open under v3 (7):**
  * W94 `adder_k2_64` (renamed) and `adder_k3_64` (both presentations);
  * W6 `wphp_adder_2_64`, `3_64`, `4_32` and `4_64`.
* **Lines are 30–45 % below W116's `full`, and CPU is 2–10× lower** where both certify. Lines grow linearly in n: at n = 64 about 45 per hole literal at k = 2, 83 at k = 3 and 115 at k = 4.
* **The margin at the top end is thin.** wphp_adder_4_64 certifies at 9.8 s (29,624 lines).
* **No value-table declines occurred.** On every adder, forward UP set each output and gave one value per pattern.

## Consequence

* **Blind recognition plus binary values closes the adder family that X86's v4 had to skip.** The fallback needs no generator weights, and its lemmas match W92's structure.
* **Policy v5 candidate:** v4 with the tree step enabled on XOR gadgets, using this fallback in place of the skip. Expected gain on W6 and W94 are the 7 sources above, at no loss on the paired adders. It must be measured as a frozen paired run (added as X93).
* **The size bound is now linear in n,** but at k = 4, n = 64 it reaches the clock. Verification is the next limit: at wphp_adder_4_64 it is 4.6 s of 9.8 s (construct 4.5 s).

## Files

* Code: `experiments/claude_x90_binary_fallback.py`
* Results: `experiments/results/x90-binary-fallback/run.jsonl`, `run.json`
