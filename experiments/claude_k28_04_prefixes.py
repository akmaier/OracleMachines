"""K28-04: what an observer of valid prefix tables recovers about the order of J28-04's accepted proofs.

Family G_m of J28-04 (m >= 2), lines (x_1), ..., (x_m), (y1), (y2), []. An ordering is accepted when every line is RUP
in turn (check_rup); the accepted orderings are the (m+2)!/2 with [] last and y1 before y2.

The observer is fixed in advance: an interface X (the line variables x_1..x_m, y1, y2; for m = 2 also all variables).
For an accepted ordering s it sees
  final         the G27-01 table on X of the completed record set F + s;
  intermediate  the tables on X of F + s[:k] for k = 0, ..., m + 3 (every valid prefix).
Classes are counted on fixed names, under one signed renaming of X applied to all tables at once (it must fix the
table of F, so it ranges over that table's stabilizer), and under a separate renaming per table. A witness pair at m = 2
shows two accepted orderings, not related by any symmetry, that agree table by table under separate renamings.

Writes experiments/results/k28-04-prefixes/prefixes.json.
"""
import itertools
import json
import sys
from math import comb, factorial
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_g27_01_types import relabel
from experiments.claude_j28_04_order import family
from experiments.claude_k28_01_single import tab, canon

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k28-04-prefixes'


def signed_maps(xs):
    for perm in itertools.permutations(xs):
        for signs in itertools.product((1, -1), repeat=len(xs)):
            sigma = {}
            for x, y, s in zip(xs, perm, signs):
                sigma[x], sigma[-x] = s * y, -s * y
            yield sigma


def act(sigma, t, xs):
    r, order = relabel(t, xs, sigma)
    assert order == sorted(xs)
    return tuple(r)


def study(m, xs=None, renaming=True):
    F, lines, _, names = family(m)
    xs = sorted(xs or names['x'] + [names['y1'], names['y2']])
    acc = [s for s in itertools.permutations(lines) if check_rup([list(c) for c in F], [list(c) for c in s])[0]]
    assert len(acc) == factorial(m + 2) // 2 and all(s[-1] == () for s in acc)
    memo = {}

    def T(recs):
        k = frozenset(recs)
        if k not in memo:
            memo[k] = tuple(tab(F + sorted(recs, key=str), xs))
        return memo[k]

    final = {T(s) for s in acc}
    seq = {s: tuple(T(s[:k]) for k in range(len(s) + 1)) for s in acc}
    row = dict(m=m, interface=len(xs), accepted=len(acc), final_classes=len(final),
               intermediate_named=len(set(seq.values())))
    # every prefix table determines which unit lines are present
    by_table = {}
    for s in acc:
        for k in range(len(s)):
            by_table.setdefault(T(s[:k]), set()).add(frozenset(s[:k]))
    row['table_determines_prefix_set'] = all(len(v) == 1 for v in by_table.values())
    if not renaming:
        return row
    t0 = T(())
    stab = [g for g in signed_maps(xs) if act(g, t0, xs) == t0]
    row['stabilizer_of_F_table'] = len(stab)
    row['stabilizer_is_Sm_on_x'] = len(stab) == factorial(m) and all(
        g[names['y1']] == names['y1'] and g[names['y2']] == names['y2'] and all(g[v] in names['x'] for v in names['x'])
        for g in stab)
    classes = {}
    for s, q in seq.items():
        k = min(tuple(act(g, t, xs) for t in q) for g in stab)
        classes.setdefault(k, set()).add(s)
    row['intermediate_one_renaming'] = len(classes)
    # within a class, are the orderings related by a permutation of the x lines (an automorphism of G_m)?
    xl = [(v,) for v in names['x']]
    perms = [dict(zip(xl, p)) for p in itertools.permutations(xl)]
    related = all(all(any(tuple(p.get(c, c) for c in a) == b for p in perms) for b in cl)
                  for cl in classes.values() for a in [next(iter(cl))])
    row['classes_are_x_permutation_orbits'] = related
    sep = {}
    for s, q in seq.items():
        sep.setdefault(tuple(canon(list(t), xs) for t in q), set()).add(s)
    row['intermediate_separate_renamings'] = len(sep)
    row['predicted'] = dict(named=factorial(m + 2) // 2, one_renaming=comb(m + 2, 2))
    return row


def witness():
    """m = 2: x1, x2, y1, y2, [] and x1, y1, y2, x2, [] agree table by table under separate renamings, not under one."""
    F, lines, _, names = family(2)
    xs = sorted(names['x'] + [names['y1'], names['y2']])
    x1, x2, y1, y2 = [(v,) for v in names['x']] + [(names['y1'],), (names['y2'],)]
    p, q = (x1, x2, y1, y2, ()), (x1, y1, y2, x2, ())
    assert all(check_rup([list(c) for c in F], [list(c) for c in s])[0] for s in (p, q))
    maps = list(signed_maps(xs))
    steps = []
    for k in range(len(p) + 1):
        a, b = tuple(tab(F + list(p[:k]), xs)), tuple(tab(F + list(q[:k]), xs))
        found = [g for g in maps if act(g, a, xs) == b]
        steps.append(dict(k=k, renamings=len(found),
                          example={str(x): found[0][x] for x in xs} if found else None))
    common = [g for g in maps if all(act(g, tuple(tab(F + list(p[:k]), xs)), xs) == tuple(tab(F + list(q[:k]), xs))
                                     for k in range(len(p) + 1))]
    return dict(p=[list(c) for c in p], q=[list(c) for c in q], names=names, steps=steps,
                each_step_matched=all(st['renamings'] for st in steps), one_renaming_for_all=len(common))


def main():
    rows = [study(2), study(3)]
    F, _, _, names = family(2)
    allv = sorted({abs(l) for c in F for l in c})
    rows.append(study(2, allv, renaming=False))
    out = dict(rows=rows, witness=witness())
    ok = all(r['final_classes'] == 1 and r['table_determines_prefix_set']
             and r['intermediate_named'] == factorial(r['m'] + 2) // 2 for r in rows)
    ok &= all(r['intermediate_one_renaming'] == comb(r['m'] + 2, 2) and r['intermediate_separate_renamings'] == r['m']
              and r['classes_are_x_permutation_orbits'] and r['stabilizer_is_Sm_on_x'] for r in rows[:2])
    ok &= out['witness']['each_step_matched'] and out['witness']['one_renaming_for_all'] == 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'prefixes.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(rows), flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
