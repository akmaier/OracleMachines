"""V56: twenty-fourth freeze -- ordered certified dispatch with a bounded Hall step.

V48 regressed by 580 F114 inputs against V42: V46's Hall step (quadratic hole
cover, V55) took 4 - >15 s there and starved CDCL. Changes against V48:
  * Hall step: V58's two-order Hall (V54 variable-disjoint shaping, then
    keep-hubs; V55's identical-output fast find; V46's checker on the FULL
    source);
  * positive counting at 64 seeds (V41's default; V48: 512, 0.9-3.4 s on F114).
Route (one 10 CPU-second trial() budget):
  counting (64) -> GF(2) k <= 12 -> Hall (two-order) -> literal counting with
  pre-pass -> CDCL with RUP.
Inputs (frozen before inspection): V48's 2,333; V52's 26 (unknown truth
already resolved in V52's manifest); V54's 80.
Acceptance: >= V42's 2,198 on V42's 2,202; >= V48 on its 131 new inputs.

Run from the repository root:
  python3 -m experiments.claude_v56_ordered_certified --freeze   (once; commit)
  python3 -m experiments.claude_v56_ordered_certified
Written by Opus (Claude Opus 5.5) for todo.md task V56.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v41_cardinality as V41
import experiments.claude_v45_encoding_robustness as V45
import experiments.claude_v47_wide_xor as V47
import experiments.claude_v48_ordered_certified as V48
import experiments.claude_v52_hall_panel as V52
import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v58_unique_violator as V58
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v56-ordered-certified')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = V48.ROUTE_FILES + ['experiments/claude_v56_ordered_certified.py', 'experiments/claude_v53_robust_hall.py',
                                 'experiments/claude_v54_shaped_hall.py', 'experiments/claude_v55_fast_hall.py',
                                 'experiments/claude_v58_unique_violator.py']
ROUTE_FILES.remove('experiments/claude_v48_ordered_certified.py')
SEEDS = 64
STEPS = [('counting', V41.route), ('gf2', V47.route), ('hall', V58.two_order),
         ('lit_counting', V45.lit_route(True)), ('cdcl', V36.route)]


def route(raw, work):
    V41.SEEDS = SEEDS          # V48's import sets 512
    for _, r in STEPS:
        a, m = r(raw, work)
        if a is not None:
            return a, m
    return None, None


def items():
    xs = V48.items()
    man = json.loads(V52.MANIFEST.read_text())['inputs']
    for (fam, size, raw, _), m in zip(V52.instances(), man):
        xs.append(('v52', fam, f'{fam}_{size}', raw, m['truth']))
    for f, a, r, s, raw, truth in V54.instances():
        xs.append(('v54', f, f'{f}_{a}_{r}_{s}', raw, truth))
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch=f'counting ({SEEDS} seeds) -> ' + ' -> '.join(t for t, _ in STEPS[1:]),
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for g, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(g, n) for g, _, n, _, _ in xs] == [(r['group'], r['name']) for r in man['inputs']]
    assert all(t is not None for *_, t in xs)
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, p, n, raw, truth in xs:
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            step = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            row = dict(group=g, panel=p, name=n, truth=truth, decided=t['answer'] is not None, step=step,
                       status=t['status'], cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["group"]}|inputs'] += 1
        s[f'{r["group"]}|decided'] += r['decided']
        s[f'step|{r["step"]}'] += r['decided']
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['decided'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()),
               undecided=[{k: r[k] for k in ('group', 'panel', 'name', 'truth', 'status')} for r in rows
                          if not r['decided']])
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
