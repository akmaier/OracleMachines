"""W29: canonical labelling with backtracking for hole classes.

W28: W13 individualizes one vertex per tied colour class (the smallest id),
which is not canonical when colour refinement leaves non-automorphic
auxiliaries tied (hexagon + two triangles: 15 keys / 20 isomorphic copies).
Here: at each tie, branch over every member of the smallest tied class,
refine, recurse; among the leaves (discrete colourings) keep the order whose
V66 key is smallest. The search is capped at CAP leaves; beyond the cap the
remaining branches follow W13's single path (first member), so the result
is still a valid ordering (soundness never depends on canonicity: equal
keys mean identical positional clause sets).
Measured: keys per 20 isomorphic copies on W28's constructions; CPU and
decided (V81 capacity alone, 10 CPU s) on W13's 825 W12 presentations
against W13.

Run from the repository root: python3 -m experiments.claude_w29_canonical_search
Written by Opus (Claude Opus 5.5) for todo.md task W29.
"""
from collections import Counter, defaultdict
import inspect
import json
from pathlib import Path
import random

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w28_w13_symmetry as W28

OUT = Path('experiments/results/w29-canonical-search')
CAP = 512           # pilot on W28's trap: 64 -> 3 keys, 512 -> 1 key (0.09 s per copy)


def canonical_local_search(vs, local, cap=CAP):
    if not local:
        return local
    n = len(vs)
    pos = {v: i for i, v in enumerate(vs)}
    aux = sorted({abs(l) for c in local for l in c} - set(pos))
    if not aux:
        return sorted(local, key=lambda c: tuple(sorted((pos[abs(l)], l > 0) for l in c)))
    occ = defaultdict(list)
    for c in local:
        for l in c:
            if abs(l) not in pos:
                occ[abs(l)].append(c)

    def refine(col):
        while True:
            sig = {a: (col[a], tuple(sorted(tuple(sorted((col[abs(m)], m > 0, abs(m) == a) for m in c))
                                             for c in occ[a]))) for a in aux}
            ranks = {s: n + i for i, s in enumerate(sorted(set(sig.values())))}
            before = len({col[a] for a in aux})
            for a in aux:
                col[a] = ranks[sig[a]]
            if len(set(col[a] for a in aux)) == before:
                return col

    def order_of(col):
        return sorted(local, key=lambda c: tuple(sorted((col[abs(l)], l > 0) for l in c)))

    best = [None, None]
    leaves = [0]

    def search(col):
        col = refine(col)
        classes = Counter(col[a] for a in aux)
        multi = sorted(c for c, k in classes.items() if k > 1)
        if not multi:
            loc = order_of(col)
            key = V74.V66.canon(vs, loc)
            leaves[0] += 1
            if best[0] is None or key < best[0]:
                best[0], best[1] = key, loc
            return
        members = [a for a in aux if col[a] == multi[0]]
        if leaves[0] >= cap:
            members = members[:1]
        top = max(col.values()) + 1
        for a in members:
            c2 = dict(col)
            c2[a] = top
            search(c2)
            if leaves[0] >= cap:
                break
    col = {v: i for v, i in pos.items()}
    col.update({a: n for a in aux})
    search(col)
    return best[1]


def patched_find_pass():
    src = inspect.getsource(V74.find_pass)
    old = "        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)\n"
    src = src.replace(old, "        vs = sorted(comp_vars[r])\n        local = _w29(vs, comp_clauses.get(r))\n")
    ns = dict(V74.__dict__)
    ns['_w29'] = canonical_local_search
    exec(compile(src, V74.__file__, 'exec'), ns)
    return ns['find_pass']


def searched(raw, work):
    saved = V74.find_pass
    V74.find_pass = patched_find_pass()
    try:
        return V81.route(raw, work)
    finally:
        V74.find_pass = saved


def w13_route(raw, work):
    with W13.installed():
        return V81.route(raw, work)


def symmetry_rows():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    rows = []
    gens = [('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp),
            ('order', V72.wphp), ('adder', V72.wphp)]
    comps = []
    for e, gen in gens:
        for ci, (vs, local) in enumerate(W28.components([tuple(c) for c in gen(2, 8, False, e)])[:3]):
            comps.append((e, 'plain', ci, vs, local))
            comps.append((e, 'doubled', ci, vs, W28.doubled(vs, local)))
    vs = [1, 2]
    aux = list(range(3, 15))
    edges = [(aux[i], aux[(i + 1) % 6]) for i in range(6)] + [(aux[6], aux[7]), (aux[7], aux[8]), (aux[8], aux[6]),
                                                                (aux[9], aux[10]), (aux[10], aux[11]), (aux[11], aux[9])]
    comps.append(('wl_trap', 'hexagon+2triangles', 0, vs, [(-1, -2)] + edges + [(-1, a) for a in aux]))
    import time
    for e, kind, ci, vs, local in comps:
        cps = W28.copies(vs, local)
        t0 = time.process_time()
        k13 = {V74.V66.canon(vs, W13.canonical_local(vs, c)) for c in cps}
        t13 = time.process_time() - t0
        t0 = time.process_time()
        k29 = {V74.V66.canon(vs, canonical_local_search(vs, c)) for c in cps}
        t29 = time.process_time() - t0
        rows.append(dict(encoding=e, construction=kind, component=ci, w13_keys=len(k13), w29_keys=len(k29),
                         w13_cpu=round(t13, 3), w29_cpu=round(t29, 3)))
        print(json.dumps(rows[-1]), flush=True)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sym = symmetry_rows()
    r13 = [json.loads(l) for l in open('experiments/results/w13-invariant-holes/run.jsonl')]
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    pres = []
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                pres.append((f, k, n, 'original' if seed is None else f'shuffle{seed}', cnf))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, p, cnf), a in zip(pres, r13):
            assert (f, p) == (a['family'], a['presentation'])
            row = dict(family=f, k=k, n=n, presentation=p)
            for tag, r in (('w13', w13_route), ('w29', searched)):
                t = V89.safe_trial(cnf, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = dict(symmetry=dict(components=len(sym), w13_canonical=sum(r['w13_keys'] == 1 for r in sym),
                           w29_canonical=sum(r['w29_keys'] == 1 for r in sym),
                           trap=[r for r in sym if r['encoding'] == 'wl_trap'],
                           cpu=dict(w13=round(sum(r['w13_cpu'] for r in sym), 2), w29=round(sum(r['w29_cpu'] for r in sym), 2))))
    for kind in ('original', 'shuffle'):
        g = [r for r in rows if r['presentation'].startswith(kind)]
        s[kind] = dict(n=len(g), w13=sum(r['w13'] for r in g), w29=sum(r['w29'] for r in g),
                       cpu_w13=round(sum(r['w13_cpu'] for r in g), 1), cpu_w29=round(sum(r['w29_cpu'] for r in g), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, symmetry_rows=sym, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
