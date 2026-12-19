# S19-01 — D17-02's two over-budget certificates are v4 capacity certificates; the faster v4 checker halves their check time (1.1–1.6 s), but they still miss 10 s (10.45 s and 11.03 s)

Task (todo.md S19-01): do D17-02's two over-budget certificates fit 10 s when checked by faster checkers instead of v11?

**Result: no, both still miss.**

- **Kind.** Both certificates are `oracle-cert-4` `capacity_hall`: 02582 has 321 pigeons and 64 holes, 02830 has 193 pigeons and 64 holes. They are not RUP proofs, so the array RUP engine does not apply.
- **The fitting faster checker** is AJ9's `verify_certificate_v4_fast.py`, with the same acceptance as v4.

| artifact | worker CPU (D17-02) | v11 | v4_fast | worker + v11 | worker + v4_fast |
|---|---|---|---|---|---|
| 02582, v7k23t family_shape | 8.85 s | ACCEPT, 3.59 s | ACCEPT, **1.60 s** | 12.44 s | **10.45 s** |
| 02830, v7k23 construct | 9.94 s | ACCEPT, 2.00 s | ACCEPT, **1.09 s** | 11.94 s | **11.03 s** |

Both checkers accept, with return code 0. The fast checker is 1.8–2.2× faster, but at load about 24 the worker alone already uses 8.8–9.9 s of the 10 s. In AG1 at low load the workers needed 5.9 and 6.9 s, which with v4_fast would total about 7.5 and 8.0 s, inside the budget.

Results are in `experiments/results/s19-01-capacity-check/run.json`, on D17-02's artifacts.
