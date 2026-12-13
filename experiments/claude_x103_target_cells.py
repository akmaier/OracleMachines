"""X103: target-cell rules for X87's canonical search, with stored-generator orbit pruning (growing-family bound).

The row asked for (a) orbit pruning on stored generators and (b) a first-largest target cell. (a) is already in X87
(children in the orbit of an explored child under the found automorphisms fixing the path are skipped before
refining, with back-jumps), and Z1 showed one extra leaf per stabilizer level is necessary on S_m, so m leaves is a
floor for any pruning by generators. Measured here is (b): X108's search (X87's decisions, faster bookkeeping)
with the target cell chosen by one of three isomorphism-invariant rules on the current partition:
  smallest       X87 / X108: the smallest non-singleton literal cell, least start
  first          the non-singleton literal cell with the least start
  first_largest  the largest non-singleton literal cell, least start (nauty's default for many graphs)
Every rule yields a canonical form (the rule depends only on the ordered partition), but different rules pick
different canonical leaves, so outputs are compared by class count (canon_signed forms per instance), not bytes.
Inputs: X108's (Z1's first holes, full search; renamed adders k = 2, 3, n = 8-64, seeds 108108-108110, every hole
with the early-exit set). Counts (refinements, leaves, automorphisms) are load-independent; CPU interleaved.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x103_target_cells
Written by Opus (Claude Opus 5.5) for todo.md task X103.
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

OUT = Path('experiments/results/x103-target-cells')
RULE = ['smallest']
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


def timed(rule, holes, full):
    RULE[0] = rule
    st, known, out = Counter(), (None if full else set()), []
    t0 = time.process_time()
    for h in holes:
        out.append(order_hole(h['lits'], h['local'], st, known))
    return time.process_time() - t0, st, out


def main():
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_z1_canon_cost as Z1
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam in ('totalizer', 'adder', 'mto', 'sinz'):
        for n in Z1.NS:
            items.append(dict(set='z1', family=fam, k=2, n=n, seed=None, holes=[Z1.first_hole(fam, n)], full=True))
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            cnf = X58.php(k, n, ['adder'] * n)
            for i in range(3):
                _, holes = X60.holes_of([tuple(c) for c in X75.transform(cnf, 108108 + i)])
                items.append(dict(set='renamed', family='adder', k=k, n=n, seed=108108 + i, holes=holes, full=False))
    rules = ['smallest', 'first', 'first_largest']
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for j, it in enumerate(items):
            r = dict({k: v for k, v in it.items() if k not in ('holes', 'full')}, m=len(it['holes'][0]['lits']), holes=len(it['holes']))
            for rule in rules[j % 3:] + rules[:j % 3]:
                cpu, st, out = timed(rule, it['holes'], it['full'])
                r[rule] = dict(cpu=round(cpu, 3), classes=len({repr(V4.canon_signed(o, nl)) for o, nl in out}),
                               refines=st['refines'], leaves=st['leaves_max'], automorphisms=st['automorphisms'], budget_hit=st['budget_hit'])
            r['classes_equal'] = len({r[x]['classes'] for x in rules}) == 1
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(set=r['set'], family=r['family'], k=r['k'], n=r['n'], m=r['m'], eq=r['classes_equal'],
                                  **{x: (r[x]['cpu'], r[x]['refines'], r[x]['leaves'], r[x]['classes']) for x in rules})), flush=True)
    s = dict(inputs=len(rows), classes_equal=sum(r['classes_equal'] for r in rows),
             cpu_total={x: round(sum(r[x]['cpu'] for r in rows), 2) for x in rules},
             refines_total={x: sum(r[x]['refines'] for r in rows) for x in rules},
             budget_hits={x: sum(r[x]['budget_hit'] for r in rows) for x in rules})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s))


if __name__ == '__main__':
    main()
