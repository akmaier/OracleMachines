# AA4: on ternary-tree interfaces, bottom-up messages recover a valid full correspondence in 40 / 40 cases, against 3 / 40 for greedy; one extra cycle edge breaks it (1 / 20), as the tree hypothesis predicts

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA4.

## Construction (`experiments/claude_aa4_tree_messages.py`)

* **Rows** as in AA3: variables a, b, c, d with (a ∨ b), (¬a ∨ ¬b), (¬a ∨ c), (¬a ∨ d). Each row has 2 local matches, because c and d are locally twins.
* **Tree.** Rows form a complete ternary tree of depth D = 1–4 (4–121 rows). The edge from parent p to child slot k is (¬tw ∨ a_child), with tw = c_p for k = 0, 2 and tw = d_p for k = 1.
  * So a parent's twin roles are determined only by how many children attach to each twin: the multiset {c: 2, d: 1}.
  * The root carries the unit (a_root).
* **Variants:**
  * **sat:** model a = 1, b = 0, c = d = 1 in every row;
  * **unsat:** sat plus (¬a_leaf) on the last leaf;
  * **cycle:** sat plus one leaf-to-leaf interface (¬c_x ∨ a_y) between leaves under different parents. The graph is no longer a tree.
* **Presentation.** A hidden twin swap per row with probability ½, then a signed global shuffle (seed `aa4:kind:D:s`, five seeds per D).
* **Recognition** (charged in CPU):
  * **Rows:** an xor pair plus the two twins reached through binary clauses with the same literal of a, resolved iteratively so that each non-pair variable is the twin of exactly one row.
  * **Row graph:** binary clauses joining a twin of one row to the a of another.
  * **Tree detection:** connected, and edges = rows − 1. It is correct on all 60 inputs: 40 trees, 20 non-trees.
* **Matchers (no map):**
  * **greedy:** top-down from the unit row. Each child takes its first local match whose interface clause exists, and a parent's twin choice is never revisited.
  * **messages:** bottom-up over (template node t, presentation row r). feas(t, r) holds for a match m of r iff:
    * t's unit pattern holds under m (root: a ∈ units; the UNSAT leaf: ¬a ∈ units; otherwise neither);
    * t's child slots pair bijectively with r's children in the presentation tree rooted at the unit row;
    * every child has a feasible match m′ for its slot's template child;
    * the slot's interface clause (¬m[tw_slot] ∨ m′[a]) exists.

    The root is then chosen top-down.
* **Checks:**
  * the accepted map (template node → row and roles) is verified as a clause-set embedding: injective on variables, every template clause's image a presentation clause;
  * the template witness (model, or the root-to-leaf unit-chain RUP refutation) is transported and checked against every presentation clause.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa4_tree_messages`;
  * **base:** `5a68503e`;
  * ≤ 0.04 s CPU per input.
* **Results files:** `run.jsonl` sha256 `26cd0d1d…`; `run.json` sha256 `7e9b613a…`.

## Result

| variant | n | tree detected | greedy: map / witness / **embedding** | messages: map / witness / **embedding** |
|---|---|---|---|---|
| sat | 20 | 20 | 20 / 20 / **3** | 20 / 20 / **20** |
| unsat | 20 | 20 | 20 / 20 / **0** | 20 / 20 / **20** |
| cycle | 20 | **0** (correctly not a tree) | 7 / 7 / **0** | 5 / 5 / **1** |

* **Both verdicts replay on trees.** Every SAT model and every UNSAT RUP refutation transported through either matcher's map checks on the presentation (40 / 40 each).
  * The witnesses use only the a-chain, so a wrong twin assignment still transports a valid witness.
* **The full correspondence is what greedy gets wrong.** On trees it is a valid embedding only 3 / 40 times. A parent's twin roles are fixed by its children's attachment counts, which top-down choice never consults.
* **Messages recover a valid embedding on every tree input (40 / 40).** That includes the UNSAT twins, where the unit-carrying leaf must be placed at its template slot among symmetric siblings.

## The message invariant (proof for trees)

**Claim.** For a rooted tree template T and a presentation P whose row graph is a tree, feas(t, r) ≠ ∅ iff the subtree of P under r is a clause-set embedding target for the subtree of T under t (with r's own match fixed accordingly).

**Proof by induction on the height of t.**

* **Leaf t.** The only template clauses in t's subtree are t's row clauses and unit pattern. The local match m and `unit_ok` test exactly these.
* **Internal t.** Every template clause in t's subtree is one of:
  * a row clause of t;
  * an interface clause between t and a child slot;
  * a clause inside a child's subtree.

  The subtrees are disjoint because T and P are trees, so their variables are disjoint. Hence an embedding exists iff:
  * m embeds t's row;
  * there is a bijection slot ↔ child of r with an existing interface image;
  * each child subtree embeds. By induction that is feas(child slot, child row) ≠ ∅ with the matching m′.

  This is exactly what the message checks.
* **Conclusion.** An accepted root match yields a full embedding, and if any embedding exists, the messages find one.

**Cost.** Each (t, r) pair tries ≤ 2 local matches × 3! child pairings × ≤ 2 child matches. That is O(|T| · |P|) pairs, linear per pair, so polynomial. Measured: ≤ 0.04 s at 121 rows.

## The cycle (role of the tree hypothesis)

* **One extra leaf-to-leaf edge makes the row graph cyclic.** Detection flags all 20 inputs.
* **The induction's disjointness step fails.** Leaf x's twin roles are fixed only by the extra edge, which lies outside every subtree. The rooted spanning tree also misplaces leaf y's parent.
* **Measured:**
  * messages run on the spanning tree accept a map 5 / 20 times and yield a valid embedding once;
  * greedy accepts 7 / 20, never valid.
  * The SAT witness still transports, since all twins are true.
* **Consequence.** Exactness needs either the tree hypothesis or a message scheme over a tree decomposition whose bags contain the cycle's rows. That costs exponentially in the treewidth and was not built.

## Consequence

* **Local matches on branching interfaces are reconciled exactly by bottom-up messages on trees.** This covers both verdicts and the full role correspondence, in polynomial time.
* **Greedy top-down matching suffices for the witnesses here, but not for the correspondence.**
* **The tree hypothesis is necessary for this scheme.** One cycle edge already breaks it, which detection reports before any answer is claimed.

## Files

* Code: `experiments/claude_aa4_tree_messages.py`
* Results: `experiments/results/aa4-tree-messages/run.jsonl`, `run.json`
