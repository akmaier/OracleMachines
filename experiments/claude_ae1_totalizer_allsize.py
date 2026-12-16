"""AE1: AD3's structural totalizer hole proof is valid for every m > k >= 1, with an exact line count.

Statement. Let E be V62.enc_totalizer over lits v_1..v_m with capacity k (registers r_N[t] = "at least t of N",
t = 1 .. min(|N|, k + 1), upward clauses, root unit (-r_root[k + 1])), and C = verify_certificate.tree_at_least(lits,
k + 1, top) (registers c_N[s], same balanced split xs[:len // 2] | xs[len // 2:], downward clauses
(-c_N[s] v c_A[i] v c_B[s - i]) for i + (s - i) = s with the convention that a missing child register is dropped,
root unit (c_root[k + 1])). The proof P walks the tree bottom-up and, for every inner node N = (A, B) and every
s = 1 .. |r_N| (= |c_N|), emits L(N, s, i) = (-c_N[s] v r_N[s] v a_i) for i = 1 .. min(s, |a|) and then
G(N, s) = (-c_N[s] v r_N[s]); finally the empty clause.
Proof (induction on the tree, then on i). For a leaf the registers coincide (c = r = the literal), so G holds
trivially. For N: assume G for A and B. L(N, s, 1): assume c_N[s], -r_N[s], -a_1; C's clause with i = 0 gives c_A[0]
(absent) or c_B[s], so c_B[s]; G(B, s) gives b_s; E's clause (-b_s v r_N[s]) gives r_N[s]: conflict -- if |b| < s the
i = 0 clause has no c_B[s] term and the clause (-c_N[s] v c_A[1] v c_B[s - 1]) applies instead, the same argument one
step later (the code's i ranges handle this). L(N, s, i + 1) from L(N, s, i): a_i holds by L(N, s, i); C's clause
(-c_N[s] v c_A[i + 1] v c_B[s - i]) with G(A, i + 1) (c_A[i + 1] -> a_(i + 1), false) and G(B, s - i) gives b_(s - i);
E's clause (-a_i v -b_(s - i) v r_N[s]) gives r_N[s]: conflict. G(N, s) from L(N, s, min(s, |a|)): a_s holds (or
|a| < s and the remaining count s - |a| <= |b| is covered by C's clause with i = |a|, giving b_(s - |a|) and E's clause
(-a_|a| v -b_(s - |a|) v r_N[s])); E's clause (-a_s v r_N[s]) gives r_N[s]. Every step is unit propagation, so each
line is RUP. At the root, G(root, k + 1) with c_root[k + 1] and -r_root[k + 1] gives the empty clause. Capacity: since
|r_N| = |c_N| = min(|N|, k + 1) for both constructions, every register the proof names exists. QED.
Line count: |P| = 1 + sum over inner nodes N of sum_{s = 1}^{min(|N|, k + 1)} (min(s, |a_N|) + 1) -- computed from the
split alone.
Check: for k = 1 .. 6, every m with k < m <= 300, and m in a stride-37 grid up to 2,000: the proof checked by RUP
against E + C (verify_certificate.check_rup) and its length compared with the formula.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae1_totalizer_allsize
Written by Opus (Claude Opus 5.5) for todo.md task AE1.
"""
import json
from multiprocessing import Pool
from pathlib import Path

import experiments.claude_ad3_totalizer_tree as AD3

OUT = Path('experiments/results/ae1-totalizer-allsize')


def formula(m, k):
    total = 1

    def walk(n):
        nonlocal total
        if n == 1:
            return
        a, b = n // 2, n - n // 2
        walk(a)
        walk(b)
        for s in range(1, min(n, k + 1) + 1):
            total += min(s, min(a, k + 1)) + 1
    walk(m)
    return total


def one(args):
    k, m = args
    lits = list(range(1, m + 1))
    local, tree = AD3.enc_tree(lits, k, m)
    top = max([abs(l) for c in local for l in c] + lits)
    lines, _ = AD3.proof(lits, tree, k, top)
    ok, why, cpu = AD3.check(lits, local, k, lines)
    return dict(k=k, m=m, ok=ok, lines=len(lines), formula=formula(m, k), cpu=cpu)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cfgs = [(k, m) for k in range(1, 7) for m in sorted(set(range(k + 1, 301)) | set(range(301, 2001, 37)))]
    with Pool(3) as pool:
        rows = pool.map(one, cfgs, chunksize=20)
    s = dict(cases=len(rows), valid=sum(r['ok'] for r in rows), formula_exact=sum(r['lines'] == r['formula'] for r in rows),
             failures=[r for r in rows if not r['ok'] or r['lines'] != r['formula']][:10],
             max_lines=max(r['lines'] for r in rows), max_check_cpu=max(r['cpu'] for r in rows),
             largest=[r for r in rows if r['m'] >= 1980])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
