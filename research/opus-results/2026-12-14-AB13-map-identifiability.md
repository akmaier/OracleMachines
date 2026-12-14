# AB13: AA3's row correspondence is identifiable from globally shuffled bytes exactly up to the template's automorphisms: every presentation has |Aut| = 2^r full isomorphisms, one of them the planted map; byte strings shared by two presentations carry different planted maps (12 / 12), and an ambiguity witness is published

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB13.

## Setup (`experiments/claude_ab13_map_identifiability.py`, base `6430e703`)

**Template:** AA3's: per row j the variables a_j, b_j, c_j, d_j with (a ∨ b), (¬a ∨ ¬b), (¬a ∨ c), (¬a ∨ d), and the interface (a₀), (¬a_j ∨ a_{j+1}), plus (¬a_{r−1}) for `asym_un`. Variants asym (SAT) / asym_un (UNSAT); r = 4, 8, 12; seeds 0–1.

**Presentations:** each per-row transposition is applied, then AA3's global shuffle (variables relabelled, random signs, literals and clauses shuffled). The shuffle is re-run with its renaming returned, and asserted byte-identical to `AA3.shuffle`. Conditions:

| condition | per-row transpositions | shuffle |
|---|---|---|
| untouched | none | AA3's |
| uniform | distinct (a ↔ c), xor (a ↔ b) or twin (c ↔ d) in every row | AA3's |
| heterogeneous | each row's kind drawn from {none, distinct, xor, twin} | AA3's |
| identical-bytes control | none (`canon_untouched`) vs twin in every row (`canon_twin`) | clauses sorted canonically, then **one shared shuffle seed** |

**Evaluator-only ground truth:** the planted map (template variable → signed presentation variable) is the transpositions composed with the shuffle's renaming. It is recomputed from the generator's seed and never given to the enumerator.

**Enumeration** (no map given):

* rows are found by AA3's blind row recognition;
* each row's signed role maps by `AA3.local_matches`;
* chains are built from the unit row along the interface clauses;
* **every** complete chain whose image of the complete clause multiset equals the presentation's, with a bijection on variables, is kept (a full isomorphism).

The same enumeration on the template itself gives |Aut(template)|.

**Classified per presentation:**

* **exact:** the isomorphism equal to the planted map;
* **symmetry-equivalent:** the other full isomorphisms;
* **non-extending,** counted three ways: local row matches in no full isomorphism; dead-end partial chains; interface rejections (locally plausible row matches tested at a chain position and rejected for lack of the interface clause).

**Results files:** `run.jsonl` (`977bda03…`), `run.json` (`9af12b8c…`).

## Result: 84 presentations, 72 distinct byte strings

| condition | n | full isomorphisms (r = 4 / 8 / 12) | = \|Aut\| | exact found | symmetry-equivalent | non-extending local matches | dead-end chains | interface rejections (max) |
|---|---|---|---|---|---|---|---|---|
| untouched | 12 | 16 / 256 / 4,096 | 12 / 12 | 12 / 12 | 2^r − 1 each | 0 | 0 | 8,144 |
| uniform distinct | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |
| uniform xor | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |
| uniform twin | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |
| heterogeneous | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |
| canon_untouched | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |
| canon_twin | 12 | same | 12 / 12 | 12 / 12 | 2^r − 1 | 0 | 0 | 8,144 |

* **|Aut(template)| = 2^r** for both variants (16, 256, 4,096): each row's twins c, d can be swapped independently.
* **Every presentation has exactly |Aut| full isomorphisms,** and the planted map is one of them (84 / 84). The correspondence is therefore identifiable exactly modulo the automorphism group, and not better.
* **Every local row match extends** to some full isomorphism, and no partial chain dead-ends: from the unit row, the interface path determines the next row.
* **The ambiguity a blind matcher meets is only in ordering:** up to 8,144 locally plausible matches on non-adjacent rows are rejected at the interface clause (AA3's "first interface failures").

**Per distinct byte string:**

* 12 byte strings are shared by two presentations each. These are exactly the 12 identical-bytes control pairs: `canon_untouched` and `canon_twin` for each (variant, r, seed).
* **In all 12 the two planted maps differ** (ambiguous byte strings: 12 / 12).
* The remaining 72 − 12 = 60 byte strings each come from one presentation. Under AA3's own shuffle the transposition also reorders the clause list, so no two conditions produce identical bytes there.

## Ambiguity witness

* **Byte string** SHA-256 `ff04854c37cbb98dd5ec704ab73f4c0d6ec7d954ad93bdfc86566243fb5bf703`: variant asym, r = 4, seed 0.
* **Produced by both:** `canon_untouched` (no transposition) and `canon_twin` (c ↔ d in every row).
* **The two planted maps differ on every twin variable:**

  | template variable | untouched | twin-swapped |
  |---|---|---|
  | c₀ = 3 | 14 | −11 |
  | d₀ = 4 | −11 | 14 |
  | c₁ = 7 | 4 | −10 |
  | d₁ = 8 | −10 | 4 |
  | c₂ = 11 | 3 | 13 |
  | d₂ = 12 | 13 | 3 |
  | c₃ = 15 | −12 | 1 |
  | d₃ = 16 | 1 | −12 |

* **No procedure that sees only the bytes can tell which map was planted.** Both are full isomorphisms of the same clause multiset.

## Consequence

* **AA3's certified correspondence is a map modulo symmetries.** The bytes determine exactly the coset planted ∘ Aut(template), of size 2^r, never a unique map when twins are present.
* **Witnesses transported through any coset member verify** (AA3 / the Dec 14 review).
* **Claims of exact recovery of a planted map are well defined only for templates without automorphisms,** or after quotienting by them.

## Files

* Code: `experiments/claude_ab13_map_identifiability.py`
* Results: `experiments/results/ab13-map-identifiability/run.jsonl`, `run.json`
