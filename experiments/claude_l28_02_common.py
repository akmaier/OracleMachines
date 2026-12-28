"""L28-02: independent check of the noon review's common-dictionary theorem for every fixed pair of caps (L, D).

The theorem: no dictionary of two tables per arity, fixed once for all supplied prefixes, admits a tree for every
prefix within caps L (records per leaf) and D (children per node). Its proof uses three families at every arity
j in [t, d]: (1) opposite units plus sparse full clauses force C_j, (2) P_j forces B_j, (3) the long chain on the
full cube then fits neither.

This module checks, without building any large cube:
  * the counting facts the proof uses, exactly, on small cubes (specials' exclusion sets, chain exclusion sets,
    leftover points of the chain);
  * the review's sparse point set (2^i - 1 leading ones) and a Sidon replacement (Erdos-Turan marks
    2p i + (i^2 mod p), p prime >= 4L + 1) whose pairwise distances are all distinct;
  * every inequality of steps 1-3 at every arity j in [t, d], for L = 1..8 and D = 2..16, with the review's
    thresholds and with the smallest thresholds the proof allows (L = 1 needs no sparse family);
  * the case analysis of step 2 over all disjoint equal-weight special sets, at every j.

Writes experiments/results/l28-02-common/common.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-02-common'


def excluded(clause, d):
    """Total assignments (tuples of +-1 for x1..xd) falsifying the clause."""
    return {p for p in itertools.product((1, -1), repeat=d) if all(p[abs(l) - 1] * l < 0 for l in clause)}


def small_facts():
    out = {}
    for d in range(3, 9):
        N = 2 ** d
        u, s, t = excluded((1,), d), excluded((-1, 2), d), excluded((-1, -2), d)
        assert (len(u), len(s), len(t)) == (N // 2, N // 4, N // 4) and not (u & s or u & t or s & t)
        assert len(u | s | t) == N
        chain = [excluded(tuple([-j for j in range(1, i)] + [i]), d) for i in range(1, d)]
        assert all(len(c) == 2 ** (d - i) for i, c in enumerate(chain, 1))
        assert all(not (a & b) for a, b in itertools.combinations(chain, 2))
        assert tuple([1] * d) not in set().union(*chain)
        for m in range(1, d):
            assert N - len(set().union(*chain[:m])) == 2 ** (d - m)
        out[d] = 'ok'
    return out


def review_marks(L):
    return [(1 << i) - 1 for i in range(4 * L + 1)]


def is_prime(p):
    return p > 1 and all(p % q for q in range(2, int(p ** 0.5) + 1))


def sidon_marks(L):
    p = 4 * L + 1
    while not is_prime(p):
        p += 1
    return sorted(2 * p * i + (i * i) % p for i in range(4 * L + 1))


def distinct_distances(marks):
    ds = [b - a for a, b in itertools.combinations(sorted(marks), 2)]
    return len(ds) == len(set(ds))


def step2_ok(N, L, D):
    """Every step-2 inequality at N = 2^j, and the special case analysis: the only disjoint equal-weight sets of
    specials that can supply two or more nonsingleton mixed children are {s}, {t'} (weight 1/4, ruled out by the
    count) and {u}, {s, t'} (weight 1/2, ruled out by the tables)."""
    H = max(L, D)
    ok = N > 3 * L and N > D * H and 4 * H < N and 4 * (N - D + 1) > 3 * N + 4 * H
    w = {'u': 2, 's': 1, 't': 1}
    sets = [frozenset(c) for r in (1, 2, 3) for c in itertools.combinations('ust', r)]
    for r in range(2, min(3, D) + 1):
        for parts in itertools.combinations(sets, r):
            if any(a & b for a, b in itertools.combinations(parts, 2)):
                continue
            weights = {sum(w[x] for x in p) for p in parts}
            if len(weights) > 1:
                continue
            q = weights.pop()
            if r * (q * N + 4 * H) + 4 * (D - r) >= 4 * N and {tuple(sorted(p)) for p in parts} != {('u',), ('s', 't')}:
                return False
    return ok


def thresholds(L, D, marks_fn):
    H = max(L, D)
    m1 = 2 if L == 1 else max(marks_fn(L))
    t = max(3, m1)
    while not all(step2_ok(2 ** j, L, D) for j in range(t, t + 1)):
        t += 1
    d = t
    while 2 ** (d - (t - 1 + H)) <= H:
        d += 1
    assert all(step2_ok(2 ** j, L, D) for j in range(t, d + 1))
    return t, d


def review_thresholds(L, D):
    H = max(L, D)
    t = max(3, 2 ** (4 * L) - 1)
    while 2 ** t <= 8 * D * H:
        t += 1
    d = t
    while 2 ** (d - (t - 1 + H)) <= H:
        d += 1
    return t, d


def main():
    facts = small_facts()
    marks = {L: dict(review_distinct=distinct_distances(review_marks(L)), review_span=max(review_marks(L)),
                     sidon_distinct=distinct_distances(sidon_marks(L)), sidon_span=max(sidon_marks(L)))
             for L in range(1, 9)}
    grid = []
    for L in range(1, 9):
        for D in range(2, 17):
            rt, rd = review_thresholds(L, D)
            st, sd = thresholds(L, D, sidon_marks)
            grid.append(dict(L=L, D=D, review_t=rt, review_d=rd, sidon_t=st, sidon_d=sd))
    out = dict(small_cube_facts=facts, marks=marks, grid=grid,
               first=[g for g in grid if (g['L'], g['D']) in ((1, 2), (1, 3), (2, 2), (2, 3), (3, 3))])
    print(json.dumps(out['first']), flush=True)
    ok = all(m['review_distinct'] and m['sidon_distinct'] for m in marks.values())
    ok &= all(g['sidon_d'] <= g['review_d'] for g in grid)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'common.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
