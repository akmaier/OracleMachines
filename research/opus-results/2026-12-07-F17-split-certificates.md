# F17: replayable certificates for the split refutations

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F16.

* **Base revision:** `31c78867`.
* **Command (383 CPU s):** `python3 -m experiments.claude_f17_split_certificates`.
* **Code:** [`experiments/claude_f17_split_certificates.py`](../../experiments/claude_f17_split_certificates.py).
* **Saved certificates:**
  [`certificates.json`](../../experiments/results/claude-f17-split-certificates/certificates.json),
  with 32 sources, plus
  [`summary.json`](../../experiments/results/claude-f17-split-certificates/summary.json).

## Certificate and checker

Each certificate has three parts:

1. **Clash pairs.** For every group, every (+-type port class, −-type port
   class) pair is listed with one clash literal x.
2. **Covers.** The list of joint inclusion-minimal covers, given as port sets.
3. **Kernel hashes.** One hash of each cover's strong kernel.

The checker starts from the original clauses. It shares only the router's
group capture and certified repair replay, and the certificate cannot
influence either. It checks three things:

* **Clash pairs.** It recomputes the groups and requires every + type / −
  type pair to be listed. For every port of the pair, x must appear in an
  **original** demand row (−p, x) on the + side and (−m, −x) on the − side.
* **Covers.** It recomputes all joint minimal covers, and the certificate
  list must match exactly.
* **Kernels.** For each joint cover it rebuilds the strong kernel, matches
  the hash, and refutes the kernel with an **independent complete DPLL**
  (`claude_b2_separator_decide.dpll_model`). Neither Z3 nor the router is
  used here. A kernel containing an empty clause is refuted directly.

## Results

* **Genuine certificates:** 32/32 accepted, for all of F7/F16's two-group
  UNSAT sources.
* **Kernel sizes and refutation kinds** were measured on the first 8 sources
  (32 kernels). Kernels have 1 to 36 clauses. 10 contain an empty clause, and
  DPLL refutes the other 22.
* **Forgeries**, made on the first source, are each rejected by the intended
  check:

  | forgery | rejection |
  |---|---|
  | one joint cover dropped | cover list differs from all joint minimal covers |
  | clash literal replaced by one without a complementary partner | clash literal not in a − demand row |
  | a kernel hash replaced | kernel hash mismatch |

## What the certificate proves

Chained together, the accepted checks prove the source UNSAT:

1. The clash pairs imply single-orientation enabling (F15).
2. Under SOE and the pinned premise, every source model satisfies the strong
   kernel of some joint minimal cover (F13).
3. Every such kernel is refuted.

## Bugs found and fixed while writing the checker

* A comprehension paired the covers with the last group's classes, which
  raised a KeyError on the first source.
* The reused DPLL does not accept an initial empty clause, so the checker now
  handles that case first.

Neither bug affected F16. F16 computes its covers in `groups_step` with
correct pairing and decides its kernels through the router's terminal.
