"""W34: twenty-seventh freeze.

V85's route with the changes measured since V85 (each with its evidence):
  capacity       V81.route with W26's guarded W13 refinement (order-invariant
                 hole classes; W13 / W26 / W27), gate and 2 s slice as V85
  oriented_cap   NEW, only for inputs that the combined candidate rule (W52)
                 judges non-canonical: V77's orientation (combined rule), then
                 the same capacity step on the oriented copy, 1.5 s slice
                 (W10 / W25 / W52; a signed renaming preserves (un)satisfiability,
                 the in-run check runs on the oriented copy)
  eo_modq_blind  W39's step: closure pre-pass (W16 / W19 / W35) and sequential
                 candidate budgeting (W39 / W45); slice 2 s (W39 / W45 used
                 4-6 s inside W8b's route; 2 s is a budget compromise, untested)
Everything else as V85 (order, other slices, final CDCL). Not included:
W53 (per-component elimination) and W37 (tighter guard) -- not finished at
freeze time; W48's capped fallback (cost / benefit open).
Inputs (frozen before any run): V85's 3,980; W24's 468 held-out
presentations (its generator); W27's 234 held-out presentations. Comparator: V85
(its run on its inputs; re-run on the others).

Run from the repository root:
  python3 -m experiments.claude_w34_freeze --freeze   (once; commit)
  python3 -m experiments.claude_w34_freeze
Refrozen after W37's state leak: module-level patches (V74.find_pass via W13,
V77.orientation, V105.allowed_tuples) now go through claude_safe_patch, which
blocks SIGPROF while setting and restoring.
Written by Opus (Claude Opus 5.5) for todo.md task W34.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v67_step_costs as C
import experiments.claude_v85_freeze as V85
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w34-freeze')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = list(json.loads(V85.MANIFEST.read_text())['route_files']) + ['experiments/claude_safe_patch.py',
    'experiments/claude_w34_freeze.py', 'experiments/claude_w13_invariant_holes.py', 'experiments/claude_w26_refine_guard.py',
    'experiments/claude_w16_bounded_prepass.py', 'experiments/claude_w39_candidate_budget.py',
    'experiments/claude_w52_combined_rule.py', 'experiments/claude_w25_candidate_rule.py',
    'experiments/claude_v77_orientation.py', 'experiments/claude_v94_canonical_orientation.py']


def capacity(raw, work):
    import experiments.claude_v81_fast_capacity as V81
    import experiments.claude_w13_invariant_holes as W13
    import experiments.claude_w26_refine_guard as W26
    cnf = [tuple(c) for c in raw]
    if not C.capacity_shaped(cnf):
        work['w34_capacity_gated'] += 1
        return None, None
    if W26.needs_refinement(cnf):
        work['w34_refined'] += 1
        with W13.installed():
            return V81.route(cnf, work)
    return V81.route(cnf, work)


def oriented_capacity(raw, work):
    import experiments.claude_v77_orientation as V77
    import experiments.claude_v94_canonical_orientation as V94
    import experiments.claude_w52_combined_rule as W52
    cnf = [tuple(c) for c in raw]
    from experiments.claude_safe_patch import patched
    with patched(V77, 'orientation', W52.combined):
        if V94.canonical(cnf):
            return None, None
        flip = W52.combined(cnf, True, False)
    if not flip:
        return None, None
    work['w34_oriented'] += 1
    ren = [tuple(-l if abs(l) in flip else l for l in c) for c in cnf]
    a, m = capacity(ren, work)
    return (False, None) if a is False else (None, None)


def steps():
    import experiments.claude_w39_candidate_budget as W39
    out = []
    for name, r, b in V85.steps():
        if name == 'capacity':
            out.append(('capacity', capacity, b))
            out.append(('oriented_capacity', oriented_capacity, 1.5))
        elif name == 'eo_modq_blind':
            out.append(('eo_modq_blind', W39.make_step('sequential'), 2.0))
        else:
            out.append((name, r, b))
    return out


def route(raw, work):
    import experiments.claude_v105_tseitin_mod3 as V105
    import experiments.claude_v118_fast_local as V118
    from experiments.claude_safe_patch import patched
    V85.V67.V41.SEEDS = V85.V67.SEEDS
    cm = patched(V105, 'allowed_tuples', V118.fast_allowed)
    cm.__enter__()
    try:
        for name, r, budget in steps():
            if budget is None:
                a, m = r(raw, work)
            else:
                res = V93.run_slice(lambda: r(raw, work), budget)
                a, m = res if res is not None else (None, None)
            if a is not None:
                work[f'step_w34_{name}'] += 1
                return a, m
        return None, None
    except V93.Slice:
        work['w34_slice_race'] += 1
        return None, None
    finally:
        cm.__exit__(None, None, None)


def items():
    import experiments.claude_w27_w13_heldout as W27
    out = [('v85', s, n, raw, t) for s, p, n, raw, t in V85.items()]
    import experiments.claude_w24_heldout_union as W24
    out += [('w24', g, f'w24_{g}_{n}', [tuple(c) for c in raw], t) for g, n, raw, t in W24.presentations()]
    out += [('w27', f, f'{n}_{p}', c, False) for f, n, p, c in W27.items()]
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, steps=[(n, b) for n, _, b in steps()],
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(source=s, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for s, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(s, n) for s, _, n, _, _ in xs] == [(m['source'], m['name']) for m in man['inputs']]
    v85 = json.loads((V85.OUT / 'run.json').read_text())['rows']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, ((s, p, n, raw, truth), m) in enumerate(zip(xs, man['inputs'])):
            cnf = [tuple(c) for c in raw]
            row = dict(source=s, panel=p, name=n, truth=truth, sha256=m['sha256'])
            t = V89.safe_trial(cnf, truth if truth is not None else False, route)
            row.update(w34=t['answer'] is not None, w34_cpu=round(t['cpu_seconds'], 3), w34_status=t['status'],
                       w34_step=next((k[9:] for k in t['work'] if k.startswith('step_w34_')), None))
            if s == 'v85':
                row.update(v85=v85[i]['v85'], v85_cpu=v85[i]['v85_cpu'])
            else:
                t = V89.safe_trial(cnf, truth if truth is not None else False, V85.route)
                row.update(v85=t['answer'] is not None, v85_cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in dict.fromkeys(r['source'] for r in rows):
        for truth in (True, False, None):
            g = [r for r in rows if r['source'] == src and r['truth'] == truth]
            if g:
                s[f'{src}|{truth}'] = dict(n=len(g), v85=sum(r['v85'] for r in g), w34=sum(r['w34'] for r in g),
                                           gained=sum(r['w34'] and not r['v85'] for r in g),
                                           lost=sum(r['v85'] and not r['w34'] for r in g),
                                           steps=dict(Counter(r['w34_step'] for r in g if r['w34'])))
    uniq = {}
    for r in rows:
        u = uniq.setdefault(r['sha256'], dict(v85=False, w34=False))
        u['v85'] |= r['v85']
        u['w34'] |= r['w34']
    s['unique_sources'] = dict(n=len(uniq), v85=sum(u['v85'] for u in uniq.values()), w34=sum(u['w34'] for u in uniq.values()),
                               gained=sum(u['w34'] and not u['v85'] for u in uniq.values()),
                               lost=sum(u['v85'] and not u['w34'] for u in uniq.values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
