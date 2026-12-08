# F73: collapsing groups whose cover choice cannot change the kernel

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F72.

* **Base revision:** `9122f966`.
* **Replay command (~15 min):** `python3 -m experiments.claude_f73_collapse_groups`
* **Code:** [`experiments/claude_f73_collapse_groups.py`](../../experiments/claude_f73_collapse_groups.py).
* **Output:** [`run.json`](../../experiments/results/claude-f73-collapse-groups/run.json).
* **Load.** F68's freeze was running at the same time; the arms ran back to
  back per input.

## Idea

The strong lane builds one clause per active table:
`tuple(diagonal[s] for s in eligible)`, where `eligible` is the enabled
ports minus the excluded ones. No clause is added if some eligible diagonal
is 0. The later layers of `strong_unsat` depend only on that layer.

A group's diagonals and exclusions depend only on its own forced cover
(F52's precondition, plus F52/F58's identical hashes). So if the group's
part of the strong layer is the same under each of its covers, every joint
cover that differs only in that group has the same kernel. The split then
needs only the group's first cover.

**The signature** of (group, cover) is computed from F66's probes, using the
replay's `Layer.terms` (diagonal = `terms[s][0]`) and the excluded ports:

* For each active table touching the group: the sorted eligible diagonals
  of the group's ports, plus whether one of them is 0.
* Tables whose other ports lie in no group: their remaining content is
  independent of the cover. They enter the signature as a **multiset keyed
  by that remaining content**, so two tables with equal remaining content
  are interchangeable.
* Tables shared with another group enter by identity.

**How the signature was found.** My first two signatures were too strict
and found nothing in g9_39:
* per port;
* per table by identity.

g9_39's irrelevant group (group 5) moves its one live literal between two
tables whose remaining content is identical, so the clause multiset does
not change.

`collapse_groups_step` is F70's state step (F66 pruning plus backtracking
search) with the signature probe added and collapsed groups fixed to cover
0. It is built from F66's source; no earlier file is changed.

## Checks and results

**Safety check.** For every input the full enumeration was rebuilt. For each
cover a collapse would skip, its kernel was compared with the kernel of its
cover-0 sibling.

| set | inputs | collapse found | kernel-hash sets equal | sibling mismatches | verdicts identical | kernels built F70 → F73 | group-step CPU F70 → F73 |
|---|---:|---:|---:|---:|---:|---|---|
| g = 7 | 11 | 9 | 11 / 11 | **0** | 11 | 622 → 355 | 10.54 → 8.05 s (1.31×) |
| g = 8 | 12 | 8 | 12 / 12 | **0** | 12 | 1,152 → 513 | 19.17 → 11.78 s (1.63×) |
| g = 9 | 10 | 9 | 10 / 10 | **0** | 10 | 1,896 → 856 | 30.88 → 17.74 s (1.74×) |

Both arms include F72's kernel memo.

* **Collapsed groups per input:** up to 4 (g8_35: groups 3, 4, 6, 7).
* **g9_39:** group 5 collapses, giving 256 kernels instead of 512. The
  group step drops from 7.71 to 4.41 s. **In the production route (10 s
  budget) it takes 5.28–5.34 s over 3 repeats**, against 8.14 s with
  F66 + F70 + F72. The margin is now 4.7 s.

## Reading

* Collapse is complementary to F66's pruning. Pruning removes covers whose
  kernel is trivially refuted. Collapse removes duplicates among the
  non-trivial kernels, and it is what g9_39 needed.
* **Remaining assumption.** Diagonals and exclusions of ports in no group
  do not depend on the forced covers, since their components contain no
  forced ports (F52's precondition). The sibling check confirms the
  consequence on all 33 inputs.
* **Follow-ups added:**
  * F74: certificates that cover collapsed groups;
  * F75: a twelfth freeze with F73, after F68;
  * F76: a g = 10 measurement.
