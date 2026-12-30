"""P30-11: is the logarithm in the morning path sum necessary?

  * Abstract weighted tree (local-type): for S = 2^k fresh occurrences build the balanced tree in which every node at
    arity offset h has weight exactly g(h) (one force count per arity, shared by all 2^l subtrees of a level), unary
    steps gain exactly A and move to h+1, branching joins two equal subtrees with charge A. Verify that g is one
    well-defined increasing function, that every node uses h <= its fresh count, that each unary gain is A, and that
    the root weight equals M(S) = (A/2) S log2 S + b S. So the path sum cannot be bounded by C A S in the abstract
    model: shared force counts do not prevent simultaneous saturation.
  * Strict visibility: the event-count bound of the doc, B_s(I) = (2I-1)Dm + (8A + 10 + floor(log2 I)) I, and the
    resulting Gray cutoffs q_0 < ... < q_k (largest q_0 with 4 u_k <= n), compared with the morning sizes, at
    (L, D, r) = (1, 2, 2), n = 2^180 and 2^240.

Writes experiments/results/p30-11-log/log.json.
"""
import json
import sys
from pathlib import Path

from experiments.claude_p30_09_paths import scaling

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-11-log'


def cdiv(a, b):
    return -(-a // b)


def abstract(k, A, b):
    g = {1: b}
    M = {1: b}
    nodes = []  # (fresh, h, weight, kind)
    nodes.append((1, 1, b, 'terminal'))
    c = 1
    for _ in range(k):
        c2 = 2 * c
        w = 2 * M[c] + A          # branching: two equal children plus charge A
        h = c + 1
        assert h not in g
        g[h] = w
        nodes.append((c2, h, w, 'branching'))
        while h < c2:
            h += 1
            w += A
            assert h not in g
            g[h] = w
            nodes.append((c2, h, w, 'unary'))
        M[c2] = w
        c = c2
    S = c
    hs = sorted(g)
    ok = hs == list(range(1, S + 1)) and all(g[h] < g[h + 1] for h in hs[:-1])
    ok &= all(h <= f and g[h] == w for f, h, w, _ in nodes)
    closed = (A * S * k) // 2 + b * S
    ok &= M[S] == closed
    return dict(S=S, A=A, b=b, root=M[S], closed_form=closed, ratio_to_AS=round(M[S] / (A * S), 3), ok=ok)


def Bs(t, D, m):
    if t == 0:
        return m
    A = (D - 1) * m
    return (2 * t - 1) * D * m + (8 * A + 10 + (t.bit_length() - 1)) * t


def strict_cutoffs(L, D, r, n):
    k, l = 2 ** r, (n - 1).bit_length()
    m = 8 * l

    def chain(q0):
        q, us = [q0], []
        for _ in range(k):
            us.append(D * Bs(q[-1], D, m) + r + L)
            q.append(cdiv(us[-1], m - 1))
        return q, us

    lo, hi = 1, n
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if 4 * chain(mid)[1][-1] <= n:
            lo = mid
        else:
            hi = mid
    q, us = chain(lo)
    old = scaling(L, D, r, n)['q']
    ok = 4 * us[-1] <= n and n - us[-1] > m and all(q[i] < q[i + 1] for i in range(k)) and q[k] <= n
    return dict(n_bits=n.bit_length(), m=m, q_strict=q, q_morning=old,
                growth=[round(q[i + 1] / q[i], 2) for i in range(k)],
                gain_bits=[q[i].bit_length() - old[i].bit_length() for i in range(k + 1)], ok=ok)


def main():
    ab = [abstract(k, A, b) for k, A, b in ((10, 8, 9), (16, 8, 9), (20, 1440, 1441))]
    sc = [strict_cutoffs(1, 2, 2, 2 ** 180), strict_cutoffs(1, 2, 2, 2 ** 240)]
    ok = all(a['ok'] for a in ab) and all(s['ok'] for s in sc)
    ok &= ab[0]['ratio_to_AS'] < ab[1]['ratio_to_AS'] < ab[2]['ratio_to_AS'] + 100
    data = dict(abstract=ab, strict=sc)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'log.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
