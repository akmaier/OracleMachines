"""L28-16: which premise of the all-units argument (evening proof, {1, 3} exclusion) is necessary.

Checks:
  A. n = 3, exact classes, binary joins, L = 1, 2, 3: the full cube with each of six unit sets (all positive, mixed
     signs, two variables only, one opposite pair only, a pair plus one, all six) has b = 2;
  B. n = 3, exact classes, L = 2, 3: the full cube with the pair (x1), (-x1) or with (x1), (x2), plus every set of at
     most three binary clauses: no one-class tree;
  C. n = 4, relaxed observer of L28-07 (sound for 'no'), L = 2, 4: the full cube with only the pair on x1, and with
     positive units on three of the four variables: no one-class tree;
  D. the cube-only excess inequality behind Theorem 2 for n = 3..69: the case-3 bound without unit coverage holds
     exactly for n = 16 and n >= 18.

Writes experiments/results/l28-16-units/units.json.
"""
import itertools
import json
import sys
from math import comb, ceil, log2
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import options, cube
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_07_binary import options_inv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-16-units'


def b_exact(R, L):
    o = options(R)
    return next(c for c in (1, 2, 3) if dpc(R, c, o, L, 2))


def part_a():
    cases = {'all positive': [(1,), (2,), (3,)], 'mixed signs': [(1,), (2,), (-3,)], 'x1 and x2 only': [(1,), (2,)],
             'one opposite pair': [(1,), (-1,)], 'pair plus x2': [(1,), (-1,), (2,)],
             'all six': [(1,), (-1,), (2,), (-2,), (3,), (-3,)]}
    rows = []
    for name, u in cases.items():
        R = sorted(set(cube(3) + u))
        assert check_rup([list(c) for c in R], [[]])[0]
        o = options(R)
        rows.append(dict(units=name, records=len(R), b={L: next(c for c in (1, 2, 3) if dpc(R, c, o, L, 2)) for L in (1, 2, 3)}))
    return rows


def part_b():
    B = [tuple(s * v for s, v in zip(sg, c)) for c in itertools.combinations((1, 2, 3), 2)
         for sg in itertools.product((1, -1), repeat=2)]
    checked, one = 0, []
    for units in ([(1,), (-1,)], [(1,), (2,)]):
        for k in range(0, 4):
            for X in itertools.combinations(B, k):
                R = sorted(set(cube(3) + units + list(X)))
                o = options(R)
                checked += 1
                for L in (2, 3):
                    if dpc(R, 1, o, L, 2):
                        one.append(dict(units=units, extra=X, L=L))
    return dict(prefixes=checked, one_class_trees=one)


def part_c():
    rows = []
    for name, u in (('one opposite pair', [(1,), (-1,)]), ('positive on three of four', [(1,), (2,), (3,)])):
        R = sorted(set(cube(4) + u))
        o = options_inv(R)
        rows.append(dict(units=name, records=len(R), relaxed_one_feasible={L: bool(dpc(R, 1, o, L, 2)) for L in (2, 4)}))
    return rows


def part_d():
    good = []
    for n in range(3, 70):
        S = 2 ** (ceil(log2(n)) + 1)
        N = 2 ** n
        E = sum((S - 2 ** i) * comb(n, i) for i in range(2, int(log2(S))))
        need = (S // 2 - n) * ceil(N / (n - 1)) + N - S
        if E < need:
            good.append(n)
    return good


def main():
    a = part_a()
    print(a, flush=True)
    b = part_b()
    print(b['prefixes'], len(b['one_class_trees']), flush=True)
    c = part_c()
    print(c, flush=True)
    d = part_d()
    print(d[:6], flush=True)
    out = dict(cube_with_units_n3=a, partial_units_plus_binaries_n3=b, cube_with_units_n4_relaxed=c,
               cube_only_excess_holds_for=d)
    ok = all(set(r['b'].values()) == {2} for r in a) and not b['one_class_trees']
    ok &= all(not v for r in c for v in r['relaxed_one_feasible'].values())
    ok &= d == [16] + list(range(18, 70))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'units.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
