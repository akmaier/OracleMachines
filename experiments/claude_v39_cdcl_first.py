"""V39: freeze with the general solver first -- CDCL (8 s), then the parity-capable cycle router.

Route (one 10 CPU-second trial() budget):
  1. V36's CDCL with RUP logging, stopped after 8 CPU s; UNSAT only with a
     V18-checked proof (charged), SAT models checked by trial();
  2. if undecided: the cycle-repair router (R.layer_route(cycle_repair=True),
     which contains the parity solver that decides Tseitin); its UNSAT
     verdicts carry no RUP proof and are counted as UNCERTIFIED.
Inputs: V38's 2,178 (F114, V13, V16 chains, V3, V31, V8), hashes frozen.
Comparator: V38 (CDCL alone) and the union rows in V38.

Run from the repository root:
  python3 -m experiments.claude_v39_cdcl_first --freeze   (once; commit)
  python3 -m experiments.claude_v39_cdcl_first
Written by Opus (Claude Opus 5.5) for todo.md task V39.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v38_cdcl_vs_union as V38
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v39-cdcl-first')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v39_cdcl_first.py', 'experiments/claude_v36_cdcl_rup.py',
               'experiments/claude_v18_fast_rup.py', 'experiments/cnf_two_center_router.py']
CDCL_SECONDS = 8.0


class Stop(Exception):
    pass


def route(raw, work):
    t0 = time.process_time()
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    deadline = t0 + CDCL_SECONDS

    class Meter(Counter):
        def __setitem__(self, k, v):
            if k in ('v36_conflicts', 'v36_learned') and time.process_time() > deadline:
                raise Stop()
            super().__setitem__(k, v)
    m = Meter()
    try:
        status, out = V36.cdcl(cnf, m)
    except Stop:
        status = None
    work['v39_conflicts'] += m['v36_conflicts']
    if status == 'SAT':
        work['step_v39_cdcl_sat'] += 1
        return True, {abs(l): out.get(abs(l), False) for c in raw for l in c}
    if status == 'UNSAT':
        if V18.check(cnf, out)[0]:
            work['step_v39_cdcl_unsat'] += 1
            work['v39_lines'] += len(out)
            return False, None
        work['v39_proof_rejected'] += 1
    a, model = R.layer_route(raw, work, cycle_repair=True)
    if a is not None:
        work['step_v39_router_sat' if a else 'step_v39_router_unsat_uncertified'] += 1
    return a, model


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_v39')), None)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = V38.items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, cdcl_seconds=CDCL_SECONDS,
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, panel=p, name=n, sha256=source_hash(R.physical_normalize([tuple(c) for c in raw],
                                                                                    Counter())))
                for g, p, n, raw, *_ in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = V38.items()
    assert [(g, n) for g, _, n, *_ in xs] == [(r['group'], r['name']) for r in man['inputs']]
    v38 = {(r['group'], r['name']): r for r in json.loads((V38.OUT / 'run.json').read_text())['rows']}
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, panel, name, raw, truth, union, ucpu in xs:
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            ref = v38[(grp, name)]
            row = dict(group=grp, panel=panel, name=name, truth=truth, new=t['answer'] is not None,
                       step=step_of(t), status=t['status'], cpu=round(t['cpu_seconds'], 3),
                       cdcl_alone=ref['cdcl'], union=union)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{r["group"]}|{v}|inputs'] += 1
        s[f'{r["group"]}|{v}|decided'] += r['new']
        s[f'step|{r["step"]}'] += r['new']
        s['gained_vs_cdcl_alone'] += r['new'] and not r['cdcl_alone']
        s['lost_vs_cdcl_alone'] += r['cdcl_alone'] and not r['new']
        s['gained_vs_union'] += r['new'] and not r['union']
        s['lost_vs_union'] += r['union'] and not r['new']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['new'])
    s['decided'] = sum(r['new'] for r in rows)
    s['inputs'] = len(rows)
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()))
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
