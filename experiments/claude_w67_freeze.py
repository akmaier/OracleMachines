"""W67: twenty-eighth freeze.

W34's route with the changes measured since (each with its evidence):
  capacity       capacity gate as W34, then W61's lazy per-component
                 refinement in place of W26's guard (W61: level with the
                 guard at lower cost, no dry pass); W61's pass looks V74's
                 capacity up at call time (W64)
  oriented_cap   W34's W52-oriented capacity step (1.5 s), then NEW
  pigeon_cap     W84's pigeon-first orientation (longest disjoint clauses
                 positive, auxiliary signs by a small SAT problem) and the
                 capacity step on that copy, 1.5 s (W84: decides mixed-encoding
                 PHP renamings W52 cannot; as a second step it loses nothing)
  eo_modq_blind  cap4s with W65's nodiv order (W54 / W59 / W60 / W65 / W77 /
                 W85), slice 2 s as W34
Everything else as W34.
Arms, interleaved per input in ONE process (W58 / W62 / W57: recorded
comparators flip with machine load at the budget edge):
  w34      W34's frozen route
  w67      this route
  w67cap3  this route with the capacity slice 3 s (W57's open question)
Inputs (frozen before any run): W34's 4,682 and W59's 240 held-out
presentations.

Run from the repository root:
  python3 -m experiments.claude_w67_freeze --freeze   (once; commit)
  python3 -m experiments.claude_w67_freeze
Written by Opus (Claude Opus 5.5) for todo.md task W67.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v67_step_costs as C
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w34_freeze as W34
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w67-freeze')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = list(json.loads(W34.MANIFEST.read_text())['route_files']) + [
    'experiments/claude_w34_freeze.py', 'experiments/claude_w67_freeze.py', 'experiments/claude_w61_lazy_refinement.py',
    'experiments/claude_w64_capacity_binding.py', 'experiments/claude_w84_pigeon_orientation.py',
    'experiments/claude_w65_component_order.py', 'experiments/claude_w54_component_cap.py',
    'experiments/claude_w53_component_elimination.py', 'experiments/claude_w83_oriented_diagnosis.py']
ROUTE_FILES = list(dict.fromkeys(ROUTE_FILES))
ARMS = ('w34', 'w67', 'w67cap3')


def capacity(raw, work):
    import experiments.claude_w61_lazy_refinement as W61
    cnf = [tuple(c) for c in raw]
    if not C.capacity_shaped(cnf):
        work['w67_capacity_gated'] += 1
        return None, None
    return W61.lazy(cnf, work)


def pigeon_capacity(raw, work):
    import experiments.claude_w84_pigeon_orientation as W84
    cnf = [tuple(c) for c in raw]
    fam = W84.pigeon_family(cnf)
    if len(fam) < 3:
        return None, None
    aux = W84.aux_signs(cnf, fam, Counter())
    if aux is None:
        return None, None
    flip = {abs(l) for c in fam for l in c if l < 0} | aux
    if not flip:
        return None, None                       # already oriented: the plain capacity step has run
    work['w67_pigeon_oriented'] += 1
    a, m = capacity([tuple(-l if abs(l) in flip else l for l in c) for c in cnf], work)
    return (False, None) if a is False else (None, None)


def steps(cap_slice=None):
    import experiments.claude_w65_component_order as W65
    out = []
    for name, r, b in W34.steps():
        if name == 'capacity':
            out.append(('capacity', capacity, cap_slice or b))
        elif name == 'oriented_capacity':
            out.append((name, r, b))
            out.append(('pigeon_capacity', pigeon_capacity, b))
        elif name == 'eo_modq_blind':
            out.append(('eo_modq_blind', W65.make_step('nodiv'), b))
        else:
            out.append((name, r, b))
    return out


def route_with(cap_slice=None):
    def route(raw, work):
        import experiments.claude_v105_tseitin_mod3 as V105
        import experiments.claude_v118_fast_local as V118
        from experiments.claude_safe_patch import patched
        W34.V85.V67.V41.SEEDS = W34.V85.V67.SEEDS
        cm = patched(V105, 'allowed_tuples', V118.fast_allowed)
        cm.__enter__()
        try:
            for name, r, budget in steps(cap_slice):
                if budget is None:
                    a, m = r(raw, work)
                else:
                    res = V93.run_slice(lambda: r(raw, work), budget)
                    a, m = res if res is not None else (None, None)
                if a is not None:
                    work[f'step_w67_{name}'] += 1
                    return a, m
            return None, None
        except V93.Slice:
            work['w67_slice_race'] += 1
            return None, None
        finally:
            cm.__exit__(None, None, None)
    return route


def items():
    import experiments.claude_w21_heldout_amo as W21
    import experiments.claude_w59_cap4s_heldout as W59
    saved = dict(W21.ENC)                       # W24's generator (inside W34.items) clears W21.ENC and keeps only
    out = [(s, p, n, raw, t) for s, p, n, raw, t in W34.items()]   # adder / order; W59 needs the original table
    W21.ENC.clear()
    W21.ENC.update(saved)
    out += [('w59', f'{f}|{k}', f'{f}_{m}_{sat}_{k}_{pres}', [tuple(c) for c in raw], sat)
            for f, q, m, sat, k, sz, pres, raw in W59.items()]
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, arms=ARMS,
        steps=[(n, b) for n, _, b in steps()], route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(source=s, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for s, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def trial(cnf, truth, route):
    try:
        return V89.safe_trial(cnf, truth, route)
    except V93.Slice:
        return dict(answer=None, status='race', cpu_seconds=10.0, work=Counter())


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(s, n) for s, _, n, _, _ in xs] == [(m['source'], m['name']) for m in man['inputs']]
    routes = dict(w34=W34.route, w67=route_with(), w67cap3=route_with(3.0))
    log_path = OUT / 'run.jsonl'
    rows = [json.loads(l) for l in log_path.open()] if log_path.exists() else []
    with log_path.open('a') as log:
        for i in range(len(rows), len(xs)):
            s, p, n, raw, truth = xs[i]
            cnf = [tuple(c) for c in raw]
            row = dict(source=s, panel=p, name=n, truth=truth, sha256=man['inputs'][i]['sha256'])
            for a in ARMS:
                t = trial(cnf, truth if truth is not None else False, routes[a])
                prefix = 'step_w34_' if a == 'w34' else 'step_w67_'
                row.update({a: t['answer'] is not None, f'{a}_cpu': round(t['cpu_seconds'], 3), f'{a}_status': t['status'],
                            f'{a}_step': next((k[len(prefix):] for k in t['work'] if k.startswith(prefix)), None),
                            f'{a}_wrong': t['answer'] is not None and truth is not None and t['answer'] != truth})
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in dict.fromkeys(r['source'] for r in rows):
        for truth in (True, False, None):
            g = [r for r in rows if r['source'] == src and r['truth'] == truth]
            if g:
                s[f'{src}|{truth}'] = dict(n=len(g), **{a: sum(r[a] for r in g) for a in ARMS},
                                           gained={a: sum(r[a] and not r['w34'] for r in g) for a in ARMS[1:]},
                                           lost={a: sum(r['w34'] and not r[a] for r in g) for a in ARMS[1:]},
                                           cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in ARMS})
    uniq = {}
    for r in rows:
        u = uniq.setdefault(r['sha256'], {a: False for a in ARMS})
        for a in ARMS:
            u[a] |= r[a]
    s['unique_sources'] = dict(n=len(uniq), **{a: sum(u[a] for u in uniq.values()) for a in ARMS})
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a in ARMS)
    s['races'] = {a: sum(r[f'{a}_status'] == 'race' for r in rows) for a in ARMS}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
