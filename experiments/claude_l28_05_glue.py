"""L28-05: does a spectrum determine substitution behaviour?

Interface and gluing. A fragment is a satisfiable original F with interface variable x1; its other variables are
private. A context is another fragment, with its private variables renamed apart. Gluing along the identity wiring
of x1 gives the original F + C. On marked completed records, (F, a) and (C, c) glue when a and c agree on x1, and the
result is M(F, a) + M(C, c) with the shared unit merged and both original parts marked: exactly M(F + C, a + c). So
the spectrum of the glued original is {b(M(F, a) + M(C, c)) : a, c compatible}. b is the binary singleton-leaf count
of K28-01 at (L, D) = (1, 2).

Checks:
  * every fragment on {x1, x2} with at most three clauses of width at most two, and every such context on {x1, x3}:
    group fragments by (spectrum, projection of the models onto x1); count the groups that some context splits by the
    glued spectrum, and the number of distinct substitution behaviours (the glued spectra over all contexts) in each
    group; smallest witness;
  * the projection theorem on all these pairs: F + C is satisfiable iff the projections meet;
  * a record-level witness: equal b, equal interface value, a common context, different glued b;
  * arity k = 1, 2, 3: every nonempty relation R on k interface variables is the projection of its own CNF; the
    spectra of these CNFs, and how many relations share one spectrum (pigeonhole: unbounded in k).

Writes experiments/results/l28-05-glue/glue.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import options
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-05-glue'
BC = {}


def b(R):
    R = tuple(sorted(set(R)))
    if R not in BC:
        o = options(list(R))
        BC[R] = next(c for c in (1, 2, 3) if dpc(list(R), c, o, 1, 2))
    return BC[R]


def models(F):
    vs = sorted({abs(l) for c in F for l in c})
    for p in itertools.product((1, -1), repeat=len(vs)):
        a = dict(zip(vs, p))
        if all(any(a[abs(l)] * l > 0 for l in c) for c in F):
            yield a


def completed(F, a):
    return sorted(set(map(tuple, F)) | {(s * v,) for v, s in a.items()})


def spectrum(F):
    return tuple(sorted({b(completed(F, a)) for a in models(F)}))


def projection(F, xs=(1,)):
    return tuple(sorted({tuple(a[x] for x in xs) for a in models(F)}))


def fragments(priv):
    lits = [tuple(s * v for s, v in zip(sg, c)) for c in ((1,), (priv,), (1, priv))
            for sg in itertools.product((1, -1), repeat=len(c))]
    return [list(F) for k in range(1, 4) for F in itertools.combinations(lits, k)
            if 1 in {abs(l) for c in F for l in c} and projection(list(F))]


def arity_one():
    A, C = fragments(2), fragments(3)
    beh = {}
    proj_ok = True
    for F in A:
        row = []
        for G in C:
            s = spectrum(F + G)
            meet = bool(set(projection(F)) & set(projection(G)))
            proj_ok &= (s != ()) == meet
            row.append(s)
        beh[tuple(map(tuple, F))] = tuple(row)
    groups = {}
    for F in A:
        groups.setdefault((spectrum(F), projection(F)), []).append(tuple(map(tuple, F)))
    rows = []
    for (s, p), mem in sorted(groups.items()):
        rows.append(dict(spectrum=list(s), projection=[list(x) for x in p], fragments=len(mem),
                         substitution_behaviours=len({beh[F] for F in mem})))
    witness = None
    for (s, p), mem in sorted(groups.items()):
        for F1, F2 in itertools.combinations(sorted(mem, key=lambda F: (len(F), F)), 2):
            for j, G in enumerate(C):
                if beh[F1][j] != beh[F2][j]:
                    witness = dict(spectrum=list(s), projection=[list(x) for x in p], first=[list(c) for c in F1],
                                   second=[list(c) for c in F2], context=G, glued=[list(beh[F1][j]), list(beh[F2][j])])
                    break
            if witness:
                break
        if witness:
            break
    return dict(fragments=len(A), contexts=len(C), groups=rows, split_groups=sum(r['substitution_behaviours'] > 1 for r in rows),
                projection_theorem=proj_ok, witness=witness)


def record_witness():
    F1, a1 = [(1,)], {1: 1}
    F2, a2 = [(1, 2)], {1: 1, 2: -1}
    G, c = [(1, 3)], {1: 1, 3: 1}
    M1, M2, MC = completed(F1, a1), completed(F2, a2), completed(G, c)
    return dict(first=dict(records=M1, b=b(M1)), second=dict(records=M2, b=b(M2)), context=dict(records=MC, b=b(MC)),
                glued=[b(M1 + MC), b(M2 + MC)])


def relations(k):
    pts = list(itertools.product((1, -1), repeat=k))
    by_spec = {}
    for r in range(1, len(pts) + 1):
        for R in itertools.combinations(pts, r):
            F = [tuple(-s * (i + 1) for i, s in enumerate(p)) for p in pts if p not in R]
            if not F:
                key = 'all points: the empty CNF'
            else:
                assert set(projection(F, tuple(range(1, k + 1)))) == set(R)
                key = str(list(spectrum(F)))
            by_spec[key] = by_spec.get(key, 0) + 1
    return dict(k=k, relations=2 ** len(pts) - 1, per_spectrum=by_spec)


def main():
    one = arity_one()
    print(json.dumps({k: v for k, v in one.items() if k != 'groups'}), flush=True)
    rec = record_witness()
    print(json.dumps(rec), flush=True)
    rel = [relations(k) for k in (1, 2, 3)]
    print(json.dumps(rel), flush=True)
    out = dict(arity_one=one, record_witness=rec, relations=rel)
    ok = one['projection_theorem'] and one['split_groups'] > 0 and one['witness'] is not None
    ok &= rec['first']['b'] == rec['second']['b'] and rec['glued'][0] != rec['glued'][1]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'glue.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
