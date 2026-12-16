# AG6: AC14's four duplicate presentations are one generation repeated. AC4's evaluation draws two random layer patterns per size, and for s = 3, t = 4 the first draw is `TTTT`, equal to the fixed all-table pattern. That one logical instance therefore appears twice, as SAT and UNSAT, each canonical and signed, with byte-identical sources: the generator and the signing seed depend only on (s, t, pattern, tag, control). No damage or shuffle leaves a source identical or equal as a clause set to another. Counts: 452 presentations, 448 unique byte strings, 448 unique clause sets, 224 generation classes, 224 symmetry classes; every signed source has a checked permutation witness (226 / 226)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG6.

## Method (`experiments/claude_ag6_presentation_audit.py`)

**Regeneration.** All 452 presentations were regenerated exactly as AC14 did:
* AC4's ledger rows;
* `M.mixed` with `rotate_at` / `drop` for the controls;
* `AB3.signed_perm` with AC4's seed `ac4:perm:{s}:{t}:{pattern}:{tag}:{control}`.

Each source's sha256 was asserted equal to the noon audit's `chains.jsonl` hash, and all 452 matched.

**Classes computed.**

| class | key |
|---|---|
| unique bytes | sha256 of the DIMACS bytes |
| unique clause sets | sorted clauses with sorted literals; catches sources that differ only in order |
| generation classes | (s, t, pattern, tag, control) |
| symmetry classes | a generation class with its canonical and signed presentations |

For every signed presentation, the signed permutation drawn from AC4's seed was recovered and checked to map the canonical clause set onto the signed one.

**Results files:** `presentations.jsonl` `3337625d…`, `summary.json` `e3e6cabd…`.

## The four duplicates, traced

| rows (k) | generation inputs | presentation | sha256 |
|---|---|---|---|
| 40 = 48 | s = 3, t = 4, `TTTT`, UNSAT, no control | canonical | `e2beacb23093d651…` |
| 41 = 49 | s = 3, t = 4, `TTTT`, UNSAT | signed | `0508ff01800f4b2d…` |
| 42 = 50 | s = 3, t = 4, `TTTT`, SAT | canonical | `b18c78638476011d…` |
| 43 = 51 | s = 3, t = 4, `TTTT`, SAT | signed | `9ecd8d9537a86043…` |

**Generation steps.** For each (s, t), AC4's evaluation builds five fixed patterns: `TA…`, `AT…`, `T…A…`, `T^t` and `A^t`. It then appends two random patterns, each drawn with its own `random.Random(f'ac4:pat:{s}:{t}:{i}')`, and generates both truths and both presentations for every pattern.

**The collision.** For (3, 4) the draws are `TTTT` and `ATTA`. The first equals the fixed `T^4` (rows 40–43 are the fixed copy, rows 48–51 the drawn copy). Generation and signing depend only on the pattern, not on its position in the list, so the copies are byte-identical. No other size has a draw equal to a fixed pattern, or two equal draws.

| size | drawn patterns | collides with a fixed pattern |
|---|---|---|
| 2 / 4 | TTAT, ATTT | no |
| 3 / 4 | **TTTT**, ATTA | **yes (T^4)** |
| 2 / 8 … 5 / 16 (11 sizes) | two random 8-, 16- or 32-letter patterns each | no |

## Identical or merely equivalent?

| question | result |
|---|---|
| sources that differ only in clause or literal order | **0**: 448 byte strings and 448 clause sets |
| signed presentation byte-identical to its canonical | **0** of 224 classes |
| signed presentation equivalent to its canonical | **all 226** signed rows (including the duplicates): equivalent by construction. Witness: the recovered signed permutation maps the canonical clause set onto the signed one (226 / 226 checked). A hash of each witness is stored per row in `presentations.jsonl`. |
| damaged control (rotated / missing) identical to its undamaged instance | **0** of 88, by bytes and by clause set |
| equivalence of a damaged control to its positive | not claimed. Equal clause sets are excluded (0 / 88); isomorphism between a rotated control and its positive was not tested. |

## Counts for AC14's panel

| | count |
|---|---|
| presentations | 452 |
| unique byte strings | 448 |
| unique clause sets | 448 |
| generation classes (logical instances) | 224 |
| symmetry classes (canonical + signed of one instance) | 224 |

## Uniqueness check for the next untouched protocol

`uniqueness_check(items)` raises on any repeated byte hash or clause set and names both generation inputs. Run on AC14's presentations, it raises at the first duplicate: `identical bytes: (3, 4, 'TTTT', 'unsat', None, 'canonical') and (3, 4, 'TTTT', 'unsat', None, 'canonical')`. Two rules for any protocol that mixes fixed and random patterns:
* run the check before freezing;
* either draw random patterns without replacement from the complement of the fixed list, or deduplicate by pattern before generating.

## Files

* Code: `experiments/claude_ag6_presentation_audit.py` (includes `uniqueness_check`)
* Results: `experiments/results/ag6-presentation-audit/presentations.jsonl`, `summary.json`
