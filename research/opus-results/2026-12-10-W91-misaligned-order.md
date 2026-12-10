# W91: misaligned literal order for W89 (negative control)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W91.

* **Code:** [`experiments/claude_w91_misaligned_order.py`](../../experiments/claude_w91_misaligned_order.py)
* **Command:** `python3 -m experiments.claude_w91_misaligned_order`
* **Output:** [`run.json`](../../experiments/results/w91-misaligned-order/run.json)

## Premise under test

W89 lists the hole literals in the adder's leaf order. The verifier's tree
counter then splits exactly like the adder, so each node lemma is local.

Here the hole's `lits`, and with them the verifier's totalizer, follow a
different order:

* **reversed;**
* **shuffled,** with seed 91.

The adder keeps its own tree. W89's construction is otherwise unchanged,
except that a node gadget that is not UNSAT is recorded instead of
asserting. The instances are k = 1 and 2, with n = 8 and 16.

## Results

| k | n | order | node lemmas derived / attempted | certificate |
|---|---|---|---|---|
| 1 | 8 | aligned | 25 / 25 | **verified** |
| 1 | 8 | reversed | 12 / 25 | rejected |
| 1 | 8 | shuffled | 13 / 25 | rejected |
| 1 | 16 | aligned | 49 / 49 | **verified** |
| 1 | 16 | reversed / shuffled | 24 / 49, 25 / 49 | rejected |
| 2 | 8 | aligned | 73 / 73 | **verified** |
| 2 | 8 | reversed / shuffled | 47 / 73, 48 / 73 | rejected |
| 2 | 16 | aligned | 145 / 145 | **verified** |
| 2 | 16 | reversed / shuffled | 95 / 145, 99 / 145 | rejected |

* **The premise is confirmed.**
  * With the aligned order, every node lemma derives locally and all 4
    certificates verify.
  * Misaligned, 31–52 % of the node lemmas are not derivable from their
    gadget. The counter's node then covers different leaves than the
    adder node whose bits the lemma mentions.
  * All 8 misaligned certificates are rejected by the standalone verifier
    with "lemma not RUP".
* **The final step reports success in every misaligned row anyway.** W89's
  code passes underived lemmas on to the parent gadgets as if derived, and
  the root covers all leaves in both trees. The lines built on those
  missing lemmas are exactly the ones the verifier rejects. So the
  verifier, not the builder's own assert, is the check that matters here.
* **Recovery with two-level gadgets was not tried.** Misalignment is not
  local: a shuffled order puts leaves of one adder subtree into many
  counter subtrees, so no bounded gadget size can be expected to repair
  it.

## Consequence

* The order of `lits` is part of the certificate design. Emitters must
  list hole literals in the encoding's tree order.
* W89's builder should also assert per lemma, as it does in its own run,
  rather than silently continuing. This control disabled that assert on
  purpose.
