"""AN5: complement audit of the graceful pair -- AL10's parity route (UNSAT) and AM12's SAT route -- on AM9's 196 sources
plus AM4's 5 knight's-tour and AM10's 5 graceful-complete sources (206). Each route runs in its own 10 s slice; a route
fires when it returns a checked decision. Prediction: together they decide all 12 graceful cycles (AK12) and fire on
nothing else -- in particular not on AM10's graceful K_n sources, whose encoding has n vertex clauses of width q + 1
rather than the cycle's n + 1 (AL10's recognizer requires W = n + 1 and 2n groups of width n).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an5_graceful_routes_audit
Written by Opus (Claude Opus 5.5) for todo.md task AN5.
"""
from collections import Counter
import hashlib
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/an5-graceful-routes-audit')
EXTRA = [('AM4', 'experiments.claude_am4_knights_tour', 'am4', 'am4-knights-tour'),
         ('AM10', 'experiments.claude_am10_graceful_complete', 'am10', 'am10-graceful-complete')]


def items():
    import experiments.claude_am9_route_matrix as AM9
    out = AM9.items()
    for fam, mod, tag, res in EXTRA:
        M = importlib.import_module(mod)
        for meta, _ in M.instances():
            out.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    return out


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    import experiments.claude_v93_cdcl_slice as V93
    cnf, name, truth = AM9.load(item)
    r1 = AL10.timed(cnf)
    t = time.process_time()
    try:
        r2 = V93.run_slice(lambda: AM12.route(cnf), 10.0)
    except V93.Slice:
        r2 = None
    r2 = dict(result=(r2 or ('timeout',))[0], cpu=round(time.process_time() - t, 3))
    fired = lambda r: r['result'] in ('SAT', 'UNSAT')
    return dict(family=item['family'], name=name, truth=truth, parity=dict(result=r1['result'], cpu=r1['cpu']), sat=r2,
                fired=fired(r1) or fired(r2), wrong=(fired(r1) and r1['result'] != 'UNSAT') or (fired(r1) and truth is True)
                or (fired(r2) and truth is not True))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, items(), chunksize=2)
    fams = sorted({r['family'] for r in rows})
    s = dict(load=os.getloadavg(), sources=len(rows),
             fired_by_family={f: sum(r['fired'] for r in rows if r['family'] == f) for f in fams},
             ak12_decided=sum(r['fired'] for r in rows if r['family'] == 'AK12'), wrong=sum(r['wrong'] for r in rows),
             max_decline_cpu=max(max(r['parity']['cpu'], r['sat']['cpu']) for r in rows if not r['fired']),
             outcomes=dict(Counter(f"{r['family']}:{r['parity']['result']}/{r['sat']['result']}" for r in rows if r['family'] in ('AK12', 'AM10'))))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
