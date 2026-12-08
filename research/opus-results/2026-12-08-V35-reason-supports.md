# V35: reason-tracking supports make every recursion proof compact

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V35.

* **Base revision:** `0e51dcd1`.
* **Replay command (~3 min):** `python3 -m experiments.claude_v35_reason_supports`
* **Code:** [`experiments/claude_v35_reason_supports.py`](../../experiments/claude_v35_reason_supports.py).
* **Output:** [`run.json`](../../experiments/results/claude-v35-reason-supports/run.json),
  [`run.jsonl`](../../experiments/results/claude-v35-reason-supports/run.jsonl).
* **Duplicate inputs.** The run lists 75 inputs, but V13's sepchain sources
  were loaded twice (`V16.inputs()` already contains them). There are
  **53 unique sources**, as in V32. Repeats gave identical results.

## Change from V32

**Reasons on clauses.** Every residual clause carries a **reason**: the set
of decision literals that explain the literals removed from it.
* Unit propagation gives a derived literal the reason of the clause that
  became unit.
* Removing a falsified literal adds that literal's reason to the clause's
  reason.
* Cut decisions enter as unit clauses whose reason is the decision itself.

**Support.** A component's support is the union of its clauses' reasons.

**Why the lemmas are RUP.** Under the support, unit propagation over the
source regenerates every removal. The component's residual clauses therefore
reappear, and its lemma is **RUP by construction**: no restricted guess and
no fallback. It is still checked by V18's checker.

**Unchanged from V32:**
* leaves of at most 32 variables by DPLL on V18's engine;
* binary merges over cuts;
* the memo keyed by (component, support).

## Results (53 unique UNSAT sources)

| | V32 | **V35** |
|---|---|---|
| accepted | 53 (14 via fallback) | **53, no fallback** |
| built and checked within 8 s | 49 | **53** |
| max time | 4,354 s | **6.21 s** |
| max lines | 478,847 | **5,689** |

**V32's four slow fallback cases:**

| source | V32 | V35 |
|---|---|---|
| chain_r4.4_k256_1 | 943 lines, 9.7 s | **85 lines, 3.7 s** |
| chain_r3.2_k128_0 | 3,479 lines, 12.4 s | **181 lines, 2.4 s** |
| chain_r3.2_k128_1 | 12,619 lines, 14.2 s | **1,558 lines, 2.7 s** |
| chain_r3.2_k256_1 | 478,847 lines, 4,354 s | **5,689 lines, 6.2 s** |

## Reading

* **The recursion is now proof-carrying without exceptions on these
  inputs.** Every UNSAT verdict gets an original-clause RUP proof in at most
  6.2 s, including chains of 3,070 variables.
* **The reasons are exactly what the restricted support was missing.** They
  capture the far decisions whose propagation reaches a component, and they
  still keep lemmas local.
* **V33** should use V35's prover for recursion verdicts.
