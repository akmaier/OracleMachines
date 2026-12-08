# V32: compact RUP proofs for the recursion

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V32.

* **Base revision:** `154cd35b`.
* **Replay command (~75 min, about 73 min of which is one fallback):**
  `python3 -m experiments.claude_v32_compact_recursion`
* **Code:** [`experiments/claude_v32_compact_recursion.py`](../../experiments/claude_v32_compact_recursion.py).
* **Output:** [`run.json`](../../experiments/results/claude-v32-compact-recursion/run.json),
  [`run.jsonl`](../../experiments/results/claude-v32-compact-recursion/run.jsonl).

## Method

**V30's problem.** V30's `rprove` re-emitted every reused sub-proof under
every boundary value:
* 16 blocks: 533 lines;
* 64 blocks: 38,455 lines and a 13 s check;
* 256 blocks: did not finish.

**One lemma per refuted component.** Here each refuted component emits one
lemma: the negation of its **support**.
* **Support.** The cut decisions on variables of source clauses that touch
  the component. UP consequences are left to the checker's propagation.
* **Leaf** (at most 32 variables in proof mode): DPLL lines on V18's engine,
  widened by the negated support.
* **Cut node:** binary merges over the cut variables combine the children's
  lemmas.
* **Memo.** Lemmas are memoized by (component clauses, support), so a
  repeated sub-problem emits nothing.

**Leaf size.** Swept at 16, 32 and 64 on chains of 16, 64 and 256 blocks.
32 and 16 give identical proofs; 64 gives about 6× more lines at 64 blocks.

**When the support is too narrow.** Propagation from a far decision may
reach the component, and the checker then rejects the restricted proof.
The proof is rebuilt with **every path decision** in each support. This
is always sound, because UP from all decisions regenerates the search's
assignment. It is checked again.

## Results (53 UNSAT inputs: V16's chains at ratio 4.4 and 3.2, V13's sepchain k = 16 / 32)

| | value |
|---|---|
| proofs accepted by V18's checker | **53 / 53** |
| restricted supports accepted | 39 |
| needed the all-decision fallback | 14 |
| built and checked within 8 s | **49** |
| proof lines (min / median / max) | 29 / 395 / 478,847 |

**Comparison with V30 on the test chains:**

| chain | V30 `rprove` | V32 |
|---|---|---|
| 16 blocks | 533 lines | 43 lines |
| 64 blocks | 38,455 lines, 13 s check | 425 lines, 0.02 s check |
| 256 blocks | no finish | 1,711 lines, 0.13 s check |

**The four over 8 s all used the fallback:**

| source | variables | lines | build + check |
|---|---:|---:|---:|
| chain_r4.4_k256_1 | 3,070 | 943 | 9.7 s |
| chain_r3.2_k128_0 | 1,533 | 3,479 | 12.4 s |
| chain_r3.2_k128_1 | 1,534 | 12,619 | 14.2 s |
| chain_r3.2_k256_1 | 3,069 | **478,847** | **4,354 s** |

## Reading

* **Lemma-per-component proofs make the recursion proof-carrying.** They are
  correct on all 53 inputs, and on 49 they are small and fast enough for
  the deadline: median 395 lines, against tens of thousands for V30's
  re-emission.
* **The restricted support is the right default.** It fails on 14 of 53,
  when unit propagation from a decision outside the component reaches into
  it.
* **The all-decision fallback is sound but can explode.** With every
  decision in every lemma, memo keys stop matching, and one chain needed
  478,847 lines. The precise fix is a support that also includes the
  decisions behind the UP literals that reach the component, i.e. a
  reason-tracking support. That is the next refinement.
* **For V33**, V32 replaces `rprove`. The fallback must be bounded by the
  budget. A source that misses it is downgraded, as V30's rule requires.
