# AL1 — Rosa's parity argument as a checked certificate: graceful C_n refuted for every n ≡ 1, 2 (mod 4) from 5 to 30, with an exact Θ(n³) size formula

Task (todo.md AL1): Rosa's parity argument for graceful cycles (AK12's open half) as a v13 extended-RUP certificate. For
every n ≡ 1, 2 (mod 4) the certificate should have a closed-form size polynomial in n, and be accepted for n = 5–30.

**Verdict: confirmed.**

- **v13 accepts all 14 certificates,** n = 5, 6, 9, 10, …, 29, 30, on AK12's encoding: 752 lines at n = 5, 48,898 at n = 30, with check CPU 0.05–11.4 s.
- **The size is exactly given by closed-form formulas** in n and m = ⌈n/2⌉. Definitions grow as Θ(n²) and lines as Θ(n³), matching all 14 generated certificates.

## The argument and the certificate

All code is in `experiments/claude_al1_graceful_parity.py`.

**Source and argument.** The source is AK12's encoding:

- x(v, a): vertex labels 0..n, with exactly-one per vertex and at-most-one per label;
- y(e, d): edge labels 1..n, with exactly-one per edge and per label;
- channel clauses (¬x(u,a) ∨ ¬x(v,b) ∨ y(e, |a−b|)).

Rosa's argument:

1. An edge's label parity is the XOR of its endpoints' label parities.
2. Summed around the cycle, these cancel.
3. That sum also counts the edges with odd labels, which is m = ⌈n/2⌉, since edge labels are a bijection onto 1..n. m is odd exactly when n ≡ 1, 2 (mod 4).

**Certificate parts.** Definitions are AND / OR only, so v13 checks them unchanged. Every line is checked by an internal RUP engine as it is generated, and the whole certificate by v13.

| Part | What it derives | Lines |
|---|---|---|
| **edge** | P(v) = OR of v's odd labels; Q(e) = an OR chain over e's odd labels. The four clauses of Q(e) ⊕ P(u) ⊕ P(v) = 0, each from helper lemmas per odd label d and per vertex label a (channel, AMO per edge, injectivity). | n·(m(n+5) + 4) |
| **cycle** | XOR accumulators S_k = Q(e₀) ⊕ … ⊕ Q(e_(k−1)), XOR built from three AND / OR definitions. Facts S_k ⊕ P(0) ⊕ P(k) = 0 by a case-split helper, and finally the unit ¬S_n. | 12(n − 2) + 7 |
| **rows** | Row XOR prefixes R(e, k) equal the OR chain, via AMO lemmas ¬O(e, j) ∨ ¬y(e, o_k). | n·(2 + m(m−1)/2 + 4(m−1)) |
| **columns** | Column XOR chains C(d, j) over the edges equal OR chains V(d, j), via AMO per label. ALO per label gives the unit C(d, n−1). | m·(4 + n(n−1)/2 + 4(n−1)) |
| **grid** | Double counting: U(j) = XOR over odd d of C(d, j−1), with invariant S_j ⊕ U(j) = 0. Each step is four XOR sums, each eliminating one or two variables. At j = n, U(n) is the XOR of the m units, so S_n = m mod 2. | 48(n−1)(m−1) − 14(m−1) + 6(n−1) + 2 |
| **close** | ¬S_n against S_n = 1, then the empty clause | 2 |

**The case-split helper** `derive(C, splits)` emits C if it is RUP. Otherwise it derives C ∨ s and C ∨ ¬s for the next hinted variable s, then emits C. Splits are used only where a sum eliminates more than one variable.

**Definitions:** D(n) = n + nm + 3n(m−1) + m(1 + 4(n−1)) + 3(n−1) + 3(n−1)(m−1).

## Results

Results are in `experiments/results/al1-graceful-parity/run.json`, with per-part counts. Load average was about 22.

| n | clauses | defs = D(n) | lines = formula | build | v13 check |
|---|---|---|---|---|---|
| 5 | 400 | 137 | 752 | 0.05 s | 0.05 s |
| 6 | 681 | 168 | 958 | 0.05 s | 0.05 s |
| 9 | 2,250 | 447 | 2,901 | 0.22 s | 0.25 s |
| 10 | 3,075 | 500 | 3,328 | 0.26 s | 0.32 s |
| 13 | 6,708 | 933 | 6,798 | 0.59 s | 0.66 s |
| 14 | 8,365 | 1,008 | 7,498 | 0.67 s | 0.76 s |
| 17 | 14,926 | 1,595 | 12,779 | 1.46 s | 1.62 s |
| 18 | 17,703 | 1,692 | 13,804 | 1.63 s | 1.88 s |
| 21 | 28,056 | 2,433 | 21,180 | 2.73 s | 3.44 s |
| 22 | 32,241 | 2,552 | 22,582 | 3.39 s | 4.19 s |
| 25 | 47,250 | 3,447 | 32,337 | 5.42 s | 6.26 s |
| 26 | 53,131 | 3,588 | 34,168 | 5.57 s | 6.43 s |
| 29 | 73,660 | 4,637 | 46,586 | 8.27 s | 9.79 s |
| 30 | 81,525 | 4,800 | 48,898 | 9.08 s | 11.43 s |

All 14 are accepted by v13. The line and definition counts equal the formulas exactly for all 14.

**Extrapolation:**

| n | lines | defs |
|---|---|---|
| 50 | 181,468 | 13,500 |
| 100 | 1,169,143 | 54,500 |

The dominant terms are nm(n+5) from the edge helpers and m·n²/2 from the column AMO lemmas, so the size is Θ(n³).

**For comparison:** the union misses every UNSAT member from n = 9 (AK12). Here n = 9 takes 0.47 s to build and check, and n = 14 about 1.4 s.

## Conclusion

AL1 is **confirmed**. Rosa's parity argument has a checked extended-RUP form on the plain graceful-cycle encoding, accepted by v13 for every n ≡ 1, 2 (mod 4) from 5 to 30. Its size is given exactly by polynomial formulas: Θ(n³) lines and Θ(n²) definitions.

That closes AK12's open half. It is also the certificate a parity route (AL10) would emit.
