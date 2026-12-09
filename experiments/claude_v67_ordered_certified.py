"""V67: twenty-fifth freeze -- union Hall and capacity Hall in the certified dispatch.

Changes against V56 (dispatch of record):
  * Hall step: V63's union with V46's 2-colouring first (V55's fast find on
    V53's structural sub-formula), then V54's shaping, then V59's overlap
    search bounded to 20 re-match rounds (no backtracking);
  * capacity step (new): V74's noise-robust capacity-k Hall (V68 direct
    proofs, CDCL fallback, reuse across isomorphic holes), behind a structural
    gate and a 2 CPU s budget (claude_v67_step_costs.capacity_route);
  * counting at 64 seeds, GF(2) k <= 12, literal counting, CDCL: as V56.
Route (one 10 CPU-second trial() budget):
  counting -> GF(2) -> Hall (union) -> literal counting -> capacity -> CDCL.
Inputs (frozen before inspection): V56's 2,439; V57 54; V58 24; V61 44;
V62 118; V69 72; V70's fresh 72; V72 128; V74 72.
Acceptance: >= V56 on V56's inputs; capacity families decided with
certificates; 0 wrong.

Run from the repository root:
  python3 -m experiments.claude_v67_ordered_certified --freeze   (once; commit)
  python3 -m experiments.claude_v67_ordered_certified
Written by Opus (Claude Opus 5.5) for todo.md task V67.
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
import experiments.claude_v56_ordered_certified as V56
import experiments.claude_v67_step_costs as C
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v67-ordered-certified')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = sorted(set(V56.ROUTE_FILES) | {
    'experiments/claude_v67_ordered_certified.py', 'experiments/claude_v67_step_costs.py',
    'experiments/claude_v59_overlap_hall.py', 'experiments/claude_v62_encoded_capacity.py',
    'experiments/claude_v66_hole_reuse.py', 'experiments/claude_v68_direct_proofs.py',
    'experiments/claude_v70_robust_holes.py', 'experiments/claude_v74_single_clause_holes.py'})
SEEDS = 64
STEPS = [('counting', V41.route), ('gf2', V47.route), ('hall', C.hall_route),
         ('lit_counting', V45.lit_route(True)), ('capacity', C.capacity_route), ('cdcl', V36.route)]


def route(raw, work):
    V41.SEEDS = SEEDS
    for _, r in STEPS:
        a, m = r(raw, work)
        if a is not None:
            return a, m
    return None, None


def items():
    import experiments.claude_v57_adversarial_noise as V57
    import experiments.claude_v58_unique_violator as V58
    import experiments.claude_v61_capacity_hall as V61
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v69_timetabling as V69
    import experiments.claude_v70_robust_holes as V70
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v74_single_clause_holes as V74
    xs = V56.items()
    xs += [('v57', m, f'{m}_a{a}_r{r}_{s}', raw, False) for m, a, r, s, raw in V57.instances()]
    xs += [('v58', 'unique', f'a{a}_k{k}_{s}', raw, False) for a, k, s, raw in V58.instances()]
    xs += [('v61', f, f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V61.instances()]
    xs += [('v62', f, f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V62.instances()]
    xs += [('v69', 'timetabling', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V69.instances()]
    xs += [('v70', 'fresh', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V70.fresh()]
    xs += [('v72', f, f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V72.instances()]
    xs += [('v74', 'sched', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V74.panel()]
    return xs


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch=f'counting ({SEEDS} seeds) -> ' + ' -> '.join(t for t, _ in STEPS[1:]),
        capacity=dict(gate=C.GATE, budget=C.CAP_BUDGET), hall_rounds=C.ROUNDS,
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
