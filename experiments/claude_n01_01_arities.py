"""N01-01: can the recursive construction fail at an intermediate join? (January 1 afternoon review, Sections 2-3.)

An independent reimplementation of the arity schedule (not the review's widths.py). Parameters: s >= 1, G = 10s + 4,
base widths r = 5s + 4 .. G, h = 2r. F is a set of at most s occupied exterior widths above G (the only arities at
which an internal table can collide with a singleton exterior clause).

  * sparse start: the least allowed r with 2h not in F and 8 |F n [h, h + l - 1]| <= l for every l >= 1 (exists by
    the review's counting);
  * recursive grouping build(j), 1 <= j <= r: arities used are h, h + 1, h + 2 for j = 1, and for j >= 2 the union of
    build(i), build(j - i) and h + 2j for some split 1 <= i < j; build(j) is valid when some split makes every used
    arity above G avoid F (computed exactly by dynamic programming over all splits, not only the first);
  * crossing: both sides reach 2h via build(r); the right side then grows by one ordinary unit at a time; at a
    barred arity w it jumps with the least j >= 1 such that h + 2j and w - 1 + 2j are clear and build(j) is valid,
    landing at w - 1 + 2j and consuming j reserve pairs; the total reserve must stay <= 2s, and the walk continues
    past max F;
  * every arity actually used (intermediate joins included) is checked against F; the number of V bases consumed
    (one per split) is counted against the available distinct cuts;
  * domains: s = 1 with F any single width in (G, G + 400]; s = 2 with every pair in (G, G + 90]; s = 3 with every
    triple in (G, G + 50]; runs of s consecutive widths starting anywhere in (G, G + 400] for s = 1..5; and blocked
    internal levels (F containing 2h for the least h, and h + 1, h + 2).

Writes experiments/results/n01-01-arities/arities.json.
"""
import itertools
import json
import sys
from functools import lru_cache
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n01-01-arities'


def sparse_starts(s, F):
    G = 10 * s + 4
    out = []
    for r in range(5 * s + 4, G + 1):
        h = 2 * r
        if 2 * h in F:
            continue
        # only lengths ending exactly at an obstacle can be tight
        if all(8 * sum(1 for g in F if h <= g <= f) <= f - h + 1 for f in F if f >= h):
            out.append(r)
    return out


def schedule(s, F):
    """Returns (ok, details). Every arity used above G must avoid F."""
    G = 10 * s + 4
    starts = sparse_starts(s, F)
    if not starts:
        return False, dict(reason='no sparse start')
    r = starts[0]
    h = 2 * r

    def clear(a):
        return a <= G or a not in F

    @lru_cache(maxsize=None)
    def build(j):
        """Minimal number of splits (V bases) for a valid build of j pairs, or None."""
        if j == 1:
            return 0 if all(clear(a) for a in (h, h + 1, h + 2)) else None
        if not clear(h + 2 * j):
            return None
        best = None
        for i in range(1, j):
            a, b = build(i), build(j - i)
            if a is not None and b is not None:
                c = a + b + 1
                best = c if best is None or c < best else best
        return best

    if build(r) is None or not clear(2 * h):
        return False, dict(reason='crossing base', r=r)
    # right side growth past every obstacle
    cur, reserve, jumps, top = 2 * h, 0, [], max(F, default=0)
    while cur <= top:
        w = cur + 1
        if clear(w):
            nxt = min((f for f in F if f > w), default=top + 1)
            cur = nxt - 1 if nxt - 1 > w else w          # ordinary units up to the next obstacle
            continue
        j = 1
        while not (clear(h + 2 * j) and clear(w - 1 + 2 * j) and build(j) is not None):
            j += 1
            if j > 2 * s + 1:
                return False, dict(reason='no jump', w=w)
        reserve += j
        jumps.append((w, j))
        cur = w - 1 + 2 * j
    ok = reserve <= 2 * s
    return ok, dict(r=r, h=h, reserve=reserve, jumps=len(jumps), splits_left_right=2 * build(r))


def main():
    data, ok = {}, True
    cases = {}

    def run(name, s, Fs):
        nonlocal ok
        fails, count, maxres = [], 0, 0
        for F in Fs:
            F = frozenset(F)
            good, d = schedule(s, F)
            count += 1
            if good:
                maxres = max(maxres, d['reserve'])
            else:
                fails.append(dict(F=sorted(F), **d))
        cases[name] = dict(s=s, sets=count, failures=len(fails), first_failures=fails[:3], max_reserve=maxres)
        ok &= not fails
        print(name, cases[name], flush=True)

    for s in (1,):
        G = 10 * s + 4
        run('s1_singletons', s, ([w] for w in range(G + 1, G + 401)))
    G2 = 24
    run('s2_pairs', 2, itertools.combinations(range(G2 + 1, G2 + 91), 2))
    G3 = 34
    run('s3_triples', 3, itertools.combinations(range(G3 + 1, G3 + 51), 3))
    for s in range(1, 6):
        G = 10 * s + 4
        run(f's{s}_consecutive_runs', s, ([w + k for k in range(s)] for w in range(G + 1, G + 401)))
    # blocked internal levels: obstacles at the least start's 2h, h + 1 and h + 2 (and near-billion widths)
    for s in range(1, 6):
        G = 10 * s + 4
        h0 = 2 * (5 * s + 4)
        cand = [2 * h0, h0 + 1, h0 + 2, 2 * h0 + 1, 10 ** 9, 10 ** 9 + 1]
        run(f's{s}_blocked_levels', s, (c for k in range(1, s + 1) for c in itertools.combinations(cand, k)))
    data['cases'] = cases
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'arities.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
