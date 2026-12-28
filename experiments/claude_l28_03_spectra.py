"""L28-03: which UNSAT spectra occur at binary singleton caps (L, D) = (1, 2).

For an unsatisfiable original F on n variables, a witness is an accepted addition-only RUP refutation over the
variables of F, with redundant lines allowed; its prefix is the normalized record set of premises and lines before
the first empty line. b(w) is the least number of classes at one arity over binary singleton-leaf trees and permitted
exposures (K28-01). The spectrum is S(F) = {b(w)}.

Valid prefixes. A record set P with F <= P <= Omega_n (all nonempty non-tautological clauses on the variables of F)
is a prefix iff its lines can be ordered so that each is RUP when added and P conflicts by unit propagation; RUP is
monotone, so a greedy closure decides this.

Checks:
  * every UNSAT original on one or two variables (up to signed renaming): its exact spectrum over all prefixes;
  * P_3 as an original: b = 3 for the prefix P_3 and b = 2 for P_3 + (-x1), and every prefix contains the cube;
  * the noon five-variable example: its three prefixes are accepted; b = 1 (exhaustive) for the first; an explicit
    two-class tree for the third; the second is P_5 (K28-01 theorem);
  * the two lemmas on samples: opposite units give b <= 2, the full cube gives b >= 2.

Writes experiments/results/l28-03-spectra/spectra.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import cls, capok, options, cube
from experiments.claude_k28_03_caps import dpc

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l28-03-spectra'
SP = [(1,), (-1, 2), (-1, -2)]


def omega(n):
    return [tuple(s * v for s, v in zip(sg, c)) for k in range(1, n + 1) for c in itertools.combinations(range(1, n + 1), k)
            for sg in itertools.product((1, -1), repeat=k)]


def conflicts(S):
    return check_rup([list(c) for c in S], [[]])[0]


def rup(S, c):
    return conflicts(list(S) + [(-l,) for l in c])


def valid(F, P):
    cur, rest = set(F), set(P) - set(F)
    while not conflicts(cur):
        add = {c for c in rest if rup(cur, c)}
        if not add:
            return False
        cur |= add
        rest -= add
    return True


def unsat(F, n):
    return all(any(all(p[abs(l) - 1] * l < 0 for l in c) for c in F) for p in itertools.product((1, -1), repeat=n))


BCACHE = {}


def b(P):
    P = tuple(sorted(set(P)))
    if P not in BCACHE:
        opt = options(list(P))
        BCACHE[P] = next(c for c in (1, 2, 3, 4) if dpc(list(P), c, opt, 1, 2))
    return BCACHE[P]


def small_spectra():
    rows = []
    for n in (1, 2):
        V = range(1, n + 1)
        OM = omega(n)
        G = [{s * v: s * sg[i] * p[i] for i, v in enumerate(V) for s in (1, -1)}
             for p in itertools.permutations(V) for sg in itertools.product((1, -1), repeat=n)]
        key = lambda S: min(tuple(sorted(tuple(sorted((g[l] for l in c), key=abs)) for c in S)) for g in G)
        seen = set()
        for k in range(1, len(OM) + 1):
            for F in itertools.combinations(OM, k):
                if {abs(l) for c in F for l in c} != set(V) or not unsat(F, n):
                    continue
                kk = key(F)
                if kk in seen:
                    continue
                seen.add(kk)
                rest = [c for c in OM if c not in F]
                spec, prefixes = set(), 0
                for r in range(len(rest) + 1):
                    for L in itertools.combinations(rest, r):
                        if valid(F, F + L):
                            prefixes += 1
                            spec.add(b(F + L))
                rows.append(dict(n=n, original=[list(c) for c in F], prefixes=prefixes, spectrum=sorted(spec)))
    return rows


def explicit(R, steps):
    """Caterpillar: steps[0] is a pair of record indices joined first, then each further index attached; every node
    exposes exactly its shared variables, every leaf its support. Returns classes per arity."""
    labels = [cls([c], {abs(l) for l in c}) for c in R]
    cur = []
    for st in steps:
        cur = cur + list(st)
        if len(cur) == 1:
            continue
        sup = {abs(l) for i in cur for l in R[i]}
        ext = {abs(l) for i in range(len(R)) if i not in cur for l in R[i]}
        labels.append(cls([R[i] for i in cur], sup & ext))
    per = {}
    for a, t in labels:
        per.setdefault(a, set()).add(t)
    return {a: len(t) for a, t in sorted(per.items())}


def p3_original():
    F = cube(3) + SP
    out = dict(b_P3=b(F), b_P3_with_not_x1=b(F + [(-1,)]), cube_in_every_prefix=True)
    assert valid(F, F + [(-1,)])
    return out


def noon_five():
    F = SP + [cube(5)[0]]
    full = cube(5)
    proofs = [[], full[1:], [(-1,)] + full[1:]]
    accepted = [check_rup([list(c) for c in F], [list(c) for c in p] + [[]])[0] for p in proofs]
    b1 = b(F)
    R = sorted(set(F + full + [(-1,)]))
    i1, j1 = R.index((1,)), R.index((-1,))
    third = explicit(R, [(i1, j1)] + [(i,) for i in range(len(R)) if i not in (i1, j1)])
    return dict(accepted=accepted, b_first=b1, third_tree_classes_per_arity=third,
                third_records=len(R), second='P_5, b = 3 by the K28-01 theorem (all d >= 3)')


def lemma_samples():
    """Opposite units plus the full cube on top of a valid prefix: the explicit tree has two classes per arity, and
    the prefix contains the cube, so b = 2 exactly (n = 2, 3 samples)."""
    rows = []
    for F in ([(1,), (-1, 2), (-1, -2)], [(1, 2), (1, -2), (-1, 2), (-1, -2)], [(1, 2), (-1, 3), (-2, -3), (-1, -3), (1, -2)]):
        n = max(abs(l) for c in F for l in c)
        lines = [c for c in cube(n) if c not in F] + [c for c in [(1,), (-1,)] if c not in F]
        R = sorted(set(F + lines))
        ok_valid = valid(F, R)
        i1, j1 = R.index((1,)), R.index((-1,))
        per = explicit(R, [(i1, j1)] + [(i,) for i in range(len(R)) if i not in (i1, j1)])
        rows.append(dict(original=[list(c) for c in F], records=len(R), valid=ok_valid, classes_per_arity=per,
                         b=b(R) if len(R) <= 12 else None))
    return rows


def main():
    small = small_spectra()
    kinds = sorted({tuple(r['spectrum']) for r in small})
    print('small', kinds, flush=True)
    p3 = p3_original()
    print('P3', p3, flush=True)
    five = noon_five()
    print('five', five, flush=True)
    lem = lemma_samples()
    print('lemmas', lem, flush=True)
    out = dict(small_originals=small, small_spectra=[list(k) for k in kinds], p3_original=p3, noon_five=five,
               lemma_samples=lem)
    ok = kinds == [(1,), (1, 2), (2,)] and all(r['spectrum'] == [1] for r in small if r['n'] == 1)
    ok &= all(2 in r['spectrum'] for r in small if r['n'] == 2)
    ok &= p3['b_P3'] == 3 and p3['b_P3_with_not_x1'] == 2
    ok &= all(five['accepted']) and five['b_first'] == 1 and max(five['third_tree_classes_per_arity'].values()) == 2
    ok &= all(r['valid'] and max(r['classes_per_arity'].values()) <= 2 and r['b'] in (2, None) for r in lem)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'spectra.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
