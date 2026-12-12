"""X87: a faster canonical hole order than X81 (growing-family bound, after X81 / X92).

X81 restores every shape class on X75's 110 transforms but costs 50-72 s per
transform at n = 32; X92: before W116 it takes 46-456 s on transformed
W114 sources. Profile (X92's transformed mto_2_2_32, first hole): 32 s,
about 2,000 refinements, 1,653 children pruned by automorphisms; each later
hole about 2 s (early exit). X81 refines every child of a search node before
exploring any (to keep only least traces), so automorphisms found at leaves
come too late to save those refinements.
Here (same graph, colours and emitted order as X81; v4 and X66 unchanged):
  search    nauty-style: the canonical leaf is the least (trace sequence along
            the path, canon_signed form). Children are visited lazily in cell
            order: a child in the orbit (under found automorphisms fixing the
            path) of an explored child is skipped before refining; a refined
            child whose trace exceeds the best leaf's trace at that depth
            (on an equal prefix) is cut. Automorphisms come from leaves equal
            to the first or the best leaf (checked on the clause set)
  early exit as X81: a leaf whose form is an earlier hole's canonical form
            ends the search (the holes are isomorphic, so the emitted form is
            the class's)
  refine    as X81, but seeded with the parent's clause colours
Inputs: X75's 11 bases and 110 transforms (same seeds), plus the n = 64
mixed bases (X60 alternations) with 5 transforms each; comparator X81's rows.

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x87_fast_canon W94DIR [BASE-FILTER]
Written by Opus (Claude Opus 5.5) for todo.md task X87.
"""
from collections import Counter, defaultdict
import hashlib
import heapq
import json
from pathlib import Path
import sys
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_x58_shape_refusal as X58
import experiments.claude_x60_shape_classes as X60
import experiments.claude_x66_classes_tree_trim as X66
import experiments.claude_x75_class_invariance as X75

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x87-fast-canon')
LEAVES = 256
T64 = 5


class Found(Exception):
    pass


def order_hole(lits, local, stats, known=None):
    pig = {abs(l): l for l in lits}
    vs = sorted({abs(l) for c in local for l in c} | set(pig))
    nodes = [x for v in vs for x in (v, -v)]
    NL, NC = len(nodes), len(local)
    idx = {x: i for i, x in enumerate(nodes)}
    adj = [[] for _ in range(NL + NC)]
    for i, c in enumerate(local):
        for l in c:
            adj[NL + i].append(idx[l])
            adj[idx[l]].append(NL + i)
    for x in nodes:
        adj[idx[x]].append(idx[-x])

    def refine(col, cells, queue):
        """Ordered-partition refinement (cells keyed by start position): split every cell by the number of
        neighbours in the splitter cell, parts in ascending count order; splitters taken least start first."""
        stats['refines'] += 1
        log = []
        inq = set(queue)
        heap = list(inq)
        heapq.heapify(heap)
        while heap:
            s = heapq.heappop(heap)
            inq.discard(s)
            cnt = defaultdict(int)
            for w in cells[s]:
                for u in adj[w]:
                    cnt[u] += 1
            by = defaultdict(list)
            for u in cnt:
                by[col[u]].append(u)
            for t in sorted(by):
                X = cells[t]
                tu = by[t]
                if len(tu) == len(X) and len({cnt[u] for u in tu}) == 1:
                    continue
                groups = defaultdict(list)
                for u in X:
                    groups[cnt.get(u, 0)].append(u)
                ks = sorted(groups)
                parts = [groups[k] for k in ks]
                log.append((s, t, tuple((k, len(groups[k])) for k in ks)))
                starts, p = [], t
                for g in parts:
                    cells[p] = g
                    for u in g:
                        col[u] = p
                    starts.append(p)
                    p += len(g)
                if t in inq:
                    add = starts[1:]
                else:
                    big = max(range(len(parts)), key=lambda i: (len(parts[i]), -i))
                    add = [st for i, st in enumerate(starts) if i != big]
                for st in add:
                    if st not in inq:
                        inq.add(st)
                        heapq.heappush(heap, st)
        return col, cells, tuple(log)

    def emit(col):
        lcol = {x: col[idx[x]] for x in nodes}
        idx_c = sorted(range(NC), key=lambda i: (col[NL + i], tuple(sorted(lcol[l] for l in local[i])), i))
        nl = [sorted(local[i], key=lambda l: lcol[l]) for i in idx_c]
        order, seen = [], set()
        for c in nl:
            for l in c:
                if abs(l) in pig and abs(l) not in seen:
                    seen.add(abs(l))
                    order.append(pig[abs(l)])
        order += sorted((l for l in lits if abs(l) not in seen), key=lambda l: lcol[l])
        return order, nl, lcol

    cset = {frozenset(c) for c in local}
    st = dict(best=None, first=None, leaves=0, hit=False)
    auts = []

    def automorphism(a, b):
        inv = {c: x for x, c in b.items()}
        pi = {x: inv[a[x]] for x in nodes}
        if all(pi[-x] == -pi[x] for x in nodes) and all(frozenset(pi[l] for l in c) in cset for c in local):
            return pi
        return None

    def orbit(y, done, fix):
        seen, todo = {y}, [y]
        while todo:
            x = todo.pop()
            for pi in fix:
                z = pi[x]
                if z in done:
                    return True
                if z not in seen:
                    seen.add(z)
                    todo.append(z)
        return False

    def leaf(col, tr, path):
        st['leaves'] += 1
        o, nl, lcol = emit(col)
        key = (tr, repr(V4.canon_signed(o, nl)))
        jump = None
        for ref in (st['first'], st['best']):
            if ref is not None and ref[0] == key:
                pi = automorphism(ref[3], lcol)
                if pi:
                    auts.append(pi)
                    stats['automorphisms'] += 1
                    jump = next((i for i, (a, b) in enumerate(zip(path, ref[4])) if a != b), len(path))
                break
        if st['first'] is None:
            st['first'] = (key, o, nl, lcol, path)
        if st['best'] is None or key < st['best'][0]:
            st['best'] = (key, o, nl, lcol, path)
        if known is not None and key[1] in known:
            st['best'] = (key, o, nl, lcol, path)
            raise Found
        return jump

    def search(col, cells, path, tr):
        if st['leaves'] >= LEAVES:
            st['hit'] = True
            return None
        lc = [(len(m), s) for s, m in cells.items() if s < NL and len(m) > 1]
        if not lc:
            return leaf(col, tr, path)
        s0 = min(lc)[1]
        done, fix, seen_auts = [], [], 0
        for v in sorted(cells[s0]):
            pick = nodes[v]
            if len(auts) > seen_auts:                       # automorphisms fixing the path, updated as leaves add them
                fix += [pi for pi in auts[seen_auts:] if all(pi[x] == x for x in path)]
                seen_auts = len(auts)
            if fix and orbit(pick, done, fix):
                stats['pruned'] += 1
                continue
            col2, cells2 = list(col), {s: list(m) for s, m in cells.items()}
            rest = [u for u in cells2[s0] if u != v]                # individualize: [v] first, the rest after
            cells2[s0] = [v]
            cells2[s0 + 1] = rest
            for u in rest:
                col2[u] = s0 + 1
            col2, cells2, lg = refine(col2, cells2, [s0])     # trace: the canonical split log
            r = (col2, cells2)
            t = tr + (lg,)
            b = st['best']
            if b is not None and t > b[0][0][:len(t)]:
                stats['trace_cut'] += 1
                continue
            done.append(pick)
            j = search(*r, path + (pick,), t)
            if j is not None and j < len(path):
                stats['jumps'] += 1
                return j
        return None

    init = [((0 if x == pig[abs(x)] else 1) if abs(x) in pig else 2) for x in nodes] + [3 + len(c) for c in local]
    order0 = sorted(range(NL + NC), key=lambda u: init[u])
    col, cells, p = [0] * (NL + NC), {}, 0
    for i, u in enumerate(order0):
        if i == 0 or init[u] != init[order0[i - 1]]:
            p = i
            cells[p] = []
        cells[p].append(u)
        col[u] = p
    col, cells, lg = refine(col, cells, list(cells))
    try:
        search(col, cells, (), (lg,))
    except Found:
        stats['known_hits'] += 1
    if known is not None:
        known.add(st['best'][0][1])
    stats['leaves_max'] = max(stats['leaves_max'], st['leaves'])
    stats['budget_hit'] += st['hit']
    return st['best'][1], st['best'][2]


def patched(fn):
    """Run fn with X60.holes_of replaced by the canonical-order version (one `known` set per call)."""
    base = X60.holes_of
    stats, known = Counter(), set()

    def holes_of(c):
        fam, holes = base(c)
        return fam, [dict(zip(('lits', 'local'), order_hole(h['lits'], h['local'], stats, known))) for h in holes]
    X60.holes_of = holes_of
    try:
        return fn(), stats
    finally:
        X60.holes_of = base


def construct(cnf):
    (cert, info), stats = patched(lambda: X66.construct(cnf))
    return cert, dict(info, **stats)


def bases64():
    return [(f'{a}/{b} n=64', X58.php(2, 64, [a if j % 2 == 0 else b for j in range(64)]))
            for a, b in (('sinz', 'order'), ('totalizer', 'commander'), ('bubble', 'adder'))] + \
        [('one order among sinz n=64', X58.php(2, 64, ['order' if j == 5 else 'sinz' for j in range(64)]))]


def main(w94dir, only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    x81 = {(r['base'], r['seed']): r for r in json.load(open('experiments/results/x81-polarity-canon/run.json'))['rows']}
    rows = []
    for name, cnf, T in [(n, c, X75.T) for n, c in X75.bases(w94dir)] + [(n, c, T64) for n, c in bases64()]:
        if only and only not in name:
            continue
        t0 = time.process_time()
        _, info0 = construct(cnf)
        base_cpu = round(time.process_time() - t0, 2)
        for i in range(T):
            t = X75.transform(cnf, 75075 + i)
            t0 = time.process_time()
            cert, info = construct(t)
            x = x81.get((name, 75075 + i), {})
            row = dict(base=name, seed=75075 + i, base_classes=info0.get('classes'), base_cpu=base_cpu, classes=info.get('classes'),
                       lines=info.get('proof_lines'), build_cpu=round(time.process_time() - t0, 2), stage=info.get('stage'),
                       **{k: info.get(k) for k in ('refines', 'pruned', 'trace_cut', 'automorphisms', 'known_hits', 'leaves_max', 'budget_hit')},
                       x81_classes=x.get('classes'), x81_lines=x.get('lines'), x81_build_cpu=x.get('build_cpu'))
            if cert is None:
                row['result'] = 'declined'
            else:
                text = W6.dimacs([list(c) for c in t]).encode()
                (d / 'r.cnf').write_bytes(text)
                p = d / 'r.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
                ok, why = V4.verify(p)
                row.update(result='verified' if ok else 'rejected', reason=why)
            rows.append(row)
        g = [r for r in rows if r['base'] == name]
        print(json.dumps(dict(base=name, base_classes=g[0]['base_classes'], classes=dict(Counter(r['classes'] for r in g)),
                              x81=dict(Counter(r['x81_classes'] for r in g)), results=dict(Counter(r['result'] for r in g)),
                              cpu=(min(r['build_cpu'] for r in g), max(r['build_cpu'] for r in g)),
                              x81_cpu=(min(r['x81_build_cpu'] or 0 for r in g), max(r['x81_build_cpu'] or 0 for r in g)),
                              refines=max(r['refines'] or 0 for r in g), leaves=max(r['leaves_max'] or 0 for r in g),
                              budget_hit=sum(r['budget_hit'] or 0 for r in g))), flush=True)
    if only:
        return
    med = lambda xs: sorted(xs)[len(xs) // 2]
    old = [r for r in rows if r['x81_classes'] is not None]
    s = dict(n=len(rows), by_result=dict(Counter(r['result'] for r in rows)), rejected=sum(r['result'] == 'rejected' for r in rows),
             classes_equal_base=sum(r['classes'] == r['base_classes'] for r in rows),
             classes_equal_x81=sum(r['classes'] == r['x81_classes'] for r in old), x81_rows=len(old),
             build_cpu_median=med([r['build_cpu'] for r in old]), x81_build_cpu_median=med([r['x81_build_cpu'] for r in old]),
             build_cpu_max=max(r['build_cpu'] for r in old), x81_build_cpu_max=max(r['x81_build_cpu'] for r in old),
             speedup_median=med([r['x81_build_cpu'] / max(r['build_cpu'], 0.01) for r in old]),
             n64=dict(rows=sum(r['x81_classes'] is None for r in rows), equal_base=sum(r['classes'] == r['base_classes'] for r in rows if r['x81_classes'] is None),
                      cpu_max=max([r['build_cpu'] for r in rows if r['x81_classes'] is None] or [0])),
             budget_hit_holes=sum(r['budget_hit'] or 0 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
