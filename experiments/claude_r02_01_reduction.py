"""R02-01: is the two-position reduction sound? (January 2 04:00 review, Sections 2-3.)

Exact local and strict scores at m = 2, where the theorem's necessary shape can be compared with every alternative
grouping directly, including exteriors the theorem excludes:

  * guard x = 1, private a = 2, fresh v = 3, z = 4, all model units positive (renaming loses nothing);
  * core K any nonempty subset of P = (x v a), I = (x v -a), N = (-x v a);
  * exterior: one to three binaries (x v +-3), (x v +-4) and one to three width-three rows (x v +-3 v +-4), i.e. every
    width from two to W = 3 occurs, with repeated widest rows allowed; canonical under the swap 3 <-> 4;
  * local score from N29-09 `one_table`, strict score from N29-10 `one_table_strict`;
  * the theorem's prediction: score one iff for some order (v, z) of the fresh positions and some literal l on z the
    only width-three row is (x v -v v l), the binaries are a nonempty subset of (x v z), (x v -z), and (end, K) is a
    listed row of the table in Section 1;
  * every local score one gets an N29-09 witness tree, re-checked by T31-05 `check_tree`.

The 42 ends of Section 3 are the exteriors with a single width-three row (x v -v v +-z) and binaries on z only.

Writes experiments/results/r02-01-reduction/reduction.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_n29_10_counts import one_table_strict
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/r02-01-reduction'
CORE = {'P': (1, 2), 'I': (1, -2), 'N': (-1, 2)}
BIN = [(1, 3), (1, -3), (1, 4), (1, -4)]
TRI = [tuple(sorted((1, 3 * s, 4 * t), key=abs)) for s in (1, -1) for t in (1, -1)]


def swap(r):
    return tuple(sorted((l if abs(l) < 3 else (7 - abs(l)) * (1 if l > 0 else -1) for l in r), key=abs))


def exteriors():
    seen, out = set(), []
    for kb in (1, 2, 3):
        for bs in itertools.combinations(BIN, kb):
            for kt in (1, 2, 3):
                for ts in itertools.combinations(TRI, kt):
                    rows = sorted(bs + ts)
                    key = min(tuple(rows), tuple(sorted(swap(r) for r in rows)))
                    if key not in seen:
                        seen.add(key)
                        out.append(list(key))
    return out


def predicted(K, ext):
    """Theorem of Section 1 at m = 2: (local, strict)."""
    ext = [tuple(r) for r in ext]
    loc = st = False
    for v, z in ((3, 4), (4, 3)):
        for l in (z, -z):
            tri = tuple(sorted((1, -v, l), key=abs))
            bins = {r for r in ext if len(r) == 2}
            if [r for r in ext if len(r) == 3] != [tri] or not bins <= {(1, z), (1, -z)}:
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
    exts = exteriors()
    cores = [set(s) for k in (1, 2, 3) for s in itertools.combinations('PIN', k)]
    table, ok = [], True
    for K in cores:
        for ext in exts:
            R = sorted(set([(1,), (2,), (3,), (4,)] + [CORE[c] for c in sorted(K)] + [tuple(r) for r in ext]))
            loc, st = bool(one_table(R)), bool(one_table_strict(R))
            pl, ps = predicted(K, ext)
            tris = [r for r in ext if len(r) == 3]
            end = len(tris) == 1 and any(-v in tris[0] and all(abs(r[1]) == 7 - v for r in ext if len(r) == 2)
                                         for v in (3, 4))
            e = dict(core=''.join(sorted(K)), exterior=[list(r) for r in ext], local=1 if loc else 2,
                     strict=1 if st else 2, predicted=[1 if pl else 2, 1 if ps else 2], end=end)
            if loc:
                w = witness(R)
                e['tree_checked'] = bool(w) and check_tree(R, w)[0]
                ok &= e['tree_checked']
            ok &= (loc, st) == (pl, ps) and (loc or not st)
            table.append(e)
            print(e, flush=True)
    ends = [e for e in table if e['end']]
    data = dict(exteriors=len(exts), decisions=len(table), local_one=sum(e['local'] == 1 for e in table),
                strict_one=sum(e['strict'] == 1 for e in table), ends=len(ends),
                ends_local_one=sum(e['local'] == 1 for e in ends), ends_strict_one=sum(e['strict'] == 1 for e in ends),
                disagreements=[e for e in table if [e['local'], e['strict']] != e['predicted']],
                all_checks=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reduction.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k not in ('table',)}, flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
