"""L28-07: independent tests of the 16:00 binary lower bound (afternoon review).

Relaxed observer. inv(node, exposure) = (arity, conflict on empty input, number of conflicting total inputs K,
number of exposed literals forced on empty input). Each is a function of the signed G27-01 table class, so equal
classes have equal invariants: if no tree has at most two invariant values per arity, no tree has at most two
classes. The dynamic program is K28-03's dpc over every tree with leaves of at most L records, binary joins and every
permitted exposure (root free).

Checks:
  A. the 19-record L = 2 example and its reductions with r = 1..5 outer clauses per test point (first r suffixes):
     exact classes for r = 1, 2 (two suffice), the relaxed observer for r = 3, 4, 5;
  B. every threshold of the general construction for L = 1..64, including the unit-split gap;
  C. the three-count original at L = 1 (n = 3, d = 6): the one-count prefix exactly, the three-count prefix with the
     relaxed observer, the two-count prefix by an explicit exact tree (its lower bound two is the singleton full-leaf argument).

Writes experiments/results/l28-07-binary/binary.json.
"""
import itertools
import json
import sys
import time
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_g27_01_types import UP
from experiments.claude_k28_01_single import options, cls, capok
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-07-binary'


def inv(clauses, xs):
    up = UP([list(c) for c in clauses])
    val, _, conf = up.run([])
    if conf is not None:
        return (len(xs), ('B',))
    K = sum(1 for p in itertools.product((1, -1), repeat=len(xs))
            if up.run([s * x for s, x in zip(p, xs)])[2] is not None)
    return (len(xs), (K, sum(1 for x in xs if x in val)))


def options_inv(R):
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    opt = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        cl = [R[i] for i in ins]
        opt[mask] = {inv(cl, sorted(sh | set(a))) for k in range(len(extra) + 1) for a in itertools.combinations(extra, k)}
    return opt


def fullc(bits):
    """Full clause excluding the point bits (1 = true) on x1..x_len."""
    return tuple(-(i + 1) if b else (i + 1) for i, b in enumerate(bits))


def nineteen(r):
    base = [(1,), (2,), (1, 2), (-1, -2)]
    sufs = [(0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1), (1, 0, 0)]
    tests = [(1, 1), (0, 1), (1, 0)]
    return base + [fullc(t + s) for t in tests for s in sufs[:r]]


def part_a():
    rows = []
    for r in range(1, 6):
        R = nineteen(r)
        assert check_rup([list(c) for c in R], [[]])[0]
        row = dict(r=r, records=len(R))
        if r <= 2:
            row['exact_two'] = bool(dpc(R, 2, options(R), 2, 2))
        else:
            row['relaxed_two'] = bool(dpc(R, 2, options_inv(R), 2, 2))
        rows.append(row)
        print(row, flush=True)
    return rows


def construction(L):
    n = max(3, L + 1)
    n += (n % 2 == 0)
    while not n * (L - 1) + 1 < 2 ** (n // 2):
        n += 2
    m = n * (L - 1) + 1
    r = (L + 1) ** 2
    d = n + max(3, (r - 1).bit_length())
    T = 2 ** (d - n)
    outer = (n + 1) * r
    gap = min(abs(2 ** (n - i) - 2 ** i) for i in range(n + 1))
    ok = (n % 2 == 1 and n > max(2, L) and m <= 2 ** n - n and r > 2 * L and T >= r and T > L
          and outer > 4 * L and outer > (n + m + 2) * (L - 1) and gap == 2 ** (n // 2) and gap > m
          and 2 ** (n - 1) > L and n + 1 > L)
    return dict(L=L, n=n, m=m, r=r, d=d, T=T, outer=outer, gap=gap, ok=ok)


def part_c():
    """L = 1: n = 3, m = 1 (kappa only), r = 4, d = 6, T = 8; tests 111 and the three points with one zero."""
    n, d = 3, 6
    units = [(1,), (2,), (3,)]
    kappa = (-1, -2, -3)
    tests = [(1, 1, 1), (0, 1, 1), (1, 0, 1), (1, 1, 0)]
    sufs = [(0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1)]
    outer = [fullc(t + s) for t in tests for s in sufs]
    F = units + [kappa] + [outer[0]]
    one = list(F)
    three = units + [kappa] + outer
    two = three + [(-1,)]
    acc = [check_rup([list(c) for c in F], [list(c) for c in lines] + [[]])[0]
           for lines in ([], outer[1:], outer[1:] + [(-1,)])]
    b_one = 1 if dpc(one, 1, options(one), 1, 2) else 2
    three_relaxed_two = bool(dpc(three, 2, options_inv(three), 1, 2))
    # explicit tree for the two-count prefix: opposite units first, then every other record, exposing shared variables
    R = sorted(set(two))
    order = [R.index((1,)), R.index((-1,))] + [i for i in range(len(R)) if R[i] not in ((1,), (-1,))]
    labels = [cls([c], {abs(l) for l in c}) for c in R]
    cur = []
    for i in order:
        cur.append(i)
        if len(cur) < 2:
            continue
        sup = {abs(l) for j in cur for l in R[j]}
        ext = {abs(l) for j in range(len(R)) if j not in cur for l in R[j]}
        labels.append(cls([R[j] for j in cur], sup & ext))
    per = {}
    for a, t in labels:
        per.setdefault(a, set()).add(t)
    return dict(accepted=acc, records=[len(one), len(three), len(two)], b_one=b_one,
                three_relaxed_two_feasible=three_relaxed_two,
                two_explicit_tree={a: len(t) for a, t in sorted(per.items())})


def main():
    a = part_a()
    b = [construction(L) for L in range(1, 65)]
    print([(x['L'], x['n'], x['d']) for x in b[:6]], flush=True)
    c = part_c()
    print(c, flush=True)
    out = dict(nineteen=a, thresholds=b, three_count_L1=c)
    ok = a[0]['exact_two'] and a[1]['exact_two'] and not a[2]['relaxed_two'] and not a[4]['relaxed_two']
    ok &= all(x['ok'] for x in b)
    ok &= all(c['accepted']) and c['b_one'] == 1 and not c['three_relaxed_two_feasible']
    ok &= max(c['two_explicit_tree'].values()) == 2
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'binary.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
