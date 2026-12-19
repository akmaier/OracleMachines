"""AT2: AS4's missed Graeco-Latin order 7 SAT members decided from blinded clauses -- a generalised Latin route.
Decoding (literal space only):
  1. exactly-one groups: for the largest width k >= 3, the width-k clauses whose literals are pairwise at-most-one (so the
     all-negative orthogonality 4-clauses are not taken as groups at k = 4); every group literal must lie in the same
     number m >= 3 of them (m = 3 for a Graeco-Latin pair: each square's literal lies in its cell, row-value and
     column-value group; there are 6k^2 groups). (A first version required m * k^2 clauses of width k with m groups per
     literal and declined every source; fixed before this result.)
  2. nogoods: every clause made only of negated group literals (the at-most-one binaries and the orthogonality
     4-clauses (-a(p,v) v -b(p,w) v -a(q,v) v -b(q,w))); positive units over group literals are givens.
Search (AS2 / AT8 generalised): choosing a literal makes it true and the rest of its m groups false; a nogood whose
members are all true but one falsifies the last; a nogood with all members true but two becomes a derived binary
nogood for the rest of the branch (for the orthogonality clauses: once a cell's pair (v, w) is fixed, no other cell may
take both v and w) -- without it order 7 timed out; a group left with one candidate forces it; an empty group fails;
arc consistency on the binary nogoods (AT8's incremental queue); branching on the open group with fewest candidates.
Model: true literals true, every other group literal false, checked on every clause; anything else declines.
Sources: AS4's 14 blinded sources (WORK/src, named as AS4's manifest), one 10 s slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at2_graeco_route WORK
  (or: ... uncapped WORK -- the order-7 SAT members with a 300 s cap)
Written by Opus (Claude Opus 5.5) for todo.md task AT2.
"""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/at2-graeco-route')


def decode(cnf):
    w = Counter(len(c) for c in cnf)
    bins = {frozenset(c) for c in cnf if len(c) == 2}
    for k in sorted((k for k in w if k >= 3), reverse=True):
        groups = [c for c in cnf if len(c) == k and all(frozenset((-a, -b)) in bins for i, a in enumerate(c) for b in c[i + 1:])]
        if len(groups) < 3 * k:
            continue
        owner = defaultdict(list)
        for gi, g in enumerate(groups):
            for l in g:
                owner[l].append(gi)
        m = Counter(len(v) for v in owner.values())
        if len(m) != 1 or next(iter(m)) < 3:
            continue
        m = next(iter(m))
        nogs = [tuple(-l for l in c) for c in cnf if c and all(-l in owner for l in c)]
        units = [c[0] for c in cnf if len(c) == 1 and c[0] in owner]
        return (k, m, groups, owner, nogs, units), None
    return None, 'no exactly-one groups'


def solve(dec):
    k, m, groups, owner, nogs, units = dec
    nog2 = defaultdict(set)
    big = defaultdict(list)                       # literal -> indices of nogoods (size > 2) containing it
    for i, n in enumerate(nogs):
        if len(n) == 2:
            nog2[n[0]].add(n[1])
            nog2[n[1]].add(n[0])
        else:
            for l in n:
                big[l].append(i)
    stats = dict(nodes=0)

    def partners(E, y):
        return nog2[y] | E[y] if y in E else nog2[y]

    def assign(T, F, E, l):
        todo = [l]
        while todo:
            x = todo.pop()
            if x in T:
                continue
            if x in F:
                return False
            T.add(x)
            touched = set()
            for gi in owner[x]:
                for y in groups[gi]:
                    if y != x:
                        if y in T:
                            return False
                        F.add(y)
                        touched.add(y)
            for y in partners(E, x):
                if y in T:
                    return False
                F.add(y)
                touched.add(y)
            for i in big[x]:
                rest = [z for z in nogs[i] if z not in T]
                if not rest:
                    return False
                if any(z in F for z in rest):
                    continue
                if len(rest) == 1:
                    F.add(rest[0])
                    touched.add(rest[0])
                elif len(rest) == 2:                 # a nogood with all but two members true: a derived binary
                    a_, b_ = rest
                    E.setdefault(a_, set()).add(b_)
                    E.setdefault(b_, set()).add(a_)
            for y in touched:
                for gj in owner[y]:
                    if any(z in T for z in groups[gj]):
                        continue
                    left = [z for z in groups[gj] if z not in F]
                    if not left:
                        return False
                    if len(left) == 1:
                        todo.append(left[0])
        return True

    def ac(T, F, E, dirty=None):
        queue = list(range(len(groups))) if dirty is None else list(dirty)
        seen = set(queue)
        while queue:
            gj = queue.pop()
            seen.discard(gj)
            if any(z in T for z in groups[gj]):
                continue
            left = [z for z in groups[gj] if z not in F]
            if not left:
                return False
            cand = set().union(*(partners(E, z) for z in left))
            for y in cand:
                if y in T or y in F or y in groups[gj]:
                    continue
                py = partners(E, y)
                if all(z in py for z in left):
                    before = set(F)
                    F.add(y)
                    for gi in owner[y]:
                        if any(z in T for z in groups[gi]):
                            continue
                        rest = [z for z in groups[gi] if z not in F]
                        if not rest:
                            return False
                        if len(rest) == 1 and not assign(T, F, E, rest[0]):
                            return False
                    for x in F - before:
                        for gk in owner[x]:
                            if gk not in seen:
                                seen.add(gk)
                                queue.append(gk)
        return True

    def rec(T, F, E, done=False):
        stats['nodes'] += 1
        if not done and not ac(T, F, E):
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
            T2, F2, E2 = set(T), set(F), {y: set(v) for y, v in E.items()}
            if assign(T2, F2, E2, l) and ac(T2, F2, E2, {gk for x in (F2 - F) | set(E2) for gk in owner[x]}):
                out = rec(T2, F2, E2, True)
                if out is not None:
                    return out
        return None
    T, F, E = set(), set(), {}
    for u in units:
        if not assign(T, F, E, u):
            return None, stats
    return rec(T, F, E), stats


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    dec, why = decode(cnf)
    if dec is None:
        return 'declined', why
    T, stats = solve(dec)
    if T is None:
        return 'declined', dict(why='no solution', **stats)
    model = {abs(l): (l in T) == (l > 0) for l in dec[3]}
    ok = all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    return ('SAT', dict(order=dec[0], groups_per_literal=dec[1], **stats)) if ok else ('declined', 'model fails a clause')


def main(work):
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['name']: m for m in json.loads(Path('experiments/results/as4-graeco-latin/manifest.json').read_text())}
    rows = []
    for p in sorted(Path(work, 'src').glob('*.cnf')):
        m = man[p.stem]
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(cnf), 10.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None)
        rows.append(dict(n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], result=r[0], info=r[1] if isinstance(r[1], (dict, type(None))) else str(r[1]),
                         cpu=round(time.process_time() - t, 3)))
        print(json.dumps(rows[-1]), flush=True)
    rows.sort(key=lambda r: (r['n'], r['k'], r['kind']))
    s = dict(load=os.getloadavg(), sources=len(rows), fired=sum(r['result'] == 'SAT' for r in rows),
             wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows),
             sat_missed=[(r['n'], r['k']) for r in rows if r['truth'] and r['result'] != 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


def uncapped(work):
    """the order-7 SAT members with a 300 s cap instead of 10 s -> uncapped.json"""
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    man = {m['name']: m for m in json.loads(Path('experiments/results/as4-graeco-latin/manifest.json').read_text())}
    rows = []
    for p in sorted(Path(work, 'src').glob('*.cnf')):
        m = man[p.stem]
        if m['n'] != 7:
            continue
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(cnf), 300.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None)
        rows.append(dict(n=7, k=m['k'], result=r[0], info=r[1], cpu=round(time.process_time() - t, 1)))
        print(json.dumps(rows[-1], default=str), flush=True)
    (OUT / 'uncapped.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1, default=str))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    uncapped(sys.argv[2]) if sys.argv[1] == 'uncapped' else main(sys.argv[1])
