"""V6: which residual formulas may share a representative -- an exhaustive census of competing keys.

Objects: CNF formulas F over a visible boundary B = {1..b} and internal
variables I = {b+1..b+i} (the residual of a component under a partial
assignment). The visible boundary relation is
    Rel(F) = { beta in {0,1}^B : F|beta is satisfiable }.
Sharing a representative G for F is SAFE when (a) Rel(F) = Rel(G) -- every
boundary query answered from G is right for F -- and (b) a model of G for a
boundary value can be lifted to a model of F with the same boundary value by
a map known from the key (no further search).

Competing keys (each merges objects with equal key):
  count      -- number of total models of F (equal counts);
  rel_size   -- |Rel(F)|;
  sampled    -- Rel(F) restricted to a fixed sample of boundary values: all
                but the last value ('sampled_all_but_one') and the first value
                only ('sampled_one');
  renamed    -- canonical form of the clause set under signed renamings of
                the INTERNAL variables (boundary fixed);
  renamed_b  -- canonical form under signed renamings of ALL variables, the
                boundary mapped onto itself; Rel is transported through the
                boundary part of the renaming;
  rel        -- Rel(F) itself (the exact criterion for (a)).
Census: b in {1, 2}, i in {0, 1, 2}, every set of at most 3 non-tautological
clauses of width 1-3 over B u I (all of them, by truth table). For each key:
classes, false merges (a class whose members' Rel differ, after transport
for renamed_b), the minimal false merge (fewest literals), and the lift
check: for every class member F and its class representative G, for every
beta in Rel, does G's model for beta, mapped by the key's map, satisfy F?

Run from the repository root: python3 -m experiments.claude_v6_shared_representatives
Written by Opus (Claude Opus 5.5) for todo.md task V6.
"""
from collections import defaultdict
from itertools import combinations, permutations, product
import json
from pathlib import Path
import time

OUT = Path('experiments/results/claude-v6-shared-representatives')


def all_clauses(n):
    out = []
    for w in (1, 2, 3):
        for vs in combinations(range(1, n + 1), w):
            for signs in product((1, -1), repeat=w):
                out.append(tuple(s * v for s, v in zip(signs, vs)))
    return out


def models(F, n):
    return [a for a in product((False, True), repeat=n)
            if all(any(a[abs(l) - 1] == (l > 0) for l in c) for c in F)]


def canon(F, perm_vars, n, fixed):
    """Lexicographically least clause set under signed renamings of perm_vars (others fixed)."""
    best, best_map = None, None
    for perm in permutations(perm_vars):
        for signs in product((1, -1), repeat=len(perm_vars)):
            m = {v: v for v in fixed}
            m.update({v: s * p for v, p, s in zip(perm_vars, perm, signs)})
            G = tuple(sorted(tuple(sorted(((m[abs(l)] if l > 0 else -m[abs(l)]) for l in c), key=abs)) for c in F))
            if best is None or G < best:
                best, best_map = G, m
    return best, best_map


def boundary_renamings(b):
    for perm in permutations(range(1, b + 1)):
        for signs in product((1, -1), repeat=b):
            yield {v: s * p for v, p, s in zip(range(1, b + 1), perm, signs)}


def transport(rel, bm, b):
    """Rel under the boundary renaming bm (v -> +-p): beta'[p] = beta[v] xor (sign < 0)."""
    out = set()
    for beta in rel:
        nb = [None] * b
        for v in range(1, b + 1):
            p = abs(bm[v])
            nb[p - 1] = beta[v - 1] if bm[v] > 0 else not beta[v - 1]
        out.add(tuple(nb))
    return frozenset(out)


def census(b, i, max_clauses=3):
    n = b + i
    cls = all_clauses(n)
    objs = []
    for k in range(max_clauses + 1):
        for F in combinations(cls, k):
            ms = models(F, n)
            rel = frozenset(a[:b] for a in ms)
            witness = {}
            for a in ms:
                witness.setdefault(a[:b], a)
            objs.append(dict(F=F, n=n, count=len(ms), rel=rel, witness=witness))
    keys = defaultdict(lambda: defaultdict(list))
    betas = list(product((False, True), repeat=b))
    t = {}
    for name in ('count', 'rel_size', 'sampled_all_but_one', 'sampled_one', 'renamed', 'renamed_b', 'rel'):
        t0 = time.process_time()
        for o in objs:
            if name == 'count':
                k = (o['count'],)
            elif name == 'rel_size':
                k = (len(o['rel']),)
            elif name == 'sampled_all_but_one':
                k = tuple(beta in o['rel'] for beta in betas[:-1])
            elif name == 'sampled_one':
                k = (betas[0] in o['rel'],)
            elif name == 'renamed':
                k, o['map_renamed'] = canon(o['F'], list(range(b + 1, n + 1)), n, range(1, b + 1))
                k = (n, k)
            elif name == 'renamed_b':
                best = None
                for bm in boundary_renamings(b):
                    G = tuple(tuple(sorted(((bm[abs(l)] if l > 0 else -bm[abs(l)]) if abs(l) <= b else l
                                            for l in c), key=abs)) for c in o['F'])
                    g, m = canon(G, list(range(b + 1, n + 1)), n, range(1, b + 1))
                    if best is None or g < best[0]:
                        best = (g, bm, m)
                k = (n, best[0])
                o['bm'], o['map_b'] = best[1], best[2]
                o['rel_t'] = transport(o['rel'], best[1], b)
            else:
                k = (o['rel'],)
            keys[name][k].append(o)
        t[name] = round(time.process_time() - t0, 3)
    result = {}
    for name, classes in keys.items():
        rel_of = (lambda o: o['rel_t']) if name == 'renamed_b' else (lambda o: o['rel'])
        false = [c for c in classes.values() if len({rel_of(o) for o in c}) > 1]
        minimal = None
        for c in false:
            by = defaultdict(list)
            for o in c:
                by[rel_of(o)].append(o)
            reps = [min(v, key=lambda o: (sum(map(len, o['F'])), o['F'])) for v in by.values()]
            reps.sort(key=lambda o: (sum(map(len, o['F'])), o['F']))
            pair = reps[:2]
            size = sum(sum(map(len, o['F'])) for o in pair)
            if minimal is None or size < minimal[0]:
                minimal = (size, [dict(clauses=[list(x) for x in o['F']], internal=o['n'] - b,
                                       rel=sorted([list(map(int, r)) for r in o['rel']])) for o in pair])
        # Lift: representative = first member; its witness for beta mapped by the key's map must satisfy F.
        lift_ok = lift_fail = 0
        if name in ('renamed', 'renamed_b'):
            # phi: F's variable -> signed canonical variable. Every model of the representative G,
            # pulled back through phi_G then pushed through phi_F^-1, must satisfy F, and the pushed
            # boundary values must be exactly Rel(F).
            phi = (lambda o: o['map_renamed']) if name == 'renamed' else \
                (lambda o: {v: (o['bm'][v] if v <= b else o['map_b'][v]) for v in range(1, o['n'] + 1)})
            for c in classes.values():
                G = c[0]
                pg = phi(G)
                by_img = {abs(w): (u, w > 0) for u, w in pg.items()}
                for o in c[1:]:
                    po = phi(o)
                    pushed = set()
                    for a in G['witness'].values():
                        val = {}
                        for v in range(1, o['n'] + 1):
                            u, pos_g = by_img[abs(po[v])]
                            val[v] = a[u - 1] if pos_g == (po[v] > 0) else not a[u - 1]
                        ok = all(any(val[abs(l)] == (l > 0) for l in cl) for cl in o['F'])
                        lift_ok += ok
                        lift_fail += not ok
                        pushed.add(tuple(val[v] for v in range(1, b + 1)))
                    lift_fail += pushed != set(o['rel'])
        elif name == 'rel':
            for c in classes.values():
                G = c[0]
                for o in c[1:]:
                    for beta in o['rel']:
                        a = G['witness'][beta]
                        val = {v: (a[v - 1] if v <= G['n'] else False) for v in range(1, o['n'] + 1)}
                        ok = all(any(val[abs(l)] == (l > 0) for l in cl) for cl in o['F'])
                        lift_ok += ok
                        lift_fail += not ok
        result[name] = dict(classes=len(classes), false_merge_classes=len(false),
                            objects_in_false_merges=sum(len(c) for c in false),
                            minimal_false_merge=minimal[1] if minimal else None,
                            lift_direct_ok=lift_ok, lift_direct_fail=lift_fail, key_cpu=t[name])
    return dict(b=b, i=i, objects=len(objs), keys=result)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for b in (1, 2):
        for i in (0, 1, 2):
            r = census(b, i)
            rows.append(r)
            print(json.dumps(dict(b=b, i=i, objects=r['objects'],
                                  **{k: (v['classes'], v['false_merge_classes'], v['lift_direct_fail'])
                                     for k, v in r['keys'].items()})), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
