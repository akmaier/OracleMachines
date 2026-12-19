"""T19-03: does v7k28's Costas gate (S19-12) change any decision outside AN4 / AO11? PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k28 = v7k23 with AQ9 / AR2's Costas route as a front gate (experiments.claude_s19_12_v7k28's worker: 2 s slice,
checked model, route 'costas'); otherwise v7k23 runs unchanged.
Sources: AS5's audit panel (AN8's 220 + AO4, AO11, AN11, AP4, AQ4, AR4; 286 sources, regenerated via AM9.load and
written to WORK/src). Arms v7k28 and v7k23, one AE6.call each per source, order alternating, 3 sources in parallel, v11
replay; changed rows repeated twice per arm. Prediction: AO11's plain misses gained; no stable loss (the
gate's decline cost on large inputs); 0 wrong; gate fires only on AN4 / AO11 plain members.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_t19_03_v7k28_panel run WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-03 (runner from S19-11).
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-03-v7k28-panel')
ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def run(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_as5_nonogram_audit as AS5
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = AN8.items()
    for fam, mod, tag, res in AS5.EXTRA:
        for meta, _ in importlib.import_module(mod).instances():
            items.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    srcs = []
    for it in items:
        cnf, name, truth = AM9.load(it)
        raw = AC17.dimacs(cnf)
        nm = name or hashlib.sha256(raw).hexdigest()[:16]
        p = work / 'src' / f'{nm}.cnf'
        p.write_bytes(raw)
        srcs.append(dict(family=it['family'], name=nm, truth=bool(truth), path=str(p)))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')

    def pair(kit, tag=''):
        k, it = kit
        row = dict(family=it['family'], name=it['name'], truth=it['truth'], run=tag)
        for a in (('v7k28', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k28')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    load0 = os.getloadavg()
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(srcs)))
    changed = [(k, it) for k, (it, r) in enumerate(zip(srcs, rows)) if ok(r['v7k28']) != ok(r['v7k23'])]
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: pair(*t), [((k + j + 1, it), f'_r{j}') for k, it in changed for j in range(2)]))
    stable = {}
    for k, it in changed:
        w = 'v7k28' if ok(rows[k]['v7k28']) else 'v7k23'
        l_ = 'v7k23' if w == 'v7k28' else 'v7k28'
        reps = [x for x in rep if x['name'] == it['name']]
        stable[it['name']] = dict(family=it['family'], first=w, stable=all(ok(x[w]) and not ok(x[l_]) for x in reps))
    ans = lambda x: {'model': True, 'cert': False}.get(str(x.get('replay', '')).split(':')[0])
    fams = defaultdict(Counter)
    for r in rows:
        fams[r['family']]['sources'] += 1
        for a in ARMS:
            fams[r['family']][a] += ok(r[a])
    s = dict(load=[load0, os.getloadavg()], sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             by_family={f: dict(c) for f, c in sorted(fams.items())},
             stable_gains=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k28'),
             stable_losses=sorted(f"{v['family']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k23'),
             unstable=sorted(f"{v['family']}:{k}" for k, v in stable.items() if not v['stable']),
             gate_fired=sum(r['v7k28']['route'] == 'costas' for r in rows),
             wrong=sum(ok(r[a]) and ans(r[a]) != r['truth'] for r in rows + rep for a in ARMS))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    run(sys.argv[2])
