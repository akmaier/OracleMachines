"""V85: twenty-sixth freeze.

Route (one 10 CPU s trial(); every UNSAT answer carries an in-run checked
certificate or proof, every SAT answer a model checked on the original
clauses by trial()):
   1. counting       V41 (V67's seeds)
   2. gf2            V47's XOR detection with width 16 (V76)
   3. hall           V67's Hall steps (V55 / V55 shaped / V59)
   4. lit_counting   V45
   5. cdcl_slice     V89's CDCL, 2 s slice (V93: 'slice2' was the best order)
   6. capacity       V67's gate (V83: keep it) + V81.route (greedy start WITH
                     its fallback; V93's correction) in a 2 s slice
   7. ordering       V95, 0.5 s slice (V106: detection up to 4 s)
   8. eo_xor         V96, 0.5 s slice
   9. ek_xor         V99, 0.5 s slice
  10. eo_modq_blind  W8b's blind step, 1 s slice
  11. linear_modq    W4's blind policy (V110 + V118), 1 s slice
  12. eo_xor_rup     V98's RUP pre-pass, 1 s slice (V106: the dominant cost)
  13. cdcl           V89's CDCL for the rest of the budget
Not included, with reasons: majority phases (withdrawn after W14), canonical
orientation (V94 / W15: misjudges commander and decoys), W13's invariant
hole classes and W16's pre-pass variants (not yet measured).
Inputs (frozen before any run of this route): V67's 3,023 presentations,
W8b's 910 (V95-V111 families, held-out, fresh, V38 controls), V76's Tseitin
(direct d = 12-16, split d = 16-24), V80's gate-control panel. Comparator:
V67 (its frozen run.json on its own inputs; re-run on the others).

Run from the repository root:
  python3 -m experiments.claude_v85_freeze --freeze   (once; commit)
  python3 -m experiments.claude_v85_freeze
Written by Opus (Claude Opus 5.5) for todo.md task V85.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v67_step_costs as C
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/claude-v85-freeze')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v85_freeze.py', 'experiments/claude_v67_ordered_certified.py',
               'experiments/claude_v67_step_costs.py', 'experiments/claude_v41_cardinality.py',
               'experiments/claude_v47_wide_xor.py', 'experiments/claude_v76_xor_beyond_12.py',
               'experiments/claude_v45_encoding_robustness.py', 'experiments/claude_v55_fast_hall.py',
               'experiments/claude_v59_overlap_hall.py', 'experiments/claude_v74_single_clause_holes.py',
               'experiments/claude_v81_fast_capacity.py', 'experiments/claude_v68_direct_proofs.py',
               'experiments/claude_v89_fast_cdcl.py', 'experiments/claude_v93_cdcl_slice.py',
               'experiments/claude_v18_fast_rup.py'] + \
              [p for p in json.loads(Path('experiments/results/w8b-blind-modular/manifest.json').read_text())['route_files']
               if p not in ('experiments/claude_v93_cdcl_slice.py', 'experiments/claude_v18_fast_rup.py')]


def steps():
    import experiments.claude_v45_encoding_robustness as V45
    import experiments.claude_v76_xor_beyond_12 as V76
    import experiments.claude_v81_fast_capacity as V81
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_v96_parity_principle as V96
    import experiments.claude_v98_parity_heldout as V98
    import experiments.claude_v99_even_colouring as V99
    import experiments.claude_w4_blind_modulus as W4
    import experiments.claude_w8b_blind_modular as W8b

    def capacity(raw, work):
        if not C.capacity_shaped([tuple(c) for c in raw]):
            work['v85_capacity_gated'] += 1
            return None, None
        return V81.route(raw, work)
    return [('counting', V67.V41.route, None), ('gf2', V76.route, None), ('hall', C.hall_route, None),
            ('lit_counting', V45.lit_route(True), None), ('cdcl_slice', V89.route, 2.0), ('capacity', capacity, 2.0),
            ('ordering', V95.route, 0.5), ('eo_xor', V96.route, 0.5), ('ek_xor', V99.route, 0.5),
            ('eo_modq_blind', W8b.modq_blind, 1.0), ('linear_modq', W4.blind_route, 1.0),
            ('eo_xor_rup', V98.prepass_route, 1.0), ('cdcl', V89.route, None)]


def route(raw, work):
    import experiments.claude_v105_tseitin_mod3 as V105
    import experiments.claude_v118_fast_local as V118
    V67.V41.SEEDS = V67.SEEDS
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    try:
        for name, r, budget in steps():
            if budget is None:
                a, m = r(raw, work)
            else:
                res = V93.run_slice(lambda: r(raw, work), budget)
                a, m = res if res is not None else (None, None)
            if a is not None:
                work[f'step_v85_{name}'] += 1
                return a, m
        return None, None
    finally:
        V105.allowed_tuples = saved


def items():
    import experiments.claude_v76_xor_beyond_12 as V76
    import experiments.claude_v80_gate_control as V80
    import experiments.claude_w8b_blind_modular as W8b
    out = [('v67', f'{g}:{p}', n, raw, t) for g, p, n, raw, t in V67.items()]
    out += [('w8b', f'{g}:{p}', n, raw, t) for g, p, n, raw, t in W8b.items()]
    out += [('v76', f, f'{f}_{v}', raw, False) for f, v, raw in V76.instances()]
    out += [('v80', b, f'{b}_{t}', raw, False) for b, t, raw in V80.instances()]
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
    v67 = json.loads((V67.OUT / 'run.json').read_text())['rows']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, ((s, p, n, raw, truth), m) in enumerate(zip(xs, man['inputs'])):
            cnf = [tuple(c) for c in raw]
            row = dict(source=s, panel=p, name=n, truth=truth, sha256=m['sha256'])
            t = V89.safe_trial(cnf, truth if truth is not None else False, route)
            row.update(v85=t['answer'] is not None, v85_cpu=round(t['cpu_seconds'], 3), v85_status=t['status'],
                       v85_step=next((k[9:] for k in t['work'] if k.startswith('step_v85_')), None))
            if s == 'v67':
                row.update(v67=v67[i]['decided'], v67_cpu=v67[i].get('cpu'))
            else:
                t = V89.safe_trial(cnf, truth if truth is not None else False, V67.route)
                row.update(v67=t['answer'] is not None, v67_cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in dict.fromkeys(r['source'] for r in rows):
        for truth in (True, False, None):
            g = [r for r in rows if r['source'] == src and r['truth'] == truth]
            if g:
                s[f'{src}|{truth}'] = dict(n=len(g), v67=sum(r['v67'] for r in g), v85=sum(r['v85'] for r in g),
                                           gained=sum(r['v85'] and not r['v67'] for r in g),
                                           lost=sum(r['v67'] and not r['v85'] for r in g),
                                           max_cpu=max(r['v85_cpu'] for r in g),
                                           steps=dict(Counter(r['v85_step'] for r in g if r['v85'])))
    uniq = {}
    for r in rows:
        u = uniq.setdefault(r['sha256'], dict(v67=False, v85=False, truth=r['truth']))
        u['v67'] |= r['v67']
        u['v85'] |= r['v85']
    s['unique_sources'] = dict(n=len(uniq), v67=sum(u['v67'] for u in uniq.values()), v85=sum(u['v85'] for u in uniq.values()),
                               gained=sum(u['v85'] and not u['v67'] for u in uniq.values()),
                               lost=sum(u['v67'] and not u['v85'] for u in uniq.values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
