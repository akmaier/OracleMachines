# V38: CDCL alone against the union — the general solver dominates on every panel but Tseitin

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V38.

* **Base revision:** `e84374fb`.
* **Replay command (~25 min):** `python3 -m experiments.claude_v38_cdcl_vs_union`
* **Code:** [`experiments/claude_v38_cdcl_vs_union.py`](../../experiments/claude_v38_cdcl_vs_union.py).
* **Output:** [`run.json`](../../experiments/results/claude-v38-cdcl-vs-union/run.json),
  [`run.jsonl`](../../experiments/results/claude-v38-cdcl-vs-union/run.jsonl).

## Setup

**CDCL alone.** V36's route, alone, under the 10 s `trial()` budget:
* UNSAT only with a V18-checked RUP proof inside the budget;
* SAT with a checked model.

**The union**, per panel:

| panel | union rows used |
|---|---|
| F114's 1,489, V13's 248, V16's 36 chains | V24's freeze rows |
| V3 | F114's route |
| V31 | best of F114, V16 and V21 |
| V8's families | F114's route |

## Results (2,174 inputs, 0 wrong)

| panel | both | CDCL only | union only | neither | CDCL faster / union faster (where both decide) |
|---|---:|---:|---:|---:|---|
| F114 (1,489) | 1,384 | **105** (74 SAT + 31 UNSAT) | **0** | 0 | 1,331 / 44 |
| V13 (248) | 163 | **85** | 0 | 0 | 163 / 0 |
| V16's chains (36) | 34 | 2 | 0 | 0 | 34 / 0 |
| V3 (232) | 191 | **41** | 0 | 0 | 191 / 0 |
| V31 (96) | 70 | **26** | 0 | 0 | 70 / 0 |
| V8 (71) | 48 | 21 | **6** | 2 | 47 / 1 |
| **all** | **1,890** | **280** | **6** | **2** | 1,836 / 45 |

**Median CPU where both decide:** union 0.79 s, CDCL 0.006 s.

**The only inputs the union decides and CDCL does not** are 6 Tseitin
formulas, on 3-regular graphs with 60–300 vertices.
* The cycle-repair router's parity solver takes 0.03–2.5 s on them.
* CDCL stops on the budget: Tseitin on expanders is exponentially hard for
  resolution.

**Neither decides** PHP(9,8) and PHP(10,9). The union declines them; CDCL
runs out of budget. CDCL does decide PHP up to (8,7), in 8.8 s.

**Where the union was faster (45 inputs).** Mostly multi-group sources
(many_groups, six groups, two-group UNSAT, ten groups). The union's step
takes a fraction of a second there, and the CDCL proof check over 30–50k
clauses costs more.

## Reading

* **On every frozen panel, a 150-line proof-logging CDCL decides everything
  the union decides, except Tseitin.** It also decides 280 inputs the union
  does not:
  * all of F114's 105 unknowns;
  * most of V13's near-threshold and perturbed sources;
  * V31's PHP(4,3) chains.

  It is usually about 100× faster. Its UNSAT answers carry checked
  original-clause RUP proofs.
* **What the structured routes still uniquely provide:**
  1. **Parity reasoning.** The cycle router's parity solver decides
     Tseitin, which no resolution-based method (CDCL, RUP) can do
     efficiently.
  2. **Guaranteed polynomial proofs on their families.** Orientation proofs
     have 15–45 lines; chain recursion is linear in the chain. CDCL's
     behaviour there is empirical; it happens to be fast.
  3. **Speed on very large multi-group sources** (45 inputs), where the
     structured step is cheaper than propagating 50k clauses.
* **Recommendation for the dispatch order:**
  * CDCL with proof logging first, with most of the budget (it decides about
    99.6 % of these panels);
  * the parity step for its XOR-structured remainder;
  * the structured steps where a guaranteed small proof is wanted, or as a
    fast pre-pass on multi-group sources.
* **Consequence for the research.** The union's measured value as a
  *decider* on these panels is now mostly superseded. Its value is in the
  certificates and proofs it yields, and in parity. Results stated as "the
  union covers family X" should now be read against this baseline.
