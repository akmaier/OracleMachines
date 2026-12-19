"""U19-16: a chain-bound rule in the Latin route, on AS9's n = 11, k = 1 UNSAT member (01a1c56c61c8b698) and, for
unchanged verdicts, AT1's 32 Futoshiki sources (AR4 20 + AS9 12).
Decoding (exact, literal space only): AS2.decode's groups; T19-10's three families and blocks; the cell family as in
U19-15 (fewest distinct cell pairs over the clue nogoods); a literal's row and column are its blocks in the two
(cell, other) family pairs, its value its block in the (other, other) pair. Clue nogoods (-a v -b with a, b in no common
group) are grouped per cell pair; each pair's forbidden value pairs must be exactly {(v, w): v >= w} (or v > w) under
one global value order, which is recovered from the first clue (per value, the number of forbidden partners) and
checked on every clue -- the route declines otherwise. Clues become directed edges A < B.
The plain chain bound (a chain A1 < ... < AL forces val(AL) >= L) is already implied by AS2's arc consistency on the
clue nogoods at its fixpoint (it is bounds propagation along each edge), so the rule added here is its generalisation
through Latin lines:
  for a cell A and a line (row or column) L, S = the cells of L reachable from A by clue edges (A excluded). In every
  solution each cell of S is > val(A) (transitivity) and the cells of S are pairwise distinct (one line), so |S|
  distinct values above val(A) are taken from U = the union of S's domains: val(A) < the |S|-th largest value of U
  (fail if |U| < |S|). Symmetrically with the cells reaching A: val(A) > the |S|-th smallest value of their union.
Sound (removes only values in no solution), so verdicts stay exact. Run after AS2's arc consistency at every node,
alternating with it to a fixpoint, as T19-10's Hall rule.
Arms on the target (600 s cap each): AS2 + chain; AS2 + Hall + chain (T19-10: timeout at 600 s); AS2 + Hall + probing
+ chain (U19-14: 33.5 s). AT1's 32 sources with AS2 + chain (600 s cap): verdicts vs AT1.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_16_chain_bound AR4_WORK AS9_WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-16.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-16-chain-bound')


def decode_chains(cnf, dec):
    """returns (cellv, cells, lines, succ, pred) or None: cellv[l] = (cell, rank); cells[c] = {rank: literal};
    lines = list of cell sets; succ / pred = transitive clue closure per cell."""
    import experiments.claude_t19_10_hall as H
    k, groups, owner = dec
    nb = [set() for _ in groups]
    for l, gs in owner.items():
        for a in gs:
            for b in gs:
                if a != b:
                    nb[a].add(b)
    fam_of, fams = {}, []
    for g in range(len(groups)):
        if g in fam_of:
            continue
        f = [h for h in range(len(groups)) if h == g or (h not in nb[g] and len(nb[g] & nb[h]) != 1)]
        for h in f:
            fam_of[h] = len(fams)
        fams.append(f)
    if len(fams) != 3 or any(len(f) != k * k for f in fams) or H.families(k, groups, owner) is None:
        return None
    gs = lambda l: set(owner[l])
    clue = [(-c[0], -c[1]) for c in cnf if len(c) == 2 and -c[0] in owner and -c[1] in owner and not (gs(-c[0]) & gs(-c[1]))]
    if not clue:
        return None
    fg = lambda l, fi: next(g for g in owner[l] if fam_of[g] == fi)
    cf = min(range(3), key=lambda fi: len({frozenset((fg(a, fi), fg(b, fi))) for a, b in clue}))
    o1, o2 = [fi for fi in range(3) if fi != cf]
    # value of a literal: the connected component of (o1, o2) groups through it (a value's row-value and column-value groups)
    par = {g: g for g in fams[o1] + fams[o2]}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for l in owner:
        par[find(fg(l, o1))] = find(fg(l, o2))
    val = {l: find(fg(l, o1)) for l in owner}
    if len(set(val.values())) != k:
        return None
    cell = {l: fg(l, cf) for l in owner}
    per = defaultdict(set)
    for a, b in clue:
        per[(cell[a], cell[b])].add((val[a], val[b]))
        per[(cell[b], cell[a])].add((val[b], val[a]))
    (A, B), first = next(iter(per.items()))
    cnt = defaultdict(int)
    for v, w in first:
        cnt[v] += 1
    vals = sorted(set(val.values()), key=lambda v: (cnt[v], v))
    rank = {v: i for i, v in enumerate(vals)}
    ge = {(v, w) for v in vals for w in vals if rank[v] >= rank[w]}
    gt = {(v, w) for v in vals for w in vals if rank[v] > rank[w]}
    edges = set()
    for (A, B), fp in per.items():
        if fp in (ge, gt):
            edges.add((A, B))                          # x(A, v) excludes x(B, w) for w <= v: A < B
        elif {(w, v) for v, w in fp} not in (ge, gt):
            return None
    cellv = {l: (cell[l], rank[val[l]]) for l in owner}
    cells = defaultdict(dict)
    for l, (c, r) in cellv.items():
        cells[c][r] = l
    if any(len(d) != k for d in cells.values()):
        return None
    lines = []
    for fi in (o1, o2):                                 # lines: cells sharing a row-value (resp. column-value) group
        # a cell's literals x(r, c, v) lie in the groups R(r, v) for all v: that set of fi-groups depends only on the line
        bucket = defaultdict(set)
        for c in cells:
            bucket[frozenset(fg(l, fi) for l in cells[c].values())].add(c)
        if len(bucket) != k or any(len(s) != k for s in bucket.values()):
            return None
        lines += list(bucket.values())
    succ, pred = defaultdict(set), defaultdict(set)
    out = defaultdict(set)
    for A, B in edges:
        out[A].add(B)
    for c in cells:
        st, seen = list(out[c]), set()
        while st:
            u = st.pop()
            if u in seen:
                continue
            seen.add(u)
            st += out[u]
        if c in seen:
            return None                                 # a clue cycle: no solution, left to the search
        succ[c] = seen
        for d in seen:
            pred[d].add(c)
    return dict(cellv=cellv, cells=dict(cells), lines=lines, succ=succ, pred=pred, edges=len(edges), k=k)


def solve(cnf, dec, ch, blocks=None, probe=False, cap=600.0):
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_t19_10_hall as H
    k, groups, owner = dec
    stats = dict(nodes=0, chain_pruned=0, chain_fail=0, hall_pruned=0, hall_fail=0, probes=0, probe_false=0)
    t0 = time.process_time()
    env = {}
    src = Path(AS2.__file__).read_text()
    a, b = src.index('def solve(cnf, dec):'), src.index('    def rec(T, F, done=False):')
    exec(compile(src[a:b].replace('def solve(cnf, dec):', 'def setup(cnf, dec):') + '    return assign, ac\n', 'as2_setup', 'exec'), AS2.__dict__ | env, env)
    assign, ac = env['setup'](cnf, dec)
    cells, lines, succ, pred = ch['cells'], ch['lines'], ch['succ'], ch['pred']
    tasks = [(A, S & L, d) for A in cells for L in lines for S, d in ((succ[A], 1), (pred[A], -1)) if S & L]

    def dom(c, T, F):
        lits = cells[c]
        t = [r for r, l in lits.items() if l in T]
        return t if t else [r for r, l in lits.items() if l not in F]

    def chain_rule(T, F):
        pruned = set()
        for A, S, d in tasks:
            U = sorted({r for c in S for r in dom(c, T, F)}, reverse=(d == 1))
            if len(U) < len(S):
                stats['chain_fail'] += 1
                return None
            bound = U[len(S) - 1]
            for r in dom(A, T, F):
                if (d == 1 and r >= bound) or (d == -1 and r <= bound):
                    pruned.add(cells[A][r])
        return pruned

    def apply(T, F, pruned):
        if any(l in T for l in pruned):
            return False
        F.update(pruned)
        dirty = {g for l in pruned for g in owner[l]}
        for g in dirty:
            if any(z in T for z in groups[g]):
                continue
            left = [z for z in groups[g] if z not in F]
            if not left:
                return False
            if len(left) == 1 and not assign(T, F, left[0]):
                return False
        return ac(T, F, dirty)

    def extra(T, F):
        while True:
            pruned = chain_rule(T, F)
            if pruned is None:
                return False
            pruned -= F
            stats['chain_pruned'] += len(pruned)
            if blocks is not None:
                for blk in blocks:
                    r = H.regin(blk, F | pruned)
                    if r is None:
                        stats['hall_fail'] += 1
                        return False
                    new = {l for l in r if l not in F and l not in pruned}
                    stats['hall_pruned'] += len(new)
                    pruned |= new
            if not pruned:
                return True
            if not apply(T, F, pruned):
                return False

    def tick():
        if time.process_time() - t0 > cap:
            raise TimeoutError

    def rec(T, F, done=False):
        stats['nodes'] += 1
        tick()
        if not done and not ac(T, F):
            return None
        if not extra(T, F):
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
        T0, F0 = set(), set()
        if not (ac(T0, F0) and extra(T0, F0)):
            return None, stats
        stats['root_chain_pruned'] = stats['chain_pruned']
        if probe:
            changed = True
            while changed:
                changed = False
                for y in [y for y in owner if y not in T0 and y not in F0]:
                    if y in T0 or y in F0:
                        continue
                    tick()
                    stats['probes'] += 1
                    T2, F2 = set(T0), set(F0)
                    if not (assign(T2, F2, y) and ac(T2, F2, {gk for x in F2 - F0 for gk in owner[x]}) and extra(T2, F2)):
                        stats['probe_false'] += 1
                        F0.add(y)
                        changed = True
                        if not (ac(T0, F0, set(owner[y])) and extra(T0, F0)):
                            return None, stats
        return rec(T0, F0, True), stats
    except TimeoutError:
        return 'timeout', stats


def main(ar4, as9):
    sys.path.insert(0, 'verifier')
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_t19_10_hall as H
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    at1 = {(r['set'], r['n'], r['k'], r['kind']): r for r in json.loads(Path('experiments/results/at1-latin-complete/run.json').read_text())['rows']}
    order = []
    for work, res in ((as9, 'as9-futoshiki-large'), (ar4, 'ar4-futoshiki')):
        man = {m['name']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        order += [(res, p, man[p.stem]) for p in sorted(Path(work, 'src').glob('*.cnf'))]

    def run(cnf, dec, ch, **kw):
        t = time.process_time()
        r, stats = solve(cnf, dec, ch, **kw)
        if r == 'timeout':
            v = 'timeout'
        elif r is None:
            v = 'UNSAT'
        else:
            model = {abs(l): (l in r) == (l > 0) for l in dec[2]}
            v = 'SAT' if all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf) else 'model fails'
        return dict(verdict=v, cpu=round(time.process_time() - t, 2), **stats)
    target = {}
    tp = next(p for _, p, _ in order if p.stem == '01a1c56c61c8b698')
    cnf = [tuple(c) for c in VM.read_dimacs(tp.read_bytes())]
    dec, _ = AS2.decode(cnf)
    t = time.process_time()
    ch = decode_chains(cnf, dec)
    target['decode'] = dict(ok=ch is not None, cpu=round(time.process_time() - t, 2), clue_edges=ch and ch['edges'],
                            chain_tasks=ch and sum(1 for A in ch['cells'] for L in ch['lines'] for S in (ch['succ'][A], ch['pred'][A]) if S & L))
    print(json.dumps(target), flush=True)
    blocks = H.families(*dec)
    for arm, kw in (('chain', {}), ('hall+chain', dict(blocks=blocks)), ('hall+probe+chain', dict(blocks=blocks, probe=True))):
        target[arm] = run(cnf, dec, ch, **kw)
        print(json.dumps({arm: target[arm]}), flush=True)
    rows = []
    for res, p, m in order:
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        dec, why = AS2.decode(cnf)
        ch = decode_chains(cnf, dec) if dec else None
        a = at1[(res, m['n'], m['k'], m['kind'])]
        row = dict(set=res, source=p.stem, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], at1=a['verdict'], decoded=ch is not None)
        if ch is not None:
            row.update(run(cnf, dec, ch))
        else:
            row['verdict'] = 'declined'
        rows.append(row)
        print(json.dumps(row), flush=True)
    exact = lambda v, t: v == ('SAT' if t else 'UNSAT')
    s = dict(load=os.getloadavg(), target=target, sources=len(rows), exact=sum(exact(r['verdict'], r['truth']) for r in rows),
             at1_exact=sum(exact(r['at1'], r['truth']) for r in rows), decoded=sum(r['decoded'] for r in rows),
             wrong=[r['source'] for r in rows if r['verdict'] in ('SAT', 'UNSAT') and not exact(r['verdict'], r['truth'])],
             changed=[(r['source'], r['at1'], r['verdict']) for r in rows if r['verdict'] != r['at1']])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
