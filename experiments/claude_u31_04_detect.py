"""U31-04: are all differences in C detectable on small actual originals?

Domain: boundary x = 1 and one private position (2) or two (2, 3); a core is a set of at most two signed nonunits of
width >= 2 on these positions, up to signed renaming of the private positions; singleton leaves and binary joins.
At each sign the types are the completed models (core, (beta), model units) up to signed automorphisms of the core;
originals pin x to beta and each private position to +, - or free, and their fibres are compared.

  * C(S) = S u {t : t -> S} by the matching criterion (all placements: every reversal set whose result is a type
    of S);
  * least scores: for every type and every context of the suite, the exact minimum (N29-09 local, N29-10 strict);
    the suite is the morning tests X, Z, A, M, Q, S, R on fresh positions above the private ones with positive fresh
    units (with two private positions only X, Z, A, M), each used at the signs where it is satisfiable with x = beta;
  * for every pair of fibres with C(A) != C(B): resolved when some test gives different least scores; unresolved
    pairs are listed, the smallest first (private positions, nonunits, fibre sizes); as a soundness check, pairs
    with C(A) = C(B) must never have different least scores;
  * for the smallest unresolved pair, a wider context search (see wider()).

Writes experiments/results/u31-04-detect/detect.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-04-detect'


def suite(base):
    f, g, h, i = base, base + 1, base + 2, base + 3
    return {'X': [], 'Z': [(1, f)], 'A': [(1, f, g)], 'M': [(-1, f, g)], 'Q': [(1, f, g, h, i)],
            'S': [(1, f, g, h), (1, -i)], 'R': [(1, -f, -g, -h), (-1, i)]}


def compatible(G, beta):
    return all(any(l == beta or abs(l) > 1 and l > 0 for l in c) for c in G)


def complete(G):
    fresh = sorted({abs(l) for c in G for l in c} - {1})
    return [(v,) for v in fresh] + list(G)


def ren(recs, sig):
    out = []
    for c in recs:
        out.append(tuple(sorted((l if abs(l) == 1 else (sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in c), key=abs)))
    return tuple(sorted(set(out)))


def signed_perms(priv):
    return [dict((p, s * q) for p, q, s in zip(priv, perm, sg))
            for perm in itertools.permutations(priv) for sg in itertools.product((1, -1), repeat=len(priv))]


def cores(priv):
    vs = [1] + list(priv)
    nus = []
    for w in range(2, len(vs) + 1):
        for S in itertools.combinations(vs, w):
            for sg in itertools.product((1, -1), repeat=w):
                nus.append(tuple(s * v for s, v in zip(sg, S)))
    sigs = signed_perms(priv)
    seen, out = set(), []
    for m in (0, 1, 2):
        for G in itertools.combinations(nus, m):
            k = min(ren(G, s) for s in sigs)
            if k not in seen:
                seen.add(k)
                out.append([tuple(c) for c in k])
    return out


def sat(core, beta, val):
    return all(any((l == beta) if abs(l) == 1 else (val[abs(l)] * (1 if l > 0 else -1) > 0) for l in c) for c in core)


class Struct:
    def __init__(self, core, beta, priv):
        self.core, self.beta, self.priv = core, beta, priv
        key = ren(core, {p: p for p in priv})
        auts = [s for s in signed_perms(priv) if ren(core, s) == key]
        self.models = [dict(zip(priv, b)) for b in itertools.product((1, -1), repeat=len(priv))
                       if sat(core, beta, dict(zip(priv, b)))]

        def image(v, s):
            out = {}
            for p in priv:
                out[abs(s[p])] = v[p] * (1 if s[p] > 0 else -1)
            return tuple(out[p] for p in priv)
        self.type_of = [min(image(v, s) for s in auts) for v in self.models]
        self.types = sorted(set(self.type_of))
        self.idx = {t: i for i, t in enumerate(self.types)}
        lab = {tuple(v[p] for p in priv): self.idx[t] for v, t in zip(self.models, self.type_of)}
        self.place = {}
        for t in self.types:
            v = dict(zip(priv, t))
            sig = {p: (p if v[p] > 0 else -p) for p in priv}
            ocore = list(ren(core, sig))
            pl = {}
            for k in range(1, len(priv) + 1):
                for T in itertools.combinations(priv, k):
                    w = tuple(-v[p] if p in T else v[p] for p in priv)
                    if w in lab:
                        pl.setdefault(lab[w], []).append(frozenset(T))
            self.place[self.idx[t]] = (ocore, pl)

    def transfers(self, i, X):
        if i in X:
            return True
        ocore, pl = self.place[i]
        F = [T for j in X for T in pl.get(j, [])]
        if not F:
            return False
        P = frozenset(p for p in self.priv if all(l > 0 for c in ocore for l in c if abs(l) == p))
        edges = [[abs(l) for l in c if abs(l) in P] for c in ocore]
        Ms = set()

        def go(k, used):
            if k == len(edges):
                Ms.add(frozenset(used))
                return
            go(k + 1, used)
            for p in edges[k]:
                if p not in used:
                    go(k + 1, used | {p})
        go(0, frozenset())
        return all(any(T <= P and not (T & M) for T in F) for M in Ms)

    def C(self, S):
        return frozenset(t for t in range(len(self.types)) if self.transfers(t, S))

    def fibres(self):
        out = {}
        for pins in itertools.product((1, -1, 0), repeat=len(self.priv)):
            f = frozenset(self.idx[t] for v, t in zip(self.models, self.type_of)
                          if all(q == 0 or v[p] == q for p, q in zip(self.priv, pins)))
            if f:
                out.setdefault(f, pins)
        return out

    def records(self, t):
        v = dict(zip(self.priv, self.types[t]))
        return list(self.core) + [(self.beta,)] + [((p,) if v[p] > 0 else (-p,)) for p in self.priv]


MEMO = {}


def score(R, vis):
    key = (tuple(sorted(set(map(tuple, R)))), vis)
    if key not in MEMO:
        MEMO[key] = 1 if (one_table if vis == 'local' else one_table_strict)(list(key[0])) else 2
    return MEMO[key]


def wider(beta):
    """The smallest unresolved pair: core (beta v -p) at sign beta, fibres {T_p} and {T_-p, T_p}. Search every
    compatible context of at most three nonunits on x and one fresh position and at most two on x and two fresh
    positions, both visibility rules, for b(T_-p) < b(T_p) (the only order that separates the least scores)."""
    st = Struct([(beta, -2)], beta, (2,))
    lo, hi = st.idx[(-1,)], st.idx[(1,)]
    found, n = [], 0
    for vs, mk in (([1, 3], 3), ([1, 3, 4], 2)):
        nus = []
        for w in range(2, len(vs) + 1):
            for S in itertools.combinations(vs, w):
                for sg in itertools.product((1, -1), repeat=w):
                    c = tuple(x * v for x, v in zip(sg, S))
                    if any(l == beta or abs(l) > 1 and l > 0 for l in c):
                        nus.append(c)
        for k in range(mk + 1):
            for G in itertools.combinations(nus, k):
                for vis in ('local', 'strict'):
                    n += 1
                    if score(st.records(lo) + complete(list(G)), vis) < score(st.records(hi) + complete(list(G)), vis):
                        found.append(dict(context=[list(c) for c in G], visibility=vis))
    return dict(core=[[beta, -2]], decisions=n, separating=found)


def main():
    data, ok = {}, True
    data['smallest_wider_search'] = {f'beta{b}': wider(b) for b in (1, -1)}
    print('wider', data['smallest_wider_search'], flush=True)
    for priv in ((2,), (2, 3)):
        tests = suite(2 + len(priv))
        if len(priv) == 2:          # the 4- and 5-fresh tests Q, S, R take minutes per strict decision here
            tests = {n: G for n, G in tests.items() if n in ('X', 'Z', 'A', 'M')}
        res = {}
        for beta in (1, -1):
            for vis in ('local', 'strict'):
                tot = dict(pairs_unequal_C=0, resolved=0, unresolved=[], equal_C_pairs=0, equal_C_but_scores_differ=0)
                for core in cores(priv):
                    st = Struct(core, beta, priv)
                    if not st.types:
                        continue
                    fib = st.fibres()
                    keys = sorted(fib, key=lambda f: (len(f), sorted(f)))
                    Cs = {f: st.C(f) for f in keys}
                    names = [n for n, G in tests.items() if compatible(G, beta)]
                    sc = {(t, n): score(st.records(t) + complete(tests[n]), vis)
                          for t in range(len(st.types)) for n in names}
                    for A, B in itertools.combinations(keys, 2):
                        la = {n: min(sc[(t, n)] for t in A) for n in names}
                        lb = {n: min(sc[(t, n)] for t in B) for n in names}
                        if Cs[A] == Cs[B]:
                            tot['equal_C_pairs'] += 1
                            tot['equal_C_but_scores_differ'] += la != lb
                            continue
                        tot['pairs_unequal_C'] += 1
                        if la != lb:
                            tot['resolved'] += 1
                        else:
                            tot['unresolved'].append(dict(core=[list(c) for c in core], pins=[list(fib[A]), list(fib[B])],
                                                          A=[list(st.types[t]) for t in sorted(A)],
                                                          B=[list(st.types[t]) for t in sorted(B)],
                                                          CA=sorted(Cs[A]), CB=sorted(Cs[B])))
                tot['unresolved'].sort(key=lambda u: (len(u['core']), len(u['A']) + len(u['B'])))
                tot['unresolved_count'] = len(tot['unresolved'])
                tot['unresolved'] = tot['unresolved'][:5]
                ok &= tot['equal_C_but_scores_differ'] == 0
                res[f'beta{beta}_{vis}'] = tot
                print(len(priv), beta, vis, {k: v for k, v in tot.items() if k != 'unresolved'}, flush=True)
        data[f'private{len(priv)}'] = dict(tests=sorted(tests), cores=len(cores(priv)), results=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'detect.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
