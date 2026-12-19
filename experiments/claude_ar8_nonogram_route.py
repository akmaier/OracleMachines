"""AR8: a nonogram route from blinded clauses -- decode AP4's placement encoding (no geometry needed) and run AQ3's line
solving on the decoded lines; answers SAT only, with a model checked on every clause.
Decoding (literal space only):
  1. placement literals: literals x occurring in some clause such that every clause containing -x is binary
     (a placement p occurs negated only in at-most-one and channelling binaries).
  2. lines: the clauses made only of placement literals whose literals are pairwise at-most-one ({-a, -b} a binary
     clause) and whose members, through their binaries {-p, l} with var(l) outside the clause ("p implies l"), all fix
     one and the same variable set (the line's cells) with pairwise distinct assignments. (On small boards a cell
     literal can pass test 1, and a cell clause (-cell v blacks) can pass the at-most-one test, but its members do not
     fix one common cell set; a unit clause of a forced cell can pass, but fixes a cell set of another size.) Kept are
     the lines whose cell set has the most common size (the board width); no variable may lie in two of them.
     (AT12, before the width filter: a candidate is dropped when one of its fixed variables is a member of a
     multi-member candidate -- fixed variables are cells and cells are never members of a true line; and when decoding
     declines, unit propagation alone is tried: a full, clause-checked assignment is answered SAT -- boards where every
     line has one placement.)
Line solving (AQ3, on tables instead of clues): per line keep the placements consistent with the known cells, fix the
cells on which all agree, repeat to a fixpoint, branch on the first open cell (true first) and recurse.
Model: the cells' values; per line the placement equal to the solved line true, the others false; every clause
checked. Any inconsistency in decoding or a failed check declines.
Sources: AP4's 12 blinded sources (n = 5, 10, 15; solvable and count-mismatch), one 10 s slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar8_nonogram_route
Written by Opus (Claude Opus 5.5) for todo.md task AR8.
"""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ar8-nonogram-route')
LAST_MODEL = None


def decode(cnf):
    occ = defaultdict(list)
    for c in cnf:
        for l in c:
            occ[l].append(c)
    lits = {l for c in cnf for l in c}
    PL = {x for x in lits if occ[-x] and all(len(c) == 2 for c in occ[-x])}
    bins = {frozenset(c) for c in cnf if len(c) == 2}
    lines, seen = [], set()
    for c in cnf:
        if not c or not all(l in PL for l in c) or not all(frozenset((-a, -b)) in bins for i, a in enumerate(c) for b in c[i + 1:]):
            continue
        own = {abs(l) for l in c}
        tabs = []
        for p in c:
            fix = {}
            for d in occ[-p]:
                l = next(x for x in d if x != -p)
                if abs(l) not in own:
                    fix[abs(l)] = l > 0
            tabs.append(fix)
        cells = sorted(tabs[0])
        if not cells or any(sorted(t) != cells for t in tabs) or len({tuple(sorted(t.items())) for t in tabs}) != len(tabs):
            continue                             # not a line: its members do not fix one cell set with distinct rows
        lines.append((cells, list(c), tabs))
    if not lines:
        return None, 'no lines'
    members = {abs(l) for _, g, _ in lines if len(g) > 1 for l in g}      # AT12: fixed variables are cells, and cells
    lines = [ln for ln in lines if not (set(ln[0]) & members)]           # are never members of a multi-member line
    if not lines:
        return None, 'no lines'
    width = Counter(len(cs) for cs, _, _ in lines).most_common(1)[0][0]
    lines = [ln for ln in lines if len(ln[0]) == width]      # every line fixes the board width's many cells
    for cs, g, _ in lines:
        own = {abs(l) for l in g}
        if own & seen:
            return None, 'placement variable in two lines'
        seen |= own
    return lines, None


def solve(lines):
    stats = dict(rounds=0, branches=0)
    cells = sorted({v for cs, _, _ in lines for v in cs})

    def propagate(val):
        changed = True
        while changed:
            changed = False
            stats['rounds'] += 1
            for cs, _, tabs in lines:
                ok = [t for t in tabs if all(val.get(v) in (None, t[v]) for v in cs)]
                if not ok:
                    return False
                for v in cs:
                    if v not in val and all(t[v] == ok[0][v] for t in ok):
                        val[v] = ok[0][v]
                        changed = True
        return True

    def rec(val):
        if not propagate(val):
            return None
        v = next((v for v in cells if v not in val), None)
        if v is None:
            return val
        stats['branches'] += 1
        for b in (True, False):
            out = rec({**val, v: b})
            if out is not None:
                return out
        return None
    return rec({}), stats


def up_model(cnf):
    """the assignment unit propagation forces, if it assigns every variable and satisfies every clause (AT12)."""
    val, changed = {}, True
    while changed:
        changed = False
        for c in cnf:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            free = [l for l in c if abs(l) not in val]
            if not free:
                return None
            if len(free) == 1:
                val[abs(free[0])] = free[0] > 0
                changed = True
    nv = {abs(l) for c in cnf for l in c}
    if set(val) != nv or not all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf):
        return None
    return val


def route(cnf):
    cnf = [tuple(c) for c in cnf]
    if () in cnf:
        return 'declined', 'empty clause'
    lines, why = decode(cnf)
    if lines is None:
        up = up_model(cnf)                       # AT12: boards where every line has one placement are fixed by units
        if up is not None:
            global LAST_MODEL
            LAST_MODEL = up                      # S19-11: the checked assignment, for writing a model file
            return 'SAT', dict(by='unit propagation')
        return 'declined', why
    val, stats = solve(lines)
    if val is None:
        return 'declined', dict(why='line solving found no solution', **stats)
    model = {v: b for v, b in val.items()}
    for cs, g, tabs in lines:
        for p, t in zip(g, tabs):
            model[abs(p)] = (all(val[v] == t[v] for v in cs)) == (p > 0)
    ok = all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    LAST_MODEL = model if ok else None           # S19-11 (module global, set below via globals())
    globals()['LAST_MODEL'] = LAST_MODEL
    return ('SAT', dict(lines=len(lines), **stats)) if ok else ('declined', 'model fails a clause')


def main():
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_ap4_nonogram as AP4
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for meta, _ in AP4.instances():
        item = dict(family='AP4', meta=meta, truth=meta['truth'], mod='experiments.claude_ap4_nonogram', tag='ap4', res='ap4-nonogram')
        b, name, truth = AM9.load(item)
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(b), 10.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None)
        rows.append(dict(n=meta['n'], k=meta['k'], kind=meta['kind'], truth=truth, source=name, clauses=len(b), result=r[0],
                         info=r[1] if isinstance(r[1], (dict, type(None))) else str(r[1]), cpu=round(time.process_time() - t, 3)))
        print(json.dumps(rows[-1]), flush=True)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=sum(r['result'] == 'SAT' for r in rows),
             wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows),
             sat_missed=[(r['n'], r['k']) for r in rows if r['truth'] and r['result'] != 'SAT'])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
