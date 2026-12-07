# R3 — Two levels of backdoor branching on the 61 misses

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `699eadd1`.
* **Command (747 CPU s):** `python3 -m experiments.claude_r3_backdoor_depth_two`
* **Code:** [`experiments/claude_r3_backdoor_depth_two.py`](../../experiments/claude_r3_backdoor_depth_two.py).
* **Output:** [`experiments/results/claude-r3-backdoor/run.jsonl`](../../experiments/results/claude-r3-backdoor/run.jsonl).
  It has one row per input, with hashes and per-arm meters, followed by a
  summary.
* **Inputs:** the 57 historical misses plus 4 random controls of B1/B3,
  archive 978 first. All are pure 3-CNF with 32–100 variables.

## Method

* **Frozen ordering:** variables by descending occurrence count; ties go to
  the smaller id.
* **Branching:** each branch assigns one literal, then runs queue-based unit
  propagation. A conflict closes the branch.
* **Terminal:** the residual is Krom (every clause has width ≤ 2) or Horn (at
  most one positive literal per clause).
  * In the decomposed arms the test applies per connected component, and the
    classes may be mixed.
  * Krom components go to 2-SAT, which returns a model or an implication
    contradiction.
  * Horn components use minimal-model propagation.

The four arms each get ten CPU seconds per input, and unsuccessful search
counts against that budget:

| arm | rule |
|---|---|
| depth1 | some variable with both branches terminal or closed |
| depth2 | strong backdoor tree of depth ≤ 2 with a per-branch second variable, decomposed |
| depth2_whole | identical branching, terminal on the whole residual |
| weak_sat | first terminal SAT leaf within depth 2 |

The strong-tree arms also return SAT as soon as a SAT leaf appears.

**Checks.**

* *SAT:* the leaf assignment, propagation and terminal model, with default
  false, is checked on every original clause.
* *UNSAT:* every leaf would be replayed from the original clauses. That means
  independent propagation and re-derived implication edges, plus a Z3 check.
  No UNSAT decision occurred.

## Results

| arm | SAT decided | UNSAT decided | declined | budget stops | largest search (leaves) |
|---|---:|---:|---:|---:|---:|
| depth1 | 0 | 0 | 61 | 0 | 201 |
| depth2 (decomposed) | **2** | 0 | 55 | 4 | 9,951 |
| depth2_whole | 2 | 0 | 55 | 4 | 23,009 |
| weak_sat | 2 | 0 | 55 | 4 | 10,219 |

The two decided sources are the same under every depth-2 arm:

| source | sha256 | vars | deciding leaf | after propagation | residual | CPU (depth2 / whole) |
|---|---|---:|---|---|---|---|
| archive 978 (SAT) | `c3c88bc40548` | 32 | x2 = 0, x22 = 1 | 28 of 32 assigned | one binary clause (Krom) | 0.152 s / 0.071 s |
| archive 1447 (SAT) | `9934d96e7284` | 48 | x48 = 0, x28 = 0 | 46 of 48 assigned | empty | 0.356 s / 0.160 s |

Both models are checked on every original clause.

* **The gain is search, not structure.** Both decisions come from two
  decisions followed by unit propagation, which leaves at most one binary
  clause. Decomposition never mattered: depth2 and depth2_whole decide the
  same inputs, and no component split was needed. Any DPLL with this variable
  order would find these models. They are new relative to the *structural*
  union of 30/87 but are not a structural reuse result.
* **No strong backdoor tree of depth ≤ 2 exists** to Horn or Krom terminals
  on any of the 14 archived UNSAT misses. The search was exhaustive over all
  first and second variables, within budget. The 2 random UNSAT controls hit
  the budget. No complete UNSAT tree of depth 2 was ever closed.
* **The four 100-variable random controls** (SAT 0, 1; UNSAT 38, 109)
  exhaust the 10 s budget at depth 2 in every arm, after about 9,400–23,000
  leaves. Depth 1 declines all 61 in at most 0.22 s.
* **Cost on misses:** depth 2 spends 1.4–5.4 s per 32/48-variable input, with
  4,033–9,121 leaves, before declining.

## Overlap and limits

* Within this study, the overlap with depth 1 is zero. Depth 1 decides
  nothing.
* Relative to the previous structural portfolio, both decisions are new
  original-source decisions, since all 61 were misses. Overlap with a plain
  DPLL baseline is total, and the router's general fallback was not part of
  the union.
* Only one ordering was frozen, and the terminal classes exclude renamable
  Horn. A different ordering or a larger depth was not tried. Depth 3 would
  cost about 50× more leaves and is not within ten seconds in this Python
  implementation.
