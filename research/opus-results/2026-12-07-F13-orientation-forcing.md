# F13: orientation forcing fails; single-orientation enabling holds and proves F10's lemma

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F12.

* **Base revision:** `fa15ec4e`.
* **Command (258 CPU s):** `python3 -m experiments.claude_f13_orientation_forcing`.
* **Code:** [`experiments/claude_f13_orientation_forcing.py`](../../experiments/claude_f13_orientation_forcing.py).
* **Output:** [`experiments/results/claude-f13-orientation-forcing/run.jsonl`](../../experiments/results/claude-f13-orientation-forcing/run.jsonl).

## Two premises, checked by Z3 on every family member

The panel covers 36 members, each canonical and signed 612383, for 72 inputs:

* `graph_family` r = 4 with 5 graphs, each with and without the extra
  tables `[a₃]×3 + [N₃]×3`;
* paired r = 2, 5, 8;
* coupled k = 1, 2;
* the guarded star k = 7;
* prism side 3, r = 2, 4.

Every member uses both seeds. Each completed group is captured with its bit
variables and anchor, and two premises are tested.

1. **Orientation forcing (OF).** Every source model fits the anchor or its
   complement on the anchor support. *Query:* a model fitting neither.
2. **Single-orientation enabling (SOE).** No source model enables a port of a
   +-type and a port of a −-type of the same group. *Query:* a model enabling
   both.

| inputs | OF holds | SOE holds |
|---|---:|---:|
| 26 SAT | **4/26** (only the 4 prism inputs) | **26/26** |
| 46 UNSAT | 46/46 (vacuous) | 46/46 |

* **OF is false on the family.** On 22/26 SAT inputs some model's bits fit
  neither the anchor nor its complement. Ports that are switched off do not
  constrain the bits. F12's proposed proof step (1) therefore fails as
  stated.
* **SOE holds on all 72.** Models may wander on unconstrained bits, but they
  never enable types of both orientations at once.

## Proof of F10's exhaustion lemma under SOE

**Premises.**

* A2's pinned premise: every retained type overlaps the anchor support, so its
  orientation is fixed.
* SOE.
* The strong kernel's construction: it forbids exactly the ports of types in
  the cover X and of types that miss both orientations of the completion c_X,
  and it requires every enabled port to fit the group's single orientation.
  This is from [complementary-demand-bounds](../complementary-demand-bounds.md).

**Proof.**

1. Let M be a source model, and let E be the set of types of M's enabled
   ports in a group. By SOE all types in E have one orientation o. Each type
   in E fits M's bits b, because its port forces its demand.
2. Normalize the types to orientation +. The normalized types in E all fit
   b (if o = +) or ¬b (if o = −), so no two of them disagree. E is therefore
   an independent set of the disagreement graph G.
3. V(G) ∖ E is a vertex cover, and it contains an inclusion-minimal cover X
   with X ∩ E = ∅.
4. The repaired completion c_X satisfies every retained normalized type: that
   is what consistency of the parity system means, by A2. Since E ⊆ retained,
   every type in E fits c_X in orientation o.
5. Hence M's port pattern, with orientation o, has no enabled port of a type
   in X, and no enabled port of a type missing both orientations. Every
   enabled port fits orientation o. So M induces a model of the strong kernel
   for X. For several groups, apply this to each group independently.

**Consequence.** If every joint choice of minimal covers has an UNSAT strong
kernel, the source is UNSAT. F10's refutations of the 32 two-group UNSAT
sources, and F12's 83, are **sound for every source on which SOE holds**.

## Status and remaining gap

* **Proved:** the lemma under the pinned premise plus SOE.
* **Machine-checked, not proved in general:** SOE itself. It holds on all 72
  members by Z3, including every member family used in F10 and F12 that this
  panel covers. The two-group F7/F10 unions were not re-queried here. A general
  proof needs the family's seed, lock and connector structure: enabling a
  negative-orientation port must violate a required hub or connector table
  under any +-type enabling.
* **Practical rule.** Before trusting a split refutation, run the SOE query
  for each group. It is one SAT call per group, so it is a sound but
  non-polynomial precondition check, or the open step of a general proof.
