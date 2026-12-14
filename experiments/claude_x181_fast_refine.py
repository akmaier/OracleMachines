"""X181: X103's order_hole with a faster colour refinement (identical outputs required).

X180: on cached class-cache queries, X103's refine is about 80 % of ordering. Two changes inside refine, nothing else:
  neighbour counts of the splitting cell by Counter over the chained adjacency lists (C loop) instead of a Python loop
  a touched cell is split by grouping only its touched vertices by count; the untouched rest (count 0) is a set
  difference, instead of a dict lookup for every vertex of the cell
The order of vertices inside a cell never matters (counts are sums, the target-cell rule and the search use cell starts,
sizes and sorted members, emit uses colours only), so leaves, traces and outputs must be identical to X103's; this is
checked on X179's six inputs and on W6 split holes (full search and early exit), then X179's cached queries are timed
with it (experiments.claude_x181_fast_refine time ...).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x181_fast_refine check X168PANEL X179WORK W6DIR
  python3 -m experiments.claude_x181_fast_refine bench X168PANEL X179WORK
  python3 -m experiments.claude_x181_fast_refine time CNF CACHEDIR CERTDIR   (X179's timed query with the fast refine)
Written by Opus (Claude Opus 5.5) for todo.md task X181. order_hole below is X103's text with only refine changed.
"""
from collections import Counter, defaultdict
import hashlib
import heapq
from itertools import chain
import json
from pathlib import Path
import subprocess
import sys
import time

import experiments.claude_x103_target_cells as X103

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x181-fast-refine')
RULE = X103.RULE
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
        """X87's refinement; with a trail, every overwritten or new cell start is recorded for undo."""
        stats['refines'] += 1
        log = []
        inq = set(queue)
        heap = list(inq)
        heapq.heapify(heap)
        while heap:
            s = heapq.heappop(heap)
            inq.discard(s)
            cnt = Counter(chain.from_iterable([adj[w] for w in cells[s]]))
            by = defaultdict(list)
            for u in cnt:
                by[col[u]].append(u)
            for t in sorted(by):
                X = cells[t]
                tu = by[t]
                if len(tu) == len(X) and len({cnt[u] for u in tu}) == 1:
                    continue
                groups = defaultdict(list)
                for u in tu:
                    groups[cnt[u]].append(u)
                if len(tu) < len(X):
                    groups[0] = list(set(X).difference(tu))        # untouched vertices; order inside a cell is irrelevant
                ks = sorted(groups)
                parts = [groups[k] for k in ks]
                log.append((s, t, tuple((k, len(groups[k])) for k in ks)))
                starts, p = [], t
                for g in parts:
                    if trail is not None:
                        trail.append((p, cells.get(p)))
                    cells[p] = g
                    if p != t:                                  # the first part keeps start t, its colours are already t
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
        if st['leaves'] >= X103.LEAVES:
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



SLOW = X103.order_hole


def install():
    X103.order_hole = order_hole


def same(lits, local, known_pre):
    a = SLOW(lits, local, Counter(), None if known_pre is None else set(known_pre))
    b = order_hole(lits, local, Counter(), None if known_pre is None else set(known_pre))
    return a == b


def check(panel, work, w6):
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    X103.RULE[0] = 'first_largest'
    panel, work, w6 = Path(panel), Path(work), Path(w6)
    files = [(panel / 'src' / f'{g}_k3_n{n}_t3.cnf', panel / 'cache_x174') for n in (48, 56) for g in ('S1', 'S2')]
    files += [(work / f'{g}_k3_n64_t3.cnf', work / f'cache_{g}_n64') for g in ('S1', 'S2')]
    res = dict(x179=[], w6=dict(holes=0, same_full=0, same_early=0, sources=0))
    for f, cache in files:
        cnf = [tuple(c) for c in VM.read_dimacs(f.read_bytes())]
        fam, holes = X60.holes_of(cnf)
        pre = json.loads((cache / 'pre_forms.json').read_text())
        r = dict(input=f.name, holes=len(holes), same_early=sum(same(h['lits'], h['local'], pre) for h in holes),
                 same_full=sum(same(h['lits'], h['local'], None) for h in holes[:6]), full_checked=min(6, len(holes)))
        res['x179'].append(r)
        print(json.dumps(r), flush=True)
    srcs = sorted(json.loads((w6 / 'sources.json').read_text()), key=lambda s: s['id'])
    for s in srcs:
        if res['w6']['holes'] >= 200:
            break
        raw = (w6 / 'src' / f"{s['id']}.cnf").read_bytes()
        if len(raw) > 2_000_000:
            continue
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        try:
            fam, holes = X60.holes_of(cnf)
            if not holes or not Y2.artificial_split(holes, V4):
                continue
        except Exception:
            continue
        res['w6']['sources'] += 1
        known = set()
        for h in holes[:200 - res['w6']['holes']]:
            res['w6']['holes'] += 1
            res['w6']['same_full'] += same(h['lits'], h['local'], None)
            res['w6']['same_early'] += same(h['lits'], h['local'], sorted(known))
            SLOW(h['lits'], h['local'], Counter(), known)
    print(json.dumps(res['w6']), flush=True)
    (OUT / 'check.json').write_text(json.dumps(res, indent=1))


def bench(panel, work):
    OUT.mkdir(parents=True, exist_ok=True)
    panel, work = Path(panel), Path(work)
    py = [sys.executable, '-W', 'ignore', '-m']
    cases = [(f'{g}', n, panel / 'src' / f'{g}_k3_n{n}_t3.cnf', panel / 'cache_x174') for n in (48, 56) for g in ('S1', 'S2')]
    cases += [(g, 64, work / f'{g}_k3_n64_t3.cnf', work / f'cache_{g}_n64') for g in ('S1', 'S2')]
    (work / 'certs181').mkdir(exist_ok=True)
    x179 = {(r['group'], r['n']): r for r in map(json.loads, open('experiments/results/x179-cached-stage-costs/run.jsonl'))}
    rows = []
    for g, n, src, cache in cases:
        for arm, mod in (('x103', 'experiments.claude_x179_cached_stage_costs'), ('x181', 'experiments.claude_x181_fast_refine')):
            pr = subprocess.run(py + [mod, 'time', str(src), str(cache), str(work / 'certs181')], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            r = dict(group=g, n=n, arm=arm, input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                     **(ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:])))
            r['x179_total'] = x179[(g, n)]['total']
            rows.append(r)
            print(json.dumps({k: r.get(k) for k in ('group', 'n', 'arm', 'result', 'total', 'stages')}), flush=True)
    (OUT / 'bench.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = []
    for g, n, _, _ in cases:
        a = next(r for r in rows if r['group'] == g and r['n'] == n and r['arm'] == 'x103')
        b = next(r for r in rows if r['group'] == g and r['n'] == n and r['arm'] == 'x181')
        s.append(dict(group=g, n=n, results=(a.get('result'), b.get('result')), total_x103=a.get('total'), total_x181=b.get('total'),
                      order_x103=a['stages']['order'] if 'stages' in a else None, order_x181=b['stages']['order'] if 'stages' in b else None,
                      under_10s_x181=bool(b.get('total') and b['total'] <= 10)))
    (OUT / 'bench.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check(*sys.argv[2:5])
    elif sys.argv[1] == 'bench':
        bench(*sys.argv[2:4])
    else:
        install()
        import experiments.claude_x179_cached_stage_costs as X179
        X179.timed(*sys.argv[2:5])
