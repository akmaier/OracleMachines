"""U1: recount the union and the remainder under one frozen dispatch order.

FROZEN (python3 -m experiments.claude_u1_union --freeze writes the manifest; a
run asserts every input hash and every route-file hash against it):

Dispatch order of the NEW (direct) arm, one shared ten-second CPU budget per
input (trial(..., cutoff=True)), first decision wins:
  1. selector tables: R2 `c3_route` (exception-free recognition, C3 joint
     2-SAT; C1's decisions are a subset on every census), then R6
     `parity_route` when step 1 declines with `complementary_side`;
  2. separators: R1 `separator_route` (B2 route + separator-only clauses,
     empty clause, replayable refutation table). SIZE GATE: articulation
     points (linear) always; the exhaustive two-variable separator search
     only when the primal graph has <= 128 variables (B1/B2/B4 sizes were
     <= 100). Without the gate the pair search alone exhausts the budget on
     the repair-family CNFs (thousands of variables);
  3. repaired templates: `layer_route(cycle_repair=True)` (D2 opt-in cycle
     repair with D1's odd-component check; internally keeps the earlier
     template/completion modes).
FALLBACK arm (the previous portfolio, as in B2/B4): `layer_route(completion=True)`
and `bridge_portfolio`, ten CPU seconds each; decided if either decides. For the
91 historical inputs the stored union status of cnf-one-bit-bounds/summary.json
is reused (archive hash asserted), not recomputed.

Inputs (all regenerated deterministically and hashed in the manifest):
  historical  87 archive + 4 random (stored truth and fallback status);
  b2_dev      the 96 B2 separator controls;
  b4_holdout  the 88 B4 holdout inputs (positive, perturbed, random);
  repair      A1 guarded star and plain star (k = 7), paired essential family
              (r = 2, 5, 8), A6 prism (side 3, r = 2, 4), R4 coupled guards
              (k = 1, 2, swap), SAT and UNSAT seeds, canonical + 612383;
  selector    C1 opposite controls, C3 named controls (canonical + 909) and
              300 inputs of C3's exhaustive panel (sample seed 20261208);
  negative    R2's well-formed negative controls and R1's witnesses.
Truth: Z3 (stored truth for historical). Every SAT answer is checked on the
raw clauses by trial(); UNSAT answers carry the route's own replayable evidence.
Storage: tracemalloc peak of the new arm, re-measured outside the budget on
every input it decides.

Run from the repository root:
  python3 -m experiments.claude_u1_union --freeze   (once, before any run)
  python3 -m experiments.claude_u1_union
Written by Opus (Claude Opus 5.5) for todo.md task U1.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path
import random
import sys
import time
import tracemalloc

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import guarded_star
from experiments.claude_a3_optimal_repair import graph_family  # noqa: F401  (kept for provenance)
from experiments.claude_b2_separator_decide import control
from experiments.claude_b4_fresh_holdout import perturb, random_cnf
from experiments.claude_c1_direct_lift import opposite_controls, two_bit_source
from experiments.claude_b1_separators import primal
from experiments.claude_c3_joint_orientation import CONTROLS as C3_CONTROLS, T00, T01, T10, T11
from experiments.claude_challenge_claim import star_family
from experiments.claude_r1_separator_clauses import separator_route, witnesses
from experiments.claude_r2_safe_entry import c3_route, negative_controls
from experiments.claude_r4_coupled_guards import coupled
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS
from experiments.measure_cnf_completed_templates import essential_family
from experiments.measure_cnf_occurrence_elimination import prism_seed
from experiments.measure_cnf_one_bit_bounds import CUBE, REPORT, oracle, presentation, scaling_source, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-u1-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_u1_union.py', 'experiments/claude_r2_safe_entry.py',
               'experiments/claude_r6_parity_bits.py', 'experiments/claude_r1_separator_clauses.py',
               'experiments/cnf_two_center_router.py', 'experiments/cnf_block_forest_join.py']
HELD = 612383
SEPARATOR_PAIR_LIMIT = 128


def file_hash(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def inputs():
    out = []
    data = REPORT.read_bytes()
    hist = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    assert sha256(data).hexdigest() == hist['archive_sha256']
    cases = json.loads(data)['cases']
    for r in hist['archive']:
        out.append(dict(panel='historical', name=f"archive_{r['id']}", raw=cases[r['id']]['source'],
                        truth=r['sat'], stored_fallback=r['union'] is not None))
    for r in hist['random']:
        out.append(dict(panel='historical', name=f"random_{r['id']}", raw=scaling_source(100, r['id']),
                        truth=r['sat'], stored_fallback=r['union'] is not None))
    for n in (32, 64, 100):
        for sep in (1, 2):
            for repeat in (False, True):
                for seed in range(4):
                    base = control(seed, n, sep, repeat)
                    for shuffle in (None, HELD):
                        out.append(dict(panel='b2_dev', name=f'ctl_{n}_{sep}_{int(repeat)}_{seed}_{shuffle}',
                                        raw=presentation(base, shuffle)[0]))
    k = 0
    for seed in range(200, 204):
        for n in (48, 80):
            for sep in (1, 2):
                for repeat in (False, True):
                    base = control(seed, n, sep, repeat)
                    out.append(dict(panel='b4_holdout', name=f'pos_{seed}_{n}_{sep}_{int(repeat)}',
                                    raw=presentation(base, 5_000_000 + k)[0]))
                    out.append(dict(panel='b4_holdout', name=f'pert_{seed}_{n}_{sep}_{int(repeat)}',
                                    raw=presentation(perturb(base, n, sep, seed), 5_000_000 + k)[0]))
                    k += 1
    for seed in range(300, 306):
        for n in (48, 80):
            for ratio in (4.0, 4.6):
                out.append(dict(panel='b4_holdout', name=f'rand_{seed}_{n}_{ratio}', raw=random_cnf(n, ratio, seed)))
    repair = {}
    for sname, seed in (('sat', []), ('unsat', CUBE)):
        repair[f'guarded_star_k7_{sname}'] = guarded_star(seed, 8, 7)[0]
        repair[f'star_k7_{sname}'] = star_family(seed, 8, 7)
        for r in (2, 5, 8):
            repair[f'paired_r{r}_{sname}'] = essential_family(seed, r, paired_defects=True)[0]
    for charge in (True, False):
        for r in (2, 4):
            repair[f'prism3_r{r}_{"sat" if charge else "unsat"}'] = \
                essential_family(prism_seed(3, charge), r, paired_defects=True)[0]
    for sname, seed in (('sat', []), ('unsat', CUBE)):
        for kk in (1, 2):
            for swap in (False, True):
                repair[f'coupled_k{kk}_{"swap" if swap else "plain"}_{sname}'] = coupled(seed, kk, swap)
    for name, raw in repair.items():
        for shuffle in (None, HELD):
            out.append(dict(panel='repair', name=f'{name}_{shuffle}', raw=presentation(raw, shuffle)[0]))
    c1, names = opposite_controls()
    sel = {f'c1_{n}': raw for (raw, _), n in zip(c1, names)}
    sel.update({f'c3_{n}': two_bit_source(t) for n, t in C3_CONTROLS.items()})
    for name, raw in sel.items():
        for shuffle in (None, 909):
            out.append(dict(panel='selector', name=f'{name}_{shuffle}', raw=presentation(raw, shuffle)[0]))
    ports = [(g, d) for g in (1, 2) for d in (T00, T01, T10, T11)]
    types = list(combinations_with_replacement(ports, 3))
    inst = [list(map(list, combo)) for kk in (1, 2) for combo in combinations(types, kk)]
    rng = random.Random(20261207)
    inst += [[list(t) for t in rng.sample(types, 3)] for _ in range(3000)]
    pick = random.Random(20261208).sample(range(len(inst)), 300)
    for i in sorted(pick):
        out.append(dict(panel='selector', name=f'c3_exhaustive_{i}', raw=two_bit_source(inst[i])))
    for name, raw in negative_controls().items():
        if name in ('empty_clause', 'zero_literal', 'tautology'):     # malformed: not CNF inputs
            continue
        for shuffle in (None, 909):
            out.append(dict(panel='negative', name=f'r2_{name}_{shuffle}', raw=presentation(raw, shuffle)[0]))
    for name, raw in witnesses().items():
        if name == 'empty_clause':
            continue
        for shuffle in (None, HELD):
            out.append(dict(panel='negative', name=f'r1_{name}_{shuffle}', raw=presentation(raw, shuffle)[0]))
    for x in out:
        x['raw'] = [tuple(c) for c in x['raw']]
        x['sha256'] = source_hash(R.physical_normalize(x['raw'], Counter()))
    return out


def with_all_vars(raw, model):
    model = dict(model)
    for c in raw:
        for l in c:
            model.setdefault(abs(l), False)
    return {v: model[v] for v in {abs(l) for c in raw for l in c}}


def new_route(raw, work):
    cnf = normalize(raw)
    verdict, reason, cert = c3_route(cnf, work)
    if verdict == 'declined' and reason == 'complementary_side':
        verdict, reason, cert = parity_route(cnf, work)
        if verdict != 'declined':
            work['step_r6_parity'] += 1
    elif verdict != 'declined':
        work['step_c3'] += 1
    if verdict == 'SAT':
        return True, with_all_vars(raw, cert)
    if verdict == 'UNSAT':
        return False, None
    g = primal(R.physical_normalize(raw, Counter()))
    gated = g.number_of_nodes() > SEPARATOR_PAIR_LIMIT and not any(True for _ in nx.articulation_points(g))
    counts = Counter()
    answer, reason, info = (None, 'gated', None) if gated else separator_route(raw, counts)
    work['separator_gated'] += gated
    work['separator_table_rows'] += counts['table_rows']
    work['separator_peak_stored'] = max(work['separator_peak_stored'], counts['peak_stored'])
    if answer is not None:
        work['step_r1_separator'] += 1
        return answer, with_all_vars(raw, info['model']) if answer else None
    answer, model = R.layer_route(raw, work, cycle_repair=True)
    if answer is not None:
        work['step_cycle_repair_router'] += 1
    return answer, model


def previous_router(raw, work):
    return R.layer_route(raw, work, completion=True)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in inputs()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch=['c3_route -> parity_route', 'separator_route (R1), pair search only <= 128 vars',
                                                  'layer_route(cycle_repair=True)'],
                                        fallback=['layer_route(completion=True)', 'bridge_portfolio'],
                                        route_files={p: file_hash(p) for p in ROUTE_FILES},
                                        inputs=rows), indent=1))
    print(f'froze {len(rows)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert file_hash(p) == h, f'{p} changed after freezing'
    xs = inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    rows = []
    for x in xs:
        raw = x['raw']
        cnf = R.physical_normalize(raw, Counter())
        truth = x['truth'] if 'truth' in x else (False if any(len(c) == 0 for c in cnf) else oracle(cnf))
        new = trial(raw, truth, new_route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_')), None)
        if 'stored_fallback' in x:
            fb = dict(decided=x['stored_fallback'], router='stored', forest='stored', cpu=None)
        else:
            a = trial(raw, truth, previous_router, cutoff=True)
            b = trial(raw, truth, bridge_portfolio, cutoff=True)
            fb = dict(decided=a['answer'] is not None or b['answer'] is not None, router=a['status'],
                      forest=b['status'], cpu=round(a['cpu_seconds'] + b['cpu_seconds'], 3))
        peak = None
        if new['answer'] is not None:
            tracemalloc.start()
            new_route(raw, Counter())
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(raw), truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), new_peak_bytes=peak, fallback=fb['decided'],
                   fallback_router=fb['router'], fallback_forest=fb['forest'], fallback_cpu=fb['cpu'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    summary = {}
    for panel in sorted({r['panel'] for r in rows}) + ['ALL']:
        g = [r for r in rows if panel in ('ALL', r['panel'])]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            s[f'{v}|inputs'] += 1
            s[f'{v}|direct_only'] += r['new'] and not r['fallback']
            s[f'{v}|fallback_only'] += r['fallback'] and not r['new']
            s[f'{v}|overlap'] += r['new'] and r['fallback']
            s[f'{v}|unknown'] += not (r['new'] or r['fallback'])
            s[f'step|{r["new_step"]}'] += 1 if r['new'] else 0
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        peaks = [r['new_peak_bytes'] for r in g if r['new_peak_bytes']]
        s['new_peak_bytes_max'] = max(peaks) if peaks else 0
        summary[panel] = {k: v for k, v in sorted(s.items()) if v != 0 or '|' in k}
    print(json.dumps(dict(summary=summary, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
