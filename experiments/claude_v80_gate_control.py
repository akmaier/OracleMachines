"""V80: negative control for V67's capacity gate.

V67 skips the capacity step when more than GATE = 0.8 of the pigeon variables
(variables of all-positive clauses) occur positively in some other clause
made only of pigeon variables. Here capacity instances get mixed-sign noise
over pigeon variables -- (x_a v -x_b v -x_c), adding clauses keeps them UNSAT
-- until that fraction reaches a target 0.5 / 0.7 / 0.8 / 0.9 / 1.0.
Bases: weak PHP (Sinz, totalizer; k = 2, n = 8, 16) and V69-style timetabling
(noise 0, a = 60, 120, k = 2). Frozen before inspection (seed 20261280).
Routes: gated capacity step (V67), the same step ungated (2 s budget), V67's
full dispatch; 10 CPU s each via trial().

Run from the repository root:
  python3 -m experiments.claude_v80_gate_control --freeze   (once; commit)
  python3 -m experiments.claude_v80_gate_control
Written by Opus (Claude Opus 5.5) for todo.md task V80.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_step_costs as C
import experiments.claude_v69_timetabling as V69
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v80-gate-control')
MANIFEST = OUT / 'manifest.json'
SEED = 20261280
TARGETS = (0.5, 0.7, 0.8, 0.9, 1.0)


def fraction(cnf):
    pig = [c for c in cnf if len(c) >= 2 and all(l > 0 for l in c)]
    pv = {l for c in pig for l in c}
    pos = {l for c in cnf if not (len(c) >= 2 and all(x > 0 for x in c)) and all(abs(x) in pv for x in c)
           for l in c if l > 0}
    return len(pos) / max(1, len(pv))


def add_noise(rng, raw, target):
    pv = sorted({l for c in raw if len(c) >= 2 and all(l > 0 for l in c) for l in c})
    out = list(raw)
    covered = {l for c in out if not (len(c) >= 2 and all(x > 0 for x in c)) and all(abs(x) in set(pv) for x in c)
               for l in c if l > 0}
    order = [v for v in pv if v not in covered]
    rng.shuffle(order)
    need = max(0, int(round(target * len(pv))) - len(covered))
    for a in order[:need]:
        b, c = rng.sample([v for v in pv if v != a], 2)
        out.append((a, -b, -c))
    return out


def instances():
    rng = random.Random(SEED)
    bases = []
    for enc in ('sinz', 'totalizer'):
        for n in (8, 16):
            bases.append((f'wphp_{enc}_2_{n}', V62.wphp(2, n, False, enc)))
    for a in (60, 120):
        bases.append((f'timetable_{a}', V69.instance(rng, a, 2, 0, False)))
    return [(name, tgt, add_noise(rng, raw, tgt)) for name, raw in bases for tgt in TARGETS]


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(base=b, target=t, fraction=round(fraction([tuple(c) for c in raw]), 3), clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for b, t, raw in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def ungated(raw, work):
    saved = C.GATE
    C.GATE = 2.0                                 # fraction <= 1 always passes
    try:
        return C.capacity_route(raw, work)
    finally:
        C.GATE = saved


def run():
    import experiments.claude_v67_ordered_certified as V67
    man = json.loads(MANIFEST.read_text())['inputs']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (b, tgt, raw), m in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(base=b, target=tgt, fraction=m['fraction'])
            for tag, r in (('gated', C.capacity_route), ('ungated', ungated), ('v67', V67.route)):
                t = trial([tuple(c) for c in raw], False, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((w[5:] for w in t['work'] if w.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {f'target{t}': {k: sum(r[k] for r in rows if r['target'] == t) for k in ('gated', 'ungated', 'v67')}
         | dict(n=sum(r['target'] == t for r in rows)) for t in TARGETS}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
