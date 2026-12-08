# V14: a negative control for the locality premise

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V14.

* **Base revision:** `9ccfeef4`.
* **Replay command (~35 min):** `python3 -m experiments.claude_v14_locality_control`
* **Code:** [`experiments/claude_v14_locality_control.py`](../../experiments/claude_v14_locality_control.py).
* **Output:** [`run.json`](../../experiments/results/claude-v14-locality-control/run.json),
  [`run.jsonl`](../../experiments/results/claude-v14-locality-control/run.jsonl).

## Design

**The premise under attack.** Every split speed-up, and the
class-representative certificates, assume that a group's exclusions and
diagonals depend only on that group's own cover. F81 measured 0 mismatches
in 12,272 checks.

**The attack.**
* **Sources.** F102's 40 dense family-3 sources at g = 6. F114 decides all
  40: 25 SAT by joint state, 15 UNSAT by the split.
* **One added coupling clause per variant:**
  * `neg` / `pos`: (¬p₀ ∨ ¬p₁) or (p₀ ∨ p₁), on a port of group 0 and a
    port of group 1, both from the first minimal cover;
  * `bits_neg` / `bits_pos`: the same two forms on demand variables x₀, x₁
    of the two groups, where x has an original row (¬p ∨ x).

**What is measured per input:**
* truth (Z3);
* F81's locality check (probe references against 16 random joint covers);
* F114's route through `trial()`, with any wrong verdict caught and
  recorded;
* F52's precondition counter;
* for a split refutation, F85.make followed by F111's compact checker.

## Results (160 coupled inputs)

| kind | inputs | SAT | groups captured | locality checks | mismatches | route outcome | wrong | certificates |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| neg (ports) | 40 | 25 | **0** | 0 | 0 | budget 40 | 0 | – |
| pos (ports) | 40 | 25 | **0** | 0 | 0 | budget 40 | 0 | – |
| bits_neg (demand variables) | 40 | 22 | **0** | 0 | 0 | budget 40 | 0 | – |
| bits_pos (demand variables) | 40 | 25 | **0** | 0 | 0 | budget 40 | 0 | – |

**Effect of one clause.**
* `capture_all` recovers **no group** on any of the 160 inputs.
* The split never runs, so the locality premise is never exercised. That
  gives 0 locality checks, 0 precondition violations and 0 certificates.
* Every input stops on the 10 s budget inside the remaining steps.
* Without the clause, F114 decides all 40 sources.

## Reading

* **No unsound path was reached.** The premise cannot be violated by a
  simple cross-group coupling clause, because group capture recognises
  groups only in their exact clause shape. One extra binary clause on two
  ports or on two demand variables already makes it decline. Nothing
  downstream of capture (pruning, collapse, assembly, certificates) sees
  such an input.
* **The cost is brittleness, not soundness.** One clause turns a 40 / 40
  decided family into 0 / 160. The decline also comes late: as a 10 s
  budget stop, not a quick "not mine".
* **What this does not show.** It does not show that locality holds on
  every input capture accepts. That remains F81's direct check on the
  generators, plus the certificate checker's per-probe precondition test.
* **Locality may break only on inputs that capture still accepts.** Finding
  one needs a coupling that capture tolerates, for example through a
  variable outside every group's demand rows. That is a smaller follow-up,
  and a stronger negative control.
