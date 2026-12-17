# AM1 — AK2's linear certificate is complete for every affine chain: proof, plus a check on all 60 UNSAT certificates

Task (todo.md AM1, an all-size proof): AK2's linear certificate is complete for every affine chain
x_j = A x_(j−1) + c_j b with invertible A, any s, d and t ≥ d.

- The controls cancel in every derived equation (h_j G_j = 0 for h ∈ D_t⊥).
- The certificate has exactly s − dim D_t derived equations, each with Σ_j popcount terms.
- The proof is backed by a generated-count check at s = 8–32.

**Verdict: confirmed.** The proof below covers every affine chain the rule recognizes. On all 60 UNSAT certificates of AD4 and AK2 (s = 4–32, d = 2–12):

| Check | Result |
|---|---|
| dim D_t = d | 60 / 60 |
| derived equations = s − dim D_t | 60 / 60 |
| every derived sum lies inside X (controls cancelled) | 60 / 60 |
| accepted by v14 | 60 / 60 |

## Proof

**Setting.** The rule's layer elimination (AK2 step 4) writes every layer j as output rows

  x_j = M_j x_(j−1) + G_j u_j + r_j    over GF(2),

where each output row i is a GF(2) sum (the bitset comb_j[i]) of the layer's source XOR equations. Equivalently, the sum of the equations in comb_j[i] is the equation

  x_j[i] + Σ_k M_j[i][k] x_(j−1)[k] + Σ_c G_j[i][c] u_j[c] = r_j[i]

(Gauss–Jordan keeps every pivot row a sum of original equations). Here u_j are the layer's free private variables (the controls). The units fix x₀ = p₀.

**Reachable space.** By induction every reachable x_t lies in p_t + D_t, where

- p_t = M_t … M_1 p₀ + Σ_j M_t … M_(j+1) r_j,
- D_t = span{ M_t … M_(j+1) G_j e : j ≤ t, e a control direction }.

(The rule computes exactly these.) For AD4's chains with invertible A, D_t equals the Krylov space V = span(b, Ab, …) once t ≥ d. So dim D_t = d (60 / 60 above), and every point of p_t + D_t is reachable.

**Derived equations.**

1. Take any h ∈ D_t⊥, and set h_t = h and h_(j−1) = h_j M_j.
2. **Controls cancel.** For every j, h_j G_j = h M_t … M_(j+1) G_j = 0, because each column of M_t … M_(j+1) G_j lies in D_t.
3. **Per layer.** Summing the output-row equations of layer j over supp(h_j) gives h_j·x_j + h_(j−1)·x_(j−1) + 0 = h_j·r_j.
4. **Telescoping.** Summing over j = t … 1 cancels every intermediate h_j·x_j, since each appears in layers j and j + 1. What remains is h·x_t + h₀·x₀ = Σ_j h_j·r_j.
5. **Removing x₀.** Adding the unit equations of x₀ on supp(h₀) gives h·x_t = h·p_t.

So each derived equation is a GF(2) sum of source equations whose support is exactly supp(h) ⊆ X = B_t (60 / 60 above).

**Completeness.**

- Taking h over a basis of D_t⊥ gives s − dim D_t independent equations, and their solution set over X is exactly p_t + D_t.
- If the end clauses exclude every point of that set, then every solution of the derived system falsifies an end clause, so v14 accepts.
- If some point is not excluded, the rule answers SAT instead: that point is reachable, and AK3 found a checked model each time.

So for every recognized affine chain, the rule's UNSAT certificate exists exactly when the formula is UNSAT, and v14 accepts it.

**Size.**

- **Derived equations:** exactly s − dim D_t.
- **Equation indices:** for each h, Σ_j popcount(⊕_(i ∈ supp h_j) comb_j[i]) plus |supp h₀|. Each comb_j[i] has at most the layer's equation count, about s·w for row weight w, so the total is at most (s − d)·t·s·w: polynomial in s and t and independent of 2^d.
- **Observed:** 59 to 376,960 indices across the 60 certificates.
- **Verifier work:** O(indices) for the sums plus 2^(dim D_t) points for the enumeration.

## Check

The code is `experiments/claude_am1_linear_complete.py`, with results in `experiments/results/am1-linear-complete/`. It covers AD4's 36 and AK2's 24 UNSAT sources, regenerated with the frozen builds, renamed. The rule finds exactly one control per layer on all of them. Load average was about 23–26.

## Conclusion

AM1 is **confirmed**. For every affine chain AK2's rule recognizes:

- the per-layer equation combinations along h ∈ D_t⊥ telescope to h·x_t = h·p_t with the controls cancelled;
- the s − dim D_t such equations cut out exactly the reachable affine space;
- so the certificate exists exactly when the chain is UNSAT, and has polynomial size independent of 2^d.

All 60 generated certificates match these counts and are accepted by v14.
