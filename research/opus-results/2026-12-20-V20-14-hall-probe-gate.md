# V20-14 — U19-14's Hall + probing route cannot decide AS9 n = 11, k = 1 as a union front gate: the target is UNSAT, the gate interface certifies SAT models only, and the route emits no refutation certificate while needing 33.5 s against a 10 s clock. Not run (precise reason)

Task (todo.md V20-14): does U19-14's Hall + root-probing Futoshiki route, as a front gate in the union, decide AS9 n = 11 k = 1 within 10 s with no loss on AT1's panel and AQ6's 134? Report a frozen variant, a paired run, gains / losses and 0 wrong.

## Why it cannot

**1. The gate interface admits SAT only.** Every front-gate variant (T19-04's v7k30, U19-07's v7k34, U19-22's v7k33, V20-01's v7k36) uses `T19-04.gate()`. It runs the route in a CPU slice and accepts only `('SAT', ...)` with a model that `verify_model` checks against the original bytes (`experiments/claude_t19_04_v7k30.py:34–42`). Any other answer falls through to the union.

**2. The target is UNSAT.** AS9 n = 11 k = 1 (`01a1c56c61c8b698`) is the reversed-clue member: AT1 truth false; T19-10's Hall route and AT1 both time out at 600 s.

**3. The route has no UNSAT certificate.** U19-14 refutes it at the root by Hall filtering and failed-literal probing (2,122 probes, 229 failed literals). It emits no proof object, and the union counts only checked artifacts. A certificate would need each failed literal and each Hall pruning step expressed as RUP or extended-RUP lemmas. That is a construction of its own, comparable to the hints V20-07 built for Mycielski, and it does not exist yet.

**4. The route alone is slower than the clock.** U19-14 measured 33.5 s CPU at the root, more than 3× the union's 10 s, before any certificate cost.

**For comparison.** V89 alone refutes the same source in 3.84 s with a 5,534-line proof (U19-15). Yet the frozen union does not decide it: v7k23 and v7k34 both timed out at 10 s in U19-07's Futoshiki part at load 12.6. The union's CDCL stages get only part of the clock after the earlier stages. The more promising lever for this member is the union's CDCL budget, or V89 first on decoded Latin sources, rather than a Hall gate.

**Answer: no, and a paired run would not change that.** As a gate, the route can only ever add SAT decisions. AT1's SAT members are already decided by the Latin gate (U19-07: 31 / 32 in v7k34). The UNSAT target would need a certified Hall / probing refutation that also fits 10 s, and neither exists. The run was not made, to avoid measuring only gate overhead.

No new code or results.
