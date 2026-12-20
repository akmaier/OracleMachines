# L20-04 — the transcript gate's limit inside v7k23 is a **0.25 s CPU budget**, not a clause count. v7k12 (`claude_x201_v7k12.py`, line 153) installs X187's `which_gate2` in place of x172's `which_gate`. `which_gate2` drops x172's 40,000-clause bound and runs the whole gate in a 0.25 s CPU slice (V93). On Z20-11's Z₃ Tseitin sources it took 0.24 s at 1,280 vertices (fires) and 0.276 s at 1,440 (cut off: no gate), so the "cap" between them is CPU time and depends on load

Task (todo.md L20-04): which module inside v7k23's chain raises x172's transcript-gate cap above its 40,000-clause constant (K20-16: fires at 79,360 clauses, declines at 89,280)? Report the module and value, a direct test, and a corrected K20-16 note.

**Source.**

- `experiments/claude_x201_v7k12.py` line 153: `P.which_gate = X187.which_gate2`, where P is x172's policy module. v7k12 is part of v7k23's chain.
- `experiments/claude_x187_gate_budget.py`: `which_gate2` uses "the same five gates and thresholds as X172's which_gate, ignoring X172's clause-count bound". It stops the one-hot scan after 10 one-hot sets, and "the whole gate runs in a 0.25 s CPU slice (V93); if it does not finish, no gate fires" (`BUDGET = 0.25`).

**Direct test** (scratchpad venv, load about 23):

| Source | Clauses | x172 `which_gate` | X187 `which_gate2`, standalone | In-union `transcript_gate` event (route_cpu) |
|---|---|---|---|---|
| Z₃ Tseitin, 1,280 vertices | 79,360 | None (40,000 bound) | onehot3 | **onehot3 (0.240 s)** |
| Z₃ Tseitin, 1,440 vertices | 89,280 | None | onehot3 | **none (0.276 s)** |

Standalone, outside the union's V93 slice set-up, `which_gate2` returns onehot3 for both. Inside the union the slice ends the gate at about 0.25 s, between the two sizes. The boundary therefore moves with load and machine speed.

**Correction to K20-16.**

- The gate's size limit is X187's 0.25 s CPU budget, not a clause count, and it is set by v7k12's substitution.
- K20-16's conclusion is unchanged. Even when the gate fires, the transcript route needs about 7.4 s at 1,280 vertices and about 8.3 s at 1,440, too slow with the preamble.
- v7k53's linear_modq front route (K20-26) bypasses both limits.

**Answer.** v7k12 (`claude_x201_v7k12.py`) replaces the gate with X187's `which_gate2`, whose limit is a 0.25 s CPU slice (`BUDGET = 0.25`). The Tseitin sources' gate cost crosses that budget between 1,280 and 1,440 vertices.
