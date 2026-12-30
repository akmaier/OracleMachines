"""P30-01: audit of the midnight lower bound on context size (Section 2 through the first window contradiction).

Independent integer recomputation, written from the review's text (the review's own bounds.py is not imported):
  * window recursion a_1 = m + 1, h_j = D (a_j - 1), a_{j+1} = h_j + 2p + 2 against the closed form
    H = D^(p+1) m + (2p+1) D (D^p - 1) / (D - 1), and disjointness of the force-count intervals
    [a_j + 1 - p, h_j + 1 + p] for D = 2..6, p = 0..14, m = 2..64;
  * the quantifiers at the five published parameter choices (n = D^e, c = 1/denominator): m = 8 ceil(log2 n),
    p = floor(c log_D n), suffix sizes u_1 = H + r + L, q_i = ceil(u_i / (m - 1)), u_{i+1} = D R(q_i) + r + L with
    R(q) = 2qDm + (q + (D-1)m) q (1 + floor(log2 q)); then c < 2^(1-k), L <= m, q_1 > p, every T_i = u_i - r - L >= H,
    u_k <= n/2, n - u_k > m (case 2 arity above m), 2^(n - u_k) > L, q_k < n, both occupancy inequalities with a = max(3^(p+1), q_k + 1) exceptional context records,
    the full-record budget sum (1 + u_i - r) <= B and enough fillers 2^(u_1 - r) - 1 - (u_1 - r) >= B - budget;
    the recomputed m, p, suffix sizes and unit-test sizes are compared with the tracked bounds.json;
  * the fresh-position example of the review: (1), (2), (1,2,3), (-1,4,5) with 3, 4, 5 exposed and 2 exposed has
    exactly one forced exposed position (unit propagation on the empty input), attaining w + 1 - p = 1;
  * a brute-force control of the window step on small cores: for every unit-propagation-closed node on a toy core
    (x with r selector-free positions and an exposed set of size > n with at most p fresh positions), the number of
    forced exposed positions lies in [w + 1 - p, w + 1 + p].

Writes experiments/results/p30-01-windows/windows.json.
"""
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/p30-01-windows'
PUBLISHED = ROOT / 'experiments/results/cnf-opus-dec30-midnight-review/bounds.json'
CASES = [(1, 2, 1, 60, 3), (3, 3, 1, 30, 3), (3, 2, 2, 180, 9), (2, 3, 2, 144, 9), (1, 2, 3, 1024, 129)]


def windows(D, p, m):
    a, out = m + 1, []
    for _ in range(p + 1):
        h = D * (a - 1)
        out.append((a, h))
        a = h + 2 * p + 2
    return out


def closed_H(D, p, m):
    return D ** (p + 1) * m + (2 * p + 1) * D * (D ** p - 1) // (D - 1)


def window_grid():
    count = 0
    for D in range(2, 7):
        for p in range(15):
            for m in range(2, 65):
                w = windows(D, p, m)
                if w[-1][1] != closed_H(D, p, m):
                    return False, count
                for (a, h), (a2, _) in zip(w, w[1:]):
                    if not (a <= h and h + 1 + p < a2 + 1 - p):
                        return False, count
                count += 1
    return True, count


def R(q, D, m):
    return 2 * q * D * m + (q + (D - 1) * m) * q * q.bit_length()   # 1 + floor(log2 q) = bit_length for q >= 1


def quantifiers(L, D, r, e, den):
    n, k = D ** e, 2 ** r
    m = 8 * (n - 1).bit_length()
    p = e // den
    H = windows(D, p, m)[-1][1]
    us, qs = [H + r + L], []
    for i in range(k):
        qs.append(-(-us[-1] // (m - 1)))
        if i < k - 1:
            us.append(D * R(qs[-1], D, m) + r + L)
    C, B = 4 * L * n, 8 * L * L * n * n
    a = max(3 ** (p + 1), qs[-1] + 1)
    budget = sum(1 + u - r for u in us)
    checks = dict(
        c_below=den > 2 ** (k - 1),
        L_at_most_m=L <= m,
        q1_above_p=qs[0] > p,
        T_at_least_H=all(u - r - L >= H for u in us),
        increasing=all(x < y for x, y in zip(us, us[1:])) and all(x < y for x, y in zip(qs, qs[1:])),
        T_next_covers_claim=all(us[i + 1] - r - L >= D * R(qs[i], D, m) for i in range(k - 1)),
        suffix_half=2 * us[-1] <= n,
        q_below_n=qs[-1] < n,
        occupancy_ordinary=C - 1 > (L - 1) * (2 * n - 1 - m + a),
        occupancy_full=B > (L - 1) * ((n - 1 - m) * C + n + a),
        budget=budget <= B,
        fillers=us[0] - r > B.bit_length() + 1,
        multiplicity=n - us[-1] > L.bit_length(),
        hidden_arity_above_m=n - us[-1] > m,
    )
    return dict(L=L, D=D, r=r, exponent=e, denominator=den, m=m, p=p, H=H, suffixes=us, unit_tests=qs,
                exceptions=a, checks=checks)


def up(R, fixed=()):
    val, changed = dict(fixed), True
    while changed:
        changed = False
        for c in R:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            open_ = [l for l in c if abs(l) not in val]
            if not open_:
                return None
            if len(open_) == 1:
                val[abs(open_[0])] = open_[0] > 0
                changed = True
    return val


def example():
    piece = [(1,), (2,), (1, 2, 3), (-1, 4, 5)]
    val = up(piece)
    return sorted(v for v in (2, 3, 4, 5) if v in val)


def toy_control():
    """Core positions 1..n with positive units, every nonunit containing +1; fresh positions n+1..n+p with units.
    For each node (a set of records) and each legal local exposure of size > n, the number of exposed positions forced
    on the empty input lies in [w + 1 - p, w + 1 + p], w = number of core units in the node."""
    n, p, tested = 4, 2, 0
    core_units = [(v,) for v in range(1, n + 1)]
    core_non = [(1, -2, -3), (1, 3, -4), (1, -2, -3, -4)]
    fresh = list(range(n + 1, n + p + 1))
    ctx = [(f,) for f in fresh] + [(1, -5, 6), (-1, 5), (5, -6)]
    allr = core_units + core_non + ctx
    for size in range(1, len(allr) + 1):
        for node in itertools.combinations(allr, size):
            rest = [c for c in allr if c not in node]
            supp = {abs(l) for c in node for l in c}
            shared = supp & {abs(l) for c in rest for l in c}
            free = sorted(supp - shared)
            w = sum(1 for c in node if len(c) == 1 and c[0] <= n)
            val = up(list(node))
            for t in range(len(free) + 1):
                for extra in itertools.combinations(free, t):
                    ex = shared | set(extra)
                    if len(ex) <= n:
                        continue
                    f = sum(1 for v in ex if v in val)
                    tested += 1
                    if not (w + 1 - p <= f <= w + 1 + p):
                        return False, tested, [list(c) for c in node], sorted(ex)
    return True, tested, None, None


def main():
    ok = True
    grid_ok, grid_n = window_grid()
    ok &= grid_ok
    pub = json.loads(PUBLISHED.read_text())['parameters']
    cases = []
    for case, P in zip(CASES, pub):
        q = quantifiers(*case)
        agree = all(q[k] == P[k] for k in ('m', 'p', 'suffixes', 'unit_tests')) and P['full'] == 8 * case[0] ** 2 * case[1] ** (2 * case[3])
        q['matches_published'] = agree
        ok &= agree and all(q['checks'].values())
        cases.append(q)
    ex = example()
    ok &= ex == [2]
    toy_ok, toy_n, bad_node, bad_ex = toy_control()
    ok &= toy_ok
    data = dict(window_grid=dict(ok=grid_ok, cases=grid_n), quantifiers=cases, fresh_example_forced=ex,
                toy_force_interval=dict(ok=toy_ok, exposures=toy_n, violating_node=bad_node, exposure=bad_ex))
    print(json.dumps(dict(window_grid=data['window_grid'], toy=data['toy_force_interval'], example=ex,
                          cases=[dict(m=c['m'], p=c['p'], match=c['matches_published'],
                                      failed=[k for k, v in c['checks'].items() if not v]) for c in cases])), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'windows.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
