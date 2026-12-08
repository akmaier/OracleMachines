"""V33: twenty-first union freeze -- proofs for every UNSAT verdict, bounded local search.

Decision: V30's decide() (V24 without V11: groups -> pruned orientation
proof; no groups -> V16 recursion with 2-vertex cuts; then F114's route).
Proof rule (as V30): every UNSAT verdict needs, inside the same 10 s budget,
an original-clause RUP proof accepted by V18's checker, else it is dropped:
  * orientation verdicts: the orientation proof;
  * joint-state (f7_states) verdicts: V28's weak-lane proof;
  * every other UNSAT verdict (recursion, R1, c3, cycle router, ...):
    V35's reason-tracking recursion prover (cuts down to 32-variable
    components, DPLL leaves), else DPLL on the whole source.
Local search: if the source is still undecided and at least 3 CPU s of the
budget remain, V27's WalkSAT runs for at most 3 s (seed 0); its model is
checked by trial().
Inputs: V24's 1,773 (hashes asserted). Comparator: V30 and V24 rows.

Run from the repository root:
  python3 -m experiments.claude_v33_union --freeze   (once; commit)
  python3 -m experiments.claude_v33_union
Written by Opus (Claude Opus 5.5) for todo.md task V33.
"""
from collections import Counter
import json
import os
from pathlib import Path
import random
import sys
import time

import experiments.claude_f114_union as F114
import experiments.claude_u1_union as U
import experiments.claude_v18_fast_rup as V18
import experiments.claude_v19_union as V19
import experiments.claude_v24_union as V24
import experiments.claude_v27_local_search as V27
import experiments.claude_v28_weak_lane_proofs as V28
import experiments.claude_v30_union as V30
import experiments.claude_v35_reason_supports as V35
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v33-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = V30.ROUTE_FILES + ['experiments/claude_v33_union.py', 'experiments/claude_v35_reason_supports.py',
                                 'experiments/claude_v27_local_search.py']
WALK_SECONDS = 3.0


class WalkStop(Exception):
    pass


def route(raw, work):
    t_start = time.process_time()
    a, m, proof = V30.decide(raw, work)
    if a is None:
        if time.process_time() - t_start <= 10.0 - WALK_SECONDS:
            cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
            if cnf and not any(len(c) == 0 for c in cnf):
                deadline = time.process_time() + WALK_SECONDS

                class Meter(Counter):
                    def __setitem__(self, k, v):
                        if k == 'v27_flips' and v % 256 == 0 and time.process_time() > deadline:
                            raise WalkStop()
                        super().__setitem__(k, v)
                wm = Meter()
                try:
                    val = V27.walksat(cnf, random.Random(0), wm)
                    work['step_v33_walksat'] += 1
                    return True, {abs(l): val.get(abs(l), False) for c in raw for l in c}
                except WalkStop:
                    work['v33_walk_stopped'] += 1
        return None, None
    if a is True:
        return a, m
    cnf = R.physical_normalize(raw, Counter())
    src = [tuple(c) for c in cnf]
    t0 = time.process_time()
    kind = 'orientation' if proof is not None else None
    if proof is None and work.get('step_f7_states'):
        _, ports, weak = V28.weak_lane(raw)
        if weak is not None:
            proof, _ = V28.lane_proof(src, weak)
            kind = 'weak_lane' if proof is not None else None
    if proof is None:
        proof, _ = V35.prove(src)
        kind = 'recursion' if proof is not None else None
    if proof is None:
        proof = V30.dpll_prove(src)
        kind = 'dpll' if proof is not None else None
    ok = proof is not None and V18.check(src, [tuple(c) for c in proof])[0]
    work['v33_proof_cpu'] += time.process_time() - t0
    if not ok:
        work['v33_dropped'] += 1
        for k in [k for k in work if k.startswith('step_')]:
            work.pop(k)
        return None, None
    work[f'v33_proof_{kind}'] += 1
    return False, None


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = V19.inputs()
    v24 = json.loads(V24.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in v24]
    files = dict(json.loads(F114.MANIFEST.read_text())['route_files'])
    files.update({p: U.file_hash(p) for p in ROUTE_FILES})
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, walk_seconds=WALK_SECONDS,
        dispatch='V30 decide; UNSAT proof by orientation / weak lane / V35 recursion prover / DPLL; '
                 'WalkSAT <= 3 s when undecided',
        route_files=files,
        inputs=[dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = V19.inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    v30 = {r['name']: r for r in map(json.loads, (V30.OUT / 'run.jsonl').read_text().splitlines())}
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            p = v30[x['name']]
            t = trial([tuple(c) for c in x['raw']], p['truth'], route, cutoff=True)
            row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], new=t['answer'] is not None,
                       status=t['status'], step=step_of(t), cpu=round(t['cpu_seconds'], 3),
                       proof={k[10:]: v for k, v in t['work'].items() if k.startswith('v33_proof_')
                              and k != 'v33_proof_cpu'},
                       dropped=t['work']['v33_dropped'], v30=p['new'], v24=p['v24'], prev=p['prev'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        grp = 'v13' if r['panel'].startswith('v13_') else ('chains' if r['panel'].startswith('chain') else 'f114')
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{grp}|{v}|decided'] += r['new']
        s[f'{grp}|{v}|inputs'] += 1
        for tag in ('v30', 'v24', 'prev'):
            s[f'{grp}|gained_vs_{tag}'] += r['new'] and not r[tag]
            s[f'{grp}|lost_vs_{tag}'] += r[tag] and not r['new']
        s['dropped'] += r['dropped']
        for k, v in r['proof'].items():
            s[f'proof|{k}'] += v
        s['budget'] += r['status'] == 'budget'
        s['walksat_decisions'] += r['step'] == 'v33_walksat'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['new'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()))
    (OUT / 'run.json').write_text(json.dumps(dict(out, changed=[r for r in rows if r['new'] != r['v30']]), indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
