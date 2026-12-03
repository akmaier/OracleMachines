# A fixed SAT update rule can require unbounded memory

A stream of edits to one ternary SAT construction separates the number of rules from the number of states. With $m$ copies of the same block, one fixed rule answers the next named query. Any exact online solver needs at least $2^m$ distinguishable states at the query boundary, even though all histories have the same length, the same terminal relation and a common satisfying assignment. The bound is $m$ bits. It applies to retained information when previous edits cannot be reread for free. A solver receiving the entire current formula for each query has a different input and can read the information there.

## Two harmless restrictions can interact

Use the [previously verified ternary block](recursive-palette-blocks.md) with terminals 0 and 1, private center 2, and spokes 3 through 5. A tuple $(u,c,v,d)$ forbids vertices $u,v$ from taking values $c,d$ together. The clean block permits exactly the six unequal terminal pairs. Of its 54 possible new exclusions, 30 individually preserve all six. Exhausting all 729 assignments for each pair of those 30 gives 405 pairs that still preserve all six and 30 that remove exactly one. Every originally allowed terminal pair occurs as such a loss. [Enumeration and generated controls](../experiments/measure_cnf_palette_block_stream.py)

Fix the terminal values to $(0,2)$ using a direct constraint. Consider these three additions.

| Name | Forbidden tuple | Effect at the pinned terminals |
| --- | --- | --- |
| A | $(0,0,3,2)$ | Excludes color 2 at spoke 3 |
| B | $(1,2,3,1)$ | Excludes color 1 at spoke 3 |
| C | $(0,1,3,0)$ | Inactive when terminal 0 has color 0 |

The clean block already excludes color 0 at spoke 3 when terminal 0 has color 0. Together A and B therefore make the pinned instance UNSAT. The assignment $(0,2,1,1,1,2)$ satisfies A and C together. The assignment $(0,2,1,2,1,2)$ satisfies B and C together. Without the pin, the enumeration also verifies that A, B and C alone, A with C, and B with C each preserve the complete six-pair relation.

**Proof of the memory bound.** Attach $m$ copies in parallel to the same pinned terminals, with disjoint private vertices. For each bit string $s$, issue one edit in each copy in the same order, A for a 1 and C for a 0. Every history ends at revision $m$ and the same satisfying assignment extends across all copies, using the first witness above everywhere. Now issue a single common query for a chosen index $i$ by adding B to copy $i$. The answer is UNSAT exactly when $s_i=1$. If two distinct histories led to the same retained state, querying an index at which they differ would give the same answer for both. Hence at least $2^m$ states are necessary. Storing the $m$ bits and reading bit $i$ attains the bound on the history payload for this promise. The fixed base, query address and working registers are separate. Any mutable source snapshot, cached witness or external edit log used to distinguish prefixes counts as retained information.

The measured index reproduced every answer profile for $m=1,2,4,8$. At eight copies (34 projected vertices), all 256 histories were distinguishable. Of 2,048 probes, 1,024 returned SAT and 1,024 returned UNSAT. This construction already embeds in the raw signed rectangle encoding, where each exclusion has a binary-clause name. Here the depth stays one while the number of independent edit locations grows.

## Updating a recovered hierarchy

On a fixed ternary graph, acquire the blocks using the existing neighborhood recognizer. Store each original scope, each block's current table with one witness per feasible terminal pair, and the block that reads each input scope. When several blocks or a source edge constrain the same terminal pair, keep a support count for each of its nine exclusions. Scope identity survives deletion of the last forbidden pair. During an edit the index can use the initial frozen table cache or compile a new constant-size table locally. It stages replacements before changing the version and replaces affected witness records even when their terminal relation survives.

An input scope of a removed block has a private endpoint. It can therefore have only one consuming block in a given pass and disappears from later passes. The output scope has at most one consumer in a later pass by the same reasoning. Updating a named source exclusion visits at most one block per layer and stops when the effective output mask survives. With expected constant-time dictionary access and word-sized addresses and support counts, the update uses $O(1+d)$ work and temporary words for depth $d$. Solving the residual graph and materializing or verifying a full model are additional costs. Repeated copies still cost space even when they share one immutable compiled table.

**Tightness for eager maintenance.** A deletion from a clean uniformly expanded matching changes one recorded relation in each of $d$ levels by the earlier all-depth deletion result. An index that eagerly stores those masks in distinct records must write at least $d$ records. The interacting additions can also reach the root at every depth. For each of the six allowed local terminal pairs the finite enumeration supplies both a single exclusion and two individually neutral exclusions that remove exactly that pair. To realize a desired loss after expanding a matched edge, transport the target back to its block's terminal names and select its single exclusion. On the next expansion realize that exclusion in the corresponding child. On the final expansion use its pair of neutral exclusions. Private interiors compose exactly, so the pair together removes the desired tuple along the whole chain. Either final exclusion in isolation leaves the first interface intact. Pinning the root to the lost tuple distinguishes the two cases. Both application orders and reversal were exercised at depths one through three. The $d$-write lower bound is specific to eagerly stored individual masks.

## Matched work measurements

All rows compare the same successive formulas and charge the initial acquisition once. Every positive answer in the main comparison includes construction and verification of a full witness. The work unit is the repository's logical operation. A graph input supplies projected edge constraints. A raw input supplies an immutable signed CNF. The index pays for recognition and edit binding. Generator knowledge is used only to prepare workloads and verify answers. The cold method rebuilds from the current input using block reuse.

| Workload | Responses | Indexed total including setup | Cold total |
| --- | ---: | ---: | ---: |
| Depth-three expanded four-clique, 2,188 vertices, two deletion/restoration cycles | 5 | 797,733 | 2,401,954 |
| Depth-three pinned interaction, 366 vertices, edits in both orders | 7 | 177,064 | 609,230 |
| Signed raw four-clique, 580,481 initial clauses, including alias and duplicate edits | 7 | 23,865,923 | 132,353,528 |

On the projected four-clique the index stored 546 block occurrences and six distinct initial templates. Acquisition took 658,935 operations and retained 271,228 logical words. The first cold UNSAT result took 453,166 operations, cheaper than acquiring and querying the index once. Each warm deletion visited three blocks, took 3,197 operations for the edit and 2,020 to decide SAT, then 19,676 to lift and 39,370 to verify the model.

Raw acquisition cost 21,473,498 operations, peaked at 181,474 logical words and retained 50,864. On removal of the final supporting signed clause for one exclusion, the edit and decision took 2,825 operations. Returning the checked raw SAT assignment took 2,387,361 operations including the edit. Even with the residual answer already cached, full verification stopped at the original 2M work cap. At the higher 24M cap it finished. A second independently shuffled and renamed encoding required a fresh acquisition of 21,472,493 operations. The named-edit protocol presupposes a particular indexed source. Independent encodings enter through acquisition. UNSAT rows report the exact solver's decision. A separate export or replay of an UNSAT proof is outside these measurements.

The ledger includes initial costs, resident and peak storage, per-edit cache use and block visits, residual solving, model lifting, source checking, and independent nominal-cap probes. Run `python3 -m experiments.measure_cnf_palette_block_stream /tmp/palette-stream.json` to reproduce it. [Ledger](../experiments/results/cnf-palette-block-stream/verification.json) · [Regression tests](../solver/test_cnf_palette_block_stream.py)

## Next question

Can a precomputed map from a named edit to its root effect answer independent one-edit queries on a fixed clean hierarchy in constant time after linear acquisition? Compare that representation with eager per-level updates, then introduce the two-edit interaction. Measure separately the history bits for cumulative streams, the size of the map, the recovery cost on fresh names and the work of producing a checked model.

The background search found a comparison for the cumulative case. Amarilli, Bourhis, Mengel and Niewerth give linear preprocessing for a fixed tree automaton and logarithmic updates before enumeration can restart. Their tree-balancing approach suggests comparing two different depths on our instances, the recovered block hierarchy and a balanced representation of the same operations. A transfer would have to preserve the permitted edits, named variables and witness output. PEqualNP's edge-function note illustrates how the choice of allowed gates and graph family enters a lower bound. Our history bound instead specifies which input the next query sees. [alphaXiv listing](https://www.alphaxiv.org/abs/1812.09519) · [Authors' paper](https://arxiv.org/abs/1812.09519) · [PEqualNP note](https://pequalnp.com/papers/note-1)
