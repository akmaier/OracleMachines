# AF1: AE2's commander hole proof (v12 'group' counter) is valid for every m > k ≥ 1, and its line count is affine in the number of groups, i.e. linear in m for fixed k. Proof by relativised group lemmas plus AE1's node induction; checked on 825 (k, m) cases (k = 1–6, every m ≤ 120, a stride-23 grid to m = 581). All are valid and the line counts are exactly affine, at 2.7–20.1 lines per literal

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF1.

## Proof

Let g = k + 2 and let the groups G_0 … G_last be consecutive chunks of the hole's literals: all of size g except possibly the last. This is how commander and v12's group counter both cut them.

**(1) Group lemmas** Q(h, s) = (¬q[h][s] ∨ c_h[s]) for s ≤ min(|G_h|, k + 1).
* **Implied by the group's own clauses.** If q[h][s] holds, the counter's clauses (¬q ∨ ⋁T) for every (|G_h| − s + 1)-subset T force at least s literals of G_h true. Commander's clause for any s of them forces c_h[s].
* **So it can be refuted.** The group clauses with the units q[h][s] and ¬c_h[s] have a refutation, and V89 finds one.
* **Relativisation.** Each learned line l, which is RUP from F ∧ ¬Q, is emitted as l ∨ Q, which is RUP from F plus the earlier lines. Q itself follows from the last of them, the empty clause widened.

**(2) Running sums.**
* **h = 0:** (¬p[0][s] ∨ R_0[s]) is RUP from Q(0, s) and commander's (¬c_0[s] ∨ R_0[s]).
* **h ≥ 1:** commander's update clauses (¬R_{h−1}[a] ∨ ¬c_h[b] ∨ R_h[a + b]), (¬R_{h−1}[s] ∨ R_h[s]) and (¬c_h[s] ∨ R_h[s]), together with the counter's (¬p[h][s] ∨ p[h − 1][i] ∨ q[h][j]), are exactly AE1's node pattern. A is the prefix, with lemma G(h − 1, ·); B is the group, with lemma Q(h, ·). So AE1's argument makes each L(h, s, i) = (¬p[h][s] ∨ R_h[s] ∨ R_{h−1}[i]) and G(h, s) = (¬p[h][s] ∨ R_h[s]) RUP.

**(3) Close.** The counter's unit p[last][k + 1], G(last, k + 1) and commander's ¬R_last[k + 1] give the empty clause. Every register exists, since both constructions cap at min(size, k + 1). ∎

**Line count.**

  |P| = Σ_h Σ_s (gadget(|G_h|, s) + 1) + |p[0]| + Σ_{h ≥ 1} Σ_s (min(s, |p[h − 1]|) + 1) + 1.

V89 is deterministic, and a gadget depends only on (|G_h|, s). For fixed k and fixed last-group size, every full group therefore contributes the same number of lines, so |P| is affine in the number of groups and linear in m.

## Check (`experiments/claude_af1_commander_allsize.py`)

| | value |
|---|---|
| cases | 825: k = 1 … 6; every m with k < m ≤ 120; m = 121, 144, … , 581 (stride 23) |
| valid (RUP against local + v12.group_at_least) | **825 / 825** |
| gadget lines exactly affine in the number of groups (per k and last-group size) | **yes** |
| largest proof | 11,688 lines |
| max check CPU | 1.26 s (load ≈ 9) |
| lines per literal at the largest m | k = 1: 2.7, 2: 4.0, 3: 5.8, 4: 8.5, 5: 12.8, 6: 20.1 |

**Results files:** `run.json` `0bae92fc…`, `run.jsonl` `d2300d66…`.

## Consequence

With AE1 (totalizer) and AE2 / AF1 (commander), two of the wphp encodings that had no explicit family proof now have verifier-aligned, linear-size hole certificates at every size. Bubble (AD11 / AE8) remains open at k ≥ 3.

## Files

* Proof check: `experiments/claude_af1_commander_allsize.py` (uses AE2's construction and verifier v12)
* Results: `experiments/results/af1-commander-allsize/run.json`, `run.jsonl`
