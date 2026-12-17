"""AQ6: AP7's diagnosis as a union variant -- CDCL (with its RUP check) before w8 / v67 -- simulated on today's panels.
Variant (simulation, stated as such): a 6 s CPU slice for V89 CDCL plus the check of its proof (verify_rup_array) or of
its model; if that decides, the variant's decision is CDCL's; otherwise the union's recorded decision on the same bytes is
kept only if its recorded CPU fits into the remaining 10 - 6 = 4 s (the union's own plan would have to run in what is
left). The union itself is not re-run with a reduced clock (its clock is internal to the worker), so this is an
approximation of the reordered plan, not a frozen union variant.
Sources: AN8's 220 (which include AL4) + AO4 (10), AO11 (8), AP4 (12), AN11 (4); AD4 / AK2 rows have no recorded union and
are left out of the comparison.
Reported: gains (union missed, variant decides), losses (union decided, variant does not), wrong answers.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq6_cdcl_first
Written by Opus (Claude Opus 5.5) for todo.md task AQ6.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
OUT = Path('experiments/results/aq6-cdcl-first')
SLICE = 6.0
EXTRA = [('AO4', 'experiments.claude_ao4_sudoku', 'ao4', 'ao4-sudoku'),
         ('AO11', 'experiments.claude_ao11_costas', 'ao11', 'ao11-costas'),
         ('AP4', 'experiments.claude_ap4_nonogram', 'ap4', 'ap4-nonogram'),
         ('AN11', 'experiments.claude_an11_magic', 'an11', 'an11-magic')]


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_rup_array as VRA
    cnf, name, truth = AM9.load(item)

    def go():
        st, ev = V89.cdcl([list(c) for c in cnf], Counter())
        if st == 'SAT':
            return 'SAT' if all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf) else None
        if st == 'UNSAT':
            return 'UNSAT' if VRA.check_rup([list(c) for c in cnf], ev)[0] else None
        return None
    t = time.process_time()
    try:
        r = V93.run_slice(go, SLICE)
    except (V93.Slice, Exception):
        r = None
    return dict(family=item['family'], name=name, truth=truth, cdcl=r, cdcl_cpu=round(time.process_time() - t, 3))


def main():
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    with Pool(3) as pool:
        rows = pool.map(one, items, chunksize=2)
    union = {}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for fam, _, _, res in AM9.BLINDED + [(f, m, t, r) for f, m, t, r in AN8.EXTRA] + EXTRA:
        for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl')):
            union[r['name']] = (ok(r), r['cpu'])
    for r in map(json.loads, open('experiments/results/ak11-route-audit/run.jsonl')):
        union[r['file']] = (r['union']['decided'], r['union']['cpu'])
    by = defaultdict(Counter)
    for r in rows:
        if r['name'] is None or r['name'] not in union:
            continue                                         # AD4 / AK2: no recorded union
        u_dec, u_cpu = union[r['name']]
        c = r['cdcl'] is not None
        wrong = c and ((r['cdcl'] == 'SAT') != bool(r['truth']))
        variant = c or (u_dec and u_cpu is not None and u_cpu <= 10 - SLICE)
        f = by[r['family']]
        f['sources'] += 1
        f['union'] += u_dec
        f['variant'] += variant
        f['gain'] += variant and not u_dec
        f['loss'] += u_dec and not variant
        f['wrong'] += wrong
    s = dict(load=os.getloadavg(), slice=SLICE, by_family={k: dict(v) for k, v in sorted(by.items())},
             totals={k: sum(v[k] for v in by.values()) for k in ('sources', 'union', 'variant', 'gain', 'loss', 'wrong')})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
