# W41: negative control for W37's two-hop signature

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W41.

* **Code:** [`experiments/claude_w41_twohop_control.py`](../../experiments/claude_w41_twohop_control.py)
  (base `df573e15`).
* **Command:** `python3 -m experiments.claude_w41_twohop_control`
* **Output:** [`run.json`](../../experiments/results/w41-twohop-control/run.json)

## Construction

* Weak PHP(k, n) with k = 2, 3 and n = 8, 16, 32.
* Each hole is a Sinz at-most-k chain over its m = kn + 1 literals.
* The chain order is the identity with one transposition (a, a + d) of two
  middle positions, at least k + 1 from either end. All such positions have
  the same two-hop signature.
* Two variants:
  * `distinct`: a different a per hole, so no two holes are positionally
    isomorphic.
  * `paired`: holes 2i and 2i + 1 share a, so the classes have size 2.
* d = 1 (adjacent) and d = 3.
* Each input appears as the original and 3 clause-order shuffles: 96 inputs.
* **Ground truth:** first-occurrence keys against W29's backtracking
  canonical classes, computed per input. Refinement helps iff there are
  fewer classes than keys.

## Results

| set | n | refinement helps | W26 refines | W37 refines | W37 false positive | W37 false negative | decided v81 / w26 / w37 / w13 | CPU v81 / w13 |
|---|---|---|---|---|---|---|---|---|
| distinct, original | 12 | 0 | 12 | 12 | 12 | 0 | 10 / 10 / 10 / 10 | 42.2 / 41.0 s |
| distinct, shuffled | 36 | 0 | 36 | 36 | 36 | 0 | 27 / 30 / 30 / 30 | 147 / 125 s |
| paired, original | 12 | 0 | 12 | 12 | 12 | 0 | 10 / 10 / 10 / 10 | 31.5 / 31.0 s |
| paired, shuffled | 36 | 36 | 36 | 36 | 0 | 0 | 27 / 30 / 30 / 30 | 150 / 94.6 s |

0 wrong.

* **(a) Equal signature, not mergeable: the premise fails as constructed.**
  * The two-hop signature is identical on every hole: 1 profile per input.
  * W37's guard refines all 96 inputs.
  * Refinement can merge nothing on 60 of them: the distinct inputs, and
    the paired originals, whose first-occurrence keys already merge.
  * W26 behaves the same. The two-hop signature adds nothing here.
* **(b) Mergeable, unequal signature: never.**
  * Over all components, no W29 class contains two signatures
    (`sig_split_classes = 0`).
  * This is expected, not just observed. W13 and W29 rename auxiliaries
    without changing signs, and the signature is built only from signs and
    occurrence counts inside the component. So **the guard has no false
    negatives**: its errors are only extra refinement, which costs time and
    is never unsound.

### The wins on distinct shuffles do not come from refinement

The always-refine arm (`w13`) decides 3 distinct shuffles that plain V81
does not: `distinct_d3_2_32`, in 5.7–6.2 s against a 10 s timeout. Nothing
merges there, since keys equal classes.

These arms use W13's patch, which binds V74's original capacity search (the
W64 defect). V81's own route tries the fast greedy capacity first and falls
back to the same search. The likely cause of the difference is therefore
the capacity function, not the hole classes. This is unverified.

## Reading

* W37's guard is a sound but coarse filter: no false negatives, and false
  positives whenever holes differ beyond two hops.
* Together with W37b, where it was too costly as written, there is no case
  for replacing W26's guard with it.
* W61 (lazy refinement) makes the guard question moot: it canonicalises
  only on profile collisions, inside the single pass.
