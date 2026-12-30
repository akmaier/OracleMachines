"""P30-14: checks for the long-clause range C = (x, -v_1, ..., -v_f) of the noon proof, Section 5.

  * the range at (L, D, r) = (1, 2, 2), n = 2^180 and 2^240: smallest q with D R(q) > n-m-1, P = ceil(n/(m-2))+2,
    the isolated-unit limit a_(k-1) = ceil(u_(k-1)/(m-2))+1, and the number of one-marker blocks of at most m-1
    core units needed to bind n-m-1 core units, compared with both ends of the range;
  * miniature tables (K28-01 classes): C with all its fresh units forces x; C with g of its fresh units outside
    (exposing x and those g positions, the consumed ones hidden) has the single-clause class of width g+1;
    a node holding fresh units of C but not C exposes them forced (the fully forced class); with x hidden and
    forced, the core clauses are satisfied and the table has no conflicting total input.

Writes experiments/results/p30-14-long/long.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab, canon
from experiments.claude_p30_09_paths import B, scaling
from experiments.claude_p30_13_noon import R, cdiv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-14-long'


def cls(clauses, xs):
    xs = sorted(xs)
    return (len(xs), canon(tab(clauses, xs), xs)) if xs else (0, tuple(tab(clauses, xs)))


def range_numbers(L, D, r, n):
    sc = scaling(L, D, r, n)
    m, q, k = sc['m'], sc['q'], 2 ** r
    T = [None] + [D * B(q[i - 1], D, m) for i in range(1, k + 1)]
    u = [None] + [T[i] + r + L for i in range(1, k + 1)]
    lo, hi = 0, cdiv(n, m - 2) + 2
    while lo + 1 < hi:
        p = (lo + hi) // 2
        if D * R(p, D, m) <= n - m - 1:
            lo = p
        else:
            hi = p
    P = cdiv(n, m - 2) + 2
    a = cdiv(u[k - 1], m - 2) + 1
    blocks = cdiv(n - m - 1, m - 1)
    return dict(n_bits=n.bit_length(), m=m, min_q=lo + 1, P=P, a_k_minus_1=a, blocks_for_n_minus_m=blocks,
                P_over_min_q=P // (lo + 1), blocks_over_min_q=blocks // (lo + 1), blocks_below_P=blocks < P,
                range_nonempty=lo + 1 < P, isolated_below_q=a < lo + 1)


def miniatures():
    out = {}
    for f in (2, 3, 4):
        vs = list(range(5, 5 + f))
        C = tuple([1] + [-v for v in vs])
        units = [(v,) for v in vs]
        out[f'f{f}_all_units_force_x'] = cls([C] + units, {1}) == cls([(1,)], {1})
        for g in range(1, f):
            inside, outside = units[:f - g], vs[f - g:]
            single = cls([tuple([1] + [-v for v in outside])], {1} | set(outside))
            out[f'f{f}_g{g}_arm_single'] = cls([C] + inside, {1} | set(outside)) == single
        out[f'f{f}_units_without_C_forced'] = cls(units, set(vs)) == cls([(v,) for v in range(2, 2 + f)],
                                                                         set(range(2, 2 + f)))
    # hidden forced x: core clauses (x, -2, -3), (x, 2, -3) with the unit on x inside, exposing 2, 3
    t = tab([(1,), (1, -2, -3), (1, 2, -3)], [2, 3])
    out['hidden_x_no_conflict'] = cls([(1,), (1, -2, -3), (1, 2, -3)], {2, 3}) == cls([], {2, 3})
    out['hidden_x_table'] = str(t)
    return out


def main():
    rn = [range_numbers(1, 2, 2, 2 ** 180), range_numbers(1, 2, 2, 2 ** 240)]
    mi = miniatures()
    ok = all(v for k, v in mi.items() if k != 'hidden_x_table')
    ok &= all(x['blocks_below_P'] and x['range_nonempty'] and x['isolated_below_q'] for x in rn)
    ok &= rn[0]['min_q'] == 6069265234061999193501598120998765088529309278711
    data = dict(range=rn, miniatures=mi)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'long.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
