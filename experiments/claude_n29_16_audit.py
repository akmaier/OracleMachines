"""N29-16: checks for the audit of sections 3-4 of the December 29 afternoon proof (common-original construction).

  * window recurrence: a_1 = m+1, h_j = D(a_j - 1), a_(j+1) = h_j + q + 2 gives h_(q+1) = H(q) =
    D^(q+1) m + (q+1) D (D^q - 1)/(D - 1), for D = 2..5, m in {8, 40, 104}, q <= 30; the forced-count ranges
    [a_l + 1, h_l + q + 1] are pairwise disjoint;
  * sizes: q_i = ceil((H(q_(i-1)) + r + L)/(m-1)) strictly increasing and independent of n once m is large; for
    (L, D, r) = (1, 2, 1) the least n = 2^e meeting 2 u_k <= n, m >= max(L, r+2, 3), q_k < n, and the filler count;
    for r = 2 the bit length of u_k;
  * lower-bound conflict count on miniatures (all selector signs): n = 9, x = 1, t = 9, one selector P = {8}; for
    each model i, each suffix length u_i in 3..5 and each set W of internal units with x not in W and
    w <= u_i - r - 1, the total inputs on X \\ W (W at model values, x free) falsifying some full record number at
    least 1 + |S_i \\ (P u W)| (W may contain the selector, i.e. hidden selectors).

Writes experiments/results/n29-16-audit/audit.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-16-audit'


def cdiv(a, b):
    return -(-a // b)


def H_rec(q, D, m):
    a, h, ranges = m + 1, None, []
    for _ in range(q + 1):
        h = D * (a - 1)
        ranges.append((a + 1, h + q + 1))
        a = h + q + 2
    return h, ranges


def H(q, D, m):
    return D ** (q + 1) * m + (q + 1) * D * (D ** q - 1) // (D - 1)


def windows():
    ok = True
    for D in range(2, 6):
        for m in (8, 40, 104):
            for q in range(31):
                h, ranges = H_rec(q, D, m)
                ok &= h == H(q, D, m)
                ok &= all(ranges[j][1] < ranges[j + 1][0] for j in range(len(ranges) - 1))
    return ok


def chain(L, D, r, m, upto=None):
    k = 2 ** r
    q, u = [0], []
    for i in range(1, k + 1):
        if upto is not None and i > upto:
            break
        u.append(H(q[-1], D, m) + r + L)
        q.append(cdiv(u[-1], m - 1))
    return q, u


def sizes():
    out = {}
    for e in range(8, 64):
        n = 2 ** e
        m = 8 * (n - 1).bit_length()
        q, u = chain(1, 2, 1, m)
        if 2 * u[-1] <= n and m >= 3 and q[-1] < n and 2 ** (u[0] - 1) - 1 - (u[0] - 1) >= 8 * n * n:
            out['r1'] = dict(n_bits=e + 1, m=m, q=q, u=u, increasing=all(a < b for a, b in zip(q, q[1:])))
            break
    m = 8 * 2 ** 20
    q, u = chain(1, 2, 2, m, upto=3)
    out['r2_first'] = dict(m=m, q=q[:4], u=u[:3])
    out['r2_uk_bits'] = (H(q[3], 2, m) + 3).bit_length()
    stable = [chain(1, 2, 2, mm, upto=2)[0] for mm in (8 * 2 ** 12, 8 * 2 ** 20, 8 * 2 ** 30)]
    out['r2_q_independent_of_n'] = stable[0] == stable[1] == stable[2]
    return out


def conflicts(n, sel, model, u, W):
    """Full records of both groups; count total inputs on X\\W (W fixed at model values) falsifying one."""
    P = {n - 1}
    X = list(range(1, n + 1))
    full = []
    for g in (0, 1):
        S = set(range(n - u[g] + 1, n + 1))
        base = {1: 1}
        for p in P:
            base[p] = -1 if g == 1 else 1      # literal false under selector value g (value 1 -> literal -p)
        for z in X:
            base.setdefault(z, -1)
        full.append(base)
        for z in S - P:
            v = dict(base)
            v[z] = 1
            full.append(v)
    val = {z: 1 for z in X}
    for p in P:
        val[p] = model
    free = [z for z in X if z not in W]
    cnt = 0
    for bits in itertools.product((0, 1), repeat=len(free)):
        a = dict(val)
        for z, b in zip(free, bits):
            a[z] = b
        if any(all((a[z] == 1) != (s > 0) for z, s in c.items()) for c in full):
            cnt += 1
    return cnt


def miniature():
    n, r = 9, 1
    ok, cases = True, 0
    for model in (0, 1):
        for ui in range(3, 6):
            u = [ui, ui] if model == 0 else [ui, ui]
            S = set(range(n - ui + 1, n + 1))
            for w in range(0, ui - r):
                for W in itertools.combinations(range(2, n + 1), w):
                    W = set(W)
                    need = 1 + len(S - {n - 1} - W)
                    c = conflicts(n, None, model, u, W)
                    ok &= c >= need
                    cases += 1
    return dict(cases=cases, ok=ok)


def main():
    win = windows()
    sz = sizes()
    mi = miniature()
    ok = win and mi['ok'] and sz['r1']['increasing'] and sz['r2_q_independent_of_n']
    data = dict(windows_ok=win, sizes=sz, miniature=mi)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
