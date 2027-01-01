"""J01-05: can two actual originals differ even under the coarser closures?

The coarser relation t ~> E (midnight review, Section 1): for every rooted binary tree over the core slots, one
support-preserving placement of some member of E has rooted full tables (x fixed with its sign) and internal counts
equal to the source at every node. Decided by the J01-04 programme (imported unchanged, condition 'C') on the pooled
placements of all members of E. C#(S) = {t : t ~> S}, D#(S) = S u {t : some s in S has s ~> {t}}.

Domain, fibres, suite and exact minima of U31-04 (imported unchanged): one or two private positions, cores of at
most two signed nonunits, pins on the private positions, both signs, local and strict (two private positions: tests
X, Z, A, M). For every pair of fibres:
  * least endpoint: if C#(A) != C#(B), resolved when some test gives different least scores;
  * greatest endpoint: if D#(A) != D#(B), resolved when some test gives different greatest scores;
  * soundness: equal C# never gives different least scores, equal D# never different greatest scores;
  * for resolved pairs the separating test is recorded; its values are exact decisions over all groupings.

Writes experiments/results/j01-05-coarse/coarse.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_u31_04_detect import Struct, cores, suite, compatible, complete, score
from experiments.claude_w31_01_trade import placements
from experiments.claude_j01_04_capacity import all_trees

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-05-coarse'


def coarse(st, t, E):
    if t in E:
        return True
    src = st.records(t)
    privs = list(st.priv)
    pl = []
    for e in sorted(E):
        pl += placements(src, privs, st.records(e))
    pl = sorted(set(pl))
    return bool(pl) and all_trees(src, pl, 'C')


def main():
    data, ok = {}, True
    for priv in ((2,), (2, 3)):
        tests = suite(2 + len(priv))
        if len(priv) == 2:
            tests = {n: G for n, G in tests.items() if n in ('X', 'Z', 'A', 'M')}
        res = {}
        for beta in (1, -1):
            for vis in ('local', 'strict'):
                tot = dict(least=dict(pairs=0, resolved=0, examples=[]), greatest=dict(pairs=0, resolved=0, examples=[]),
                           soundness_failures=0, unresolved_least=[], unresolved_greatest=[])
                for core in cores(priv):
                    st = Struct(core, beta, priv)
                    n = len(st.types)
                    if not n:
                        continue
                    fib = st.fibres()
                    keys = sorted(fib, key=lambda f: (len(f), sorted(f)))
                    memo = {}

                    def rel(t, E):
                        k = (t, frozenset(E))
                        if k not in memo:
                            memo[k] = coarse(st, t, E)
                        return memo[k]
                    Cs = {f: frozenset(t for t in range(n) if rel(t, f)) for f in keys}
                    Ds = {f: frozenset(f) | frozenset(t for t in range(n) for s in f if s != t and rel(s, {t})) for f in keys}
                    names = [m for m, G in tests.items() if compatible(G, beta)]
                    sc = {(t, m): score(st.records(t) + complete(tests[m]), vis) for t in range(n) for m in names}
                    for A, B in itertools.combinations(keys, 2):
                        la = {m: min(sc[(t, m)] for t in A) for m in names}
                        lb = {m: min(sc[(t, m)] for t in B) for m in names}
                        ga = {m: max(sc[(t, m)] for t in A) for m in names}
                        gb = {m: max(sc[(t, m)] for t in B) for m in names}
                        desc = dict(core=[list(c) for c in core], pins=[list(fib[A]), list(fib[B])],
                                    A=[list(st.types[t]) for t in sorted(A)], B=[list(st.types[t]) for t in sorted(B)])
                        if Cs[A] == Cs[B]:
                            tot['soundness_failures'] += la != lb
                        else:
                            tot['least']['pairs'] += 1
                            sep = [m for m in names if la[m] != lb[m]]
                            if sep:
                                tot['least']['resolved'] += 1
                                if len(tot['least']['examples']) < 3:
                                    tot['least']['examples'].append(dict(desc, test=sep[0], values=[la[sep[0]], lb[sep[0]]]))
                            else:
                                tot['unresolved_least'].append(desc)
                        if Ds[A] == Ds[B]:
                            tot['soundness_failures'] += ga != gb
                        else:
                            tot['greatest']['pairs'] += 1
                            sep = [m for m in names if ga[m] != gb[m]]
                            if sep:
                                tot['greatest']['resolved'] += 1
                                if len(tot['greatest']['examples']) < 3:
                                    tot['greatest']['examples'].append(dict(desc, test=sep[0], values=[ga[sep[0]], gb[sep[0]]]))
                            else:
                                tot['unresolved_greatest'].append(desc)
                for k in ('unresolved_least', 'unresolved_greatest'):
                    tot[k].sort(key=lambda u: (len(u['core']), len(u['A']) + len(u['B'])))
                    tot[k + '_count'] = len(tot[k])
                    tot[k] = tot[k][:5]
                ok &= tot['soundness_failures'] == 0
                res[f'beta{beta}_{vis}'] = tot
                print(len(priv), beta, vis, dict(least=(tot['least']['pairs'], tot['least']['resolved']),
                                                 greatest=(tot['greatest']['pairs'], tot['greatest']['resolved']),
                                                 sound=tot['soundness_failures']), flush=True)
        data[f'private{len(priv)}'] = dict(tests=sorted(tests), results=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'coarse.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
