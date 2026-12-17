# AK1 — all-size proof for AI8's Mycielski lifting certificate: exact size formula and RUP-checked lemma patterns

Task (todo.md AK1): AI8's Mycielski lifting certificate has closed-form size (definitions and lines for M_i at i − 1
colours, matching 3,920 / 16,051 at M6), and each of its local lemma patterns is RUP for every i. Evidence: the size
formula with its derivation, a symbolic RUP check of every pattern on a generic neighbourhood, and agreement with the
generated counts for M3–M8.

**Verdict: confirmed.**

- The size formulas reproduce the generated certificates exactly for M3–M8:

  | | M6 | M7 | M8 |
  |---|---|---|---|
  | definitions / lines | 3,920 / 16,051 | 26,340 / 126,289 | 192,360 / 1,009,744 |

- Every lemma pattern is RUP on the generic neighbourhood for k = 2–12 colours and every apex colour: 29,337 pattern lines, 0 failures.
- The base and the level closure are RUP.
- With the uniformity argument below, AI8's construction refutes M_i with i − 1 colours for every i ≥ 2.

## Size (derivation)

**Graph sizes.** n_(i+1) = 2n_i + 1 and e_(i+1) = 3e_i + n_i (copy edges, two shadow edges per edge, one apex edge per shadow), with n₂ = 2 and e₂ = 1. So

  n_i = 3·2^(i−2) − 1,    e_i = (7·3^(i−2) + 1)/2 − 3·2^(i−2).

**Certificate sizes.** Level i uses k = i − 1 colours. For each of the k apex colours it adds:

- 2·n_(i−1)·(k − 1) definitions (p and y per copy vertex and per colour ≠ c);
- per copy vertex, 1 ALO line and 3·C(k−1, 2) AMO lines;
- per copy edge, 3·(k − 1) edge lines;
- the level below.

It then adds one closing line. So

  D(2) = 0,   D(i) = (i − 1)·(2·n_(i−1)·(i − 2) + D(i − 1))
  L(2) = 1,   L(i) = (i − 1)·(n_(i−1)·(1 + 3·C(i − 2, 2)) + 3·(i − 2)·e_(i−1) + L(i − 1)) + 1

| i | n_i | e_i | D(i) | L(i) | generated defs / lines |
|---|---|---|---|---|---|
| 3 | 5 | 5 | 8 | 13 | 8 / 13 |
| 4 | 11 | 20 | 84 | 190 | 84 / 190 |
| 5 | 23 | 71 | 600 | 1,921 | 600 / 1,921 |
| 6 | 47 | 236 | 3,920 | 16,051 | 3,920 / 16,051 |
| 7 | 95 | 755 | 26,340 | 126,289 | 26,340 / 126,289 |
| 8 | 191 | 2,360 | 192,360 | 1,009,744 | 192,360 / 1,009,744 |

The graph sizes n_i and e_i also match AH4's `mycielski(i)` for i = 2–8.

**Growth.** Unrolling the recursion gives L(i) = (i − 1)! · Σ_j g(j)/(j − 1)!, where g(j) is the level's own lines. The sum converges, because the factorial beats g's 3^j. So L(i) = Θ((i − 1)!):

| i | 8 | 10 | 12 | 14 |
|---|---|---|---|---|
| L(i) / (i − 1)! | 200.3 | 217.7 | 220.2 | 220.5 |

With i ≈ log₂ n, this is 2^(Θ(i log i)) = n^(Θ(log log n)) in the vertex count n = n_i. The certificate is quasi-polynomial in the graph, not polynomial:

| i | L(i) |
|---|---|
| 9 | 8.6·10⁶ |
| 10 | 7.9·10⁷ |
| 12 | 8.8·10⁹ |

The factor (i − 1) per level comes from the case split on the apex colour, and every case repeats the level below. Removing it would need a colour-symmetric lemma, which AI8's per-colour definitions do not give.

## Patterns (generic RUP check)

Every certificate line is one of the following:

- **ALO_y(v)**;
- **the AMO triple:** ¬x(v,a) ∨ ¬y(v,b); ¬p(v,a) ∨ ¬y(v,b); ¬y(v,a) ∨ ¬y(v,b);
- **the edge triple:** ¬x(v,a) ∨ ¬y(w,a); ¬p(v,a) ∨ ¬y(w,a); ¬y(v,a) ∨ ¬y(w,a);
- **the level closure;**
- **the K₂ base.**

Each line is RUP from clauses on a bounded neighbourhood that every Mycielskian has (by AH4's construction):

- copy vertices v and w, which are adjacent;
- their shadows sv and sw, and the apex z;
- the edges v–w, v–sw, sv–w, sv–z and sw–z;
- ALO and AMO for each of these vertices;
- the p and y definitions of v and w.

`experiments/claude_ak1_lift_patterns.py` builds exactly this neighbourhood for k = 2–12 and each apex colour c. It then checks every pattern line in certificate order, both orientations, with `verify_certificate.RUP.implied`.

| k | pattern lines checked | failures |
|---|---|---|
| 2 / 3 / 4 / 5 / 6 | 17 / 79 / 225 / 491 / 913 | 0 |
| 7 / 8 / 9 / 10 | 1,527 / 2,369 / 3,475 / 4,881 | 0 |
| 11 / 12 | 6,623 / 8,737 | 0 |

The closure (k lines ¬x(z,c) ∨ G plus ALO(z) ∨ G imply G) and the base (K₂, one colour) are RUP as well.

**Why the neighbourhood check covers every level of every M_i:**

1. **Guards.** All guard literals are false under the RUP assumption. One guard literal therefore propagates exactly like a longer guard. The apex literal x(z, c) that the new guard adds is part of the check.
2. **Deeper levels.** Below the top, the "x" literals are the parent's y variables. Their colouring clauses are exactly the parent's lemma lines, so the neighbourhood and its clauses have the same shape. Any further clauses in the database (other definitions, other lemmas) only strengthen unit propagation, which is monotone.
3. **All k.**
   - AMO and edge lines involve at most three colours (a, b, c). The check at k ≤ 12 covers every combination, since nothing else in their propagation depends on k.
   - The ALO line's propagation is the same for every k:
     1. all y(v, ·) are false;
     2. so x(v, a) and p(v, a) are false for every a ≠ c;
     3. so x(v, c) holds, by ALO(v);
     4. so x(sv, a) is false for every a ≠ c, by the p definitions;
     5. and x(sv, c) is false, by the edge sv–z and x(z, c);
     6. so ALO(sv) is in conflict.

## Conclusion

AK1 is **confirmed**:

- AI8's certificate has exactly D(i) definitions and L(i) lines, which match the generated certificates for M3–M8.
- Every line pattern is RUP for every level and every number of colours.
- So the construction gives a checked refutation of M_i with i − 1 colours for all i ≥ 2. Its size is quasi-polynomial: about 220·(i − 1)! lines.
