# W16: cheaper variants of the RUP exclusion pre-pass

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W16.

* **Code:** [`experiments/claude_w16_bounded_prepass.py`](../../experiments/claude_w16_bounded_prepass.py).
* **Output:** [`run.json`](../../experiments/results/w16-bounded-prepass/run.json).
* **Replay:** `python3 -m experiments.claude_w16_bounded_prepass`, about 6 h
  under load.

## Variants

Each variant computes the group set, capped at 10 CPU s.

| variant | rule |
|---|---|
| full | V100's pre-pass: one unit-propagation test per pair |
| memo | full, with pair results cached across clauses (identical output) |
| **closure** | one propagation per literal; a pair counts as excluded if it is excluded as a binary, by implication, or because one literal fails alone. Sound but incomplete. |
| closure+ | closure, then the full test on the pairs it leaves open (identical output) |
| short | full, restricted to clauses of length ≤ 12 |

**Inputs:**

* **cost:** V106's 150 most expensive pre-pass inputs plus 150 sampled;
* **decisions:** V98's, V109's and W8b's fresh UNSAT inputs. Each counts as
  decided by eo_xor (parity) or by the eo_modq elimination (mod-q).

## Results

| set | variant | capped at 10 s | same groups as full | CPU total / median / max | decided |
|---|---|---|---|---|---|
| cost (300) | full | 88 | — | 1,810 / 8.8 / 10.0 s | |
| cost (300) | memo | 88 | 206 | 1,823 / 8.9 / 10.1 s | |
| cost (300) | **closure** | **0** | 47 (165 with fewer groups) | **469 / 2.1 / 3.4 s** | |
| cost (300) | closure+ | 117 | 181 | 1,855 / 9.3 / 10.0 s | |
| cost (300) | short | 80 | 206 | 1,806 / 8.7 / 10.0 s | |
| decisions (122) | full | 0 | — | 19.5 s | 122 |
| decisions (122) | memo | 0 | 122 | 21.0 s | 122 |
| decisions (122) | **closure** | 0 | 44 (78 with fewer) | **5.4 s** | **122** |
| decisions (122) | closure+ | 0 | 122 | 11.1 s | 122 |
| decisions (122) | short | 0 | 44 | 11.8 s | **76** |

## Findings

**closure is the only variant that removes the cost.**

* CPU falls by 74 % (1,810 → 469 s), the maximum falls from 10.0 s to 3.4 s,
  and nothing hits the cap.
* It finds fewer groups on 165 of 300 cost inputs and 78 of 122 decision
  inputs.
* Yet it **decides all 122** decision inputs: the groups it misses are not
  needed for the refutations.
* W19 and W35 confirm this inside W8b's route, and W38 probes its
  blind spot.

**memo and closure+ do not help.**

* Caching saves nothing. The likely reason, not measured, is that pairs
  rarely repeat across clauses.
* closure+ falls back to the expensive test exactly where closure leaves
  pairs open, so its cost matches full.

**short loses decisions (76 / 122).** Presumably groups longer than 12
literals are needed; which ones was not examined.

The "same as full" counts are taken only where both runs finished, which is
why memo reads 206 rather than 212.

## Recommendation

Use closure for the blind eo_modq step, as W19 / W35 do.
