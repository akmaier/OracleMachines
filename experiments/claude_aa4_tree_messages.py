"""AA4: reconciling local matches on branching (tree) interfaces by messages.

Rows as in AA3: row variables a, b, c, d with (a v b), (-a v -b), (-a v c), (-a v d); c and d are locally twins. Rows
form a complete ternary tree of depth D (1 + 3 + ... + 3^D rows). Edge parent p -> child k (k = 0, 1, 2): the interface
clause (-tw v a_child) with tw = c_p for k = 0, 2 and tw = d_p for k = 1, so a parent's twin roles are fixed only by how
many children attach to each twin (template multiset {c: 2, d: 1} at every internal row). Root unit (a_root).
  sat        as above; model a = 1, b = 0, c = d = 1 in every row
  unsat      plus (-a_leaf) for the last leaf; refutation: units a along the root-leaf path, then the empty clause
  cycle      sat plus one extra leaf-to-leaf interface (-c_x v a_y) between leaves under different parents (the graph of
             rows is no longer a tree; leaf x's twin roles are now fixed only by this edge)
Presentation: per row a hidden twin swap with probability 1/2, then a signed global shuffle (seed 'aa4:kind:D:s').
Blind matchers (rows recognised as in AA3; row graph edges = binary clauses joining a twin of one row to the a-variable
of another; tree detection: connected, edges = rows - 1; charged in CPU):
  greedy     top-down from the row carrying the unit: the first local match of each child whose interface clause
             exists, parents' twin choice never revisited (the control)
  messages   bottom-up on the tree rooted at the unit row: a row's match m is feasible iff its children can be paired with
             the template's child slots so that each child has a feasible match m' and the clause (-tw(m, slot) v m'[a])
             exists; then top-down choice of feasible matches (exact on trees by induction over subtrees)
Checks: the accepted map is verified as a clause-set embedding (every template clause's image is a presentation clause,
and the map is injective on variables); the template witness (model, or the root-leaf unit-chain RUP refutation) is
transported through it and checked against every presentation clause.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa4_tree_messages
Written by Opus (Claude Opus 5.5) for todo.md task AA4.
"""
from collections import defaultdict
from itertools import permutations
import json
from pathlib import Path
import time

import experiments.claude_aa3_row_transposition as AA3

import sys
sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/aa4-tree-messages')
SLOT_TW = ('c', 'd', 'c')


def tree(D):
    nodes, kids = [0], defaultdict(list)
    frontier, nxt = [0], 1
    for _ in range(D):
        new = []
        for p in frontier:
            for k in range(3):
                kids[p].append(nxt)
                nodes.append(nxt)
                new.append(nxt)
                nxt += 1
        frontier = new
    return nodes, kids


def template(kind, D):
    nodes, kids = tree(D)
    v = AA3.var
    cl = [tuple(AA3.lit(t, j) for t in c) for j in nodes for c in AA3.ROW]
    cl.append((v('a', 0),))
    for p in nodes:
        for k, ch in enumerate(kids[p]):
            cl.append((-v(SLOT_TW[k], p), v('a', ch)))
    leaves = [n for n in nodes if not kids[n]]
    extra = None
    if kind == 'unsat':
        cl.append((-v('a', leaves[-1]),))
    if kind == 'cycle':
        x, y = leaves[0], leaves[-1]
        cl.append((-v('c', x), v('a', y)))
        extra = (x, y)
    return cl, nodes, kids, leaves, extra


def present(cl, nodes, seed):
    import random
    rng = random.Random(seed)
    sw = {}
    for j in nodes:
        if rng.random() < 0.5:
            sw[AA3.var('c', j)], sw[AA3.var('d', j)] = AA3.var('d', j), AA3.var('c', j)
    return AA3.shuffle(AA3.apply(cl, sw), seed)


def rows_of(cnf):
    """Rows on tree interfaces: an xor pair (x, y); the pair variable with further binary clauses is a; a's own twins are
    the two non-pair neighbours reached through binary clauses carrying the same literal of a (the parent's twin, if
    any, is reached through the opposite literal of a, since the interface clause uses a positively where the row
    clauses use it negatively, under any sign shuffle)."""
    bins = [c for c in cnf if len(c) == 2]
    bset = {frozenset(c) for c in bins}
    pairs = set()
    for c in bins:
        x, y = c
        if frozenset((-x, -y)) in bset:
            pairs.add(tuple(sorted((abs(x), abs(y)))))
    in_pair = {v for p in pairs for v in p}
    nb = defaultdict(lambda: defaultdict(list))            # var -> literal of var in the clause -> other variables
    for c in bins:
        for i in (0, 1):
            if abs(c[1 - i]) not in in_pair:
                nb[abs(c[i])][c[i]].append(abs(c[1 - i]))
    cand = {}
    for x, y in sorted(pairs):
        cand[(x, y)] = [tuple(sorted(g)) for a in (x, y) for g in nb[a].values() if len(g) == 2]
    rows, claimed = [], set()
    changed = True
    while changed:                                         # each non-pair variable is a twin of exactly one row
        changed = False
        for p, gs in list(cand.items()):
            free = [g for g in gs if not set(g) & claimed]
            if len(free) == 1:
                rows.append((p[0], p[1], *free[0]))
                claimed |= set(free[0])
                del cand[p]
                changed = True
    return rows


def graph(cnf, rows):
    owner = {}
    for rw in rows:
        for v in rw:
            owner[v] = rw
    cset = {frozenset(c) for c in cnf}
    edges = set()
    for c in cnf:
        if len(c) == 2:
            r0, r1 = owner.get(abs(c[0])), owner.get(abs(c[1]))
            if r0 and r1 and r0 != r1:
                edges.add(frozenset((r0, r1)))
    return cset, edges


def greedy(cnf, rows, cset, cands, root):
    maps, seen, stack = {}, {root}, [root]
    unit = {c[0] for c in cnf if len(c) == 1}
    maps[root] = next((m for m in cands[root] if m['a'] in unit), None)
    if maps[root] is None:
        return None
    adj = defaultdict(set)
    for e in _edges:
        x, y = tuple(e)
        adj[x].add(y)
        adj[y].add(x)
    while stack:
        p = stack.pop()
        for ch in sorted(adj[p]):
            if ch in seen:
                continue
            m = next((m for m in cands[ch] if any(frozenset((-maps[p][tw], m['a'])) in cset for tw in 'cd')), None)
            if m is None:
                return None
            maps[ch] = m
            seen.add(ch)
            stack.append(ch)
    return maps


def messages(cnf, rows, cset, cands, root):
    """Bottom-up messages over (template node, presentation row): feas[t][r] = matches m of row r such that r can play
    template node t: the unit pattern of t holds under m, and t's child slots pair bijectively with r's children (in the
    rooted presentation tree) so that each child has a feasible match m' for its slot's template child and the slot's
    interface clause (-m[tw] v m'[a]) exists. Exact on trees by induction over subtrees; returns presentation maps."""
    tn, tkids, tunsat = _tmpl
    units = {c[0] for c in cnf if len(c) == 1}
    adj = defaultdict(set)
    for e in _edges:
        x, y = tuple(e)
        adj[x].add(y)
        adj[y].add(x)
    parent, order, stack = {root: None}, [], [root]
    while stack:
        p = stack.pop()
        order.append(p)
        for ch in adj[p]:
            if ch not in parent:
                parent[ch] = p
                stack.append(ch)
    rkids = defaultdict(list)
    for ch, p in parent.items():
        if p is not None:
            rkids[p].append(ch)
    depth_t = {0: 0}
    for t in tn:
        for k in tkids[t]:
            depth_t[k] = depth_t[t] + 1
    feas = {}

    def unit_ok(t, m):
        want_root = t == 0
        want_neg = t == tunsat
        return (m['a'] in units) == want_root and (-m['a'] in units) == want_neg

    for t in sorted(tn, key=lambda t: -depth_t[t]):
        for r in rows:
            ok = []
            for m in cands[r]:
                if not unit_ok(t, m) or len(rkids[r]) != len(tkids[t]):
                    continue
                if not tkids[t]:
                    ok.append((m, {}))
                    continue
                for perm in permutations(rkids[r]):
                    pick = {}
                    for slot, (tch, rch) in enumerate(zip(tkids[t], perm)):
                        mm = next((x for x, _ in feas.get((tch, rch), []) if frozenset((-m[SLOT_TW[slot]], x['a'])) in cset), None)
                        if mm is None:
                            break
                        pick[tch] = (rch, mm)
                    else:
                        ok.append((m, pick))
                        break
            if ok:
                feas[(t, r)] = ok
    top = feas.get((0, root))
    if not top:
        return None
    maps, assign, stack = {}, {0: root}, [(0, root, top[0])]
    while stack:
        t, r, (m, pick) = stack.pop()
        maps[r] = m
        for tch, (rch, mm) in pick.items():
            assign[tch] = rch
            stack.append((tch, rch, next(x for x in feas[(tch, rch)] if x[0] is mm)))
    messages.assign = assign
    return maps


def embed_ok(tcl, maps_by_template, cset):
    img = {}
    for j, m in maps_by_template.items():
        for role in AA3.ROLES:
            img[AA3.var(role, j)] = m[role]
    if len({abs(l) for l in img.values()}) != len(img):
        return False
    return all(frozenset((1 if l > 0 else -1) * img[abs(l)] for l in c) in cset for c in tcl)


def main():
    global _edges
    OUT.mkdir(parents=True, exist_ok=True)
    rows_out = []
    with (OUT / 'run.jsonl').open('w') as f:
        for kind in ('sat', 'unsat', 'cycle'):
            for D in (1, 2, 3, 4):
                for s in range(5):
                    tcl, nodes, kids, leaves, extra = template(kind, D)
                    global _tmpl
                    _tmpl = (nodes, kids, leaves[-1] if kind == 'unsat' else None)
                    cnf = present(tcl, nodes, f'aa4:{kind}:{D}:{s}')
                    t0 = time.process_time()
                    rows = rows_of(cnf)
                    cset, _edges = graph(cnf, rows)
                    is_tree = len(_edges) == len(rows) - 1
                    detect_cpu = time.process_time() - t0
                    cands = {rw: AA3.local_matches(cset, rw) for rw in rows}
                    unit = {c[0] for c in cnf if len(c) == 1}
                    root = next(rw for rw in rows if any(m['a'] in unit for m in cands[rw]))
                    out = dict(kind=kind, D=D, seed=s, rows=len(rows), template_rows=len(nodes), is_tree=is_tree, detect_cpu=round(detect_cpu, 4),
                               local_matches=sorted({len(x) for x in cands.values()}))
                    for name, fn in (('greedy', greedy), ('messages', messages)):
                        t1 = time.process_time()
                        try:
                            maps = fn(cnf, rows, cset, cands, root)
                        except Exception as e:
                            maps = None
                            out[f'{name}_error'] = repr(e)[:100]
                        cpu = time.process_time() - t1
                        res = dict(found=maps is not None, cpu=round(cpu, 4))
                        if maps is not None:
                            # align presentation rows to template nodes by walking both trees from the root
                            res.update(witness=witness_ok(kind, cnf, maps, rows, root, cset, len(nodes)))
                            if name == 'messages':           # the messages' own node -> row assignment
                                res.update(embedding=embed_ok(tcl, {t: maps[r] for t, r in messages.assign.items()}, cset)
                                           if len(messages.assign) == len(nodes) else False)
                            else:
                                res.update(embedding=embedding_by_bfs(tcl, nodes, kids, extra, maps, cset, root))
                        out[name] = res
                    rows_out.append(out)
                    f.write(json.dumps(out) + '\n')
    s = {}
    for kind in ('sat', 'unsat', 'cycle'):
        g = [r for r in rows_out if r['kind'] == kind]
        s[kind] = dict(n=len(g), tree_detected=sum(r['is_tree'] for r in g),
                       **{f'{a}_{k}': sum(bool(r[a].get(k)) for r in g) for a in ('greedy', 'messages') for k in ('found', 'witness', 'embedding')},
                       max_cpu_messages=max(r['messages']['cpu'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


def witness_ok(kind, cnf, maps, rows, root, cset, n):
    if kind in ('sat', 'cycle'):
        asg = {}
        for m in maps.values():
            for role, val in (('a', True), ('b', False), ('c', True), ('d', True)):
                l = m[role]
                asg[abs(l)] = val if l > 0 else not val
        return all(any(asg.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    neg = {-c[0] for c in cnf if len(c) == 1 and c[0] < 0} | {-c[0] for c in cnf if len(c) == 1}
    leaf = next(r for r, m in maps.items() if -m['a'] in {c[0] for c in cnf if len(c) == 1})
    adj = defaultdict(set)
    for e in _edges:
        x, y = tuple(e)
        adj[x].add(y)
        adj[y].add(x)
    prev, stack = {root: None}, [root]
    while stack:
        p = stack.pop()
        for q in adj[p]:
            if q not in prev:
                prev[q] = p
                stack.append(q)
    path = []
    r = leaf
    while r is not None:
        path.append(r)
        r = prev[r]
    path.reverse()
    lines = []
    for r in path[1:]:
        lines.append([maps[r]['a']])
    lines.append([])
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), lines)
    return ok


def embedding_by_bfs(tcl, nodes, kids, extra, maps, cset, root):
    """Template node -> presentation row: root to root, then children matched to rows by the interface clause the
    accepted maps use for each template slot; the full template clause set is then checked under the induced map."""
    adj = defaultdict(set)
    for e in _edges:
        x, y = tuple(e)
        adj[x].add(y)
        adj[y].add(x)
    assign, stack, used = {0: root}, [0], {root}
    while stack:
        t = stack.pop()
        p = assign[t]
        for slot, tch in enumerate(kids[t]):
            tw = maps[p][SLOT_TW[slot]]
            row = next((q for q in adj[p] if q not in used and q in maps and frozenset((-tw, maps[q]['a'])) in cset), None)
            if row is None:
                return False
            assign[tch] = row
            used.add(row)
            stack.append(tch)
    return embed_ok(tcl, {t: maps[r] for t, r in assign.items()}, cset)


_edges = set()
_tmpl = None

if __name__ == '__main__':
    main()
