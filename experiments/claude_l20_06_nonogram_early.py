"""L20-06: an exact early exit in AR8's nonogram decode. AR8.decode builds every member's fixed-cell table of a candidate
line before comparing them; decode_early builds the first member's table, then each further member's, and drops the
candidate at the first member whose fixed-variable set differs (AR8's own rejection test, applied as soon as it can
fail) -- otherwise identical (same tables, same distinct-row test, same AT12 filters). Equivalence is checked, not
assumed: decode and decode_early are run on every source below and their outputs compared exactly.
Sources: AP4's nonogram sources (AR8's), Langford (U19-17 / V20-20), AT9, AS5's 286 (T19-03's work dir) and the first
1,000 W6 sources. Reported: equivalence, decode CPU before / after.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_06_nonogram_early SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task L20-06.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/l20-06-nonogram-early')


def decode_early(cnf):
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
        tabs, cells, bad = [], None, False
        for p in c:
            fix = {}
            for d in occ[-p]:
                l = next(x for x in d if x != -p)
                if abs(l) not in own:
                    fix[abs(l)] = l > 0
            if cells is None:
                cells = sorted(fix)
                if not cells:
                    bad = True
                    break
            elif sorted(fix) != cells:
                bad = True
                break
            tabs.append(fix)
        if bad or len({tuple(sorted(t.items())) for t in tabs}) != len(tabs):
            continue
        lines.append((cells, list(c), tabs))
    if not lines:
        return None, 'no lines'
    members = {abs(l) for _, g, _ in lines if len(g) > 1 for l in g}
    lines = [ln for ln in lines if not (set(ln[0]) & members)]
    if not lines:
        return None, 'no lines'
    width = Counter(len(cs) for cs, _, _ in lines).most_common(1)[0][0]
    lines = [ln for ln in lines if len(ln[0]) == width]
    for cs, g, _ in lines:
        own = {abs(l) for l in g}
        if own & seen:
            return None, 'placement variable in two lines'
        seen |= own
    return lines, None


def _one(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ar8_nonogram_route as AR8
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t = time.process_time()
    a = AR8.decode(cnf)
    ta = time.process_time() - t
    t = time.process_time()
    b = decode_early(cnf)
    tb = time.process_time() - t
    return dict(src=str(path), clauses=len(cnf), equal=(a == b), lines=(len(a[0]) if a[0] else 0), why=a[1],
                decode=round(ta, 3), early=round(tb, 3))


def main(scratch):
    from concurrent.futures import ProcessPoolExecutor
    S = Path(scratch)
    groups = {'ap4': sorted((S / 'ap4' / 'src').glob('*.cnf')), 'langford': sorted((S / 'u1917' / 'src').glob('*.cnf')) + sorted((S / 'v2020' / 'src').glob('*.cnf')),
              'at9': sorted((S / 'at9' / 'src').glob('*.cnf')), 'as5': sorted((S / 'l2001' / 'src').glob('*.cnf')),
              'w6': sorted((S / 'w6' / 'src').glob('*.cnf'))[:1000]}
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    with ProcessPoolExecutor(4) as ex:
        for g, ps in groups.items():
            rows = list(ex.map(_one, map(str, ps), chunksize=4))
            res[g] = dict(sources=len(rows), equal=sum(r['equal'] for r in rows), with_lines=sum(r['lines'] > 0 for r in rows),
                          decode_cpu=round(sum(r['decode'] for r in rows), 2), early_cpu=round(sum(r['early'] for r in rows), 2),
                          max_decode=max((r['decode'] for r in rows), default=0), max_early=max((r['early'] for r in rows), default=0),
                          unequal=[r['src'] for r in rows if not r['equal']], rows=rows)
            print(json.dumps({g: {k: v for k, v in res[g].items() if k != 'rows'}}), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
