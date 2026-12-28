"""L28-15: is the private variable count enough information? (strict binary singleton caps)

Observer: L = 1, binary joins, strict parent visibility (a node exposes every variable shared with its exterior,
at most its support, and, for a join, only variables exposed by one of its children; the root may expose any
subset allowed by that rule). b is the least number of signed G27-01 table classes at one arity.

Fragments: satisfiable originals with interface x1 and exactly k private variables, every one occurring; the
completed records M(F, a) carry a unit on every variable. Contexts: satisfiable originals on x1 and one fresh
private variable, at most three clauses of width at most two. The glued spectrum is computed over every model.

For k = 1 (fragments with at most three clauses of width at most two on {x1, x2}) the module groups fragments by
(projection on x1, strict spectrum) and reports, for every group, the number of distinct strict substitution
behaviours over all contexts, and the smallest separated pair.

Writes experiments/results/l28-15-count/count.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls, capok, minimize

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-15-count'
BC = {}


def strict_b(R):
    """Least cap with a strict binary singleton-leaf tree."""
    R = tuple(sorted(set(R)))
    if R in BC:
        return BC[R]
    n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    sup = {}
    sh = {}
    for m in range(1, 1 << n):
        s = frozenset().union(*(V[i] for i in range(n) if m >> i & 1))
        o = frozenset().union(*(V[i] for i in range(n) if not m >> i & 1)) if m != full else frozenset()
        sup[m], sh[m] = s, s & o
    TC = {}

    def lab(m, E):
        if (m, E) not in TC:
            TC[(m, E)] = cls([R[i] for i in range(n) if m >> i & 1], set(E))
        return TC[(m, E)]

    for cap in (1, 2, 3):
        caps = {None: cap}
        st = {}
        for m in sorted(range(1, 1 << n), key=lambda x: bin(x).count('1')):
            out = {}
            if m & (m - 1) == 0:
                extra = sorted(sup[m] - sh[m])
                for k in range(len(extra) + 1):
                    for a in itertools.combinations(extra, k):
                        E = sh[m] | frozenset(a)
                        out.setdefault(E, []).append(frozenset([lab(m, E)]))
            else:
                low, sub = m & -m, (m - 1) & m
                while sub:
                    if sub & low:
                        for E1, S1 in st[sub].items():
                            for E2, S2 in st[m ^ sub].items():
                                vis = (E1 | E2) & sup[m]
                                if not sh[m] <= vis:
                                    continue
                                extra = sorted(vis - sh[m])
                                pairs = [a | b for a in S1 for b in S2 if capok(a | b, caps)]
                                if not pairs:
                                    continue
                                for k in range(len(extra) + 1):
                                    for x in itertools.combinations(extra, k):
                                        E = sh[m] | frozenset(x)
                                        c = lab(m, E)
                                        for u in pairs:
                                            if capok(u | {c}, caps):
                                                out.setdefault(E, []).append(u | {c})
                    sub = (sub - 1) & m
            st[m] = {E: minimize(v) for E, v in out.items()}
        if st[full]:
            BC[R] = cap
            return cap
    raise AssertionError('three always suffice')


def models(F):
    vs = sorted({abs(l) for c in F for l in c})
    for p in itertools.product((1, -1), repeat=len(vs)):
        a = dict(zip(vs, p))
        if all(any(a[abs(l)] * l > 0 for l in c) for c in F):
            yield a


def spectrum(F):
    return tuple(sorted({strict_b(sorted(set(map(tuple, F)) | {(s * v,) for v, s in a.items()})) for a in models(F)}))


def projection(F):
    return tuple(sorted({a[1] for a in models(F)}))


def fragments(priv):
    lits = [tuple(s * v for s, v in zip(sg, c)) for c in ((1,), (priv,), (1, priv))
            for sg in itertools.product((1, -1), repeat=len(c))]
    return [list(F) for k in range(1, 4) for F in itertools.combinations(lits, k)
            if {abs(l) for c in F for l in c} == {1, priv} and projection(list(F))]


def contexts(priv):
    lits = [tuple(s * v for s, v in zip(sg, c)) for c in ((1,), (priv,), (1, priv))
            for sg in itertools.product((1, -1), repeat=len(c))]
    return [list(F) for k in range(1, 4) for F in itertools.combinations(lits, k)
            if 1 in {abs(l) for c in F for l in c} and projection(list(F))]


def main():
    A, C = fragments(2), contexts(3)
    beh = {tuple(map(tuple, F)): tuple(spectrum(F + G) for G in C) for F in A}
    groups = {}
    for F in A:
        groups.setdefault((projection(F), spectrum(F)), []).append(tuple(map(tuple, F)))
    rows, witness = [], None
    for (p, s), mem in sorted(groups.items()):
        rows.append(dict(projection=list(p), spectrum=list(s), fragments=len(mem),
                         strict_behaviours=len({beh[F] for F in mem})))
        if witness is None:
            for F1, F2 in itertools.combinations(sorted(mem, key=lambda F: (len(F), F)), 2):
                j = next((j for j in range(len(C)) if beh[F1][j] != beh[F2][j]), None)
                if j is not None:
                    witness = dict(first=[list(c) for c in F1], second=[list(c) for c in F2], context=C[j],
                                   glued=[list(beh[F1][j]), list(beh[F2][j])], projection=list(p), spectrum=list(s))
                    break
    out = dict(private_variables=1, fragments=len(A), contexts=len(C), groups=rows, witness=witness)
    print(json.dumps(out), flush=True)
    ok = witness is not None
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'count.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
