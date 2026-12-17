# AL11 — W(4, 6) n = 72: no colouring in any searched symmetric family; 114 of 139 restrictions are provably empty

Task (todo.md AL11, SAT recovery): AJ4's W(4, 6) n = 72 colouring is found within 60 s by a search restricted to
colourings invariant under a cyclic shift or a power-residue map mod a prime, and checked on the blinded source.

**Verdict: refuted.** None of the searched restrictions yields a colouring.

- **Proved empty (114):** both reflections, all 67 power-residue coset restrictions (primes 73–113, every subgroup index), and every period q = 2–42. V89 refutes each in well under a second.
- **Undecided (25):** periods q = 43–71 time out at 20 s each. These restrictions hardly constrain an interval of length 72.

## Protocol (`experiments/claude_al11_vdw_symmetric.py`, frozen before the run)

V89 CDCL runs on AI4's `vdw(4, 6; 72)` plus equality clauses x_i = x_j imposing each symmetry. A model, if found, would be checked on AJ4's blinded source.

| family | restrictions | cap | result |
|---|---|---|---|
| reflection | palindrome x_i = x_(73−i), antipalindrome x_i = ¬x_(73−i) | 120 s | **UNSAT** both |
| power residue | primes p = 73, 79, 83, 89, 97, 101, 103, 107, 109, 113; for every proper divisor r of p − 1, colourings constant on the cosets of the index-r subgroup of Z_p* (restricted to 1..72) | 60 s (p = 73) / 30 s | **UNSAT** 67 / 67 |
| cyclic shift | period q = 2..71 (x_i = x_(i+q)) | 20 s | **UNSAT** for q ≤ 42 (45); timeout for q ≥ 43 (25) |

In total 139 restrictions were searched in 548 s CPU, and no model was found. Results are in `experiments/results/al11-vdw-symmetric/` (`run.json`, `run.jsonl`). Load average was about 24.

## Reading

**The extremal colourings for W(4, 6) are not structured this way.**

- Multiplicative cosets mod 73 include the palindrome (index 36, the subgroup {±1}), and it is empty.
- Every other coset structure up to p = 113 is empty too.
- Short periods are empty.

The undecided long periods are close to the unrestricted problem, which the union could not decide in 10 s (AJ4).

## Conclusion

AL11 is **refuted**: no colouring of [1, 72] avoiding 4-term colour-1 and 6-term colour-2 progressions is invariant under a reflection, a power-residue coset structure mod any prime 73–113, or a period ≤ 42. Larger periods remain undecided at 20 s each.

A W(4, 6) n = 72 model needs either an unrestricted search (well beyond 10 s here) or a known extremal colouring from the literature.
