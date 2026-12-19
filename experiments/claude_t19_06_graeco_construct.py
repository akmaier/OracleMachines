"""T19-06: a construction route for Graeco-Latin pairs from blinded clauses (AS4 / AT9 encoding).
Decoding (literal space only):
  1. groups: AT2.decode's exactly-one groups (6n^2 groups of width n; every literal in 3); nogoods: the 4-literal
     orthogonality clauses.
  2. squares: the connected components of the group-intersection graph -- square A's groups never meet B's.
  3. families within a square: two disjoint groups are in the same family iff their numbers of common neighbouring
     groups is not 1 (same family: 0 or n; different families: 1); a union-find over that relation gives 3 families.
  4. cells: a 4-clause (-a(p,v) v -b(p,w) v -a(q,v) v -b(q,w)) pairs A- and B-literals of the same cell; the family of A
     (and of B) whose groups the 4-clauses' A / B literals at the same cell share is the cell family; A's cell group at
     cell p is matched to B's cell group at p by co-occurrence: over all 4-clauses, an A cell group occurs with its own
     B partner in every clause that contains it and with any other B cell group only occasionally (a first version took
     the first consistent pairing and mislabelled cells beyond n = 3).
  5. labels: in A, rows = classes of cell groups meeting a common row-value group, where the row-value family is the
     non-cell family whose groups meet n cell groups of a single row class ... implemented as: for each non-cell family F
     of A, cell groups meeting the same F-group form a class; the two non-cell families give the two coordinates (call
     them rows and columns); values of a literal = the class of its row-value group under 'shares a column-value
     neighbour' (same value).
  6. givens: positive units on group literals, read as (row, col, A value) / (row, col, B value).
Construction: base pair (r + c, 2r + c) mod n (odd n) or (r xor c, 2r xor c) over GF(4) / GF(8); backtracking over row
and column bijections constrained by the givens, with symbol bijections for A and B built on the fly (injective); the
full pair is then written as a model (each cell's A / B literal true, others false) and checked on every clause;
transposed coordinates are tried if the first assignment of rows / columns fails.
Sources: AS4's SAT members (n = 3, 4, 5, 7) and AT9's (n = 8, 9), 10 s slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_06_graeco_construct SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-06.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-06-graeco-construct')
GF4 = [[0, 0, 0, 0], [0, 1, 2, 3], [0, 2, 3, 1], [0, 3, 1, 2]]


def base_pair(n):
    import experiments.claude_at9_graeco_large as AT9
    if n == 4:
        return [[r ^ c for c in range(n)] for r in range(n)], [[GF4[2][r] ^ c for c in range(n)] for r in range(n)]
    if n == 8:
        return [[r ^ c for c in range(n)] for r in range(n)], [[AT9.gf8mul(2, r) ^ c for c in range(n)] for r in range(n)]
    if n % 2:
        return [[(r + c) % n for c in range(n)] for r in range(n)], [[(2 * r + c) % n for c in range(n)] for r in range(n)]
    return None


class UF:
    def __init__(self, items):
        self.p = {x: x for x in items}

    def f(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


def decode(cnf):
    import experiments.claude_at2_graeco_route as AT2
    dec, why = AT2.decode(cnf)
    if dec is None:
        return None, why
    n, m, groups, owner, nogs, units = dec
    if m != 3:
        return None, 'not 3 groups per literal'
    G = len(groups)
    meets = [set() for _ in range(G)]
    for l, gs in owner.items():
        for a in gs:
            for b in gs:
                if a != b:
                    meets[a].add(b)
    uf = UF(range(G))
    for gi in range(G):
        for gj in meets[gi]:
            uf.u(gi, gj)
    comps = defaultdict(list)
    for gi in range(G):
        comps[uf.f(gi)].append(gi)
    if len(comps) != 2:
        return None, f'{len(comps)} squares'
    sq = list(comps.values())
    fam = {}
    for k, gl in enumerate(sq):
        u2 = UF(gl)
        for a in gl:
            for b in gl:
                if a < b and b not in meets[a] and len(meets[a] & meets[b]) != 1:
                    u2.u(a, b)
        cls = defaultdict(list)
        for g in gl:
            cls[u2.f(g)].append(g)
        if len(cls) != 3 or any(len(v) != n * n for v in cls.values()):
            return None, 'families'
        for fi, members in enumerate(cls.values()):
            for g in members:
                fam[g] = (k, fi)
    sqof = {l: fam[owner[l][0]][0] for l in owner}
    # cell families: 4-clause literals of different squares at the same cell share their cell groups via the clause
    four = [c for c in nogs if len(c) == 4]
    if not four:
        return None, 'no orthogonality clauses'
    a1, b1, a2, b2 = None, None, None, None
    c0 = four[0]
    As = [l for l in c0 if sqof[l] == 0]
    Bs = [l for l in c0 if sqof[l] == 1]
    # in a 4-clause the two A literals share a value group (same v) and the two B literals share one (same w);
    # the cell family of A is the family not containing a group common to both A literals
    def common(x, y):
        return set(owner[x]) & set(owner[y])
    if len(As) != 2 or len(Bs) != 2:
        return None, '4-clause shape'
    valfamA = {fam[g][1] for g in common(*As)}
    valfamB = {fam[g][1] for g in common(*Bs)}
    # each square's cells family: the one family that is not a 'value' family; value families are those containing a
    # group shared by the two A literals of some 4-clause (one per clause; collect over all clauses)
    vf = {0: set(), 1: set()}
    for c in four:
        As = [l for l in c if sqof[l] == 0]
        Bs = [l for l in c if sqof[l] == 1]
        if len(As) == 2 and len(Bs) == 2:
            vf[0] |= {fam[g][1] for g in common(*As)}
            vf[1] |= {fam[g][1] for g in common(*Bs)}
    cellfam = {}
    for k in (0, 1):
        rest = {0, 1, 2} - vf[k]
        if len(rest) != 1:
            return None, f'cell family of square {k}: {sorted(vf[k])}'
        cellfam[k] = rest.pop()
    cellA = {g for g in range(G) if fam[g] == (0, cellfam[0])}
    cellB = {g for g in range(G) if fam[g] == (1, cellfam[1])}
    cell_of = lambda l, k: next(g for g in owner[l] if fam[g] == (k, cellfam[k]))
    # match A cell groups to B cell groups through 4-clauses: a(p, v) and b(p, w) at the same cell p appear together;
    # the pairing (A literal, B literal) of the same cell is the one where the clause's A / B literals do not share a value
    cooc = defaultdict(lambda: defaultdict(int))
    for c in four:
        As = [l for l in c if sqof[l] == 0]
        Bs = [l for l in c if sqof[l] == 1]
        if len(As) != 2 or len(Bs) != 2:
            continue
        for x in As:
            for y in Bs:
                cooc[cell_of(x, 0)][cell_of(y, 1)] += 1
    match = {ca: max(row, key=row.get) for ca, row in cooc.items()}   # a cell's own B partner occurs in every clause with it
    if len(set(match.values())) != len(match):
        return None, 'cell matching not injective'
    if len(match) != n * n:
        return None, f'cell matching {len(match)}'
    # rows / cols of A: the two non-cell families; cell groups meeting a common group of that family form a coordinate class
    nonc = sorted({0, 1, 2} - {cellfam[0]})
    coord = []
    for f in nonc:
        u3 = UF(sorted(cellA))
        fgroups = [g for g in range(G) if fam[g] == (0, f)]
        for g in fgroups:
            cs = [h for h in meets[g] if h in cellA]
            for h in cs[1:]:
                u3.u(cs[0], h)
        lab = {}
        for h in cellA:
            lab.setdefault(u3.f(h), len(lab))
        if len(lab) != n:
            return None, 'coordinate classes'
        coord.append({h: lab[u3.f(h)] for h in cellA})
    # values: for square k, value class of a literal = class of its group in family nonc[0] of k under 'meet the same
    # group of family nonc[1]' (row-value groups (r, v) and (r', v) meet the same column-value groups)
    def values(k):
        nonck = sorted({0, 1, 2} - {cellfam[k]})
        f0 = [g for g in range(G) if fam[g] == (k, nonck[0])]
        u4 = UF(f0)
        for g in range(G):
            if fam[g] == (k, nonck[1]):
                cs = [h for h in meets[g] if fam[h] == (k, nonck[0])]
                for h in cs[1:]:
                    u4.u(cs[0], h)
        lab = {}
        for g in f0:
            lab.setdefault(u4.f(g), len(lab))
        if len(lab) != n:
            return None
        return {l: lab[u4.f(next(g for g in owner[l] if fam[g] == (k, nonck[0])))] for l in owner if sqof[l] == k}
    va, vb = values(0), values(1)
    if va is None or vb is None:
        return None, 'value classes'
    inv = {v: k for k, v in match.items()}
    rc = lambda l: (coord[0][cell_of(l, 0)], coord[1][cell_of(l, 0)]) if sqof[l] == 0 else (coord[0][inv[cell_of(l, 1)]], coord[1][inv[cell_of(l, 1)]])
    lit = {}
    for l in owner:
        r, c = rc(l)
        lit[(sqof[l], r, c, va[l] if sqof[l] == 0 else vb[l])] = l
    giv = {}
    for u in units:
        r, c = rc(u)
        giv.setdefault((r, c), [None, None])[sqof[u]] = va[u] if sqof[u] == 0 else vb[u]
    return dict(n=n, lit=lit, givens=giv), None


def construct(n, giv):
    base = base_pair(n)
    if base is None:
        return None
    PA, PB = base
    cells = sorted(giv)
    for transpose in (False, True):
        g = {((c, r) if transpose else (r, c)): v for (r, c), v in giv.items()}
        cl = sorted(g)
        pi, sg, al, be = {}, {}, {}, {}

        def ok_map(m, k, v):
            return m.get(k, v) == v and (k in m or v not in m.values())

        def rec(i):
            if i == len(cl):
                return True
            r, c = cl[i]
            a, b = g[(r, c)]
            for pr in ([pi[r]] if r in pi else [x for x in range(n) if x not in pi.values()]):
                for sc in ([sg[c]] if c in sg else [x for x in range(n) if x not in sg.values()]):
                    va, vb = PA[pr][sc], PB[pr][sc]
                    if (a is not None and not ok_map(al, va, a)) or (b is not None and not ok_map(be, vb, b)):
                        continue
                    saved = (dict(pi), dict(sg), dict(al), dict(be))
                    pi[r], sg[c] = pr, sc
                    if a is not None:
                        al[va] = a
                    if b is not None:
                        be[vb] = b
                    if rec(i + 1):
                        return True
                    pi.clear(); pi.update(saved[0]); sg.clear(); sg.update(saved[1]); al.clear(); al.update(saved[2]); be.clear(); be.update(saved[3])
            return False
        if rec(0):
            for m in (pi, sg, al, be):
                free = [x for x in range(n) if x not in m.values()]
                for k in range(n):
                    if k not in m:
                        m[k] = free.pop(0)
            A = [[al[PA[pi[r]][sg[c]]] for c in range(n)] for r in range(n)]
            B = [[be[PB[pi[r]][sg[c]]] for c in range(n)] for r in range(n)]
            if transpose:
                A = [list(x) for x in zip(*A)]
                B = [list(x) for x in zip(*B)]
            return A, B
    return None


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    d, why = decode(cnf)
    if d is None:
        return 'declined', why, None
    n = d['n']
    pair = construct(n, d['givens'])
    if pair is None:
        return 'declined', 'no construction fits the givens', None
    A, B = pair
    val = {abs(l): False if l > 0 else True for l in d['lit'].values()}
    for r in range(n):
        for c in range(n):
            for k, v in ((0, A[r][c]), (1, B[r][c])):
                l = d['lit'][(k, r, c, v)]
                val[abs(l)] = l > 0
    ok = all(any(val.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    return ('SAT', dict(n=n), val) if ok else ('declined', 'model fails a clause', None)


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import vm
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for res, d in (('as4-graeco-latin', 'as4'), ('at9-graeco-large', 'at9')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            if not m['truth']:
                continue
            raw = (scratch / d / 'src' / f"{m['name']}.cnf").read_bytes()
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: route(cnf), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None, None)
            row = dict(n=m['n'], k=m['k'], name=m['name'], result=r[0], info=str(r[1])[:80], cpu=round(time.process_time() - t, 2))
            if r[0] == 'SAT':
                (work / f"{m['name']}.cnf").write_bytes(raw)
                (work / f"{m['name']}.model.json").write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                              true=sorted(v for v, x in r[2].items() if x))))
                row['verify_model'] = vm(work / f"{m['name']}.model.json")
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
