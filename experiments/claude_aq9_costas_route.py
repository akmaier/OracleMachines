"""AQ9: a Costas route from blinded clauses -- recover AN4's permutation-matrix structure and its displacement gadgets,
build a Costas array of that order (Welch / Lempel-Golomb, AP11), and return a model checked on every clause.
Recognition (literal space only):
  1. exactly-one groups: the 2n clauses of width n (n >= 4) whose literals lie in exactly two of them; one family is the
     rows, the other the columns (decided below).
  2. occurrence cliques: the non-group variables z with ternary clauses (-x v -x' v z) over two group literals, grouped
     by their pairwise at-most-one clauses into cliques (one per displacement (dx, dy)); a clique's size is n - dx.
  3. order: in the cliques of size n - 1 (dx = 1), each ternary clause joins two row groups (adjacent rows) and two
     column groups whose column distance is dy; the cliques whose column pairs form a single path over all n columns
     have |dy| = 1; one of them (dy = +1 by choice) orders the columns, and the adjacent-row pairs order the rows (up to
     reversal, which keeps the Costas property).
  4. model: a Costas permutation pi of order n (AP11: Welch for p - 1, p - 2; Lempel-Golomb over GF(16) for 14) placed
     as x(row i, column pi(i)) true; each z set to whether its own (i, dx, dy) is realized; checked on every clause.
Sources: AO11's 8 blinded sources (orders 13-16, plain and prefix) and AN4's 14 (orders 6-12). Only orders with a
construction here (14, 15, 16; plus 6, 10, 12 by Welch p - 1 and 9, 11 by Welch p - 2) can fire, and only on the plain
(SAT) members -- a prefix member's units make the constructed model fail its check, so the route declines there.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq9_costas_route
Written by Opus (Claude Opus 5.5) for todo.md task AQ9.
"""
from collections import Counter, defaultdict
import hashlib
import importlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/aq9-costas-route')
LAST_MODEL = None
PRIMES = (5, 7, 11, 13, 17, 19, 23, 29, 31)


def costas_of(n):
    import experiments.claude_ap11_costas_constructions as AP11
    if n == 14:
        return AP11.lempel_golomb16()
    if n + 1 in PRIMES:
        return AP11.welch(n + 1)[0]
    if n + 2 in PRIMES:
        w = AP11.welch(n + 2)[0]
        return [v - 1 for v in w[1:]]
    if n <= 13:
        return search(n)                         # orders without a construction here (7, 8, 13): backtracking (AR2)
    return None


def search(n):
    """first Costas permutation of order n by backtracking on the difference triangle -- added for AR2."""
    perm, used, vec = [], [False] * n, [set() for _ in range(n)]

    def rec():
        i = len(perm)
        if i == n:
            return True
        for v in range(n):
            if used[v]:
                continue
            add = [(dx, v - perm[i - dx]) for dx in range(1, i + 1)]
            if any(dy in vec[dx] for dx, dy in add):
                continue
            for dx, dy in add:
                vec[dx].add(dy)
            used[v] = True
            perm.append(v)
            if rec():
                return True
            perm.pop()
            used[v] = False
            for dx, dy in add:
                vec[dx].discard(dy)
        return False
    return perm if rec() else None


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    rec = recognize(cnf)
    if rec[0] == 'declined':
        return rec
    n, owner, pairs_of, rowg, colg, ri, corder = rec
    pi = costas_of(n)
    if pi is None:
        return 'declined', f'no construction for order {n}'
    ci = {g: i for i, g in enumerate(corder)}
    val = {}
    for l in owner:
        i, v = ri[rowg(l)], ci[colg(l)]
        val[abs(l)] = (pi[i] == v) == (l > 0)
    for z, prs in pairs_of.items():
        a, b = prs[0]
        i1, i2 = ri[rowg(a)], ri[rowg(b)]
        v1, v2 = ci[colg(a)], ci[colg(b)]
        if i1 > i2:
            i1, i2, v1, v2 = i2, i1, v2, v1
        dx, dy = i2 - i1, v2 - v1
        val[abs(z)] = (pi[i1 + dx] - pi[i1] == dy) == (z > 0)
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    global LAST_MODEL
    LAST_MODEL = val if ok else None              # S19-12: the checked assignment, for writing a model file
    return ('SAT' if ok else 'declined'), (dict(order=n) if ok else 'constructed model fails a clause (e.g. prefix units)')


def recognize(cnf):
    """steps 1-3: ('declined', why) or (n, owner, pairs_of, rowg, colg, row index, column order) -- split out for AR1."""
    w = Counter(len(c) for c in cnf)
    cand = [k for k, v in w.items() if k >= 4 and v == 2 * k]
    if not cand:
        return 'declined', 'no exactly-one family'
    n = max(cand)
    groups = [c for c in cnf if len(c) == n]
    owner = defaultdict(list)
    for gi, g in enumerate(groups):
        for l in g:
            owner[l].append(gi)
    if len(owner) != n * n or any(len(v) != 2 for v in owner.values()):
        return 'declined', 'group literals'
    pairs_of = defaultdict(list)                   # z literal -> [(x, x')]
    for c in cnf:
        if len(c) == 3:
            xs = [-l for l in c if -l in owner]
            zs = [l for l in c if -l not in owner and l not in owner]
            if len(xs) == 2 and len(zs) == 1:
                pairs_of[zs[0]].append((xs[0], xs[1]))
    if not pairs_of:
        return 'declined', 'no displacement gadgets'
    zset = set(pairs_of)
    adj = defaultdict(set)
    for c in cnf:
        if len(c) == 2 and -c[0] in zset and -c[1] in zset:
            adj[-c[0]].add(-c[1])
            adj[-c[1]].add(-c[0])
    cliques, seen = [], set()
    for z in zset:
        if z in seen:
            continue
        comp, st = set(), [z]
        while st:
            u = st.pop()
            if u in comp:
                continue
            comp.add(u)
            st += list(adj[u] - comp)
        seen |= comp
        cliques.append(comp)
    dx1 = [comp for comp in cliques if len(comp) == n - 1]
    gsets = [set(g) for g in groups]
    famA = {0} | {gi for gi in range(len(groups)) if not (gsets[gi] & gsets[0])}   # groups of one family are disjoint
    famB = set(range(len(groups))) - famA
    if len(famA) != n or len(famB) != n:
        return 'declined', 'group families'
    best = None
    for fam in (famA, famB):                     # the family whose groups the dx = 1 gadgets join in a path is the rows
        rowg = lambda l, f=fam: next(g for g in owner[l] if g in f)
        rnb = defaultdict(set)
        for comp in dx1:
            for z in comp:
                for x1, x2 in pairs_of[z]:
                    r1, r2 = rowg(x1), rowg(x2)
                    if r1 != r2:
                        rnb[r1].add(r2)
                        rnb[r2].add(r1)
        ends = [r for r in rnb if len(rnb[r]) == 1]
        if len(rnb) == n and len(ends) == 2 and all(len(v) <= 2 for v in rnb.values()):
            rorder, prev = [min(ends)], None
            while len(rorder) < n:
                nx_ = [r for r in rnb[rorder[-1]] if r != prev]
                if not nx_:
                    break
                prev = rorder[-1]
                rorder.append(nx_[0])
            if len(rorder) == n:
                best = (fam, rorder)
                break
    if best is None:
        return 'declined', 'row order'
    rowfam, rorder = best
    rowg = lambda l: next(g for g in owner[l] if g in rowfam)
    colg = lambda l: next(g for g in owner[l] if g not in rowfam)
    ri = {g: i for i, g in enumerate(rorder)}
    corder = None
    for comp in dx1:                             # orient each pair by the row order; a dy = +-1 clique is a directed path
        nxt = {}
        for z in comp:
            for x1, x2 in pairs_of[z]:
                if ri[rowg(x1)] > ri[rowg(x2)]:
                    x1, x2 = x2, x1
                nxt[colg(x1)] = colg(x2)
        starts = [c for c in nxt if c not in set(nxt.values())]
        if len(nxt) == n - 1 and len(starts) == 1:
            order = [starts[0]]
            while order[-1] in nxt and len(order) <= n:
                order.append(nxt[order[-1]])
            if len(order) == n and len(set(order)) == n:
                corder = order
                break
    if corder is None:
        return 'declined', 'column order'
    return n, owner, pairs_of, rowg, colg, ri, corder

def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam, mod, tag, res in (('AN4', 'experiments.claude_an4_costas', 'an4', 'an4-costas'), ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas')):
        M = importlib.import_module(mod)
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for meta, cnf in M.instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.blind(cnf, f'{tag}:blind:{ch}')
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: route(b), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            rows.append(dict(family=fam, n=meta['n'], kind=meta['kind'], truth=meta['truth'], source=man[ch]['name'], result=r[0],
                             info=str(r[1]), cpu=round(time.process_time() - t, 3)))
            print(json.dumps(rows[-1]), flush=True)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=sum(r['result'] == 'SAT' for r in rows),
             wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows),
             ao11_sat_decided=[r['n'] for r in rows if r['family'] == 'AO11' and r['result'] == 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
