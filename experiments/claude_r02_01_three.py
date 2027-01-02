"""R02-01, second check: the 04:00 theorem at m = 3 against perturbed exteriors, over all binary trees.

  * guard x = 1, private a = 2, fresh 3, 4, 5, all model units positive; core K any nonempty subset of P, I, N;
  * base exteriors: the theorem's shape for the order 3, 4, 5, (x v -3 v -4 v l), (x v -4 v l), binaries a nonempty
    subset of (x v 5), (x v -5), l = +-5 (six bases);
  * perturbations of each base: unchanged; one extra width-four row (a second widest row); the width-three row
    replaced by any other guarded width-three row; one extra binary on 3 or 4;
  * exact local (N29-09 `one_table`) and strict (N29-10 `one_table_strict`) scores, compared with the theorem's
    prediction over all six orders of the fresh positions and both literals l; every local one gets an N29-09 witness
    re-checked by T31-05 `check_tree`.

Writes experiments/results/r02-01-three/three.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r02-01-three'
CORE = {'P': (1, 2), 'I': (1, -2), 'N': (-1, 2)}
FRESH = (3, 4, 5)


def srt(r):
    return tuple(sorted(r, key=abs))


def guarded(k):
    return [srt((1,) + tuple(v * s for v, s in zip(sub, sg)))
            for sub in itertools.combinations(FRESH, k) for sg in itertools.product((1, -1), repeat=k)]


def exteriors():
    out = []
    for l in (5, -5):
        for bins in ([(1, 5)], [(1, -5)], [(1, 5), (1, -5)]):
            quad, tri = srt((1, -3, -4, l)), srt((1, -4, l))
            base = [quad, tri] + bins
            out.append(('base', base))
            out += [('extra widest', base + [q]) for q in guarded(3) if q != quad]
            out += [('other width three', [quad, t] + bins) for t in guarded(2) if t != tri]
            out += [('extra binary', base + [b]) for b in [(1, 3), (1, -3), (1, 4), (1, -4)]]
    return out


def predicted(K, ext):
    ext = {srt(r) for r in ext}
    loc = st = False
    for order in itertools.permutations(FRESH):
        vs, z = order[:-1], order[-1]
        for l in (z, -z):
            wide = {srt((1,) + tuple(-v for v in vs[i:]) + (l,)) for i in range(len(vs))}
            bins = {r for r in ext if len(r) == 2}
            if {r for r in ext if len(r) >= 3} != wide or not bins or not bins <= {(1, z), (1, -z)}:
                continue
            exact = bins == {(1, l)}
            if exact and l < 0:
                loc = True
                st |= K <= {'P', 'N'} or K == {'I'}
            elif exact:
                loc |= K in ({'I'}, {'N'})
            else:
                loc |= K == {'I'}
    return loc, st


def main():
    cores = [set(s) for k in (1, 2, 3) for s in itertools.combinations('PIN', k)]
    table, ok = [], True
    for K in cores:
        for kind, ext in exteriors():
            R = sorted(set([(1,), (2,)] + [(v,) for v in FRESH] + [CORE[c] for c in sorted(K)] + ext))
            loc, st = bool(one_table(R)), bool(one_table_strict(R))
            pl, ps = predicted(K, ext)
            e = dict(core=''.join(sorted(K)), kind=kind, exterior=[list(r) for r in ext], local=1 if loc else 2,
                     strict=1 if st else 2, predicted=[1 if pl else 2, 1 if ps else 2])
            if loc:
                w = witness(R)
                e['tree_checked'] = bool(w) and check_tree(R, w)[0]
                ok &= e['tree_checked']
            ok &= (loc, st) == (pl, ps) and (loc or not st)
            table.append(e)
            print(e, flush=True)
    kinds = {}
    for e in table:
        d = kinds.setdefault(e['kind'], dict(decisions=0, local_one=0, strict_one=0))
        d['decisions'] += 1
        d['local_one'] += e['local'] == 1
        d['strict_one'] += e['strict'] == 1
    data = dict(decisions=len(table), by_kind=kinds,
                disagreements=[e for e in table if [e['local'], e['strict']] != e['predicted']],
                all_checks=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'three.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k != 'table'}, flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
