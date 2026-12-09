# V99: even colouring and exactly-k parity certificates (new CNF class)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V99.

* **Code:** [`experiments/claude_v99_even_colouring.py`](../../experiments/claude_v99_even_colouring.py).
* **Output:** [`run.json`](../../experiments/results/claude-v99-even-colouring/run.json).
* **Replay:** `python3 -m experiments.claude_v99_even_colouring`, about
  1 h. Most of that is the comparators hitting their budget.
* **Standalone verifier:** the `ek_xor` kind ([V100](2026-12-09-V100-parity-verifier.md)).

## Class

An **even colouring** formula is built on a connected graph in which every
vertex has even degree d. At each vertex, exactly d/2 of the incident
edges must be true:

* at-least-d/2 is encoded as all (d/2+1)-subsets of the edge literals;
* at-most-d/2 is encoded as all (d/2+1)-subsets of their negations.

The formula is satisfiable iff the number of edges is even, a known
result. It is hard for resolution.

## Certificate (`ek_xor`)

* An exactly-k group fixes the parity of its true count, so it implies
  XOR(group) = k mod 2. Negated literals move into the right-hand side, so
  the certificate does not depend on signs.
* Every edge lies in two vertex groups. Summing all groups gives
  0 = Σ_v d_v/2 = |E| mod 2, which is a contradiction when |E| is odd.

**Group detection** is sign-agnostic:

* clauses joined through shared variable pairs form a candidate group;
* the orientation is spread through clauses of the same size;
* both complete subset families must be present.

## Results (10 CPU s each; 0 wrong)

| family | v | `ek_xor` | V96 (exactly-one) | V67 dispatch | V89 CDCL |
|---|---|---|---|---|---|
| 6-regular, odd \|E\| (UNSAT) | 11–61 | **6 / 6** | 0 | 0 | 0 |
| 10-regular, odd \|E\| (UNSAT) | 11–61 | **6 / 6** | 0 | 0 | 0 |
| renamed copies (UNSAT) | | **12 / 12** | 0 | 0 | 0 |
| 6- and 10-regular, even \|E\| (SAT), with renamed copies | 12–30 | **0 / 12 certified** | 0 | 12 (models) | 12 |

**Neither the dispatch nor CDCL decides any odd instance, even at 11
vertices.** The certificate decides all 24 in at most 0.28 s, and the even
SAT controls are solved by CDCL and never certified.

## Use

This is the third new class after ordering (V95) and parity (V96). It
needs a generalization of V96: exactly-k groups instead of exactly-one.
Its verifier kind `ek_xor` has been added and checked (V100: 24 / 24
verified, 174 / 174 tampered rejected).
