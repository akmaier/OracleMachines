"""K28-01: does one supplied prefix force three tables at a common arity in every binary tree with singleton leaves?

A prefix is a normalized record set that conflicts by unit propagation (so the single line [] is RUP from it). A tree is
an unordered binary tree whose leaves are the single records. A node exposes every variable it shares with the other
records and may expose more of its own support (the root shares none). Its class is its G27-01 table on the exposed
variables up to signed renaming; the arity is the number of exposed variables.

  dp         for every node set, the inclusion-minimal sets of classes used by some tree on it with at most `cap`
             classes per arity (the cap is monotone, so minimal sets suffice). Exhaustive over all trees and all
             permitted exposures.
  prefixes   P = the eight full clauses on x1, x2, x3 with (x1), (-x1 | x2), (-x1 | -x2): no tree with two classes per
             arity; three suffice, and the excess can be put at arity 2 or 3 but not at 0 or 1. One-record deletions:
             removing a full clause containing x1 keeps the obstruction, and the 10-record result is
             deletion-minimal; every other deletion that still conflicts admits two. The review's A and B, and P
             with the redundant line (-x1) added, admit two each.
  lemmas     the tables used by the written proof: the four arity-2 classes, the arity-3 classes of the two cases,
             and the exclusion counts of the special records for d = 3, 4, 5.

Writes experiments/results/k28-01-single/single.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize
from experiments.claude_g27_01_types import UP, table, norm, relabel

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k28-01-single'
CANON = {}


def tab(clauses, xs):
    return norm(table(UP([list(c) for c in clauses]), sorted(xs)))


def canon(t, xs):
    """The least relabelling of table t onto the variables 1..w, over every signed bijection from xs."""
    k = (tuple(xs), tuple(t))
    if k not in CANON:
        best = None
        for perm in itertools.permutations(range(1, len(xs) + 1)):
            for signs in itertools.product((1, -1), repeat=len(xs)):
                sigma = {}
                for x, y, s in zip(xs, perm, signs):
                    sigma[x], sigma[-x] = s * y, -s * y
                r = str(relabel(t, xs, sigma)[0])
                best = r if best is None or r < best else best
        CANON[k] = (len(xs), best)
    return CANON[k]


def cls(clauses, xs):
    xs = sorted(xs)
    return canon(tab(clauses, xs), xs)


def options(R):
    """Classes available at each node set over every permitted exposure."""
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    opt = {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh, extra = sup & out, sorted(sup - out)
        opt[mask] = {cls([R[i] for i in ins], sh | set(add))
                     for k in range(len(extra) + 1) for add in itertools.combinations(extra, k)}
    return opt


def capok(s, caps):
    cnt = {}
    for a, _ in s:
        cnt[a] = cnt.get(a, 0) + 1
    return all(v <= caps.get(a, caps[None]) for a, v in cnt.items())


def minimize(sets):
    out = []
    for s in sorted(set(sets), key=len):
        if not any(t <= s for t in out):
            out.append(s)
    return out


def dp(R, caps, opt):
    """Inclusion-minimal class sets of trees on all of R within the per-arity caps."""
    n = len(R)
    res = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            res[mask] = minimize(frozenset([c]) for c in opt[mask])
            continue
        low, sub, cand = mask & -mask, (mask - 1) & mask, set()
        while sub:
            if sub & low:
                for a in res[sub]:
                    for b in res[mask ^ sub]:
                        u = a | b
                        if capok(u, caps):
                            cand.update(u | {c} for c in opt[mask] if capok(u | {c}, caps))
            sub = (sub - 1) & mask
        res[mask] = minimize(cand)
    return res[(1 << n) - 1]


def cube(d):
    return [tuple(s * i for i, s in enumerate(signs, 1)) for signs in itertools.product((-1, 1), repeat=d)]


def per_arity(s):
    out = {}
    for a, _ in s:
        out[a] = out.get(a, 0) + 1
    return {str(a): out[a] for a in sorted(out)}


def study(R):
    R = [tuple(c) for c in R]
    assert len(set(R)) == len(R) and sorted(normalize(R)) == sorted(normalize(normalize(R)))
    assert check_rup([list(c) for c in R], [[]])[0]
    opt = options(R)
    two = dp(R, {None: 2}, opt)
    row = dict(records=len(R), two_per_arity=bool(two),
               classes_available={str(a): n for a, n in sorted(per_arity(set().union(*opt.values())).items())})
    if two:
        row['example_counts'] = per_arity(min(two, key=lambda s: (len(s), sorted(s))))
    else:
        three = dp(R, {None: 3}, opt)
        row['three_per_arity'] = bool(three)
        arities = sorted({a for c in set().union(*opt.values()) for a in [c[0]]})
        row['third_class_can_sit_at'] = [a for a in arities if dp(R, {None: 2, a: 3}, opt)]
    return row


def lemmas():
    u, s, t = (1,), (-1, 2), (-1, -2)
    C2, F2, F2b, W2, B2 = cls([s], [1, 2]), cls([u, s], [1, 2]), cls([u, t], [1, 2]), cls([s, t], [1, 2]), \
        cls([u, s, t], [1, 2])
    Q = cube(3)
    f1 = (-1, -2, -3)
    C3 = cls([f1], [1, 2, 3])
    M2 = [c for c in Q if c != f1] + [u, s]
    F3 = cls(M2, [1, 2, 3])
    B3 = cls(Q + [u, s], [1, 2, 3])
    case2 = []
    pos = [c for c in Q if c[0] > 0]
    neg = [c for c in Q if c[0] < 0]
    # case 2: the child with (x1) derives x1 at the empty assignment, the child with (-x1|x2), (-x1|-x2) derives nothing
    for k1 in range(2):
        for k2 in range(2):
            for A in itertools.combinations(pos, k1):
                for B in itertools.combinations(neg, k2):
                    F1 = [c for c in neg if c not in B] + list(A)
                    F2_ = [c for c in pos if c not in A] + list(B)
                    m1, m2 = F1 + [s, t], F2_ + [u]
                    case2.append(dict(m1=tab(m1, [1, 2, 3])[(3 ** 3 - 1) // 2], m2=tab(m2, [1, 2, 3])[(3 ** 3 - 1) // 2]))
    assert all(r['m1'] == () and r['m2'] == (1,) for r in case2)
    counts = {}
    for d in (3, 4, 5):
        pts = list(itertools.product((False, True), repeat=d))
        ex = lambda c: sum(all((l > 0) != p[abs(l) - 1] for l in c) for p in pts)
        counts[d] = dict(N=2 ** d, u=ex(u), s=ex(s), t=ex(t), union=len([p for p in pts if any(
            all((l > 0) != p[abs(l) - 1] for l in c) for c in (u, s, t))]))
        assert counts[d]['u'] == 2 ** (d - 1) and counts[d]['s'] == counts[d]['t'] == 2 ** (d - 2)
        assert counts[d]['union'] == 2 ** d
        assert check_rup([list(c) for c in cube(d) + [u, s, t]], [[]])[0]
    return dict(arity2_distinct=len({C2, F2, W2, B2}) == 4 and F2 == F2b,
                arity3_distinct=len({C3, F3, B3}) == 3,
                F3_is_forced_table=tab(M2, [1, 2, 3]) == tab([(1,), (2,), (3,)], [1, 2, 3]),
                case2_splits=len(case2), exclusion_counts={str(d): v for d, v in counts.items()})


def main():
    P = cube(3) + [(1,), (-1, 2), (-1, -2)]
    P10 = [c for c in P if c != (1, -2, -3)]
    rows = {'P': study(P), 'P10': study(P10), 'P+(-x1)': study(P + [(-1,)]),
            'A': study(cube(3) + [(1,), (-1,)]), 'B': study(cube(3) + [(1,), (-1, 2)])}
    assert check_rup([list(c) for c in P], [[-1], []])[0]
    deletions = []
    for i, r in enumerate(P10):
        rest = P10[:i] + P10[i + 1:]
        if check_rup([list(c) for c in rest], [[]])[0]:
            deletions.append(dict(deleted=list(r), two_per_arity=study(rest)['two_per_arity']))
        else:
            deletions.append(dict(deleted=list(r), conflicts=False))
    out = dict(prefixes=rows, deletions=deletions, lemmas=lemmas())
    print(json.dumps({k: rows[k]['two_per_arity'] for k in rows}), flush=True)
    ok = (not rows['P']['two_per_arity'] and rows['P']['three_per_arity']
          and rows['P']['third_class_can_sit_at'] == [2, 3] and rows['A']['two_per_arity']
          and rows['B']['two_per_arity'] and rows['P+(-x1)']['two_per_arity'] and not rows['P10']['two_per_arity']
          and rows['P10']['third_class_can_sit_at'] == [2, 3]
          and all(r.get('two_per_arity', True) for r in deletions)
          and out['lemmas']['arity2_distinct'] and out['lemmas']['arity3_distinct']
          and out['lemmas']['F3_is_forced_table'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'single.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
