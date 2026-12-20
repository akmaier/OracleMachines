"""Z20-03: which seeds / node budgets of Y20-03's node-capped hall portfolio decide both 02399 and 02401 (v7k45: 02399 only)?
FROZEN HERE BEFORE ANY RUN. In-process, on the CSP the union extracts (X151.recognize, as X236 does), each search under
Y20-03's counter clock (one tick per node / restart read):
  X230.solve with random.Random(f'x236:{h}{suffix}') and X241.solve_wdeg with random.Random(f'x241:{h}{suffix}'), each
  alone with a 2,000-tick budget, for suffix in ('', ':1', ..., ':7') (suffix '' = v7k45's seeds): the tick at which a
  model is found (or none), and the CPU per tick.
A setting (suffix, B230, B241) decides a source if X230 finds a model within B230 ticks or X241 within B241. Chosen
setting: among suffixes deciding both sources, the one with the least worst-case CPU (X230 then X241, as the portfolio
runs them); then on X226's 24 hall-gate sources the chosen suffix and v7k45's ('') measured the same way (2,000 ticks per
search, no CPU slice), to see whether the change loses any source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_03_hall_grid W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task Z20-03.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/z20-03-hall-grid')
SUFFIXES = [''] + [f':{i}' for i in range(1, 8)]
BUDGET = 2000


class Clock:
    def __init__(self):
        self.t = 0

    def process_time(self):
        self.t += 1
        return self.t


def first_tick(solver_mod, fn, edge, noise, n, seed, budget):
    real = solver_mod.time
    c = Clock()
    solver_mod.time = c
    t = time.process_time()
    try:
        D, st = fn(edge, noise, n, random.Random(seed), budget)
    finally:
        solver_mod.time = real
    return dict(found=D is not None and D != 'UNSAT', unsat=D == 'UNSAT', ticks=c.t, cpu=round(time.process_time() - t, 2))


def measure(path, suffixes=SUFFIXES):
    import verify_model as VM
    import experiments.claude_x151_matching_search as X151
    import experiments.claude_x230_hall_csp as X230
    import experiments.claude_x241_csp_wdeg as X241
    raw = Path(path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    edge, noise, n = X151.recognize(cnf)
    res = {}
    for sfx in suffixes:
        res[sfx] = dict(x230=first_tick(X230, X230.solve, edge, noise, n, f'x236:{h}{sfx}', BUDGET),
                        x241=first_tick(X241, X241.solve_wdeg, edge, noise, n, f'x241:{h}{sfx}', BUDGET))
    return res


def main(w6):
    sys.path.insert(0, 'verifier')
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(load_start=os.getloadavg(), targets={})
    for sid in ('02399', '02401'):
        out['targets'][sid] = measure(Path(w6) / 'src' / f'{sid}.cnf')
        print(json.dumps({sid: out['targets'][sid]}), flush=True)
    both = []
    for sfx in SUFFIXES:
        worst = 0.0
        ok = True
        for sid in ('02399', '02401'):
            m = out['targets'][sid][sfx]
            a, b = m['x230'], m['x241']
            if a['found']:
                worst = max(worst, a['cpu'])
            elif b['found']:
                worst = max(worst, a['cpu'] + b['cpu'])
            else:
                ok = False
        if ok:
            both.append((worst, sfx))
    out['deciding_both'] = [dict(suffix=s_, worst_cpu=w) for w, s_ in sorted(both)]
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    if not both:
        return
    sfx = sorted(both)[0][1]
    prof = [json.loads(l) for l in open('experiments/results/x226-shared-gates/profile.jsonl')]
    rows = []
    for it in prof:
        if not it['hall']['fired']:
            continue
        sid = it['id'][3:] if str(it['id']).startswith('w6:') else it['id']
        m = measure(Path(w6) / 'src' / f'{sid}.cnf', ['', sfx])
        rows.append(dict(id=sid, v7k45_seeds=m[''], chosen=m[sfx]))
        print(json.dumps(rows[-1]), flush=True)
    out['chosen'] = sfx
    out['panel24'] = rows
    out['load_end'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
