# AP1 — the apex is the only peel candidate in every Mycielskian M_i (i ≥ 4): a degree proof, checked to M10

Task (todo.md AP1, an all-size proof): AO1's open step. In every Mycielskian M_i (i ≥ 4) the apex is the only vertex
passing AK6's peel test (an independent neighbourhood of size (|V| − 1)/2 with a copy / shadow matching), proved by a
degree / neighbourhood argument and checked exhaustively for M4–M10.

**Verdict: confirmed, with a full proof.** The peel test's size condition alone already singles out the apex, because no other vertex of M_i (i ≥ 4) has degree (|V| − 1)/2. With AO1, this completes the all-size proof that AK6's route recognizes and refutes every M_i at i − 1 colours, under any presentation.

## Proof

Write n_j = |V(M_j)|, so n_2 = 2 and n_(j+1) = 2n_j + 1. M_(j+1) = μ(M_j) has copies c, shadows sh(c) and an apex z. Degrees in μ(G):

| Vertex | Degree |
|---|---|
| copy c | 2·deg_G(c): its copy neighbours plus their shadows |
| shadow sh(c) | deg_G(c) + 1: the copy neighbours of c, plus z |
| apex z | \|G\| |

**Claim: Δ(M_j) = n_(j−1) for j ≥ 3,** with the apex attaining it. For j = 3, M_3 = C5 has Δ = 2 = n_2. Inductively, Δ(M_(j+1)) is the largest of:

- 2Δ(M_j) = 2n_(j−1), from the copies;
- Δ(M_j) + 1 = n_(j−1) + 1, from the shadows;
- n_j = 2n_(j−1) + 1, from the apex.

The apex's value is the largest.

**Now take M_i with i ≥ 4,** so |V| = n_i and the peel's size condition is deg = (n_i − 1)/2 = n_(i−1).

- **Copies** have degree at most 2Δ(M_(i−1)) = 2n_(i−2) = n_(i−1) − 1 < n_(i−1).
- **Shadows** have degree at most Δ(M_(i−1)) + 1 = n_(i−2) + 1 < n_(i−1), since n_(i−1) = 2n_(i−2) + 1 and n_(i−2) ≥ 2.
- **The apex** has degree exactly n_(i−1).

So the apex is the only vertex passing the size test, and therefore the only candidate. The peel then removes z and N(z), the shadows. The remaining copy induces exactly M_(i−1), and the argument repeats down to M_3 = C5.

At C5 every vertex is a valid apex. Each choice leaves K₂, the recursion's base, so every choice completes (AO1).

**Consequence for AK6's route.**

- **Recognition succeeds,** on any presentation:
  - structure recovery is presentation-independent (AO1);
  - the peel is forced at every level above C5;
  - the base is K₂ with k = i − 1 colours.
- **The certificate is valid:** it is AI8's lifting, whose line patterns are RUP for all i (AK1).

So the route refutes every M_i at i − 1 colours.

## Check (`experiments/claude_ap1_apex_unique.py`)

For M4–M10 and every peel level, the check records:

- the number of vertices with degree (|V| − 1)/2;
- the number passing the full peel test (`AO1.candidates`);
- the apex's degree, and the largest copy and shadow degrees.

Results are in `experiments/results/ap1-apex-unique/run.json`.

| graph | levels (vertices: deg-half count / full-test count / max copy deg / max shadow deg) | unique above C5 | bounds hold |
|---|---|---|---|
| M4 | 11: 1/1/4/3; 5: C5 | yes | yes |
| M6 | 47: 1/1/22/12; 23: 1/1/10/6; 11: 1/1/4/3 | yes | yes |
| M8 | 191: 1/1/94/48; …; 11: 1/1/4/3 | yes | yes |
| M10 | 767: 1/1/382/192; 383: 1/1/190/96; …; 11: 1/1/4/3 | yes | yes |

M5, M7 and M9 behave likewise. At every level the copies' maximum degree is exactly half − 1, as the proof predicts, and the shadows' is about half / 2.

## Conclusion

AP1 is **confirmed**. In every Mycielskian M_i with i ≥ 4, the apex is the unique vertex of degree (|V| − 1)/2, so AK6's peel can never take a wrong turn. With AO1 and AK1, the Mycielski route is proved complete and sound for all i. The exhaustive check up to M10 (767 vertices) agrees with the proof's bounds exactly.
