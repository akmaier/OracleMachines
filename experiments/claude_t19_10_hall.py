"""T19-10: a family-aware Hall check (all-different filtering) in AS2's Latin route, on AS9's n = 11, k = 1 UNSAT member
(01a1c56c61c8b698; AS2 / AT1: timeout at 600 s) and, for unchanged verdicts, on AT1's 32 sources.
Family recovery (literal space only, after AS2.decode's 3k^2 exactly-one groups, each literal in three groups):
  two groups are neighbours when they share a literal. In a Latin encoding a cell group C(r, c) shares literals with
  the row-value groups R(r, *) and the column-value groups K(c, *); R(r, v) with C(r, *) and K(*, v); K(c, v) with
  C(*, c) and R(*, v). Two disjoint groups of one family have 0 or k common neighbours (C(r, c), C(r', c') with r != r'
  and c != c': none; C(r, c), C(r, c'): the k groups R(r, *)), two disjoint groups of different families exactly one
  (C(r, c), R(r', v): K(c, v)). So 'disjoint and common neighbours != 1' is the same-family relation; its classes must
  be three families of k^2 groups, otherwise the route declines.
Blocks: for each pair of families, the components of their intersection graph; each must be k + k groups meeting
  pairwise in one literal (a row: C(r, *) x R(r, *) over x(r, *, *); a column; a value: R(*, v) x K(*, v)). Every
  solution picks one literal per group, so in each block the chosen literals form a perfect matching of the block's
  bipartite graph (groups of one family vs groups of the other, an edge per literal not yet false).
Hall rule (Regin's all-different filtering): per block, a maximum matching; if it is not perfect, fail (Hall's
  condition violated); otherwise a literal is false when its edge lies in no perfect matching (not matched and its
  endpoints in different strongly connected components of the matching-oriented graph). Run after AS2's arc
  consistency at every node, alternating with it to a fixpoint. Sound (it removes only literals in no solution of the
  block's exactly-one constraints), so verdicts stay exact.
Each source with a 600 s cap; AT1's verdicts compared row by row.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_10_hall AR4_WORK AS9_WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-10.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-10-hall')


def families(k, groups, owner):
    nb = [set() for _ in groups]
    for l, gs in owner.items():
        for a in gs:
            for b in gs:
                if a != b:
                    nb[a].add(b)
    parent = list(range(len(groups)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a in range(len(groups)):
        for b in range(a + 1, len(groups)):
            if b not in nb[a] and len(nb[a] & nb[b]) != 1:
                parent[find(a)] = find(b)
    cls = defaultdict(list)
    for g in range(len(groups)):
        cls[find(g)].append(g)
    fam = list(cls.values())
    if len(fam) != 3 or any(len(f) != k * k for f in fam):
        return None
    fid = {g: i for i, f in enumerate(fam) for g in f}
    blocks = []
    for i in range(3):
        for j in range(i + 1, 3):
            adj = defaultdict(set)
            lits = defaultdict(dict)
            for l, gs in owner.items():
                a = next((g for g in gs if fid[g] == i), None)
                b = next((g for g in gs if fid[g] == j), None)
                adj[a].add(b)
                adj[b].add(a)
                lits[a][b] = l
            seen = set()
            for a in fam[i]:
                if a in seen:
                    continue
                comp, st = set(), [a]
                while st:
                    u = st.pop()
                    if u in comp:
                        continue
                    comp.add(u)
                    st += list(adj[u] - comp)
                seen |= comp
                A = sorted(g for g in comp if fid[g] == i)
                B = sorted(g for g in comp if fid[g] == j)
                if len(A) != k or len(B) != k or any(len(lits[x]) != k or set(lits[x]) != set(B) for x in A):
                    return None
                blocks.append([[lits[x][y] for y in B] for x in A])
    return blocks


def regin(block, F):
    """block: k x k literal matrix; returns None on a Hall violation, else the literals in no perfect matching."""
    k = len(block)
    edges = [[j for j in range(k) if block[i][j] not in F] for i in range(k)]
    mb = [-1] * k
    for i in range(k):
        seen = [False] * k

        def aug(u):
            for v in edges[u]:
                if not seen[v]:
                    seen[v] = True
                    if mb[v] == -1 or aug(mb[v]):
                        mb[v] = u
                        return True
            return False
        if not aug(i):
            return None
    ma = [0] * k
    for v, u in enumerate(mb):
        ma[u] = v
    # oriented graph: A-node u -> B-node v for unmatched edges, B-node v -> A-node mb[v]; nodes 0..k-1 A, k..2k-1 B
    succ = [[k + v for v in edges[u] if v != ma[u]] for u in range(k)] + [[mb[v]] for v in range(k)]
    idx, low, on, st, comp, cnt = {}, {}, set(), [], {}, [0]

    def tarjan(s):
        stack = [(s, 0)]
        idx[s] = low[s] = cnt[0]
        cnt[0] += 1
        st.append(s)
        on.add(s)
        while stack:
            u, i = stack[-1]
            if i < len(succ[u]):
                stack[-1] = (u, i + 1)
                w = succ[u][i]
                if w not in idx:
                    idx[w] = low[w] = cnt[0]
                    cnt[0] += 1
                    st.append(w)
                    on.add(w)
                    stack.append((w, 0))
                elif w in on:
                    low[u] = min(low[u], idx[w])
            else:
                stack.pop()
                if stack:
                    low[stack[-1][0]] = min(low[stack[-1][0]], low[u])
                if low[u] == idx[u]:
                    while True:
                        w = st.pop()
                        on.discard(w)
                        comp[w] = u
                        if w == u:
                            break
    for s in range(2 * k):
        if s not in idx:
            tarjan(s)
    return [block[u][v] for u in range(k) for v in edges[u] if v != ma[u] and comp[u] != comp[k + v]]


def solve(cnf, dec, blocks, cap=600.0):
    """AS2's search -- its assign and ac closures taken from AS2.solve's source unchanged, the same smallest-group
    branching -- with the Hall rule after arc consistency at every node; 'timeout' past cap CPU seconds."""
    import experiments.claude_as2_latin_route as AS2
    k, groups, owner = dec
    stats = dict(nodes=0, hall_fail=0, hall_pruned=0)
    t0 = time.process_time()
    env = {}
    src = Path(AS2.__file__).read_text()
    a, b = src.index('def solve(cnf, dec):'), src.index('    def rec(T, F, done=False):')
    body = src[a:b] + '    return assign, ac\n'
    exec(compile(body.replace('def solve(cnf, dec):', 'def setup(cnf, dec):'), 'as2_setup', 'exec'), AS2.__dict__ | env, env)
    assign, ac = env['setup'](cnf, dec)

    def hall(T, F):
        while True:
            pruned = []
            for blk in blocks:
                r = regin(blk, F)
                if r is None:
                    stats['hall_fail'] += 1
                    return False
                pruned += [l for l in r if l not in F]
            if not pruned:
                return True
            stats['hall_pruned'] += len(pruned)
            if any(l in T for l in pruned):
                return False
            F.update(pruned)
            dirty = {g for l in pruned for g in owner[l]}
            for g in dirty:                              # forced literals of groups reduced to one candidate
                if any(z in T for z in groups[g]):
                    continue
                left = [z for z in groups[g] if z not in F]
                if not left:
                    return False
                if len(left) == 1 and not assign(T, F, left[0]):
                    return False
            if not ac(T, F, dirty):
                return False

    def rec(T, F, done=False):
        stats['nodes'] += 1
        if time.process_time() - t0 > cap:
            raise TimeoutError
        if not done and not ac(T, F):
            return None
        if not hall(T, F):
            return None
        best = None
        for gi, g in enumerate(groups):
            if any(z in T for z in g):
                continue
            left = [z for z in g if z not in F]
            if not left:
                return None
            if best is None or len(left) < len(best[1]):
                best = (gi, left)
        if best is None:
            return T
        for l in best[1]:
            T2, F2 = set(T), set(F)
            if assign(T2, F2, l) and ac(T2, F2, {gk for x in F2 - F for gk in owner[x]}):
                out = rec(T2, F2, True)
                if out is not None:
                    return out
        return None
    try:
        return rec(set(), set()), stats
    except TimeoutError:
        return 'timeout', stats


def main(ar4, as9):
    sys.path.insert(0, 'verifier')
    import experiments.claude_as2_latin_route as AS2
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    at1 = {(r['set'], r['n'], r['k'], r['kind']): r for r in json.loads(Path('experiments/results/at1-latin-complete/run.json').read_text())['rows']}
    rows = []
    order = []
    for work, res in ((as9, 'as9-futoshiki-large'), (ar4, 'ar4-futoshiki')):
        man = {m['name']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        ps = sorted(Path(work, 'src').glob('*.cnf'), key=lambda p: p.stem != '01a1c56c61c8b698')
        order += [(res, p, man[p.stem]) for p in ps]
    for res, p, m in order:
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        t = time.process_time()
        dec, why = AS2.decode(cnf)
        blocks = families(*dec) if dec else None
        t1 = time.process_time()
        if blocks is None:
            verdict, stats = 'declined', {}
        else:
            ch, stats = solve(cnf, dec, blocks)
            if ch == 'timeout':
                verdict = 'timeout'
            elif ch is None:
                verdict = 'UNSAT'
            else:
                model = {abs(l): (l in ch) == (l > 0) for l in dec[2]}
                verdict = 'SAT' if all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf) else 'model fails'
        a = at1[(res, m['n'], m['k'], m['kind'])]
        rows.append(dict(set=res, source=p.stem, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], blocks=len(blocks) if blocks else None,
                         family_cpu=round(t1 - t, 2), verdict=verdict, cpu=round(time.process_time() - t, 2), at1=a['verdict'], at1_nodes=a['nodes'], **stats))
        print(json.dumps(rows[-1]), flush=True)
    exact = lambda r: r['verdict'] == ('SAT' if r['truth'] else 'UNSAT')
    s = dict(load=os.getloadavg(), sources=len(rows), exact=sum(exact(r) for r in rows), at1_exact=sum(r['at1'] == ('SAT' if r['truth'] else 'UNSAT') for r in rows),
             wrong=[r['source'] for r in rows if r['verdict'] in ('SAT', 'UNSAT') and not exact(r)],
             changed=[(r['source'], r['at1'], r['verdict']) for r in rows if r['verdict'] != r['at1']],
             target=next(r for r in rows if r['source'] == '01a1c56c61c8b698'))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
