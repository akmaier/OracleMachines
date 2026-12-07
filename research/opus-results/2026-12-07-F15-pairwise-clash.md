# F15 — Single-orientation enabling from a pairwise-clash certificate

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F13.

* **Base revision:** `9da60826`.
* **Command (40 CPU s):** `python3 -m experiments.claude_f15_pairwise_clash`
* **Code:** [`experiments/claude_f15_pairwise_clash.py`](../../experiments/claude_f15_pairwise_clash.py).
* **Output:** [`experiments/results/claude-f15-pairwise-clash/run.json`](../../experiments/results/claude-f15-pairwise-clash/run.json).

## Sufficient condition, checkable without a SAT call

**Pairwise clash.** Every retained +-type and every retained −-type of a group
contain complementary literals. The test is O(T²) mask operations per group.

**Lemma.** Pairwise clash implies single-orientation enabling (SOE).

*Proof.* Enabling a port forces every literal of its demand through its
binary rows. A +-port and a −-port whose demands contain x and ¬x cannot both
be enabled. ∎

**How this was found.** A Z3 unsat core for "enable a +-port and a −-port"
on the smallest member has **2 clauses**: the two demand rows on one shared
bit.

## Why the guarded family satisfies it

This argument is per family. The check below confirms it member by member.

* The anchor is all twins positive. So +-types carry positive twin literals
  and −-types carry negative ones, and any two of them clash wherever their
  twin supports meet.
* Disjoint twin supports occur only for a half port a_i and **its own** mate
  N_i, whose supports are complementary halves (`matching_copy`).
* `essential_family` gives exactly that pair the indispensable bit y_i with
  opposite demands, `(−a_i, y_i)` and `(−N_i, −y_i)`. So they clash on y_i.
* Reversed (mixed) ports miss both orientations and are excluded up front.
* Added guard, coupled and cross tables copy demands of existing ports. They
  introduce no new types, so the clash set is unchanged.

## Results

| panel | inputs | groups with the clash certificate | type pairs checked |
|---|---:|---:|---:|
| F13 family members (canonical + 612383) | 72 | **all** | 6,780 |
| F7/F10 two-group sources | 548 | **all** (both groups on every input) | 82,200 |

This agrees with F13's Z3 SOE result on all 72 members. Every member that was
checked by Z3 is also certified structurally.

## Consequences

* **F10's split refutations are sound with a polynomial precondition.** On
  every source whose groups pass the clash check, "every joint strong kernel
  is UNSAT" proves the source UNSAT. The chain is clash ⇒ SOE, then F13's
  proof under SOE and the pinned premise.
  * All **32** two-group UNSAT sources of F7/F10 pass the check. Their
    refutations are now unconditional.
  * F12's **83** UNSAT refutations use the same families with copied
    demand types. Their per-input certificates were not re-run here, so that
    coverage rests on the copied-types argument above.
* **Cost.** Deciding the kernels of each joint choice still uses a terminal
  solver. In F10 that was Z3, and the router's own terminal is the intended
  replacement. The number of joint choices grows as the product of the
  minimal-cover counts per group, which is exponential in the number of
  groups, as F9 requires.
* **Next step.** Put the clash check plus the split into the dispatcher as an
  UNSAT step after the group-state arm, with kernels decided by the router's
  terminal. Re-freeze it, and test whether it decides F7's 32 UNSAT sources
  inside the shared 10 s.
