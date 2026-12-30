"""P30-13: integer and combinatorial checks for the audit of the noon one-clause bounds.

Independent of the noon check modules (it recomputes from the stated formulas):
  * entropy step: for every distribution p of an integer mass a <= 30 over 2..4 children, 1 - max p <= H2(p)/2;
    exact worst light-child mass f(a) over trees with fan-in 2 (a <= 512) and fan-in 3 enumerated directly (a <= 96),
    allowing children to carry less than the parent; check 2 f(a) <= a log2 a, i.e. 4^f(a) <= a^a;
  * the trunk bound R(q) of Section 2: D R(floor(5 q_i/4)) <= T_(i+1) = D B(q_i), for i = 0 .. k-1;
  * local upper count q_i + f + 1 <= floor(5 q_i/4) for f = 1, 2; packed strict count (L = 2)
    ceil(u_i/(m-3)) + 2 <= floor(5 q_i/4);
  * strict singleton leaves: 2 S(3(u_i+1)+1) <= T_(i+1) for the stated S(q) = 6q+m+2 and for the corrected
    S'(q) = 6q+m+5, which allows a retained terminal whose fresh positions come only from the extra clause;
  * strict upper arities: arms at n+1, n+2, n+3, chain n+2j+4, n+2j+3 (j = 1..u) are distinct and above n+3;
  * localization: largest p with D R(p) <= n-m-1, T_k < n-m-1, and 2^(n-w-1) > L at w = n-m-1.

Writes experiments/results/p30-13-noon/noon.json.
"""
import itertools
import json
import math
import sys
from pathlib import Path

from experiments.claude_p30_09_paths import B, scaling

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-13-noon'


def cdiv(a, b):
    return -(-a // b)


def R(q, D, m):
    A = (D - 1) * m
    return (2 * q + 1) * D * m + A + (A + 3) * (2 * q + cdiv(q * q.bit_length(), 2))


def S(q, m):
    return 6 * q + m + 2


def S_corr(q, m):
    return 6 * q + m + 5


def entropy_step():
    worst, cases = 1.0, 0
    for a in range(2, 31):
        for k in range(2, 5):
            for parts in itertools.combinations_with_replacement(range(1, a), k):
                if sum(parts) != a:
                    continue
                p = [x / a for x in parts]
                H = -sum(x * math.log2(x) for x in p)
                slack = H / 2 - (1 - max(p))
                worst = min(worst, slack)
                cases += 1
    return dict(cases=cases, min_slack=round(worst, 12), ok=worst > -1e-12)


def light_mass():
    N2 = 512
    f = [0, 0]
    for a in range(2, N2 + 1):
        f.append(max(f[a - 1], max(f[b] + f[c] + b for b in range(1, a // 2 + 1) for c in range(b, a - b + 1))))
    ok2 = all(4 ** f[a] <= a ** a for a in range(1, N2 + 1))
    eq2 = [a for a in range(2, 65) if 4 ** f[a] == a ** a]
    N3 = 96
    g = [0, 0]
    for a in range(2, N3 + 1):
        best = g[a - 1]
        for b in range(1, a // 2 + 1):
            for c in range(b, a - b + 1):
                best = max(best, g[b] + g[c] + b)
                for d in range(c, a - b - c + 1):
                    best = max(best, g[b] + g[c] + g[d] + b + c)
        g.append(best)
    ok3 = all(4 ** g[a] <= a ** a for a in range(1, N3 + 1))
    return dict(f2_512=f[N2], ok2=ok2, equality2=eq2, g3_96=g[N3], ok3=ok3, same_as_binary=g == f[:N3 + 1])


def sizes(L, D, r, n):
    sc = scaling(L, D, r, n)
    m, q, k = sc['m'], sc['q'], 2 ** r
    T = [None] + [D * B(q[i - 1], D, m) for i in range(1, k + 1)]
    u = [None] + [T[i] + r + L for i in range(1, k + 1)]
    out = dict(scaling_checks=all(sc['checks'].values()), q_consistent=all(q[i] == cdiv(u[i], m - 1)
                                                                          for i in range(1, k + 1)))
    out['trunk'] = all(D * R(5 * q[i] // 4, D, m) <= T[i + 1] for i in range(k))
    out['trunk_ratio_max'] = round(max(R(5 * q[i] // 4, D, m) / B(q[i], D, m) for i in range(k)), 4)
    out['local_upper'] = all(q[i] + f + 1 <= 5 * q[i] // 4 for i in range(1, k + 1) for f in (1, 2))
    out['packed_upper'] = all(cdiv(u[i], m - 3) + 2 <= 5 * q[i] // 4 for i in range(1, k + 1))
    out['strict_stated'] = all(2 * S(3 * (u[i] + 1) + 1, m) <= T[i + 1] for i in range(1, k))
    out['strict_corrected'] = all(2 * S_corr(3 * (u[i] + 1) + 1, m) <= T[i + 1] for i in range(1, k))
    out['strict_margin_bits'] = min((T[i + 1] // (2 * S_corr(3 * (u[i] + 1) + 1, m))).bit_length()
                                    for i in range(1, k))
    lo, hi = 0, cdiv(n, m - 2) + 2
    while lo + 1 < hi:
        p = (lo + hi) // 2
        if D * R(p, D, m) <= n - m - 1:
            lo = p
        else:
            hi = p
    out['localization'] = dict(max_p_bits=lo.bit_length(), Tk_below=T[k] < n - m - 1,
                               conflicts_exceed_L=2 ** m > L, min_q=lo + 1 if n == 2 ** 180 else None)
    return out


def strict_arities(umax=50):
    ok = True
    for u in range(1, umax + 1):
        chain = [a for j in range(1, u + 1) for a in (2 * j + 4, 2 * j + 3)]
        ok &= len(set(chain)) == len(chain) and min(chain) > 3
    return ok


def main():
    ent = entropy_step()
    lm = light_mass()
    cfg = [(1, 2, 2, 2 ** 180), (1, 2, 2, 2 ** 240), (2, 2, 2, 2 ** 180), (2, 3, 2, 2 ** 240)]
    sz = {f'L{L}_D{D}_r{r}_n2^{n.bit_length() - 1}': sizes(L, D, r, n) for L, D, r, n in cfg}
    sa = strict_arities()
    noon_min_q = 6069265234061999193501598120998765088529309278711
    ok = ent['ok'] and lm['ok2'] and lm['ok3'] and sa
    for v in sz.values():
        ok &= all(v[x] for x in ('scaling_checks', 'q_consistent', 'trunk', 'local_upper', 'packed_upper',
                                 'strict_stated', 'strict_corrected'))
        ok &= v['localization']['Tk_below'] and v['localization']['conflicts_exceed_L']
    ok &= sz['L1_D2_r2_n2^180']['localization']['min_q'] == noon_min_q
    data = dict(entropy_step=ent, light_mass=lm, sizes=sz, strict_arities_distinct=sa)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'noon.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
