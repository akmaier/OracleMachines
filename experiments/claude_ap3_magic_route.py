"""AP3: a magic-square route from blinded clauses -- decode AN11's encoding (cells, values with their numbers, lines and
their geometry, the partial-sum states), place a constructed square (Siamese for odd n, doubly-even for n = 0 mod 4) and
return a model checked on every clause.
Decoding (literal space only):
  1. exactly-one groups: the 2N clauses of width N (N = n^2) whose literals pairwise have at-most-one clauses; every group
     literal lies in exactly two groups.
  2. lines: each line's sum gadget starts at a positive unit literal s00 (a non-group literal); a transition clause is
     (-s v -x v s') with x a group literal. From s00 all transitions use one group (the line's first cell); the x
     literals' other groups are values. Following the transitions of the reached states gives the line's cells in order.
  3. value numbers: from s00 of one line, the depth-2 states reached by (value V at cell 0, value W at cell 1) are shared
     exactly by the pairs with equal sums. The value V whose (V, V) pair is alone in its sum class is 1 or N (mirror
     images; either gives a magic square); with that V as 1, value W gets the size of the sum class of (1, W).
  4. geometry: of the 2n + 2 lines, two families of n pairwise disjoint lines are rows and columns, the other two lines
     are diagonals; columns are ordered by the first diagonal (row r's diagonal cell is in column r) and rows so that the
     second diagonal is the anti-diagonal.
  5. model: the square's values placed on the recovered cells (the x literal of (cell, value number) true, the cell's
     others false); per line the states reached by the actual values true, every other state literal false.
Sources: AN11's four blinded sources (orders 2-5; the route answers SAT only, so order 2 must be declined). One 10 s
slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap3_magic_route
Written by Opus (Claude Opus 5.5) for todo.md task AP3.
"""
from collections import Counter, defaultdict
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ap3-magic-route')
LAST_MODEL = None


def lux(n):
    """Conway's LUX method for n = 4m + 2 (m >= 1) -- added for AQ8."""
    import experiments.claude_ao3_magic_constructions as AO3
    k = n // 2
    m = (k - 1) // 2
    S = AO3.siamese(k)
    P = [['L'] * k for _ in range(m + 1)] + [['U'] * k] + [['X'] * k for _ in range(k - m - 2)]
    P[m][m], P[m + 1][m] = 'U', 'L'
    g = [[0] * n for _ in range(n)]
    for i in range(k):
        for j in range(k):
            b = 4 * (S[i][j] - 1)
            blk = {'L': [[b + 4, b + 1], [b + 2, b + 3]], 'U': [[b + 1, b + 4], [b + 2, b + 3]], 'X': [[b + 1, b + 4], [b + 3, b + 2]]}[P[i][j]]
            for a in range(2):
                for c in range(2):
                    g[2 * i + a][2 * j + c] = blk[a][c]
    return g


def construct(n):
    import experiments.claude_ao3_magic_constructions as AO3
    if n % 2:
        return AO3.siamese(n)
    if n % 4 == 0:
        return AO3.doubly_even(n)
    if n >= 6:
        return lux(n)                                   # n = 2 mod 4 (AQ8)
    return None


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    w = Counter(len(c) for c in cnf)
    cand = [k for k, v in w.items() if k >= 4 and v == 2 * k]
    if not cand:
        return 'declined', 'no exactly-one family'
    N = max(cand)
    n = round(N ** 0.5)
    if n * n != N:
        return 'declined', 'N not a square'
    groups = [c for c in cnf if len(c) == N]
    owner = defaultdict(list)
    for gi, g in enumerate(groups):
        for l in g:
            owner[l].append(gi)
    if len(owner) != N * N or any(len(v) != 2 for v in owner.values()):
        return 'declined', 'group literals'
    trans = defaultdict(list)                    # state literal -> [(x literal, next state literal)]
    for c in cnf:
        if len(c) == 3:
            xs = [l for l in c if -l in owner]
            if len(xs) == 1:
                rest = [l for l in c if l != xs[0]]
                s = next((l for l in rest if l < 0 or True), None)
                neg = [l for l in rest if -l not in owner]
                if len(neg) == 2:
                    a, b = neg
                    # one of a, b is -s (the source state), the other s' (positive in the encoding's sense)
                    trans[(a, b)].append(-xs[0])
    units = [c[0] for c in cnf if len(c) == 1 and c[0] not in owner and -c[0] not in owner]
    # transitions: clause (-s v -x v s'): source literal s, target literal s'
    out = defaultdict(list)
    for (a, b), xs in trans.items():
        for x in xs:
            out[-a].append((x, b))
            out[-b].append((x, a))
    def frontier_n(u):
        fr = {u}
        for _ in range(n):
            fr = {t for s in fr for _, t in out.get(s, [])}
            if not fr:
                return 0
        return len(fr)
    # a line's start s00 reaches many final states after n steps; walking back from a forbidden final state (a negative
    # unit of the encoding) reaches only s00
    starts = [u for u in units if out.get(u) and frontier_n(u) > 1]
    if len(starts) != 2 * n + 2:
        return 'declined', f'lines: {len(starts)}'
    lines = []
    for s0 in starts:
        cells, frontier = [], {s0}
        for depth in range(n):
            gs = Counter(g for s in frontier for x, _ in out.get(s, []) for g in owner[x])
            if not gs:
                return 'declined', 'line too short'
            cell = max(gs, key=lambda g: (gs[g], -g))
            cells.append(cell)
            frontier = {t for s in frontier for x, t in out.get(s, []) if cell in owner[x]}
        lines.append((s0, cells))
    cell_groups = {c for _, cs in lines for c in cs}
    if len(cell_groups) != N:
        return 'declined', 'cell groups'
    value_groups = sorted(set(range(len(groups))) - cell_groups)
    lit = {}
    for l, gs in owner.items():
        cg = next(g for g in gs if g in cell_groups)
        vg = next(g for g in gs if g not in cell_groups)
        lit[(cg, vg)] = l
    # value numbers from one line's depth-2 states
    s0, cs = lines[0]
    d1 = {}
    for x, t in out[s0]:
        vg = next(g for g in owner[x] if g not in cell_groups)
        d1[vg] = t
    cls = defaultdict(set)
    for V, t in d1.items():
        for x, u in out.get(t, []):
            if cs[1] in owner[x]:
                W = next(g for g in owner[x] if g not in cell_groups)
                cls[u].add((V, W))
    alone = [V for V in d1 if any(p == {(V, V)} for p in cls.values())]
    if len(alone) not in (1, 2):                 # (N, N) overflows M for odd n, leaving only value 1 alone
        return 'declined', 'value extremes'
    one = min(alone)
    num = {}
    for u, pairs in cls.items():
        for V, W in pairs:
            if V == one:
                num[W] = len(pairs)
    if sorted(num.values()) != list(range(1, N + 1)):
        return 'declined', 'value numbers'
    # geometry
    sets = [frozenset(c) for _, c in lines]
    disjoint = lambda a, b: not (sets[a] & sets[b])
    fams = []
    used = set()
    for i in range(len(sets)):
        if i in used:
            continue
        fam = [i] + [j for j in range(len(sets)) if j != i and j not in used and disjoint(i, j)]
        if len(fam) == n and all(disjoint(a, b) for a, b in combinations(fam, 2)):
            fams.append(fam)
            used |= set(fam)
        if len(fams) == 2:
            break
    if len(fams) != 2:
        return 'declined', 'rows / columns'
    rows, cols = fams
    diags = [i for i in range(len(sets)) if i not in used]
    if len(diags) != 2:
        return 'declined', 'diagonals'
    D1, D2 = sets[diags[0]], sets[diags[1]]
    row_of = {c: r for r in rows for c in sets[r]}
    col_of = {c: k for k in cols for c in sets[k]}
    col_order = {}
    for r in rows:
        d = next(iter(sets[r] & D1))
        col_order[r] = col_of[d]
    phi = {}
    for r in rows:
        b = next(iter(sets[r] & D2))
        phi[r] = next(rr for rr in rows if col_order[rr] == col_of[b])
    order, seen = [None] * n, set()
    pairs = [(r, phi[r]) for r in rows if r not in seen and not seen.update({r, phi[r]})]
    lo, hi = 0, n - 1
    for r, p in pairs:
        if r == p:
            order[n // 2] = r
        else:
            order[lo], order[hi] = r, p
            lo += 1
            hi -= 1
    if None in order:
        return 'declined', 'row order'
    sq = construct(n)
    if sq is None:
        return 'declined', 'no construction for this order'
    val = {}
    vnum = {v: g for g, v in num.items()}
    for ri, r in enumerate(order):
        for c in sets[r]:
            k = order.index(next(rr for rr in rows if col_order[rr] == col_of[c]))
            g = vnum[sq[ri][k]]
            for vg in value_groups:
                l = lit[(c, vg)]
                val[abs(l)] = (vg == g) == (l > 0)
    canon = set()                                # every state literal in its encoding polarity (forward from the starts)
    for s0, _ in lines:
        fr = {s0}
        for _ in range(n + 1):
            canon |= fr
            fr = {t for s in fr for _, t in out.get(s, [])}
    for L in canon:
        val[abs(L)] = L < 0                      # not reached: the state literal false
    for s0, cs in lines:
        s = s0
        val[abs(s)] = s > 0
        for cell in cs:
            x = next(l for l in owner if cell in owner[l] and val.get(abs(l)) == (l > 0))
            s = next(t for xx, t in out[s] if xx == x)
            val[abs(s)] = s > 0
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    global LAST_MODEL
    LAST_MODEL = val if ok else None              # R19-03: the checked assignment, for writing a model file
    return ('SAT' if ok else 'SAT_unchecked'), dict(order=n)


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an11_magic as AN11
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/an11-magic/manifest.json').read_text())}
    rows = []
    for meta, cnf in AN11.instances():
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        b = AC17.blind(cnf, f'an11:blind:{ch}')
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(b), 10.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None)
        rows.append(dict(order=meta['n'], truth=meta['truth'], source=man[ch]['name'], result=r[0], info=str(r[1]), cpu=round(time.process_time() - t, 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
