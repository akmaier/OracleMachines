"""M29-05: audit of the full-cube lemma (midnight review, section 7) and the two empty-input cases it inherits from
the evening review.

A. Step lemmas by exhaustive unit propagation:
   1. on unit-free record sets without the empty premise, the active inputs of size w - 1 (w the shortest width) are
      exactly the faces of the width-w records, and no smaller input is active (n = 3: all sets of <= 3 records;
      n = 4: all sets of <= 2 records);
   2. conflict case: a leaf with one unit and at most one other nonfull record never conflicts on empty input (n = 3
      with one full record; n = 4 with up to two); with one unit and <= n records the most full records in a
      conflicting leaf is n - 3 at n = 4;
   3. forcing case: in every nonconflicting leaf of <= n records with h >= 1 forces on empty input, the units number
      at most h and the nonfull records at least min(h, n - 1) (n = 3 all leaves; n = 4 leaves containing x1).
B. Capacity inequalities for 3 <= n <= 256 (conflict, forcing, graph, w = n).
C. Direct b at n = 3 (K28-03 search, D = 2, L = 1, 2, 3) on cube prefixes with an opposite pair, a binary chain,
   three or two positive units, and the empty premise: b >= 2 in each, and b = 2 with an opposite pair or the empty
   premise.

Writes experiments/results/m29-05-cube/cube.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_g27_01_types import UP
from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-05-cube'


def records(n, widths):
    return [tuple(x * s for x, s in zip(sup, sg)) for w in widths for sup in itertools.combinations(range(1, n + 1), w)
            for sg in itertools.product((1, -1), repeat=w)]


def run(L, assume=()):
    v, _, c = UP([list(r) for r in L]).run(list(assume))
    return v, c is not None


def faces_check(n, k):
    ok, count = True, 0
    for size in range(1, k + 1):
        for L in itertools.combinations(records(n, range(2, n + 1)), size):
            w = min(map(len, L))
            faces = {frozenset(-x for x in r if x != l) for r in L if len(r) == w for l in r}
            for s in range(w):
                for sup in itertools.combinations(range(1, n + 1), s):
                    for sg in itertools.product((1, -1), repeat=s):
                        rho = [x * t for x, t in zip(sup, sg)]
                        val, conf = run(L, rho)
                        active = conf or len(val) > s
                        ok &= active == (s == w - 1 and frozenset(rho) in faces)
            count += 1
    return dict(n=n, max_records=k, sets=count, active_are_faces=ok)


def conflict_check():
    out = {}
    for n, fulls in ((3, (1,)), (4, (1, 2))):
        nonfull = records(n, range(2, n))
        full = records(n, (n,))
        never = True
        for f in fulls:
            for o in nonfull:
                for F in itertools.combinations(full, f):
                    never &= not run([(1,), o] + list(F))[1]
        out[str(n)] = dict(one_unit_one_other_never_conflicts=never)
    n = 4
    other = [r for r in records(n, range(2, n + 1))]
    best = 0
    for k in range(1, n):
        for rest in itertools.combinations(other, k):
            if run([(1,)] + list(rest))[1]:
                best = max(best, sum(len(r) == n for r in rest))
    out['4']['max_full_in_conflicting_one_unit_leaf'] = best
    return out


def forcing_check():
    out = {}
    for n in (3, 4):
        allr = records(n, range(1, n + 1))
        pool = [r for r in allr if r != (1,)] if n == 4 else allr
        ok, count = True, 0
        for k in range(1, n + 1):
            for rest in itertools.combinations(pool, k - 1 if n == 4 else k):
                L = [(1,)] + list(rest) if n == 4 else list(rest)
                if len(L) > n:
                    continue
                val, conf = run(L)
                if conf or not val:
                    continue
                h = len(val)
                units = sum(len(r) == 1 for r in L)
                nonfull = sum(len(r) < n for r in L)
                ok &= units <= h and nonfull >= min(h, n - 1)
                count += 1
        out[str(n)] = dict(forcing_leaves=count, units_le_h_and_nonfull_ge_min=ok)
    return out


def capacities(top=256):
    ok = dict(conflict=5 < 8, forcing=True, graph=True, full_width=True)
    for n in range(3, top + 1):
        if n >= 4:
            ok['conflict'] &= (n - 1) + 2 * n * (n - 3) < 2 ** n
        ok['forcing'] &= max(2 * h * (n - min(h, n - 1)) for h in range(1, n + 1)) < 2 ** n
        ok['graph'] &= max(t * n - t * (t + 1) // 2 for t in range(1, n + 1)) == n * (n - 1) // 2 < 2 ** (n - 1)
        ok['full_width'] &= n < 2 ** (n - 1)
    return dict(n=[3, top], **ok)


def direct():
    cube = records(3, (3,))
    prefixes = {'opposite_pair': [(1,), (-1,)], 'binary_chain': [(1,), (-1, 2), (-1, -2)],
                'three_units': [(1,), (2,), (3,)], 'two_units': [(1,), (2,)], 'empty_premise': [()]}
    out = {}
    for name, extra in prefixes.items():
        R = cube + extra
        assert run(R)[1]
        o = options(R)
        out[name] = {str(L): next(c for c in (1, 2, 3) if dpc(R, c, o, L, 2)) for L in (1, 2, 3)}
    return out


def main():
    out = dict(faces=[faces_check(3, 3), faces_check(4, 2)], conflict=conflict_check(), forcing=forcing_check(),
               capacities=capacities(), direct_b=direct())
    print(json.dumps(out), flush=True)
    ok = all(r['active_are_faces'] for r in out['faces'])
    ok &= all(v['one_unit_one_other_never_conflicts'] for v in out['conflict'].values())
    ok &= out['conflict']['4']['max_full_in_conflicting_one_unit_leaf'] == 1
    ok &= all(v['units_le_h_and_nonfull_ge_min'] for v in out['forcing'].values())
    ok &= all(v for k, v in out['capacities'].items() if k != 'n')
    ok &= all(b >= 2 for d in out['direct_b'].values() for b in d.values())
    ok &= all(b == 2 for name in ('opposite_pair', 'empty_premise') for b in out['direct_b'][name].values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'cube.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
