"""L28-13: audit of the evening proof that the UNSAT spectrum {1, 3} is impossible at every binary leaf cap.

Checks:
  A. the tight one-unit case: the unit and the two binaries are all nonfull at n = 4..6.
     Count each category from the records. The remaining n - 3 records have full width.
  B. all capacity inequalities of the three empty-input cases for n = 3..64, with the exact excess E against
     (T - n) m + N - T for n >= 5, the fraction argument at n = 3, 4 and the asymptotic bound from n = 24;
  C. the lemma itself at n = 3 under the relaxed observer of L28-07 (a sound necessary condition): the full cube
     with all six signed units, alone and with two extra binaries, admits no one-class tree at L = 1, 2, 3 (D = 2);
  D. the L > n case: an explicit tree (one leaf with the trace reasons and the conflict record, then singletons) has
     at most two classes per arity on several prefixes on three variables at L = 4;
  E. n <= 2: every prefix of every UNSAT original on two variables has b <= 2 at L = 1 (exhaustive), hence at every L.

Writes experiments/results/l28-13-audit/audit.json.
"""
import itertools
import json
import sys
from math import comb, ceil, log2
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import cls, capok, options, cube
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_07_binary import options_inv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-13-audit'


def conflicts(S):
    return check_rup([list(c) for c in S], [[]])[0]


def part_a():
    rows = []
    for n in (4, 5, 6):
        leaf = [(1,), (-1, 2), (-1, -2)] + [c for c in cube(n) if c[0] < 0][:n - 3]
        rows.append(dict(n=n, records=len(leaf), full=sum(len(c) == n for c in leaf),
                         nonfull=sum(len(c) < n for c in leaf),
                         units=sum(len(c) == 1 for c in leaf), conflicts=conflicts(leaf)))
    return rows


def excess(n):
    T = 2 ** ceil(log2(n))
    j = int(log2(T))
    E = sum((T - 2 ** i) * comb(n, i) for i in range(2, j))
    N = 2 ** n
    m = ceil(N / (n - 4))
    return E, (T - n) * m + N - T


def part_b():
    out = dict(conflict=[], forces=[], silent=[])
    ok = True
    for n in range(3, 65):
        N = 2 ** n
        cap = 5 if n == 3 else (n - 1) + 2 * n * (n - 3)
        ok &= cap < N
        out['conflict'].append([n, cap])
        f = max(2 * h * (n - min(h, n - 1)) for h in range(1, n + 1))
        ok &= f < N
        out['forces'].append([n, f])
        if n in (3, 4):
            ok &= (n - 1) / 4 + 1 / N < 1
        else:
            ok &= 3 / 4 + n / N < 1
            E, need = excess(n)
            ok &= E < need
            out['silent'].append([n, E, need])
            if n >= 24:
                T = 2 ** ceil(log2(n))
                ok &= E <= T * 4 ** (int(log2(T)) - 1) * (5 / 4) ** n < 2 * n ** 3 * (5 / 4) ** n < N / 2 < N - T
    shortfall = min(need - E for n, E, need in out['silent'] if n <= 23)
    return out, ok, shortfall


def part_c():
    base = cube(3) + [(v,) for v in (1, 2, 3)] + [(-v,) for v in (1, 2, 3)]
    rows = []
    for name, R in (('cube_and_units', base), ('plus_two_binaries', base + [(-1, 2), (-1, -2)])):
        R = sorted(set(R))
        o = options_inv(R)
        rows.append(dict(prefix=name, records=len(R),
                         **{f'L{L}_relaxed_one_feasible': bool(dpc(R, 1, o, L, 2)) for L in (1, 2, 3)}))
    return rows


def trace_leaf(R):
    """Reasons of one unit-propagation trace plus the conflict record."""
    val, used = set(), []
    while True:
        for c in R:
            if all(-l in val for l in c):
                return used + [c]
        for c in R:
            free = [l for l in c if l not in val and -l not in val]
            if len(free) == 1 and not any(l in val for l in c) and c not in used:
                used.append(c)
                val.add(free[0])
                break
        else:
            raise AssertionError('no conflict')


def part_d():
    rows = []
    for name, R in (('P3', cube(3) + [(1,), (-1, 2), (-1, -2)]), ('cube_units', cube(3) + [(1,), (-1,)]),
                    ('chain', [(1,), (-1, 2), (-2, 3), (-1, -3), (1, 2, 3)])):
        R = sorted(set(R))
        leaf = trace_leaf(R)
        assert len(leaf) <= 4
        rest = [c for c in R if c not in leaf]
        labels = [cls(leaf, {abs(l) for c in leaf for l in c} & {abs(l) for c in rest for l in c})]
        labels += [cls([c], {abs(l) for l in c}) for c in rest]
        cur = list(leaf)
        for c in rest:
            cur.append(c)
            ext = [d for d in R if d not in cur]
            labels.append(cls(cur, {abs(l) for d in cur for l in d} & {abs(l) for d in ext for l in d}))
        per = {}
        for a, t in labels:
            per.setdefault(a, set()).add(t)
        rows.append(dict(prefix=name, records=len(R), leaf=len(leaf), classes_per_arity={a: len(t) for a, t in sorted(per.items())}))
    return rows


def part_e():
    n = 2
    OM = [tuple(s * v for s, v in zip(sg, c)) for k in (1, 2) for c in itertools.combinations((1, 2), k)
          for sg in itertools.product((1, -1), repeat=k)]
    worst = 0
    count = 0
    for k in range(2, len(OM) + 1):
        for P in itertools.combinations(OM, k):
            if not conflicts(P):
                continue
            count += 1
            o = options(list(P))
            b = next(c for c in (1, 2, 3) if dpc(list(P), c, o, 1, 2))
            worst = max(worst, b)
    return dict(conflicting_record_sets=count, max_b_at_L1=worst)


def main():
    a = part_a()
    print(a, flush=True)
    b, b_ok, shortfall = part_b()
    print('capacities', b_ok, 'min shortfall n<=23', shortfall, flush=True)
    c = part_c()
    print(c, flush=True)
    d = part_d()
    print(d, flush=True)
    e = part_e()
    print(e, flush=True)
    out = dict(tight_one_unit_leaves=a, capacities=b, capacities_ok=b_ok, min_shortfall_5_to_23=shortfall,
               lemma_n3_relaxed=c, large_leaf_trees=d, two_variables=e)
    ok = all(r['conflicts'] and r['units'] == 1 and r['nonfull'] == 3
             and r['full'] + r['nonfull'] == r['records'] == r['n'] for r in a) and b_ok
    ok &= all(not r[k] for r in c for k in r if k.endswith('feasible'))
    ok &= all(max(r['classes_per_arity'].values()) <= 2 for r in d) and e['max_b_at_L1'] <= 2
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
