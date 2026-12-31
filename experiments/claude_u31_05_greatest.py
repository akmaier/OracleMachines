"""U31-05: does the greatest score determine D?

Same domain, fibres and context suite as U31-04 (imported unchanged): one or two private positions, cores of at most
two signed nonunits, pins on the private positions, singleton leaves and binary joins, both signs and both
visibility rules; with two private positions the suite is X, Z, A, M.
  D(S) = S u {t : some s in S has s -> {t}} (single transfers by the matching criterion).
  * for every pair of fibres with D(A) != D(B): resolved when some test gives different greatest scores (max over the
    fibre of the exact minimum); as a soundness check, pairs with D(A) = D(B) must never differ in greatest score;
  * cross-tabulation with the lower question of U31-04: whether C also differs and whether the least scores already
    separate the pair;
  * for the smallest unresolved pairs with one private position, the wider context search of U31-04 (at most three
    nonunits on x and one fresh position, at most two on x and two fresh positions) for a context separating the
    greatest scores.

Writes experiments/results/u31-05-greatest/greatest.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_u31_04_detect import Struct, cores, suite, compatible, complete, score

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-05-greatest'


def D(st, S):
    return frozenset(S) | frozenset(t for t in range(len(st.types)) for s in S if s != t and st.transfers(s, {t}))


def wider_contexts(beta):
    out = []
    for vs, mk in (([1, 3], 3), ([1, 3, 4], 2)):
        nus = []
        for w in range(2, len(vs) + 1):
            for S in itertools.combinations(vs, w):
                for sg in itertools.product((1, -1), repeat=w):
                    c = tuple(x * v for x, v in zip(sg, S))
                    if any(l == beta or abs(l) > 1 and l > 0 for l in c):
                        nus.append(c)
        for k in range(mk + 1):
            out += [list(G) for G in itertools.combinations(nus, k)]
    return out


def main():
    data, ok = {}, True
    for priv in ((2,), (2, 3)):
        tests = suite(2 + len(priv))
        if len(priv) == 2:
            tests = {n: G for n, G in tests.items() if n in ('X', 'Z', 'A', 'M')}
        res = {}
        for beta in (1, -1):
            for vis in ('local', 'strict'):
                tot = dict(pairs_unequal_D=0, resolved=0, unresolved=[], equal_D_pairs=0, equal_D_but_greatest_differ=0,
                           unequal_D_and_unequal_C=0, lower_already_separates=0, only_lower_separates=0,
                           wider=[])
                for core in cores(priv):
                    st = Struct(core, beta, priv)
                    if not st.types:
                        continue
                    fib = st.fibres()
                    keys = sorted(fib, key=lambda f: (len(f), sorted(f)))
                    Ds = {f: D(st, f) for f in keys}
                    Cs = {f: st.C(f) for f in keys}
                    names = [n for n, G in tests.items() if compatible(G, beta)]
                    sc = {(t, n): score(st.records(t) + complete(tests[n]), vis)
                          for t in range(len(st.types)) for n in names}
                    for A, B in itertools.combinations(keys, 2):
                        ga = {n: max(sc[(t, n)] for t in A) for n in names}
                        gb = {n: max(sc[(t, n)] for t in B) for n in names}
                        la = {n: min(sc[(t, n)] for t in A) for n in names}
                        lb = {n: min(sc[(t, n)] for t in B) for n in names}
                        if Ds[A] == Ds[B]:
                            tot['equal_D_pairs'] += 1
                            tot['equal_D_but_greatest_differ'] += ga != gb
                            continue
                        tot['pairs_unequal_D'] += 1
                        tot['unequal_D_and_unequal_C'] += Cs[A] != Cs[B]
                        tot['lower_already_separates'] += la != lb
                        if ga != gb:
                            tot['resolved'] += 1
                        else:
                            tot['only_lower_separates'] += la != lb
                            u = dict(core=[list(c) for c in core], pins=[list(fib[A]), list(fib[B])],
                                     A=[list(st.types[t]) for t in sorted(A)], B=[list(st.types[t]) for t in sorted(B)],
                                     DA=sorted(Ds[A]), DB=sorted(Ds[B]), C_differs=Cs[A] != Cs[B],
                                     least_separated=la != lb)
                            tot['unresolved'].append(u)
                            if len(priv) == 1:
                                found = []
                                for G in wider_contexts(beta):
                                    s = {t: score(st.records(t) + complete(G), vis) for t in A | B}
                                    if max(s[t] for t in A) != max(s[t] for t in B):
                                        found.append([list(c) for c in G])
                                tot['wider'].append(dict(core=u['core'], pins=u['pins'],
                                                         contexts=len(wider_contexts(beta)), separating=found[:3],
                                                         separating_count=len(found)))
                tot['unresolved'].sort(key=lambda u: (len(u['core']), len(u['A']) + len(u['B'])))
                tot['unresolved_count'] = len(tot['unresolved'])
                tot['unresolved'] = tot['unresolved'][:5]
                ok &= tot['equal_D_but_greatest_differ'] == 0
                res[f'beta{beta}_{vis}'] = tot
                print(len(priv), beta, vis, {k: v for k, v in tot.items() if k not in ('unresolved',)}, flush=True)
        data[f'private{len(priv)}'] = dict(tests=sorted(tests), results=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'greatest.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
