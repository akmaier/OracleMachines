# X27: sound merges under valid relabelings (control for X11)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X27.

## Setup

* **Relations.** Tseitin vertex relations R(s, c) = {k ∈ Z_q^d : Σ s_i k_i ≡ c}, for **every** sign vector s ∈ {±1}^d and charge c, with q ∈ {3, 5} and d ∈ {3, 4}.
  * X11 had fixed s_1 = +1, so it saw no coincidences.
  * Each relation is represented by its set of allowed value tuples. X11 showed this determines the Boolean boundary relation when the exactly-one structure is shared. Here, at q = 3, d = 3, the merges with the identity map were re-checked on the full 2^9 Boolean relation, and all agreed.
* **Valid relabelings G:** permutations of the d edge blocks, times per-block value negation k ↦ −k. So |G| = d!·2^d (48 or 384).
* **Measured:**
  * expected merges, by brute force over every pair and every map in G, checked pointwise on all q^d tuples;
  * keyed merges, using as key the lexicographically smallest image of the tuple set over G. Each keyed merge is then **confirmed by its explicit map**, checked pointwise;
  * "wrong" maps: the identity with two values of one block swapped (not a negation), checked pointwise against the partner relation.
* **Command:** `python3 -m experiments.claude_x27_relabel_control`

## Result

| q, d | relations (distinct) | expected merges | identical (identity map) | keyed merges | keyed = expected | confirmed by map | swapped-value maps rejected | classes (by charge) | brute force CPU | keying CPU |
|---|---|---|---|---|---|---|---|---|---|---|
| 3, 3 | 24 (12) | 148 | 12 | 148 | **yes** | **148 / 148** | 139 / 148 | {0}, {1, 2} | 0.04 s | 0.01 s |
| 3, 4 | 48 (24) | 616 | 24 | 616 | **yes** | **616 / 616** | 601 / 616 | {0}, {1, 2} | 3.6 s | 0.44 s |
| 5, 3 | 40 (20) | 268 | 20 | 268 | **yes** | **268 / 268** | **268 / 268** | {0}, {1, 4}, {2, 3} | 0.38 s | 0.05 s |
| 5, 4 | 80 (40) | 1,112 | 40 | 1,112 | **yes** | **1,112 / 1,112** | **1,112 / 1,112** | {0}, {1, 4}, {2, 3} | 62.3 s | 3.4 s |

## Findings

* **Sound merges exist and are found exactly.** The canonical key with an explicit map merges exactly the pairs that are equal under some map of G (148 / 616 / 268 / 1,112), with no false merges and no misses, and every merge is confirmed pointwise by its map.
* **Identical relations.** (s, c) and (−s, −c) are literally the same constraint (Σ −s_i k_i ≡ −c ⟺ Σ s_i k_i ≡ c), so they merge even under the identity map. Each relation is built twice this way, so the identity-map merges equal the number of distinct relations: 12, 24, 20 and 40.
* **Classes.** Under G, the classes are exactly the charges up to sign: {0} and {c, −c}. Value negation on all blocks maps charge c to −c, and per-block negation flips individual signs.
* **"Wrong" maps are rejected unless they are in fact valid.**
  * At q = 5, every map that swaps two nonzero values of one block is rejected (1,380 / 1,380).
  * At q = 3, 24 of 764 such maps are accepted. In Z_3, swapping 0 and 1 (fixing 2) is the **affine** map k ↦ 1 − k. It lies outside G but genuinely transports R(s, c) to another relation of the same class (it shifts the charge by s_i). So the pointwise check accepted a valid map; these are not false merges.
  * The check judges the map by the relation, not by membership in a pre-declared group. That is the property X11 asked for.
* **Cost.**
  * Brute force over all pairs and maps grows as (#relations)² · d!·2^d · q^d: 62 s at q = 5, d = 4.
  * Keying (one pass of |G| images per relation, then grouping) costs 3.4 s there, about 18× cheaper.
  * The pointwise confirmation of a keyed merge is a single q^d-tuple comparison.

## Files

* Code: `experiments/claude_x27_relabel_control.py` (seed 27027 for the swapped-value maps)
* Result: `experiments/results/x27-relabel-control/run.json`
