"""P30-06: is every prescribed selector order realizable? Audit of the dawn order criterion and its realization.

Independent checks, written from the dawn review's text (its orders.py is not imported):
  * the order lemma on threshold orders of the 2^r selector words, every order for r = 1, 2, 3 and, for r = 4,
    the lexicographic, reversed and Gray orders plus 30,000 seeded random orders: (1) the number of response classes of the 3^r faces (a face answers each cut with the
    set of values of its vertices) equals the number of faces whose two extreme vertices differ on every free
    coordinate; (2) all faces are distinguished iff parallel edges point the same way iff every square has opposite
    extremes iff some axis flip makes the order a linear extension of the coordinatewise order; (3) the class count
    lies in [2^r + r 2^(r-1), 3^r] and no class has more than 2^(r-1) faces;
  * thresholds with ties and a zero threshold: a tie between two vertices merges their singleton faces, so all faces
    are distinguished only for strict orders; a zero threshold (one already with no isolated unit) changes nothing;
  * the Gray order (lexicographic in prefix parities) for r = 1..8: every nontrivial face has extremes differing in
    exactly one coordinate, the class count is 2^r + r 2^(r-1), the largest class has 2^(r-1) faces (those freeing
    bit 1 with the other bits 0 or free); lexicographic order attains 3^r;
  * the Gray class and the decision-tree bound (r = 2..4, every map from vertices to {1, 2}): any further context gives
    at most two different answers on the large class, so r - 1 binary tests are needed; with the extremes, the r - 1
    trailing-axis observations (fixed value or free) identify every face for the Gray order (r = 1..7);
  * the order-dependent bookkeeping of the strict upper tree on small analogues (r = 2, 3, every order, n = 24 or 32,
    suffix sizes increasing with rank): after the units on the last u_i positions with the selector values of the
    rank-i word, every clause of another group is satisfied, every same-group flip and filler is satisfied, A_i has
    exactly the prefix residual (x, -x_2, ..., -x_(n - u_i)), every chain clause is satisfied or has that residual, and
    every ordinary clause is satisfied; at rank i the falsified anchor and its single flips number 1 + u_i - r - w for
    any w hidden suffix units, independently of the order.

Writes experiments/results/p30-06-order/order.json.
"""
import itertools
import json
import random
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-06-order'


def faces(r):
    return list(itertools.product((0, 1, None), repeat=r))


def members(face):
    return [tuple(v) for v in itertools.product(*[(c,) if c is not None else (0, 1) for c in face])]


def extremes(face, rank):
    vs = members(face)
    return min(vs, key=rank.get), max(vs, key=rank.get)


def class_count(r, rank):
    keys = Counter((rank[a], rank[b]) for a, b in (extremes(f, rank) for f in faces(r)))
    return len(keys), max(keys.values())


def opposite_count(r, rank):
    n = 0
    for f in faces(r):
        a, b = extremes(f, rank)
        if all(a[i] != b[i] for i in range(r) if f[i] is None):
            n += 1
    return n


def parallel_ok(r, rank):
    for i in range(r):
        dirs = set()
        for v in itertools.product((0, 1), repeat=r):
            if v[i] == 0:
                w = v[:i] + (1,) + v[i + 1:]
                dirs.add(rank[v] < rank[w])
        if len(dirs) > 1:
            return False
    return True


def squares_ok(r, rank):
    for f in faces(r):
        if sum(c is None for c in f) == 2:
            a, b = extremes(f, rank)
            if any(a[i] == b[i] for i in range(r) if f[i] is None):
                return False
    return True


def flip_extension(r, rank):
    for flip in itertools.product((0, 1), repeat=r):
        ok = True
        for v in itertools.product((0, 1), repeat=r):
            for i in range(r):
                if v[i] == 0:
                    w = v[:i] + (1,) + v[i + 1:]
                    lo, hi = (v, w) if flip[i] == 0 else (w, v)
                    if rank[lo] > rank[hi]:
                        ok = False
                        break
            if not ok:
                break
        if ok:
            return True
    return False


def lemma_order(r, order):
    rank = {v: i for i, v in enumerate(order)}
    cc, big = class_count(r, rank)
    all_dist = cc == 3 ** r
    conds = (parallel_ok(r, rank), squares_ok(r, rank), flip_extension(r, rank))
    ok = (cc == opposite_count(r, rank) and all(c == all_dist for c in conds)
          and 2 ** r + r * 2 ** (r - 1) <= cc <= 3 ** r and big <= 2 ** (r - 1))
    return ok, all_dist, cc, big


def lemma_all():
    out, ok = {}, True
    rng = random.Random(30006)
    for r in (1, 2, 3, 4):
        words = list(itertools.product((0, 1), repeat=r))
        if r <= 3:
            orders = itertools.permutations(words)
        else:
            orders = itertools.chain([tuple(words), tuple(gray(r)), tuple(reversed(words))],
                                     (rng.sample(words, len(words)) for _ in range(30000)))
        n = good = 0
        counts = Counter()
        for o in orders:
            k, dist, cc, _ = lemma_order(r, o)
            ok &= k
            n += 1
            good += dist
            counts[cc] += 1
        out[str(r)] = dict(orders=n, all_faces_distinguished=good, class_counts=dict(sorted(counts.items())))
    return ok, out


def ties_and_zero():
    """Weak threshold maps (ties allowed, 0 allowed) for r = 2: classes = distinct (min, max) threshold pairs."""
    r, best_tie, zero_ok = 2, 0, True
    words = list(itertools.product((0, 1), repeat=r))
    for th in itertools.product(range(4), repeat=4):
        t = dict(zip(words, th))
        keys = {(min(t[v] for v in members(f)), max(t[v] for v in members(f))) for f in faces(r)}
        if len(set(th)) < 4:
            best_tie = max(best_tie, len(keys))
        if len(set(th)) == 4:
            shifted = dict(zip(words, [x + 1 for x in th]))
            keys2 = {(min(shifted[v] for v in members(f)), max(shifted[v] for v in members(f))) for f in faces(r)}
            zero_ok &= len(keys2) == len(keys)
    return dict(max_classes_with_a_tie=best_tie, all_nine_needs_strict=best_tie < 9, zero_threshold_harmless=zero_ok)


def gray(r):
    return sorted(itertools.product((0, 1), repeat=r),
                  key=lambda v: tuple(sum(v[:i + 1]) % 2 for i in range(r)))


def gray_checks():
    out, ok = {}, True
    for r in range(1, 9):
        order = gray(r)
        rank = {v: i for i, v in enumerate(order)}
        one = all(sum(a[i] != b[i] for i in range(r)) == 1
                  for f in faces(r) if any(c is None for c in f) for a, b in [extremes(f, rank)])
        cc, big = class_count(r, rank)
        e0, e1 = (0,) * r, (1,) + (0,) * (r - 1)
        big_class = [f for f in faces(r) if f[0] is None and all(c in (0, None) for c in f[1:])]
        same = all({extremes(f, rank)[0], extremes(f, rank)[1]} == {e0, e1} for f in big_class)
        lex = {v: i for i, v in enumerate(sorted(itertools.product((0, 1), repeat=r)))}
        lex_cc = class_count(r, lex)[0] if r <= 6 else None
        good = one and cc == 2 ** r + r * 2 ** (r - 1) and big == 2 ** (r - 1) and same and len(big_class) == 2 ** (r - 1)
        good &= lex_cc in (None, 3 ** r)
        ok &= good
        out[str(r)] = dict(classes=cc, largest=big, faces=3 ** r, lex_classes=lex_cc, ok=good)
    return ok, out


def decision_checks():
    out, ok = {}, True
    for r in range(2, 5):
        words = list(itertools.product((0, 1), repeat=r))
        cls = [f for f in faces(r) if f[0] is None and all(c in (0, None) for c in f[1:])]
        worst = 0
        for vals in itertools.product((1, 2), repeat=len(words)):
            b = dict(zip(words, vals))
            answers = {frozenset(b[v] for v in members(f)) for f in cls}
            worst = max(worst, len(answers))
        ok &= worst <= 2
        out[str(r)] = dict(class_size=len(cls), most_answers=worst, tests_needed=r - 1)
    trailing = True
    for r in range(1, 8):
        rank = {v: i for i, v in enumerate(gray(r))}
        seen = {}
        for f in faces(r):
            key = (extremes(f, rank), tuple(f[1:]))
            if seen.setdefault(key, f) != f:
                trailing = False
    ok &= trailing
    return ok, dict(classes=out, trailing_observations_identify=trailing)


def upper_bookkeeping():
    """Explicit small analogue of the rank-dependent records; positions 1..n, x = 1, selectors n-r..n-1, t = n."""
    ok, cases = True, 0
    for r, n, us in ((2, 24, (4, 6, 8, 10)), (3, 32, (5, 7, 9, 11, 13, 15, 17, 19))):
        sel = list(range(n - r, n))
        words = list(itertools.product((0, 1), repeat=r))
        nonsel = [j for j in range(2, n + 1) if j not in sel]
        for order in itertools.permutations(words) if r == 2 else itertools.islice(itertools.permutations(words), 0, 40320, 97):
            groups = {}
            for i, w in enumerate(order, 1):
                u = us[i - 1]
                suff = set(range(n - u + 1, n + 1))
                A = frozenset([1] + [-j for j in nonsel] + [(-s if b else s) for s, b in zip(sel, w)])
                flips = [frozenset((A - {-j}) | {j}) for j in nonsel if j in suff]
                groups[i] = (w, u, suff, A, flips)
            w1, u1, s1, A1, _ = groups[1]
            fillers = [frozenset((A1 - {-a, -b}) | {a, b}) for a, b in itertools.combinations(sorted(j for j in nonsel if j in s1), 2)]
            chains = [frozenset([1] + [-k for k in range(2, j + 1)]) for j in range(3, n)]
            ordinary = [frozenset([1, n, -(n - 1 - r)])]
            for i, (w, u, suff, A, flips) in groups.items():
                val = {j: True for j in nonsel if j in suff}
                val.update({s: bool(b) for s, b in zip(sel, w)})

                def reduce(c):
                    if any(val.get(abs(l)) == (l > 0) for l in c):
                        return None
                    return frozenset(l for l in c if abs(l) not in val)
                residual = frozenset([1] + [-k for k in range(2, n - u + 1)])
                same = flips + (fillers if i == 1 else [])
                other = [c for i2, g in groups.items() if i2 != i for c in [g[3]] + g[4] + (fillers if i2 == 1 else [])]
                cases += 1
                ok &= reduce(A) == residual
                ok &= all(reduce(c) is None for c in same + other + ordinary)
                ok &= all(reduce(c) is None or reduce(c) == residual for c in chains if max(map(abs, c)) > n - u)
                for hidden in range(0, u - r):
                    conflicts = 1 + len([j for j in nonsel if j in suff]) - hidden
                    ok &= conflicts == 1 + u - r - hidden
    return ok, cases


def main():
    ok = True
    l_ok, lemma = lemma_all()
    tz = ties_and_zero()
    g_ok, gr = gray_checks()
    d_ok, dec = decision_checks()
    u_ok, ucases = upper_bookkeeping()
    ok = l_ok and g_ok and d_ok and u_ok and tz['all_nine_needs_strict'] and tz['zero_threshold_harmless']
    ok &= lemma['2']['all_faces_distinguished'] == 8 and lemma['3']['all_faces_distinguished'] == 384
    data = dict(lemma=lemma, ties_and_zero=tz, gray=gr, decision=dec, upper_bookkeeping=dict(ok=u_ok, cases=ucases))
    print(json.dumps(dict(lemma={k: v['all_faces_distinguished'] for k, v in lemma.items()}, ties=tz,
                          gray={k: (v['classes'], v['largest']) for k, v in gr.items()}, decision=dec,
                          upper=[u_ok, ucases])), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'order.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
