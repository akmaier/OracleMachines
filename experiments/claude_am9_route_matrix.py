"""AM9: complement audit of the four new routes together -- AK2 linear, AK6 Mycielski, AL8 clique, AL10 parity -- on
every panel source of today: AD4 (72), AK2 (48), AH4 (8), AI4 (12), AJ4 (6), AK4 (8), AK11 (20), AK12 (12), AL4 (10).
Each route runs on each source in its own 10 s CPU slice (linear: AK2.arm; Mycielski: AK6.timed; clique: AL8.route in a
slice; parity: AL10.timed); a route 'fires' when it returns a checked decision. Reported: the firing matrix (route x
family), wrong answers, and -- where the panel recorded the frozen union's decisions on the same bytes (AH4, AI4, AJ4,
AK4, AK12, AL4 eval.jsonl; AK11 run.jsonl; AD4's CDCL-timeout subset via AK5) -- the decisions the routes add.
Prediction: each route fires only on its own family; 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am9_route_matrix
Written by Opus (Claude Opus 5.5) for todo.md task AM9.
"""
from collections import Counter, defaultdict
import hashlib
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/am9-route-matrix')
BLINDED = [('AH4', 'experiments.claude_ah4_mycielski', 'ah4', 'ah4-mycielski'),
           ('AI4', 'experiments.claude_ai4_van_der_waerden', 'ai4', 'ai4-van-der-waerden'),
           ('AJ4', 'experiments.claude_aj4_van_der_waerden', 'aj4', 'aj4-van-der-waerden'),
           ('AK4', 'experiments.claude_ak4_queens_colouring', 'ak4', 'ak4-queens-colouring'),
           ('AK12', 'experiments.claude_ak12_graceful_cycles', 'ak12', 'ak12-graceful-cycles'),
           ('AL4', 'experiments.claude_al4_golomb', 'al4', 'al4-golomb')]


def items():
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_ak2_linear_chain as AK2
    out = [dict(family='AD4', it=it, truth=it['tag'] == 'sat') for it in AD4.instances()]
    out += [dict(family='AK2', it=it, truth=it['tag'] == 'sat') for it in AK2.instances()]
    for fam, mod, tag, res in BLINDED:
        M = importlib.import_module(mod)
        for meta, _ in M.instances():
            out.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    for k in range(20):
        out.append(dict(family='AK11', k=k))
    return out


def load(item):
    import experiments.claude_ac17_lineages as AC17
    if item['family'] in ('AD4', 'AK2'):
        M = importlib.import_module('experiments.claude_ad4_affine_chain' if item['family'] == 'AD4' else 'experiments.claude_ak2_linear_chain')
        return M.build(item['it']), None, item['truth']
    if item['family'] == 'AK11':
        import experiments.claude_ak11_route_audit as AK11
        import verify_model as VM
        s = [x for x in AK11.sources() if x['kind'] == 'random'][item['k']]
        return [tuple(c) for c in VM.read_dimacs(s['raw'])], hashlib.sha256(s['raw']).hexdigest()[:16], s['truth']
    M = importlib.import_module(item['mod'])
    cnf = next(c for m, c in M.instances() if m == item['meta'])
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    man = {m['canonical_sha256']: m for m in json.loads(Path(f"experiments/results/{item['res']}/manifest.json").read_text())}
    return AC17.blind(cnf, f"{item['tag']}:blind:{ch}"), man[ch]['name'], item['truth']


def clique_timed(cnf):
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_v93_cdcl_slice as V93
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: AL8.route(cnf), 10.0)
    except V93.Slice:
        r = None
    return dict(result=(r or ('timeout',))[0], cpu=round(time.process_time() - t, 3))


def one(item):
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al10_parity_route as AL10
    cnf, name, truth = load(item)
    res = {}
    r, _ = AK2.arm('linear', cnf)
    res['linear'] = dict(result=r['result'], cpu=r['cpu'])
    r = AK6.timed(cnf)
    res['mycielski'] = dict(result=r['result'], cpu=r['cpu'])
    res['clique'] = clique_timed(cnf)
    r = AL10.timed(cnf)
    res['parity'] = dict(result=r['result'], cpu=r['cpu'])
    for k, v in res.items():
        v['fired'] = v['result'] in ('SAT', 'UNSAT')
        v['wrong'] = v['fired'] and (v['result'] == 'SAT') != truth
    return dict(family=item['family'], name=name, truth=truth, **{k: v for k, v in res.items()})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, items(), chunksize=2)
    routes = ('linear', 'mycielski', 'clique', 'parity')
    fams = sorted({r['family'] for r in rows})
    matrix = {rt: {f: sum(r[rt]['fired'] for r in rows if r['family'] == f) for f in fams} for rt in routes}
    union = {}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for fam, _, _, res in BLINDED:
        for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl')):
            union[r['name']] = ok(r)
    for r in map(json.loads, open('experiments/results/ak11-route-audit/run.jsonl')):
        union[r['file']] = r['union']['decided']
    for r in map(json.loads, open('experiments/results/ak5-affine-union/run.jsonl')):
        union[r['name']] = False
    added = Counter()
    for r in rows:
        if r['name'] in union and not union[r['name']] and any(r[rt]['fired'] for rt in routes):
            added[r['family']] += 1
    s = dict(load=os.getloadavg(), sources=len(rows), by_family=dict(Counter(r['family'] for r in rows)), firing_matrix=matrix,
             wrong={rt: sum(r[rt]['wrong'] for r in rows) for rt in routes},
             fired_outside_family={rt: {f: n for f, n in matrix[rt].items() if n and f not in
                                         {'linear': ('AD4', 'AK2'), 'mycielski': ('AH4',), 'clique': ('AK4', 'AK11', 'AH4'), 'parity': ('AK12',)}[rt]}
                                   for rt in routes},
             union_decisions_added_where_recorded=dict(added),
             max_decline_cpu={rt: max(r[rt]['cpu'] for r in rows if not r[rt]['fired']) for rt in routes})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
