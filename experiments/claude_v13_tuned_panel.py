"""V13: a held-out, threshold-tuned separator / port panel, frozen before inspection.

V3's separator chains were 46 / 48 UNSAT because the block ratio was too high.
Here each family's ratio was chosen on a pilot with a separate seed (777;
12 sources per cell, Z3 truth; script kept beside the results as pilot.py
output pilot.json) to put the chain or star near 50 % SAT:
  sepchain_k{4,8,16,32}: r = 3.6, 3.2, 3.2, 2.9;
  portstar_g{4,8,12}:    r = 3.9, 3.7, 3.4.
Generators, perturbation and controls are V3's (claude_v3_transfer_panel):
8 bases per family size, each also perturbed (k or g cross clauses), every
base and perturbed source given canonically and in one signed shuffle
(seed 8,000,000 + index). Controls: random 3-CNF n = 60 at 3.5 and 5.0,
planted 4.26, PHP(5,4), PHP(6,5) -- 4 each (2 PHP), new seed.
Excluded: hashes equal to F114's 1,489 training inputs, V3's 232, or another
base. Comparator: F114's frozen route (route-file hashes asserted) under
trial()'s 10 CPU-second budget; truth by Z3 on the original clauses.

Run from the repository root:
  python3 -m experiments.claude_v13_tuned_panel --freeze   (once; commit)
  python3 -m experiments.claude_v13_tuned_panel
Written by Opus (Claude Opus 5.5) for todo.md task V13.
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
import experiments.claude_v3_transfer_panel as V3
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v13-tuned-panel')
MANIFEST = OUT / 'manifest.json'
SEED = 20261210
SHUFFLE0 = 8_000_000
RATIOS = {('sepchain', 4): 3.6, ('sepchain', 8): 3.2, ('sepchain', 16): 3.2, ('sepchain', 32): 2.9,
          ('portstar', 4): 3.9, ('portstar', 8): 3.7, ('portstar', 12): 3.4}
PER_CELL = 8


def bases():
    rng = random.Random(SEED)
    out = []
    for (fam, size), r in RATIOS.items():
        gen = V3.sepchain if fam == 'sepchain' else V3.portstar
        tag = f'{fam}_{"k" if fam == "sepchain" else "g"}{size}'
        for s in range(PER_CELL):
            raw = list(gen(rng, size, r))
            out.append(dict(family=tag, name=f'{tag}_{s}', raw=raw))
            out.append(dict(family=f'{tag}_perturbed', name=f'{tag}_{s}_perturbed',
                            raw=V3.perturb(rng, raw, gen.private, size)))
    for ratio in (3.5, 5.0):
        for s in range(4):
            out.append(dict(family=f'control_random_{ratio}', name=f'control_random_{ratio}_{s}',
                            raw=[V3.clause(rng, list(range(1, 61))) for _ in range(round(ratio * 60))]))
    for s in range(4):
        plant = {v: rng.random() < 0.5 for v in range(1, 61)}
        raw = []
        while len(raw) < round(4.26 * 60):
            c = V3.clause(rng, list(range(1, 61)))
            if any(plant[abs(l)] == (l > 0) for l in c):
                raw.append(c)
        out.append(dict(family='control_planted', name=f'control_planted_{s}', raw=raw))
    for p, h in ((5, 4), (6, 5)):
        out.append(dict(family='control_php', name=f'control_php_{p}_{h}', raw=V3.php(p, h)))
    return out


def inputs():
    excluded_hashes = {r['sha256'] for r in json.loads(F114.MANIFEST.read_text())['inputs']}
    excluded_hashes |= {r['sha256'] for r in json.loads(V3.MANIFEST.read_text())['inputs']}
    xs, excluded, seen = [], [], set()
    for i, b in enumerate(bases()):
        raw = [tuple(c) for c in b['raw']]
        h = source_hash(R.physical_normalize(raw, Counter()))
        if h in excluded_hashes or h in seen:
            excluded.append(dict(name=b['name'], sha256=h, reason='training/V3' if h in excluded_hashes else 'dup'))
            continue
        seen.add(h)
        for shuffle in (None, SHUFFLE0 + i):
            src = raw if shuffle is None else [tuple(c) for c in presentation(raw, shuffle)[0]]
            hs = source_hash(R.physical_normalize(src, Counter()))
            if shuffle is not None and (hs in excluded_hashes or hs in seen):
                excluded.append(dict(name=b['name'], sha256=hs, reason='shuffle collides'))
                continue
            seen.add(hs)
            xs.append(dict(family=b['family'], base=b['name'], shuffle=shuffle, raw=src, sha256=hs,
                           name=b['name'] + ('' if shuffle is None else f'_s{shuffle}')))
    return xs, excluded


def route_files():
    man = json.loads(F114.MANIFEST.read_text())['route_files']
    for p, h in man.items():
        assert U.file_hash(p) == h, f'{p} changed since F114 froze'
    return man


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs, excluded = inputs()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, shuffle_seed0=SHUFFLE0, ratios={f'{k[0]}_{k[1]}': v
                                                                                           for k, v in RATIOS.items()},
        budget_cpu_seconds=10, route='experiments.claude_f114_union.route', route_files=route_files(),
        truth='Z3 on the original clauses', excluded=excluded,
        inputs=[dict(family=x['family'], base=x['base'], shuffle=x['shuffle'], name=x['name'], sha256=x['sha256'],
                     clauses=len(x['raw']), variables=len({abs(l) for c in x['raw'] for l in c})) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} presentations of {len({x["base"] for x in xs})} bases; excluded {len(excluded)}')


def run():
    man = json.loads(MANIFEST.read_text())
    assert route_files() == man['route_files']
    xs, _ = inputs()
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in man['inputs']]
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            truth = oracle(R.physical_normalize(x['raw'], Counter()))
            t = trial(x['raw'], truth, F114.route, cutoff=True)
            row = dict(family=x['family'], base=x['base'], name=x['name'], shuffle=x['shuffle'], sha256=x['sha256'],
                       truth=truth, decided=t['answer'] is not None, status=t['status'],
                       step=next((k[5:] for k in t['work'] if k.startswith('step_')
                                  and not k.startswith('step_detail')), None),
                       cpu=round(t['cpu_seconds'], 3), variables=len({abs(l) for c in x['raw'] for l in c}))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    summary = {}
    by_fam = {}
    for r in rows:
        by_fam.setdefault(r['family'], {}).setdefault(r['base'], []).append(r)
    for fam, bs in sorted(by_fam.items()):
        s = Counter()
        for rs in bs.values():
            v = 'SAT' if rs[0]['truth'] else 'UNSAT'
            n = sum(r['decided'] for r in rs)
            s[f'{v}|{["none", "one", "both"][n]}'] += 1
            for r in rs:
                s[f'step|{r["step"]}'] += r['decided']
                s['budget'] += r['status'] == 'budget'
        s['max_cpu_decided'] = max((r['cpu'] for rs in bs.values() for r in rs if r['decided']), default=None)
        summary[fam] = dict(sorted(s.items()))
    out = dict(summary=summary, load_average=dict(start=load_start, end=os.getloadavg()))
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
