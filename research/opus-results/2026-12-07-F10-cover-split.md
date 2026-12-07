# F10: refuting two-group sources by splitting over cover choices

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F7.

* **Base revision:** `c8fe84ae`.
* **Command (24 min wall):** `python3 -m experiments.claude_f10_cover_split`
* **Code:** [`experiments/claude_f10_cover_split.py`](../../experiments/claude_f10_cover_split.py).
* **Output:** [`experiments/results/claude-f10-cover-split/run.json`](../../experiments/results/claude-f10-cover-split/run.json).
  It includes the first refutation table: joint covers and strong-kernel hashes.

## Rule

For every joint choice of inclusion-minimal covers (one per repaired group),
force the choice through the certified repair path, replay it, and take the
router's **strong** kernel. Declare the source UNSAT when **every** joint
choice has an UNSAT strong kernel. In this run Z3 decides the kernels; the
router's terminal could replace it.

**Intended justification (the exhaustion lemma, not yet proved).** A source
model fixes the bits b_g of each group.

* The types that fit neither b_g nor its complement form a vertex cover Y_g.
  The types that do fit are pairwise consistent, and every enabled port of
  the model has a type outside Y_g.
* Y_g contains a minimal cover X_g.
* If the model satisfied the strong kernel of (X_g)_g, then "all joint strong
  kernels UNSAT" would imply source UNSAT.

**The gap.** The strong kernel fixes each group's bits to the repaired
completion c_X, or its complement. The completion is computed from **all**
retained types, including those in Y_g ∖ X_g. The model's bits b_g violate
those types, so b_g may differ from c_X on bits that its enabled ports
demand. Then the model need not satisfy that strong kernel. The lemma
therefore needs an argument, for example choosing X_g = Y_g when Y_g is
itself minimal, or showing that c_X agrees with b_g on the supports of the
enabled types. That argument is **not given here**.

## Measurements

F7's panel has 548 inputs: two bases, all cross-table sets of size at most 2,
canonical and 612383. Each source has 4 joint choices (2 minimal covers per
group), and there are 0 certificate failures.

| base | inputs | joint choices | SAT sources with some SAT strong kernel | UNSAT sources with every strong kernel UNSAT |
|---|---:|---:|---:|---:|
| free_free | 274 SAT | 1,096 | **274/274** | — |
| coupled_free | 242 SAT + 32 UNSAT | 1,096 | **242/242** | **32/32** |

* **No SAT source violates the necessary direction.** Each of the 516 SAT
  sources has a joint choice whose strong kernel is SAT. A violation would
  have refuted the lemma, and none appeared.
* **All 32 two-group UNSAT sources that F7 left open are refuted by the
  split.** Every one of their 4 joint strong kernels is UNSAT. The first saved
  example is `coupled_free` with cross tables `a1_A/a0_B` and `a1_A/a1_B`,
  canonical. Its four (1, 1) covers all give UNSAT strong kernels.
* **Status.** These are **conditional refutations**. They are sound once the
  exhaustion lemma is proved. In this family they agree with Z3 on the source
  in 32/32 cases.

## Cost and next step

* **Cost.** The split costs the product of the minimal-cover counts. That is
  4 here, and exponential in the number of groups in general, consistent
  with F9.
* **Next step.** Prove the lemma, or find a counterexample: a SAT source with
  every joint strong kernel UNSAT. A targeted search should use groups where
  Y_g ∖ X_g is non-empty for the model's bits, meaning models that also
  disagree with types the minimal cover keeps. Such models exist only when the
  minimal cover is strictly inside Y_g.
