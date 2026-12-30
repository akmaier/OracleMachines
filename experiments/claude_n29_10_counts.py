"""N29-10: independent audit of the December 29 morning counts (one private variable, L = 1, D = 2).

  * domain: all 4 + 256 normalized clause sets on declared variables {1} or {1, 2} (clauses of width 1 or 2);
    for each satisfiable one and each model, the completed record set (original plus model units, merged), with x
    flipped to positive per boundary value and the private variable flipped to positive. Checks: every completed type
    is one of the nine X, U, B, I, P, BI, BP, IP, BIP; 98 satisfiable presentations; 28 families (pairs of fibres);
    the only multi-type fibre is {B, I}; unused declared variables and signed flips create no further type;
  * minima: an exact decision of b = 1 for local exposure (the N29-09 procedure, imported) and an independent strict
    variant written here (states carry the node exposure; each parent exposure must lie in the union of the children's
    exposures), for the nine types on the seven morning tests X, Z, A, M, Q, S, R; compared with the published tables
    (section 3 of the morning review), entry by entry.

Writes experiments/results/n29-10-counts/counts.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import one_table, cid

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/n29-10-counts'

TYPES = {'X': [(1,)], 'U': [(1,), (2,)]}
for name, cl in (('B', [(1, 2)]), ('I', [(1, -2)]), ('P', [(-1, 2)]), ('BI', [(1, 2), (1, -2)]),
                 ('BP', [(1, 2), (-1, 2)]), ('IP', [(1, -2), (-1, 2)]), ('BIP', [(1, 2), (1, -2), (-1, 2)])):
    TYPES[name] = [(1,), (2,)] + cl
TESTS = {'X': [], 'Z': [(1, 3)], 'A': [(1, 3, 4)], 'M': [(-1, 3, 4)], 'Q': [(1, 3, 4, 5, 6)],
         'S': [(1, 3, 4, 5), (1, -6)], 'R': [(1, -3, -4, -5), (-1, 6)]}
# published (morning review, section 3): {test: {type: (local, strict)}}
PUB = {'X': {'X': (1, 1), 'U': (1, 1), 'I': (1, 1), 'P': (1, 1), 'B': (2, 2), 'BP': (2, 2), 'BI': (2, 2),
             'IP': (2, 2), 'BIP': (2, 2)},
       'Z': {'X': (2, 2), 'U': (1, 2), 'I': (1, 1), 'P': (1, 1), 'B': (2, 2), 'BP': (2, 2), 'BI': (1, 1),
             'IP': (1, 1), 'BIP': (1, 1)},
       'A': {'X': (2, 2), 'U': (1, 1), 'I': (2, 2), 'P': (2, 2)},
       'M': {'U': (1, 1), 'I': (1, 2), 'P': (2, 2)},
       'Q': {'B': (2, 2), 'BP': (1, 1), 'BI': (1, 1), 'IP': (1, 1), 'BIP': (2, 2)},
       'S': {'I': (1, 2), 'P': (1, 1)},
       'R': {'BI': (1, 1), 'IP': (1, 2)}}


def one_table_strict(R):
    R = sorted(set(map(tuple, R))); n = len(R)
    V = [frozenset(abs(l) for l in c) for c in R]
    full = (1 << n) - 1
    sh_of, ex_of = {}, {}
    for mask in range(1, 1 << n):
        ins = [i for i in range(n) if mask >> i & 1]
        sup = frozenset().union(*(V[i] for i in ins))
        out = frozenset().union(*(V[i] for i in range(n) if not mask >> i & 1)) if mask != full else frozenset()
        sh_of[mask], ex_of[mask] = sup & out, sorted(sup - out)

    def options(mask, allowed):
        ins = [i for i in range(n) if mask >> i & 1]
        sh = sh_of[mask]
        if not sh <= allowed:
            return []
        extra = [v for v in ex_of[mask] if v in allowed]
        res = []
        for k in range(len(extra) + 1):
            for add in itertools.combinations(extra, k):
                xs = sorted(sh | set(add))
                res.append((frozenset(xs), (len(xs), cid(tab([R[i] for i in ins], xs), xs))))
        return res

    def okst(st):
        d = {}
        for a, c in st:
            if d.setdefault(a, c) != c:
                return False
        return True

    res = {}
    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        if mask & (mask - 1) == 0:
            sup = frozenset().union(*(V[i] for i in range(n) if mask >> i & 1))
            res[mask] = {(frozenset([c]), xs) for xs, c in options(mask, sup)}
            continue
        low, sub, cand = mask & -mask, (mask - 1) & mask, set()
        while sub:
            if sub & low:
                for a, ea in res[sub]:
                    for b, eb in res[mask ^ sub]:
                        u = a | b
                        if okst(u):
                            for xs, c in options(mask, ea | eb):
                                if okst(u | {c}):
                                    cand.add((u | {c}, xs))
            sub = (sub - 1) & mask
        byx = {}
        for s, xs in sorted(cand, key=lambda t: len(t[0])):
            lst = byx.setdefault(xs, [])
            if not any(t <= s for t in lst):
                lst.append(s)
        res[mask] = {(s, xs) for xs, lst in byx.items() for s in lst}
    return bool(res[full])


def domain():
    def norm(rs):
        return frozenset(tuple(sorted(c, key=abs)) for c in rs)
    types = {name: norm(r) for name, r in TYPES.items()}
    inv = {v: k for k, v in types.items()}
    pres, sat, fams, bad = 0, 0, set(), []
    multi = set()
    for nv in (1, 2):
        lits = [l for v in range(1, nv + 1) for l in (v, -v)]
        cls = [(l,) for l in lits] + ([c for c in itertools.product((1, -1), (2, -2))] if nv == 2 else [])
        for k in range(len(cls) + 1):
            for F in itertools.combinations(cls, k):
                pres += 1
                fib = {1: set(), -1: set()}
                for a in itertools.product((1, -1), repeat=nv):
                    val = {v + 1: a[v] for v in range(nv)}
                    if not all(any(val[abs(l)] * (1 if l > 0 else -1) > 0 for l in c) for c in F):
                        continue
                    comp = set(F) | {(val[v] * v,) for v in val}
                    sx, sy = val[1], val.get(2, 1)
                    flip = lambda l: (l * sx if abs(l) == 1 else l * sy)
                    t = norm([tuple(flip(l) for l in c) for c in comp])
                    if t not in inv:
                        bad.append(sorted(t))
                    fib[val[1]].add(inv.get(t, 'NEW'))
                if fib[1] or fib[-1]:
                    sat += 1
                    for f in fib.values():
                        if len(f) > 1:
                            multi.add(tuple(sorted(f)))
                    fams.add((tuple(sorted(fib[1])), tuple(sorted(fib[-1]))))
    sizes = {}
    for a, b in fams:
        key = tuple(sorted((len(a), len(b))))
        sizes[str(key)] = sizes.get(str(key), 0) + 1
    return dict(presentations=pres, satisfiable=sat, families=len(fams), new_types=len(bad),
                multi_fibres=[list(m) for m in sorted(multi)], fibre_size_pairs=sizes)


def main():
    dom = domain()
    print(json.dumps(dom, sort_keys=True), flush=True)
    vals, diffs = {}, []
    for t, recs in TESTS.items():
        ctx_units = [(v,) for v in sorted({abs(l) for c in recs for l in c} | {1}) if v != 2]
        for name in PUB[t]:
            H = TYPES[name] + ctx_units + recs
            loc = 1 if one_table(H) else 2
            st = 1 if one_table_strict(H) else 2
            vals[f'{t}.{name}'] = [loc, st]
            if (loc, st) != PUB[t][name]:
                diffs.append([t, name, [loc, st], list(PUB[t][name])])
            print(t, name, loc, st, flush=True)
    ok = dom['presentations'] == 260 and dom['satisfiable'] == 98 and dom['families'] == 28
    ok &= dom['new_types'] == 0 and dom['multi_fibres'] == [['B', 'I']] and not diffs
    data = dict(domain=dom, minima=vals, differences=diffs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'counts.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
