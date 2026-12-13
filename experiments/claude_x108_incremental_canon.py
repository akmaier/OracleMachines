"""X108: cheaper bookkeeping for X87's canonical search (growing-family bound, after Z1 / X96).

Z1: X87's first-hole search uses <= m(m+1)/2 refinements and about m^3 CPU, so renamed holes stop near m = 65-129.
The todo row asked for an incremental refinement. A profile of X87 on Z1's adder hole (m = 65; 4.5 s) shows the
refinement itself is already incremental (seeded with the individualized cell only) and costs 0.6 s; the search
bookkeeping costs the rest: per child, a Python-level copy of the whole cell dictionary, a scan of all cells for the
target cell, and a re-check of every stored automorphism against the whole path.
Here order_hole is X87's (same graph, colours, refinement, traces, automorphism pruning, back-jumps, leaf keys and
emitted order) with three bookkeeping changes that do not change any decision:
  trail       a child's refinement writes cells in place and records (start, old cell) pairs; they are undone after
              the child returns (col is still copied, a C-level list copy)
  fix         the automorphisms fixing path + (pick) are the parent's fixing set filtered by pi[pick] == pick, plus
              newly found ones checked against the whole path (the same set as X87's, in the same order)
  target      unchanged (smallest literal cell, least start)
Identity is checked: same emitted order and local form, and the same stats counters, as X87 on every input.
Inputs: Z1's first holes (totalizer, adder, mto, sinz; n = 4 .. 64) and X96's renamed adders (first hole, n = 8 .. 64,
3 seeds); CPU of X87 and X108 interleaved per input.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x108_incremental_canon
Written by Opus (Claude Opus 5.5) for todo.md task X108.
"""
from collections import Counter, defaultdict
import heapq
import json
from pathlib import Path
import sys
import time

import experiments.claude_x87_fast_canon as X87

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x108-incremental-canon')
LEAVES = X87.LEAVES
Found = X87.Found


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
        """X87's refinement; with a trail, every overwritten or new cell start is recorded for undo."""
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
        s0 = min(lc)[1]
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


def timed(fn, holes):
    st, known, out = Counter(), set(), []
    t0 = time.process_time()
    for h in holes:
        out.append(fn(h['lits'], h['local'], st, known))
    return time.process_time() - t0, st, out


def main():
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_z1_canon_cost as Z1
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam in ('totalizer', 'adder', 'mto', 'sinz'):                 # Z1: first hole, full search (no early exit)
        for n in Z1.NS:
            items.append(dict(set='z1', family=fam, k=2, n=n, seed=None, holes=[Z1.first_hole(fam, n)], first_only=True))
    for k in (2, 3):                                                   # X96-style renamed adders: every hole, early exit
        for n in (8, 16, 32, 64):
            cnf = X58.php(k, n, ['adder'] * n)
            for i in range(3):
                _, holes = X60.holes_of([tuple(c) for c in X75.transform(cnf, 108108 + i)])
                items.append(dict(set='renamed', family='adder', k=k, n=n, seed=108108 + i, holes=holes, first_only=False))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for it in items:
            run = (lambda fn: timed(lambda a, b, s, kn: fn(a, b, s, None), it['holes'])) if it['first_only'] else (lambda fn: timed(fn, it['holes']))
            arms = (('x87', X87.order_hole), ('x108', order_hole))
            res = {}
            for name, fn in (arms if len(rows) % 2 == 0 else arms[::-1]):  # interleaved order
                res[name] = run(fn)
            same_out = res['x87'][2] == res['x108'][2]
            same_stats = dict(res['x87'][1]) == dict(res['x108'][1])
            classes = len({repr(V4.canon_signed(o, nl)) for o, nl in res['x108'][2]})
            r = dict({k: v for k, v in it.items() if k not in ('holes', 'first_only')}, m=len(it['holes'][0]['lits']), holes=len(it['holes']),
                     x87_cpu=round(res['x87'][0], 3), x108_cpu=round(res['x108'][0], 3), speedup=round(res['x87'][0] / max(res['x108'][0], 1e-4), 2),
                     identical_output=same_out, identical_stats=same_stats, classes=classes, stats=dict(res['x108'][1]))
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps({k: r[k] for k in ('set', 'family', 'k', 'n', 'seed', 'm', 'x87_cpu', 'x108_cpu', 'speedup', 'identical_output', 'identical_stats', 'classes')}), flush=True)
    s = dict(inputs=len(rows), identical_output=sum(r['identical_output'] for r in rows), identical_stats=sum(r['identical_stats'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s))


if __name__ == '__main__':
    main()
