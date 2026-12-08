# V5: exporting the split's refutation as an original-clause proof

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V5.

* **Base revision:** `14cf5680`.
* **Replay command (~20 CPU min with `--slow`):**
  `python3 -m experiments.claude_v5_compositional_proof --slow`
* **Code:** [`experiments/claude_v5_compositional_proof.py`](../../experiments/claude_v5_compositional_proof.py).
* **Output:** [`run.json`](../../experiments/results/claude-v5-compositional-proof/run.json).
* **Source.** f3_g6_10: 4,397 variables, 47,280 clauses. This is V2's one
  source certified within the deadline. Its compact certificate has 4
  representative kernels.

## Setup

**The argument being exported.** The split's soundness argument
([F13](2026-12-07-F13-orientation-forcing.md), [F15](2026-12-07-F15-pairwise-clash.md))
has three parts:

* **(a)** clash pairs give single-orientation enabling;
* **(b)** every model's enabled port set avoids some minimal cover X;
* **(c)** for every X, no model exists in that case. The router shows this
  by refuting X's strong kernel.

**The test.** Each part is tested as a RUP derivation from the original
clauses. A RUP derivation is a list of clauses, each of whose negation
unit propagation refutes. The checker is F45's independent RUP checker.

## Results

| part | derivation | size | checked | CPU |
|---|---|---|---|---|
| (a) clash → SOE | every clash pair gives the binary clause (¬p ∨ ¬m) | 2,077 clauses | **2,077 / 2,077 RUP** from the source | 12.9 s |
| (b) covering, per group | port clauses that UP derives from the source (1–30 per group), plus "each minimal cover has an enabled port", refuted | 1–3 RUP lines per group | **6 / 6 groups accepted** | 1.9 s |
| (c) cases, by UP | source + ¬ports(X) for all 256 joint covers | – | **0 / 256** refuted by UP | 3.2 s |
| (c) kernel clauses under the case X₀ | each of the 107 clauses of X₀'s strong kernel, RUP from source + ¬ports(X₀) | – | **96 / 107**; 11 are not RUP | – |
| (c) one case by DPLL | source + ¬ports(X₀) | – | UNSAT | **1,126 s** |

**Siblings (V6).**
* All 7 sibling covers that are mapped to a representative have a kernel
  with the **identical** hash. The equivalence is the identity, so no
  renaming has to be proved.
* A forged mapping to a representative with a different signature gives a
  different kernel hash and **is rejected**.

**Omitted branch.**
* In 4 of 6 groups, dropping one cover from (b) makes the covering formula
  SAT, so the omission is detected.
* In groups 0 and 2 the formula stays UNSAT. Unit port clauses that UP
  derives from the source already rule out the dropped cover. The omission
  is therefore not a forgery there: the remaining covers suffice.

## The obstruction

* **Parts (a) and (b) export cleanly.** They are short RUP derivations from
  the original clauses, about 14 s in total.
* **Part (c) does not.** The kernel X₀ is refuted by unit propagation in
  about 0.04 ms (F109). But the case it stands for, source + ¬ports(X₀),
  is not UP-refutable, and plain DPLL needs 1,126 s for it. 11 of the
  kernel's clauses cannot be derived by RUP even inside the case.
* **Why.** The kernel is **not** a consequence of the case. F13's proof,
  step 5, maps a model M of the case to a *different* assignment that
  satisfies the kernel: M's port pattern is kept, but the group bits are
  replaced by the repaired completion c_X.
  * That is a without-loss-of-generality step, an assignment that may be
    changed while preserving satisfiability.
  * Resolution, and so RUP/DRAT-RUP, can only derive consequences.
  * Concretely, kernel clauses like (1) and (−1) are among the 11 non-RUP
    clauses. They encode the WLOG fixing, not anything implied by the case.
* **Counterexample to a direct compositional RUP export.** f3_g6_10,
  representative cover X₀:
  * the kernel is UP-refutable;
  * 11 of its 107 clauses are not RUP under the case;
  * the case itself needs 1,126 CPU s of DPLL.

## What would close the gap

The WLOG step is what **propagation-redundant (PR)** clauses express.
* A clause C can be added with a witness ω when F|¬C ⊨_UP F|ω. Here ω is
  the reassignment of the group bits to c_X under the case.
* A PR proof (checkable by dpr-trim-style checkers) would therefore have:
  1. (a) and (b) as RUP lines;
  2. per representative case, PR lines fixing the bits to c_X with
     witness ω, followed by the kernel's UP refutation as RUP lines;
  3. siblings reusing their representative's lines, since the kernels are
     identical.
* Its size would be about the kernel sizes plus the bits fixed. That is
  comparable to the compact certificate, without trusting the router's
  replay code.
* **This is a proposal, not a result.** Whether F|¬C ⊨_UP F|ω holds by unit
  propagation for these ω is the next thing to test. The obstruction above
  only rules out RUP.

## Against V2

* **Compact certificate:** 40 KB, emitted and checked in about 3.7 s, but
  it trusts the router's replay code inside the checker.
* **This export:**
  * (a) + (b) are about 2,100 lines in about 14 s, and need no trusted
    code.
  * (c) is not exportable as RUP at practical cost (≥ 1,126 s per case).
