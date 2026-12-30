"""P30-09: audit of the morning path bound (Sections 1-3 of the 08:00 review).

Independent checks, written from the review's text (its paths.py is not imported):
  * the offset identity n + h - f = n - s - w - delta + z on toy instances, brute force: core positions 1..n0 with
    positive units, every core nonunit containing +1, a pinned compatible context on fresh positions with repeated
    occurrences; for every node (set of records) and every legal local exposure (shared <= exposure <= support):
    unforced support positions are all exposed, the forced core positions are exactly the internal units plus at
    most x (delta in {0, 1}, both values occurring), s + h <= t whenever h > 0, and the identity holds;
  * monotonicity used by the potential: along record-set inclusions s never increases upward, a forced position
    stays forced, and z increases by at most the number of fresh positions newly entering the support;
  * the path-top sum: for random trees with occurrence counts t, choosing at each node the child of largest t, every
    occurrence lies in at most 1 + floor(log2 I) path tops, and the sum of top values is at most I (1 + floor(log2 I));
  * the scaling of Section 1 at several (L, D, r, n), including sizes that are not powers of two:
    q_0 >= 1, t < q_i <= K l t, q_k <= n / (32 l), u_k <= n / 4, n - u_k > m >= max(L, r + 2), 2^(m-1) >= 4 L n,
    B(t) <= 2 D m l t on all q_i, both occupancy inequalities with a = q_(k-1);
  * the review's numbers for L = 1, D = 2, r = 2, n = 2^180: the old T_2 recomputed from the midnight recursion, the
    largest I with D B(I) <= old T_2, and the largest p with 2 p 3^p <= q_1 for the new suffixes.

Writes experiments/results/p30-09-paths/paths.json.
"""
import itertools
import json
import random
import sys
from pathlib import Path

from experiments.claude_p30_01_windows import quantifiers, up

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-09-paths'

N0 = 4
CORE_NON = [(1, -2, -3), (1, -2, -3, -4), (1, 4, -2), (1, -3, 4)]
FRESH = [5, 6]
CTX = [(-1, 5), (5, -6), (1, -5, 6), (-5, 6), (1, 6)]
RECORDS = [(v,) for v in range(1, N0 + 1)] + CORE_NON + [(f,) for f in FRESH] + CTX


def occurrences(recs):
    return sum(1 for c in recs for l in c if abs(l) in FRESH)


def offset_checks():
    tested, deltas, bad = 0, set(), None
    allr = RECORDS
    for size in range(1, len(allr) + 1):
        for node in itertools.combinations(allr, size):
            rest = [c for c in allr if c not in node]
            supp = {abs(l) for c in node for l in c}
            shared = supp & {abs(l) for c in rest for l in c}
            val = up(list(node))
            forced = set(val)
            units_in = {c[0] for c in node if len(c) == 1 and c[0] <= N0}
            w = len(units_in)
            core_forced = {v for v in forced if v <= N0}
            extra = core_forced - units_in
            if not extra <= {1}:
                return False, tested, deltas, dict(node=node, extra=sorted(extra))
            delta = len(extra)
            s = N0 - len(supp & set(range(1, N0 + 1)))
            z = len([f for f in FRESH if f in supp and f not in forced])
            t = occurrences(node)
            free = sorted(supp - shared)
            for k in range(len(free) + 1):
                for more in itertools.combinations(free, k):
                    ex = shared | set(more)
                    if not all(v in ex for v in supp if v not in forced):
                        continue          # a hidden unforced position: illegal, its unit would be outside
                    tested += 1
                    h = len(ex) - N0
                    f = len([v for v in ex if v in forced])
                    ok = (N0 + h - f == N0 - s - w - delta + z) and (h <= 0 or s + h <= t)
                    if not ok:
                        return False, tested, deltas, dict(node=node, exposure=sorted(ex))
                    if h > 0:
                        deltas.add(delta)
            # the skipped case must never be legal: an unforced support position is never free to hide
            if any(v in free for v in supp if v not in forced):
                return False, tested, deltas, dict(node=node, hidden_unforced=True)
    return True, tested, deltas, bad


def monotone_checks():
    n_pairs = 0
    allr = RECORDS
    nodes = [frozenset(c) for k in range(1, len(allr) + 1) for c in itertools.combinations(allr, k)]
    rng = random.Random(30009)
    for _ in range(20000):
        P = rng.choice(nodes)
        C = frozenset(x for x in P if rng.random() < .6)
        if not C:
            continue
        n_pairs += 1
        sP = {abs(l) for c in P for l in c}
        sC = {abs(l) for c in C for l in c}
        fP, fC = set(up(list(P))), set(up(list(C)))
        s_up = N0 - len(sP & set(range(1, N0 + 1))) <= N0 - len(sC & set(range(1, N0 + 1)))
        stays = fC <= fP
        zP = len([f for f in FRESH if f in sP and f not in fP])
        zC = len([f for f in FRESH if f in sC and f not in fC])
        entering = len([f for f in FRESH if f in sP and f not in sC])
        if not (s_up and stays and zP - zC <= entering):
            return False, n_pairs
    return True, n_pairs


def path_tops():
    rng = random.Random(9)
    worst = 0
    for trial in range(3000):
        # random tree: leaves carry occurrence counts, internal t = sum of children
        leaves = [rng.choice([0, 0, 1, 1, 2, 3]) for _ in range(rng.randint(2, 40))]
        nodes = [dict(t=x, kids=[]) for x in leaves]
        while len(nodes) > 1:
            k = min(len(nodes), rng.randint(2, 4))
            rng.shuffle(nodes)
            kids, nodes = nodes[:k], nodes[k:]
            nodes.append(dict(t=sum(c['t'] for c in kids), kids=kids))
        root = nodes[0]
        I = root['t']
        if I == 0:
            continue
        cap = 1 + (I.bit_length() - 1)
        tops = []

        def walk(v, top):
            if top:
                tops.append(v['t'])
            if v['kids']:
                heavy = max(range(len(v['kids'])), key=lambda i: v['kids'][i]['t'])
                for i, c in enumerate(v['kids']):
                    walk(c, i != heavy)
        walk(root, True)
        if sum(tops) > I * cap:
            return False, trial, worst
        worst = max(worst, sum(tops) / (I * cap))
    return True, 3000, round(worst, 4)


def B(t, D, m):
    if t == 0:
        return m
    return (2 * t - 1) * D * m + ((D - 1) * m + 3) * t * t.bit_length()


def scaling(L, D, r, n):
    k, l = 2 ** r, (n - 1).bit_length()
    m, K = 8 * l, 4 * D * D
    q = [n // (32 * K ** k * l ** (k + 1))]
    us = []
    for i in range(1, k + 1):
        T = D * B(q[-1], D, m)
        us.append(T + r + L)
        q.append(-(-us[-1] // (m - 1)))
    a = q[k - 1]
    checks = dict(
        q0_positive=q[0] >= 1,
        growth=all(q[i - 1] < q[i] <= K * l * q[i - 1] for i in range(1, k + 1)),
        qk_small=32 * l * q[k] <= n,
        uk_quarter=4 * us[-1] <= n,
        gap=n - us[-1] > m >= max(L, r + 2),
        chain_room=(m - 1) >= (4 * L * n).bit_length(),
        B_linear=all(B(t, D, m) <= 2 * D * m * l * t for t in q if 1 <= t < n),
        occupancy=4 * L * n - 1 > (L - 1) * (2 * n - 1 - m + a)
        and 8 * L * L * n * n > (L - 1) * ((n - 1 - m) * 4 * L * n + n + a),
    )
    return dict(L=L, D=D, r=r, n_bits=n.bit_length(), m=m, q=q, checks=checks)


def review_numbers():
    n = 2 ** 180
    old = quantifiers(1, 2, 2, 180, 9)
    T2_old = old['suffixes'][1] - 2 - 1
    D, m = 2, old['m']
    lo, hi = 0, 1 << 40
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if D * B(mid, D, m) <= T2_old:
            lo = mid
        else:
            hi = mid - 1
    new = scaling(1, 2, 2, n)
    q1 = new['q'][1]
    p = 0
    while 2 * (p + 1) * 3 ** (p + 1) <= q1:
        p += 1
    return dict(T2_old=T2_old, largest_I=lo, old_unit_tests=old['unit_tests'], new_q=new['q'], positions_excluded=p)


def main():
    ok = True
    o_ok, o_n, deltas, o_bad = offset_checks()
    ok &= o_ok and deltas == {0, 1}
    m_ok, m_n = monotone_checks()
    ok &= m_ok
    p_ok, p_n, p_worst = path_tops()
    ok &= p_ok
    grid = [scaling(L, D, r, n) for L, D, r, n in
            [(1, 2, 2, 2 ** 180), (1, 2, 2, 3 ** 120), (3, 2, 2, 2 ** 200), (2, 3, 2, 5 ** 100), (1, 2, 3, 2 ** 1024),
             (2, 4, 1, 10 ** 40), (1, 2, 1, 2 ** 80 + 12345)]]
    ok &= all(all(g['checks'].values()) for g in grid)
    rv = review_numbers()
    ok &= rv['T2_old'] == 205136785160496 and rv['largest_I'] == 2031338850 and rv['positions_excluded'] == 77
    ok &= rv['old_unit_tests'][0] == 2158362
    data = dict(offset=dict(ok=o_ok, exposures=o_n, deltas=sorted(deltas), failure=o_bad),
                monotone=dict(ok=m_ok, pairs=m_n), path_tops=dict(ok=p_ok, trees=p_n, worst_ratio=p_worst),
                scaling=grid, review_numbers=rv)
    print(json.dumps(dict(offset=[o_ok, o_n, sorted(deltas)], monotone=[m_ok, m_n], tops=[p_ok, p_worst],
                          scaling=[[k for k, v in g['checks'].items() if not v] for g in grid],
                          review={k: v for k, v in rv.items() if k not in ('old_unit_tests', 'new_q')})), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'paths.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
