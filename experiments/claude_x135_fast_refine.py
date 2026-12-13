"""X135: a faster refinement for X103's canonical search, with identical output (growing-family bound).

X135 asked for refinement that keeps the parent's equitable partition and re-splits only cells reached from the
individualized vertex. X103 / X108 already do exactly that: each child refines the parent's partition (restored by a
trail) with only the individualized cell queued. Profiling X130's renamed G3 k = 3, n = 48 holes (48 holes, m = 145)
shows instead 8,707 refinements for 117 leaves, and refinement = 11.1 of 17.0 s: per-refinement constant work, not
re-refinement from scratch. Here order_hole is X103's (first-largest rule, same search, same pruning, same trace) with
only the refinement's counting changed: neighbour counts by collections.Counter over the chained adjacency lists (C
loops), and in a cell touched by few vertices the untouched remainder taken as one count-0 group. The splits, their
order and the log are the same as X103's, so canonical forms and traces are identical; checked per hole.
Inputs: X130's renamed holes (G1-G3, k = 3, n = 24-48, seed 130130) and Z1's first holes (full search, n in Z1.NS).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x135_fast_refine
Written by Opus (Claude Opus 5.5) for todo.md task X135.
"""
from collections import Counter, defaultdict
import heapq
from itertools import chain
import json
import math
from pathlib import Path
import sys
import time

import experiments.claude_x103_target_cells as X103

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x135-fast-refine')
RULE = ['first_largest']
LEAVES = X103.LEAVES
Found = X103.Found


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

    def refine(col, cells, queue, trail=None):
        """X103's refinement with the same splits and log, counted in C (Counter over chained adjacency) and with the
        untouched part of a split cell taken as one group instead of being re-counted vertex by vertex."""
        stats['refines'] += 1
        log = []
        inq = set(queue)
        heap = list(inq)
        heapq.heapify(heap)
        while heap:
            s = heapq.heappop(heap)
            inq.discard(s)
            cs = cells[s]
            cnt = Counter(chain.from_iterable([adj[w] for w in cs])) if len(cs) > 1 else Counter(adj[cs[0]])
            by = defaultdict(list)
            for u in cnt:
                by[col[u]].append(u)
            for t in sorted(by):
                X = cells[t]
                tu = by[t]
                if len(tu) == len(X):
                    if len(tu) == 1:
                        continue
                    c0 = cnt[tu[0]]
                    if all(cnt[u] == c0 for u in tu):
                        continue
                    groups = defaultdict(list)
                    for u in X:
                        groups[cnt[u]].append(u)
                else:
                    groups = defaultdict(list)
                    if len(tu) * 4 < len(X):
                        touched = set(tu)
                        groups[0] = [u for u in X if u not in touched]
                        for u in X:
                            if u in touched:
                                groups[cnt[u]].append(u)          # X order within each group, as in X103
                    else:
                        for u in X:
                            groups[cnt.get(u, 0)].append(u)
                ks = sorted(groups)
                parts = [groups[k] for k in ks]
                log.append((s, t, tuple((k, len(groups[k])) for k in ks)))
                starts, p = [], t
                for g in parts:
                    if trail is not None:
                        trail.append((p, cells.get(p)))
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

    def undo(cells, trail):
        for p, old in reversed(trail):
            if old is None:
                del cells[p]
            else:
                cells[p] = old

    def search(col, cells, path, tr, pfix, pseen):
        if st['leaves'] >= LEAVES:
            st['hit'] = True
            return None
        lc = [(len(m), s) for s, m in cells.items() if s < NL and len(m) > 1]
        if not lc:
            return leaf(col, tr, path)
        if RULE[0] == 'smallest':
            s0 = min(lc)[1]
        elif RULE[0] == 'first':
            s0 = min(s for _, s in lc)
        else:
            s0 = min(lc, key=lambda t: (-t[0], t[1]))[1]
        done, fix, seen_auts = [], list(pfix), pseen       # the parent's fixing set, already filtered by the last pick
        for v in sorted(cells[s0]):
            pick = nodes[v]
            if len(auts) > seen_auts:                       # automorphisms fixing the path, updated as leaves add them
                fix += [pi for pi in auts[seen_auts:] if all(pi[x] == x for x in path)]
                seen_auts = len(auts)
            if fix and orbit(pick, done, fix):
                stats['pruned'] += 1
                continue
            col2, trail = list(col), [(s0, cells[s0]), (s0 + 1, cells.get(s0 + 1))]
            rest = [u for u in cells[s0] if u != v]                 # individualize: [v] first, the rest after
            cells[s0] = [v]
            cells[s0 + 1] = rest
            for u in rest:
                col2[u] = s0 + 1
            col2, _, lg = refine(col2, cells, [s0], trail)     # trace: the canonical split log
            t = tr + (lg,)
            b = st['best']
            if b is not None and t > b[0][0][:len(t)]:
                stats['trace_cut'] += 1
                undo(cells, trail)
                continue
            done.append(pick)
            j = search(col2, cells, path + (pick,), t, [pi for pi in fix if pi[pick] == pick], seen_auts)
            undo(cells, trail)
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
        search(col, cells, (), (lg,), [], 0)
    except Found:
        stats['known_hits'] += 1
    if known is not None:
        known.add(st['best'][0][1])
    stats['leaves_max'] = max(stats['leaves_max'], st['leaves'])
    stats['budget_hit'] += st['hit']
    return st['best'][1], st['best'][2]


def timed(fn, holes, full):
    st, known, out = Counter(), (None if full else set()), []
    t0 = time.process_time()
    for h in holes:
        out.append(fn(h['lits'], h['local'], st, known))
    return time.process_time() - t0, st, out


def main():
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x118_mixed_frontier as X118
    import experiments.claude_z1_canon_cost as Z1
    OUT.mkdir(parents=True, exist_ok=True)
    X103.RULE[0] = 'first_largest'
    items = []
    for fam in ('totalizer', 'adder', 'mto', 'sinz'):
        for n in Z1.NS:
            items.append(dict(set='z1', family=fam, n=n, holes=[Z1.first_hole(fam, n)], full=True))
    for g, fs in X118.FAMILIES.items():
        for n in (24, 32, 40, 48):
            cnf = X58.php(3, n, [fs[j % len(fs)] for j in range(n)])
            _, holes = X60.holes_of([tuple(c) for c in X75.transform(cnf, 130130)])
            items.append(dict(set='x130_renamed', family=g, n=n, holes=holes, full=False))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for j, it in enumerate(items):
            res = {}
            for name, fn in ((('x103', X103.order_hole), ('x135', order_hole)) if j % 2 == 0 else (('x135', order_hole), ('x103', X103.order_hole))):
                res[name] = timed(fn, it['holes'], it['full'])
            same = all(a == b for a, b in zip(res['x103'][2], res['x135'][2]))
            r = dict(set=it['set'], family=it['family'], n=it['n'], m=len(it['holes'][0]['lits']), holes=len(it['holes']),
                     local=max(len(h['local']) for h in it['holes']), identical=same,
                     x103_cpu=round(res['x103'][0], 3), x135_cpu=round(res['x135'][0], 3),
                     refines=(res['x103'][1]['refines'], res['x135'][1]['refines']), leaves=(res['x103'][1]['leaves_max'], res['x135'][1]['leaves_max']))
            r['speedup'] = round(r['x103_cpu'] / r['x135_cpu'], 2) if r['x135_cpu'] else None
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(r), flush=True)
    fits = {}
    for key in ('z1', 'x130_renamed'):
        for fam in sorted({r['family'] for r in rows if r['set'] == key}):
            g = [r for r in rows if r['set'] == key and r['family'] == fam and r['x103_cpu'] > 0.01]
            if len(g) >= 3:
                xs = [math.log(r['m'] if key == 'z1' else r['n']) for r in g]
                mx = sum(xs) / len(xs)
                fit = lambda col: round(sum((x - mx) * (math.log(r[col]) - sum(math.log(q[col]) for q in g) / len(g)) for x, r in zip(xs, g)) / sum((x - mx) ** 2 for x in xs), 2)
                fits[f'{key}:{fam}'] = dict(x103=fit('x103_cpu'), x135=fit('x135_cpu'), vs='m' if key == 'z1' else 'n')
    s = dict(inputs=len(rows), identical=sum(r['identical'] for r in rows), x103_cpu=round(sum(r['x103_cpu'] for r in rows), 2),
             x135_cpu=round(sum(r['x135_cpu'] for r in rows), 2), fitted_exponents=fits,
             renamed_n48={r['family']: (r['x103_cpu'], r['x135_cpu']) for r in rows if r['set'] == 'x130_renamed' and r['n'] == 48})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
