# W25: pigeon-candidate rule fix

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W25.

* **Code:** [`experiments/claude_w25_candidate_rule.py`](../../experiments/claude_w25_candidate_rule.py).
* **Output:** [`run.json`](../../experiments/results/w25-candidate-rule/run.json).
* **Replay:** `python3 -m experiments.claude_w25_candidate_rule`.

## Rules

Only V77's step-1 pigeon-candidate rule changes. The votes and the rest of
V94 are unchanged.

| rule | candidate clauses |
|---|---|
| v94 | V94 part 2: length ≥ 2 |
| **len3** | length ≥ 3 |
| len4 | length ≥ 4 |

A rule (b), requiring exclusion-like clauses, was dropped before the run.
Sinz pigeon variables share no clause with another pigeon variable, so it
would reject the very case it should accept.

**Inputs:** 540 in all.

* W15's 144 constructions: original, pigeon-negated and decoy, over six
  encodings;
* V62 / V72 inputs with at most 60,000 clauses, original and
  signed-renamed.

## Results (0 wrong)

| inputs | n | V67 | V94 (v94 rule) | **len3** | len4 |
|---|---|---|---|---|---|
| V62 originals | 100 | 85 | 82 | 84 | 85 |
| V62 renamed | 100 | 47 | 72 | 72 | 72 |
| V72 originals | 98 | 82 | 71 | **82** | 82 |
| V72 renamed | 98 | 39 | 48 | **59** | 60 |
| W15, all | 144 | 112 | 118 | **129** | 129 |
| **total** | 540 | 365 | 391 | **426** | **428** |

### Canonical verdicts on W15's constructions

| construction | v94 | len3 / len4 |
|---|---|---|
| decoys, all 6 encodings | 0 / 48 canonical | **48 / 48** |
| commander originals | 0 / 8 | **8 / 8** |
| pigeon-negated Sinz, totalizer, bubble, commander | correctly non-canonical, 0 / 32 | correctly non-canonical, 0 / 32 |

## Findings

**The length-3 rule fixes W15's false "needs orientation" verdicts.**

* Decoy and commander originals are judged canonical again.
* **The originals' losses disappear:** V72 originals go 71 → 82, equal to
  V67.
* Pigeon-negated commander is now oriented correctly: 4 → **8 / 8**.

**Renamed inputs improve too:** V72 renamed 48 → 59.

**Overall: 426 / 540, against 391 for V94 and 365 for V67.**

**Remaining losses against V67: two.**

* `sched_subset_2_400` original, and `sched_order_sat_2_400` renamed.
  Neither cause was examined.
* Against V94, len3 loses one: pigeon-negated `order_3_16`.

**len4 against len3.** It is +2 in total, on V62 originals and V72 renamed.
But it also judges 10 V62 renamed inputs canonical that the shorter rules
orient, a sign that it is starting to miss real pigeon clauses. **len3 is
the safer choice.**

**W15's other failure stays.** Pigeon-negated order and adder still find
no candidate under any rule.

## Consequence

Use len3 in the guarded orientation (W10's guard). W30 combines it with
W13 / W26 on the open held-out sources.
