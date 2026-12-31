"""U31-06: is every incomparable pair of individual types observable after reoptimization?

Domain, suite and exact minima of U31-04 (imported unchanged): one or two private positions, cores of at most two
signed nonunits, both signs, both visibility rules (two private positions: tests X, Z, A, M). Two types s, t of one
(core, sign) are incomparable when neither transfers singly to the other (matching criterion), so each direction has
a single bad layout.
  * for every incomparable pair: the tests with b_s < b_t and with b_s > b_t; observable when some test separates;
  * the T31-05 pair (x v a v b), (-x v a v b) with one versus two true private literals, as a named case;
  * for unresolved pairs with one private position, the wider context search of U31-04 / U31-05;
  * direction profile: pairs separated in both directions, in one direction only, or not at all.

Writes experiments/results/u31-06-incomparable/incomparable.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_u31_04_detect import Struct, cores, suite, compatible, complete, score, ren, signed_perms
from experiments.claude_u31_05_greatest import wider_contexts

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-06-incomparable'


NAMED = list(min(ren([(1, 2, 3), (-1, 2, 3)], s) for s in signed_perms((2, 3))))


def main():
    data, ok = {}, True
    for priv in ((2,), (2, 3)):
        tests = suite(2 + len(priv))
        if len(priv) == 2:
            tests = {n: G for n, G in tests.items() if n in ('X', 'Z', 'A', 'M')}
        res = {}
        for beta in (1, -1):
            for vis in ('local', 'strict'):
                tot = dict(incomparable=0, comparable=0, separated=0, both_directions=0, one_direction=0,
                           unresolved=[], wider=[], named=None)
                for core in cores(priv):
                    st = Struct(core, beta, priv)
                    n = len(st.types)
                    if n < 2:
                        continue
                    names = [m for m, G in tests.items() if compatible(G, beta)]
                    sc = {(t, m): score(st.records(t) + complete(tests[m]), vis) for t in range(n) for m in names}
                    for s, t in itertools.combinations(range(n), 2):
                        if st.transfers(s, {t}) or st.transfers(t, {s}):
                            tot['comparable'] += 1
                            continue
                        tot['incomparable'] += 1
                        lt = [m for m in names if sc[(s, m)] < sc[(t, m)]]
                        gt = [m for m in names if sc[(s, m)] > sc[(t, m)]]
                        if lt or gt:
                            tot['separated'] += 1
                            tot['both_directions'] += bool(lt and gt)
                            tot['one_direction'] += bool(lt) != bool(gt)
                        else:
                            u = dict(core=[list(c) for c in core], s=list(st.types[s]), t=list(st.types[t]))
                            tot['unresolved'].append(u)
                            if len(priv) == 1:
                                found = [G for G in wider_contexts(beta)
                                         if score(st.records(s) + complete(G), vis) !=
                                         score(st.records(t) + complete(G), vis)]
                                tot['wider'].append(dict(u, contexts=len(wider_contexts(beta)),
                                                         separating=[[list(c) for c in G] for G in found[:3]],
                                                         separating_count=len(found)))
                        if len(priv) == 2 and list(core) == NAMED:
                            tot['named'] = dict(s=list(st.types[s]), t=list(st.types[t]), lt=lt, gt=gt)
                tot['unresolved'].sort(key=lambda u: (len(u['core']), u['core']))
                tot['unresolved_count'] = len(tot['unresolved'])
                tot['unresolved'] = tot['unresolved'][:5]
                res[f'beta{beta}_{vis}'] = tot
                print(len(priv), beta, vis, {k: v for k, v in tot.items() if k != 'unresolved'}, flush=True)
        data[f'private{len(priv)}'] = dict(tests=sorted(tests), results=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'incomparable.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
