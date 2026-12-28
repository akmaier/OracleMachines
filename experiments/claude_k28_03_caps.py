"""K28-03: the binary three-table distinctions under two clauses per leaf (L = 2) or ternary joins (D = 3).

Examples: the review's A_d (full clauses on x1..xd with (x1), (-x1)) and B_d (full clauses with
S_i = (-x1 | ... | -x(i-1) | xi), i < d), and K28-01's P_d (full clauses with (x1), (-x1 | x2), (-x1 | -x2)).

  exhaustive  d = 3, caps (L, D) in {(1, 2), (2, 2), (1, 3), (2, 3)}: least number of classes per arity over all trees
              and permitted exposures for A, B, P alone, and for one interpretation shared by A and B. The K28-01
              dynamic program, extended to leaves of up to L records and nodes of up to D children.
  trees       d = 3..6, explicit trees for caps (1, 3) and (2, 2); every node table is checked equal, after an
              explicit signed renaming, to a named reference table (clause C, all-forced F, constant conflict B,
              W = {(-x1 | x2), (-x1 | -x2)}, T = a pair of full clauses differing in the last variable).
  small       every prefix of the eight full clauses on three variables with two or three special premises of
              width <= 2 that conflicts, up to signed renaming: the least number of classes per arity under
              (1, 2), (2, 2) and (1, 3).

Writes experiments/results/k28-03-caps/caps.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_g27_01_types import relabel
from experiments.claude_k28_01_single import cube, options, capok, minimize, tab

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k28-03-caps'


def dpc(R, cap, opt, L, D):
    """Minimal class sets of trees on all of R with leaves of <= L records and nodes of <= D (2 or 3) children."""
    caps = {None: cap}
    n = len(R)
    res = {}

    def add(cand, u, mask):
        if capok(u, caps):
            cand.update(u | {c} for c in opt[mask] if capok(u | {c}, caps))

    for mask in sorted(range(1, 1 << n), key=lambda m: bin(m).count('1')):
        k = bin(mask).count('1')
        cand = set()
        if k <= L:
            cand.update(frozenset([c]) for c in opt[mask])
        low, sub = mask & -mask, (mask - 1) & mask
        while k >= 2 and sub:
            if sub & low:
                rest = mask ^ sub
                for a in res[sub]:
                    for b in res[rest]:
                        add(cand, a | b, mask)
                if D >= 3:
                    l2, s2 = rest & -rest, (rest - 1) & rest
                    while s2:
                        if s2 & l2:
                            for a in res[sub]:
                                for b in res[s2]:
                                    if capok(a | b, caps):
                                        for e in res[rest ^ s2]:
                                            add(cand, a | b | e, mask)
                        s2 = (s2 - 1) & rest
            sub = (sub - 1) & mask
        res[mask] = minimize(cand)
    return res[(1 << n) - 1]


def specials(name, d):
    return {'A': [(1,), (-1,)], 'B': [tuple([-j for j in range(1, i)] + [i]) for i in range(1, d)],
            'P': [(1,), (-1, 2), (-1, -2)]}[name]


def least(R, L, D):
    opt = options(R)
    for cap in (1, 2, 3):
        top = dpc(R, cap, opt, L, D)
        if top:
            return cap, top
    raise AssertionError('three always suffice')


def exhaustive():
    rows = []
    for L, D in ((1, 2), (2, 2), (1, 3), (2, 3)):
        row = dict(L=L, D=D)
        tops = {}
        for name in 'ABP':
            R = cube(3) + specials(name, 3)
            opt = options(R)
            tops[name] = {cap: dpc(R, cap, opt, L, D) for cap in (2, 3)}
            row[name] = 2 if tops[name][2] else 3
        row['A_and_B_shared'] = 2 if any(capok(a | b, {None: 2}) for a in tops['A'][2] for b in tops['B'][2]) else 3
        rows.append(row)
    return rows


# explicit trees: each node is (records, exposed variables, kind, reference records, signed renaming of the exposure)

def flip_to(c, target):
    """Signed renaming on the variables of c carrying the literals of c to those of target (same variables)."""
    sigma = {}
    for l in c:
        t = next(m for m in target if abs(m) == abs(l))
        sigma[l], sigma[-l] = t, -t
    return sigma


def ident(xs):
    return {s * x: s * x for x in xs for s in (1, -1)}


def leaf(c):
    xs = sorted(abs(l) for l in c)
    pos = tuple(sorted(abs(l) for l in c))
    return ([c], xs, 'C', [pos], flip_to(c, pos))


def pair_leaf(g, d):
    """Leaf {(g | xd), (g | -xd)} for a full sign pattern g on x1..x(d-1); renamed to the all-negative pattern."""
    recs = [tuple(g) + (d,), tuple(g) + (-d,)]
    ref = [tuple(-x for x in range(1, d)) + (d,), tuple(-x for x in range(1, d)) + (-d,)]
    sigma = ident(range(1, d + 1))
    for l in g:
        sigma[l], sigma[-l] = -abs(l), abs(l)
    return (recs, list(range(1, d + 1)), 'T', ref, sigma)


def grow(R, nodes, cur, add, kind, ref_of):
    cur = cur + add
    full = sorted(cur) == sorted(R)
    sup = sorted({abs(l) for c in cur for l in c})
    out = {abs(l) for c in R if c not in cur for l in c}
    xs = [] if full else sorted(out & set(sup))
    nodes.append((list(cur), xs, 'C' if full else kind, [()] if (full or kind == 'B') else ref_of(xs), ident(xs)))
    return cur


def explicit(name, d, L, D):
    R = cube(d) + specials(name, d)
    units = lambda xs: [(x,) for x in xs]
    nodes = []
    kappa = tuple(-x for x in range(1, d))
    gs = [g for g in itertools.product(*[(x, -x) for x in range(1, d)])]
    if (L, D) == (1, 3):
        nodes += [leaf(c) for c in R]
        if name == 'A':
            cur = grow(R, nodes, [], [(1,), (-1,)], 'B', None)
            for c in cube(d):
                cur = grow(R, nodes, cur, [c], 'B', None)
        elif name == 'P':
            cur = grow(R, nodes, [], [(1,), (-1, 2), (-1, -2)], 'B', None)
            for c in cube(d):
                cur = grow(R, nodes, cur, [c], 'B', None)
        else:
            sp = specials('B', d)
            cur = [sp[0]]
            for c in sp[1:]:
                cur = grow(R, nodes, cur, [c], 'F', units)
            cur = grow(R, nodes, cur, [kappa + (d,), kappa + (-d,)], 'B', None)  # ternary: chain, rho, kappa
            for c in cube(d):
                if c not in cur:
                    cur = grow(R, nodes, cur, [c], 'B', None)
    else:  # (2, 2): full clauses in pair leaves
        pairs = [pair_leaf(g, d) for g in gs]
        nodes += pairs
        if name == 'A':
            nodes.append(([(1,), (-1,)], [1], 'B', [()], ident([1])))
            cur = [(1,), (-1,)]
        elif name == 'P':
            nodes += [leaf((1,)), ([(-1, 2), (-1, -2)], [1, 2], 'W', [(-1, 2), (-1, -2)], ident([1, 2]))]
            cur = grow(R, nodes, [(1,)], [(-1, 2), (-1, -2)], 'B', None)
        else:
            sp = specials('B', d)
            nodes.append((sp[:2], [1, 2], 'F', units([1, 2]), ident([1, 2])))
            cur = sp[:2]
            for c in sp[2:]:
                nodes.append(leaf(c))
                cur = grow(R, nodes, cur, [c], 'F', units)
        # the pair with g = kappa first (it closes the conflict for B_d), then the others
        for p in sorted(pairs, key=lambda p: tuple(p[0][0]) != kappa + (d,)):
            cur = grow(R, nodes, cur, p[0], 'B', None)
    assert sorted(nodes[-1][0]) == sorted(R)
    per = {}
    for recs, xs, kind, ref, sigma in nodes:
        out = {abs(l) for c in R if c not in recs for l in c}
        sup = {abs(l) for c in recs for l in c}
        assert out & sup <= set(xs) <= sup
        assert len(recs) <= L or kind != 'C' or len(recs) == len(R)
        t = tab(recs, xs)
        r, order = relabel(t, xs, sigma)
        assert order == sorted(xs) and r == tab(ref, xs), (name, d, L, D, recs, xs, kind)
        per.setdefault(len(xs), set()).add('C' if (len(xs) == 1 and kind == 'F') else kind)
    sizes = [len(n[0]) for n in nodes]
    return dict(name=name, d=d, nodes=len(nodes), max_leaf=max(len(n[0]) for n in nodes if
                                                               not any(set(m[0]) < set(n[0]) for m in nodes)),
                per_arity={str(a): sorted(v) for a, v in sorted(per.items())}), sizes


def trees():
    out = []
    for L, D in ((1, 3), (2, 2)):
        for d in range(3, 7):
            rows = {name: explicit(name, d, L, D)[0] for name in 'ABP'}
            shared = {}
            for name in 'AB':
                for a, ks in rows[name]['per_arity'].items():
                    shared.setdefault(a, set()).update(ks)
            out.append(dict(L=L, D=D, d=d, trees=rows, A_and_B=dict((a, sorted(v)) for a, v in sorted(shared.items())),
                            max_per_arity=dict(A=max(map(len, rows['A']['per_arity'].values())),
                                               B=max(map(len, rows['B']['per_arity'].values())),
                                               P=max(map(len, rows['P']['per_arity'].values())),
                                               A_and_B=max(map(len, shared.values())))))
    return out


def small():
    cands = [tuple(s * v for s, v in zip(sg, vs)) for k in (1, 2) for vs in itertools.combinations((1, 2, 3), k)
             for sg in itertools.product((1, -1), repeat=k)]
    G = [{s * v: s * sg[i] * p[i] for i, v in enumerate((1, 2, 3)) for s in (1, -1)}
         for p in itertools.permutations((1, 2, 3)) for sg in itertools.product((1, -1), repeat=3)]
    key = lambda S: min(tuple(sorted(tuple(sorted((g[l] for l in c), key=abs)) for c in S)) for g in G)
    orbs = {}
    for k in (2, 3):
        for S in itertools.combinations(cands, k):
            if check_rup([list(c) for c in cube(3) + list(S)], [[]])[0]:
                orbs.setdefault(key(S), S)
    rows = []
    for S in sorted(orbs.values()):
        R = cube(3) + list(S)
        rows.append(dict(specials=[list(c) for c in S],
                         **{f'L{L}D{D}': least(R, L, D)[0] for L, D in ((1, 2), (2, 2), (1, 3))}))
    return rows


def main():
    ex = exhaustive()
    print(json.dumps(ex), flush=True)
    tr = trees()
    sm = small()
    out = dict(exhaustive=ex, trees=tr, small=sm)
    three = [r['specials'] for r in sm if r['L1D2'] == 3]
    out['small_summary'] = dict(prefixes=len(sm), three_at_L1D2=three,
                                three_at_L2D2=[r['specials'] for r in sm if r['L2D2'] == 3],
                                three_at_L1D3=[r['specials'] for r in sm if r['L1D3'] == 3])
    print(json.dumps(out['small_summary']), flush=True)
    ok = (ex[0] == dict(L=1, D=2, A=2, B=2, P=3, A_and_B_shared=3)
          and all(r['A'] == r['B'] == r['P'] == r['A_and_B_shared'] == 2 for r in ex[1:])
          and all(v <= 2 for r in tr for v in r['max_per_arity'].values())
          and not out['small_summary']['three_at_L2D2'] and not out['small_summary']['three_at_L1D3'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'caps.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
