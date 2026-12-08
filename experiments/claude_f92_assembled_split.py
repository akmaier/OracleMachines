"""F92: assembled kernels inside the split (F83's step + F90's assembly).

F83's reduced step with two changes (built from F66's source with F70's and
F83's replacements plus these; earlier files unchanged):
  * one probe pass (one full discover + replay per cover index) yields the
    exclusions, F73's signatures AND, per port, its diagonal and exclusion
    under its group's choice (ports in no group: from probe 0), plus blocks;
  * each surviving joint cover's kernel is ASSEMBLED from those values
    (F90: identical to replay on 3,469 kernels) and refuted exactly as
    strong_unsat refutes its first strong layer: further discover / replay
    layers while a certificate is found, then the selector. If the probe
    pass declines, the step falls back to strong_unsat.
Checks: F80's 14 family-2 UNSAT and F76's 18 g = 10 UNSAT through F75's route
with this step at cap 1,024 (verdicts by trial()); F75's 1,169 inputs: 0 lost,
0 step changes against F75.

Run from the repository root: python3 -m experiments.claude_f92_assembled_split
Written by Opus (Claude Opus 5.5) for todo.md task F92.
"""
from collections import Counter
import inspect
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f66_partial_pruning as F66
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f83_reduced_cap as F83
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete

OUT = Path('experiments/results/claude-f92-assembled-split')
CAP = 1024


def probe_all(cnf, sts, covers, port_type, work, tables):
    """F73's probes, also returning per-port (diagonal, excluded) by group choice and the blocks."""
    ordered = [sorted(t) for t in tables]
    excl, sig, val, blocks = {}, {}, {}, None
    for k in range(max(len(c) for c in covers)):
        choice = [min(k, len(c) - 1) for c in covers]
        FORCE['ports'] = {p for gi, ci in enumerate(choice) for t in covers[gi][ci] for p in sts[gi]['classes'][t]}
        with X.patched():
            R.complete_template = forced_complete
            cert = R.discover(cnf, work, completion=True)
            if cert is None:
                return None
            layer = R.replay(cnf, cert, work, completion=True)
        ex = set(cert['excluded_ports'])
        blocks = blocks or [(a, list(e)) for a, e in cert['blocks']]
        diag = lambda p: layer.terms[p][0] if layer.terms.get(p) else 0
        for s in layer.terms:
            g = port_type.get(s, (None,))[0]
            if g is None and k > 0:
                continue
            val.setdefault((g, choice[g]) if g is not None else (None, None), {})[s] = (diag(s), s in ex)
        for gi, ci in enumerate(choice):
            excl[(gi, ci)] = frozenset(p for p in ex if port_type.get(p, (None,))[0] == gi)
            parts = Counter()
            for ti, t in enumerate(ordered):
                owners = {port_type[p][0] for p in t if p in port_type}
                if gi not in owners:
                    continue
                own = [diag(p) for p in t if port_type.get(p, (None,))[0] == gi and p not in ex]
                part = (tuple(sorted(own)), any(v == 0 for v in own))
                if owners == {gi}:
                    rest = [diag(p) for p in t if p not in port_type and p not in ex]
                    parts[(('context', tuple(sorted(rest)), any(v == 0 for v in rest)), part)] += 1
                else:
                    parts[(('table', ti), part)] += 1
            sig[(gi, ci)] = frozenset(parts.items())
        work['split_probes'] += 1
    return excl, sig, val, blocks


def probe_compat(cnf, sts, covers, port_type, work, tables):
    out = probe_all(cnf, sts, covers, port_type, work, tables)
    STATE['probe'] = out
    return (None, None) if out is None else (out[0], out[1])


STATE = {}


def assembled_unsat(cnf, combo, port_type, ports, work):
    out = STATE.get('probe')
    if out is None:
        return F16.strong_unsat(cnf, ports, work)
    _, _, val, blocks = out

    def look(s):
        g = port_type.get(s, (None,))[0]
        return val[(g, combo[g]) if g is not None else (None, None)][s]

    strong = []
    for active, enabled in blocks:
        if active:
            vals = [look(s) for s in enabled]
            eligible = [d for d, x in vals if not x]
            if all(eligible):
                strong.append(tuple(eligible))
    strong = R.physical_normalize(strong, work)
    with X.patched():
        R.complete_template = forced_complete
        FORCE['ports'] = ports
        while True:
            c2 = R.discover(strong, work, completion=True)
            if c2 is None:
                break
            strong = R.replay(strong, c2, work, completion=True).strong
        answer, _ = R.selector_route(strong, work, conflicts=True)
    work['split_kernels_solved'] += 1
    work['f92_assembled'] += 1
    return answer is False


def build():
    src = inspect.getsource(F66.pruned_groups_step)
    src = src.replace(F70.OLD, F70.NEW).replace(F83.OLD_SPLIT, F83.NEW_SPLIT)
    old = '        if not F16.strong_unsat(cnf, ports, work):\n'
    assert src.count(old) == 1
    src = src.replace(old, '        if not _f92_unsat(cnf, combo, port_type, ports, work):\n')
    src = src.replace('def pruned_groups_step(raw, work):',
                      'def assembled_groups_step(raw, work, *, _f70_search=None, _f73_probe=None, _f83_raw_limit=None, '
                      '_f92_unsat=None):', 1)
    ns = {}
    exec(compile(src, '<f92 assembled_groups_step>', 'exec'), F66.__dict__, ns)
    fn = ns['assembled_groups_step']
    fn.__kwdefaults__.update(_f70_search=F70.search, _f73_probe=probe_compat, _f83_raw_limit=F83.RAW_LIMIT,
                             _f92_unsat=assembled_unsat)
    return fn


ASSEMBLED_GROUPS_STEP = build()


def assembled_step(raw, work):
    STATE.clear()
    try:
        with F42.both_sides():
            return ASSEMBLED_GROUPS_STEP(raw, work)
    finally:
        STATE.clear()


route = F72.with_memo(F70.route_with(assembled_step, CAP))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f75_union as F75
    import experiments.claude_f76_ten_groups as F76
    import experiments.claude_f80_second_family as F80
    import random
    from experiments.claude_f18_many_groups import base
    from experiments.claude_f30_cover_counts import tables as cross_tables
    from experiments.claude_r4_coupled_guards import add_table
    from experiments.measure_cnf_one_type_repair import trial
    rows = []
    f80 = {r['name']: r for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    for x in F80.inputs():
        if not f80[x['name']]['truth']:
            t = trial(x['raw'], False, route, cutoff=True)
            rows.append(dict(set='family2', name=x['name'], status=t['status'], cpu=round(t['cpu_seconds'], 3),
                             kernels=t['work']['split_kernels_solved'], assembled=t['work']['f92_assembled']))
            print(json.dumps(rows[-1]), flush=True)
    truth10 = {r['name']: r['truth'] for r in json.loads((F76.OUT / 'run.json').read_text())['rows']}
    rng = random.Random(F76.SEED)
    raw0, ports = base(F76.G)
    for n in range(F76.N):
        tset = cross_tables(rng, F76.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        if not truth10[f'g9_{n}']:                    # F76's labels
            t = trial([tuple(c) for c in raw], False, route, cutoff=True)
            rows.append(dict(set='g10', name=f'g10_{n}', status=t['status'], cpu=round(t['cpu_seconds'], 3),
                             kernels=t['work']['split_kernels_solved'], assembled=t['work']['f92_assembled']))
            print(json.dumps(rows[-1]), flush=True)
    prev = {}
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[(r['panel'], r['name'])] = r
    eq = Counter()
    for x in F75.inputs():
        p = prev[(x['panel'], x['name'])]
        t = trial(x['raw'], p['truth'], route, cutoff=True)
        step = next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        new = t['answer'] is not None
        eq['lost'] += p['new'] and not new
        eq['gained'] += new and not p['new']
        eq['step_changed'] += p['new'] and new and p['new_step'] != step
        eq['inputs'] += 1
        eq['max_cpu_decided'] = max(eq['max_cpu_decided'], round(t['cpu_seconds'], 3) if new else 0)
    summary = {s: dict(inputs=sum(r['set'] == s for r in rows), decided=sum(r['set'] == s and r['status'] == 'decided' for r in rows),
                       max_cpu_decided=max((r['cpu'] for r in rows if r['set'] == s and r['status'] == 'decided'), default=None))
               for s in ('family2', 'g10')}
    summary['f75'] = dict(eq)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
