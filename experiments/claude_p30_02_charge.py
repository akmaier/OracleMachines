"""P30-02: audit of the midnight isolated-unit charge bound R(q) on retained subtrees.

The midnight claim: if T_i >= D R(q) then b = 2 on M_i + U_q, with
    R(q) = 2qDm + (q + (D-1)m) q (1 + floor(log2 q)).
Checked here:
  * the divisor sum: sum_{h<=q} floor(q/h) <= q (1 + floor(log2 q)) for q = 1..4096;
  * a sharper bound with the same proof, using f >= w + h at arity n + h (every exposed isolated position is forced
    and at most e - h core positions are hidden when e isolated positions are exposed):
        R'(q) = (2q - 1) D m + sum_{h=1}^{q} floor(q/h) (q - h + 1 + (D-1)m)  <=  R(q)   for q = 1..512, D = 2..6,
    m = 1..64;
  * an exhaustive control of the counting on an abstract model of retained nodes. A retained node has weight w > m,
    s >= 1 isolated units inside, an arity n + h with 1 <= h <= s, and the force count f_h of its arity class with
    f_h - 1 - s <= w <= f_h - h. It is terminal (w <= Dm), unary (one retained child of weight in [w - (D-1)m, w)
    with no more units), or branching (2..D retained children with disjoint units, w - sum <= (D - children) m).
    Over every assignment h -> f_h the largest weight of a retained node with at most q units is at most R'(q), for
    (D, m, q) in a small grid;
  * the growth of the unit-test sizes q_i at the five published parameter sets: q_{i+1} <= 4 (D + 1) q_i^2 once
    q_i >= m, and q_k < n; the ratios log q_i / (c 2^(i-1) log n) are recorded (not checked).

Writes experiments/results/p30-02-charge/charge.json.
"""
import itertools
import json
import math
import sys
from pathlib import Path

from experiments.claude_p30_01_windows import CASES, quantifiers

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-02-charge'
GRID = [(2, 1, 1), (2, 1, 2), (2, 1, 3), (2, 2, 1), (2, 2, 2), (2, 3, 2), (3, 1, 2), (3, 2, 2)]


def R(q, D, m):
    return 2 * q * D * m + (q + (D - 1) * m) * q * q.bit_length()


def R_sharp(q, D, m):
    return (2 * q - 1) * D * m + sum((q // h) * (q - h + 1 + (D - 1) * m) for h in range(1, q + 1))


def divisor_sums():
    return all(sum(q // h for h in range(1, q + 1)) <= q * q.bit_length() for q in range(1, 4097))


def sharper():
    return all(R_sharp(q, D, m) <= R(q, D, m) for q in range(1, 513) for D in range(2, 7) for m in range(1, 65))


def abstract_max(D, m, q, f):
    """Largest weight of a retained node with at most q units, given the force count f[h] of each arity n + h."""
    W = R(q, D, m) + D * m + 2
    feas = {}          # (w, s) -> True, s = exact number of units

    def admissible(w, s):
        return any(f[h] - 1 - s <= w <= f[h] - h for h in range(1, s + 1))

    for w in range(m + 1, W + 1):
        for s in range(1, q + 1):
            if not admissible(w, s):
                continue
            ok = w <= D * m
            if not ok:
                ok = any(feas.get((w2, s2)) for w2 in range(max(m + 1, w - (D - 1) * m), w) for s2 in range(1, s + 1))
            if not ok:
                for c in range(2, D + 1):
                    for split in itertools.product(range(1, s + 1), repeat=c):
                        if sum(split) > s:
                            continue
                        lists = [[w2 for w2 in range(m + 1, w) if feas.get((w2, s2))] for s2 in split]
                        if any(not x for x in lists):
                            continue
                        lo = w - (D - c) * m
                        sums = {0}
                        for x in lists:
                            sums = {a + b for a in sums for b in x if a + b <= w}
                        if any(lo <= t <= w for t in sums):
                            ok = True
                            break
                    if ok:
                        break
            if ok:
                feas[(w, s)] = True
    return max([w for (w, s) in feas] + [m])


def abstract_control():
    rows = []
    for D, m, q in GRID:
        top = R(q, D, m) + D * m + q + 3
        best = m
        for f in itertools.product(range(m + 2, top + 1), repeat=q):
            fh = dict(zip(range(1, q + 1), f))
            best = max(best, abstract_max(D, m, q, fh))
        rows.append(dict(D=D, m=m, q=q, max_weight=best, R_sharp=R_sharp(q, D, m), R=R(q, D, m),
                         ok=best <= R_sharp(q, D, m)))
    return rows


def growth():
    out = []
    for case in CASES:
        Q = quantifiers(*case)
        L, D, r, e, den = case
        n, m = D ** e, Q['m']
        qs = Q['unit_tests']
        ratios = [round(math.log(x) / math.log(n) / (2 ** i / den), 4) for i, x in enumerate(qs)]
        square = all(y <= 4 * (D + 1) * x * x for x, y in zip(qs, qs[1:]) if x >= m)
        out.append(dict(L=L, D=D, r=r, exponent=e, denominator=den, log_ratio_to_c_2i=ratios, squaring_ok=square,
                        last_below_n=qs[-1] < n))
    return out


def main():
    ok = True
    ds, sh = divisor_sums(), sharper()
    ok &= ds and sh
    ab = abstract_control()
    ok &= all(x['ok'] for x in ab)
    gr = growth()
    ok &= all(x['squaring_ok'] and x['last_below_n'] for x in gr)
    data = dict(divisor_sums_to_4096=ds, sharper_below_R=sh, abstract=ab, growth=gr,
                sharp_examples={str(q): [R_sharp(q, 2, 480), R(q, 2, 480)] for q in (1, 2, 8, 64, 1024)})
    print(json.dumps(dict(divisor=ds, sharper=sh, abstract=[(x['D'], x['m'], x['q'], x['max_weight'], x['R_sharp'], x['R'])
                                                             for x in ab], growth=[x['log_ratio_to_c_2i'] for x in gr])), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'charge.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
