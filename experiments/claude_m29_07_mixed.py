"""M29-07: an unbounded subclass with model-independent counts at (L, D) = (3, 3).

Theorem (doc): let a be a model of F. Call a variable private if it occurs in exactly one clause of width >= 2.
Suppose every binary clause has both variables private, and every clause of width >= 3 has a literal true under a
on a private variable. Then b(M(F, a)) = 1 for L >= 3, D >= 3 (L >= 2 suffices without binary clauses).

Checks:
  * the explicit tree of the proof on 60 generated instances (4 to 7 variables): every exposure legal, and per arity
    one table class (trivial tables at arity >= 2, the unit table at arity 1, one table at arity 0); tables computed
    under every partial input;
  * exhaustive b at (3, 3) by the K28-03 search on small members (two models meeting the condition each):
    disjoint 2+2 and 2+3, and two ternary clauses sharing variables, all b = 1;
  * the contrast: the single binary clause has the mixed spectrum {1, 2} at (1, 2).

Writes experiments/results/m29-07-mixed/mixed.json.
"""
import itertools
import json
import random
import sys
from pathlib import Path

from experiments.claude_k28_01_single import cls, options, tab
from experiments.claude_k28_03_caps import dpc
from experiments.claude_l28_05_glue import models, completed

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/m29-07-mixed'
BC = {}


def b(R, L, D):
    R = tuple(sorted(set(R)))
    if (R, L, D) not in BC:
        o = options(list(R))
        BC[R, L, D] = next(c for c in (1, 2, 3, 4) if dpc(list(R), c, o, L, D))
    return BC[R, L, D]


def private(F):
    occ = {}
    for c in F:
        if len(c) >= 2:
            for l in c:
                occ[abs(l)] = occ.get(abs(l), 0) + 1
    return {v for v, k in occ.items() if k == 1}


def condition(F, a):
    P = private(F)
    for c in F:
        if len(c) == 2 and not {abs(l) for l in c} <= P:
            return False
        if len(c) >= 3 and not any(abs(l) in P and a[abs(l)] * l > 0 for l in c):
            return False
    return True


def tree(F, a):
    """The proof's tree: nodes (records, exposure); exposures chosen as in the proof."""
    P = private(F)
    allvars = sorted({abs(l) for c in F for l in c})
    unit = {v: (v * a[v],) for v in allvars}
    nodes, used = [], set()
    tops = []
    for c in F:
        if len(c) == 1:
            continue
        if len(c) == 2:
            vs = [abs(l) for l in c]
            nodes.append(([c, unit[vs[0]], unit[vs[1]]], set()))
            used |= set(vs)
            tops.append(len(nodes) - 1)
            continue
        w = next(abs(l) for l in c if abs(l) in P and a[abs(l)] * l > 0)
        nodes.append(([c, unit[w]], {abs(l) for l in c} - {w}))
        used.add(w)
        tops.append(len(nodes) - 1)
    wide = [t for t in tops if nodes[t][1]]
    cur = None
    for t in wide:
        if cur is None:
            cur = t
            continue
        recs = nodes[cur][0] + nodes[t][0]
        nodes.append((recs, nodes[cur][1] | nodes[t][1]))
        cur = len(nodes) - 1
    if cur is not None:
        rest = sorted(nodes[cur][1])
        while len(rest) > 2:
            v = rest.pop(0)
            nodes.append(([unit[v]], {v}))
            nodes.append((nodes[cur][0] + [unit[v]], set(rest)))
            used.add(v)
            cur = len(nodes) - 1
        for v in rest:
            nodes.append(([unit[v]], {v}))
            used.add(v)
        nodes.append((nodes[cur][0] + [unit[v] for v in rest], set()))
    for v in allvars:
        if v not in used:
            nodes.append(([unit[v]], set()))
    return nodes, [unit[v] for v in allvars]


def check_tree(F, a):
    nodes, units = tree(F, a)
    allrecs = sorted(set(map(tuple, F)) | set(units))
    legal, classes = True, {}
    for recs, E in nodes:
        sup = {abs(l) for r in recs for l in r}
        rest = [r for r in allrecs if r not in recs]
        shared = sup & {abs(l) for r in rest for l in r}
        legal &= shared <= E <= sup
        t = tab(recs, E)
        if len(E) >= 2:
            k = ('trivial', len(E)) if all(v == () for v in t) else ('other', len(E), str(t))
        else:
            k = cls(recs, E)
        classes.setdefault(len(E), set()).add(k)
    return legal and max(len(v) for v in classes.values()) == 1 and all(
        k[0] == 'trivial' for a_, v in classes.items() if a_ >= 2 for k in v)


def instances(seed=0, count=60):
    rng = random.Random(seed)
    out = []
    while len(out) < count:
        n = rng.randint(4, 7)
        k = rng.randint(1, 4)
        F = []
        vs = list(range(1, n + 1))
        for _ in range(k):
            w = rng.choice((2, 3, 3, 4))
            F.append(tuple(sorted((v * rng.choice((1, -1)) for v in rng.sample(vs, min(w, n))), key=abs)))
        F = sorted(set(F))
        if {abs(l) for c in F for l in c} != set(vs):
            continue
        ms = [m for m in models(F) if condition(F, m)]
        if ms:
            out.append((F, rng.choice(ms)))
    return out


def main():
    inst = instances()
    trees_ok = all(check_tree(F, a) for F, a in inst)
    small = {'disjoint_2_2': [(1, 2), (3, 4)], 'disjoint_2_3': [(1, 2), (3, 4, 5)],
             'shared_3_3': [(1, 2, 3), (-2, 3, 4)]}
    rows = {}
    for name, F in small.items():
        ms = list(models(F))
        good = [m for m in ms if condition(F, m)]
        pick = good[:: max(1, len(good) // 2)][:2]
        rows[name] = dict(models=len(ms), meeting_condition=len(good), tested=len(pick),
                          b_33=sorted({b(completed(F, m), 3, 3) for m in pick}))
    contrast = sorted({b(completed([(1, 2)], m), 1, 2) for m in models([(1, 2)])})
    out = dict(tree_instances=len(inst), proof_trees_ok=trees_ok, exhaustive=rows, single_clause_at_1_2=contrast)
    print(json.dumps(out), flush=True)
    ok = trees_ok and all(r['b_33'] == [1] for r in rows.values()) and contrast == [1, 2]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'mixed.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
