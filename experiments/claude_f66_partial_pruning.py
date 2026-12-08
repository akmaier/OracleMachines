"""F66: prune joint covers refuted by a one- or two-group partial choice.

F63: 56-62 % of the split's strong kernels contain the empty clause. In
replay's strong lane an active table contributes the clause of its enabled
ports minus the excluded ones; it is EMPTY when every enabled port is
excluded. Exclusions are decided per discovery component from that
component's forced ports only (F52's precondition, checked on 2,199 covers),
so whether a table is emptied depends only on the cover choices of the
groups its ports belong to (one, or two for a cross table).
pruned_groups_step is F16's group step (copied verbatim) with one change in
the split: before enumerating the joint covers it runs one probe per cover
index k (every group takes its cover min(k, n_g - 1)) through discover +
replay -- the same calls strong_unsat makes, so every (group, cover) pair's
per-group checks pass on some probe -- and records each group's excluded
ports per cover from the probe's certificate. A joint cover is pruned when
some active table, all of whose ports lie in groups, has every port
excluded under the cover's choices; only the others get strong_unsat. A
probe that declines (discover returns None) disables pruning for that input.
Checks:
  * soundness spot check: on F63's 23 inputs, every pruned cover's kernel is
    rebuilt and must contain the empty clause, and strong_unsat must be True;
  * equivalence: verdicts of the pruned and unpruned group step agree on
    F63's inputs, F62's g = 9 refutations and every split input of F59;
  * CPU: group step with F58.hoisted() active, pruned vs unpruned.

Run from the repository root: python3 -m experiments.claude_f66_partial_pruning
Written by Opus (Claude Opus 5.5) for todo.md task F66.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_f16_union as F16
import experiments.claude_f17_split_certificates as C17
import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f15_pairwise_clash import clash_certificate
from experiments.claude_f7_two_groups import capture_all, group_structure, kept_ok

OUT = Path('experiments/results/claude-f66-partial-pruning')
TRACE = {'on': False, 'pruned': []}


def probe_exclusions(cnf, sts, covers, port_type, work):
    """Per (group, cover index): the group's excluded ports, from one probe per cover index."""
    excl = {}
    for k in range(max(len(c) for c in covers)):
        choice = [min(k, len(c) - 1) for c in covers]
        FORCE['ports'] = {p for gi, ci in enumerate(choice) for t in covers[gi][ci] for p in sts[gi]['classes'][t]}
        with X.patched():
            R.complete_template = forced_complete
            cert = R.discover(cnf, work, completion=True)
            if cert is None:
                return None
            R.replay(cnf, cert, work, completion=True)
        ex = set(cert['excluded_ports'])
        for gi, ci in enumerate(choice):
            excl[(gi, ci)] = frozenset(p for p in ex if port_type.get(p, (None,))[0] == gi)
        work['split_probes'] += 1
    return excl


def pruned_groups_step(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    groups, cert = capture_all(cnf)
    if cert is None or not groups:
        return None, None
    sts = [group_structure(c, a) for c, a, _ in groups]
    if any(s is None for s in sts):
        return None, None
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    intra, cross = {gi: [] for gi in range(len(sts))}, []
    for t in tables:
        gs = {port_type[p][0] for p in t if p in port_type}
        if any(p not in port_type for p in t):
            continue
        (intra[next(iter(gs))] if len(gs) == 1 else cross).append(t)
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    states = [[(o, X_) for o in '+-' for X_ in covers[gi]
               if all(kept_ok(st, port_type, gi, o, X_, t) for t in intra[gi])] for gi, st in enumerate(sts)]
    for combo in product(*states):
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
            FORCE['ports'] = {p for gi, (o, X_) in enumerate(combo) for t in X_ for p in sts[gi]['classes'][t]}
            work['step_detail_joint_state'] += 1
            with X.patched():
                R.complete_template = forced_complete
                return R.layer_route(raw, work, completion=True)
    if not all(clash_certificate(c, a)[0] for c, a, _ in groups):
        work['split_no_clash'] += 1
        return None, None
    joint = list(product(*[range(len(c)) for c in covers]))
    if len(joint) > F16.SPLIT_CAP:
        work['split_over_cap'] += 1
        return None, None
    # --- F66: partial-choice pruning ---
    excl = probe_exclusions(cnf, sts, covers, port_type, work)
    usable = [sorted(t) for t in tables if all(p in port_type for p in t)] if excl is not None else []
    for combo in joint:
        hit = next((i for i, t in enumerate(usable)
                    if all(p in excl[(port_type[p][0], combo[port_type[p][0]])] for p in t)), None)
        ports = {p for gi, ci in enumerate(combo) for t in covers[gi][ci] for p in sts[gi]['classes'][t]}
        if hit is not None:
            work['split_pruned'] += 1
            if TRACE['on']:
                TRACE['pruned'].append((frozenset(ports), usable[hit]))
            continue
        if not F16.strong_unsat(cnf, ports, work):
            return None, None
    work['split_refuted'] += 1
    return False, None


def pruned_step(raw, work):
    with F42.both_sides():
        return pruned_groups_step(raw, work)


def pruned_route(raw, work):
    """F42.variant_route with the pruned group step."""
    saved = F22.ORIGINAL_GROUPS_STEP
    F22.ORIGINAL_GROUPS_STEP = pruned_step
    try:
        return F23.new_route(raw, work)
    finally:
        F22.ORIGINAL_GROUPS_STEP = saved


def capped(step, cap):
    def run(raw, work):
        saved = F16.SPLIT_CAP
        F16.SPLIT_CAP = cap
        try:
            with F58.hoisted():
                return step(raw, work)
        finally:
            F16.SPLIT_CAP = saved
    return run


def timed(step, raw):
    t0 = process_time()
    w = Counter()
    a, _ = step(raw, w)
    return a, round(process_time() - t0, 3), w


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f46_seven_groups as F46
    import experiments.claude_f50_seven_in_dispatcher as F50
    import experiments.claude_f55_eight_in_dispatcher as F55
    import experiments.claude_f59_union as F59
    from experiments.claude_f62_nine_groups import G as G9, SEED as SEED9, N as N9, OUT as OUT9
    import random
    from experiments.claude_f18_many_groups import base
    from experiments.claude_f30_cover_counts import tables as cross_tables
    from experiments.claude_r4_coupled_guards import add_table
    cases = []
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    cases += [('g7', x, 128) for x in F50.seven_group_inputs() if x['name'] in n7]
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    cases += [('g8', x, 256) for x in F55.eight_group_inputs() if x['name'] in n8]
    n9 = {r['name'] for r in json.loads((OUT9 / 'run.json').read_text())['rows'] if not r['truth']}
    rng = random.Random(SEED9)
    raw0, ports = base(G9)
    for n in range(N9):
        tset = cross_tables(rng, G9)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        if f'g9_{n}' in n9:
            cases.append(('g9', dict(name=f'g9_{n}', raw=[tuple(c) for c in raw]), 512))
    rows = []
    for g, x, cap in cases:
        base_step, new_step = capped(F42.groups_step, cap), capped(pruned_step, cap)
        a0, c0, w0 = timed(base_step, x['raw'])
        a1, c1, w1 = timed(new_step, x['raw'])
        row = dict(set=g, name=x['name'], verdicts=[a0, a1], cpu_unpruned=c0, cpu_pruned=c1,
                   kernels_unpruned=w0['split_kernels_solved'], kernels_pruned=w1['split_kernels_solved'],
                   pruned=w1['split_pruned'], probes=w1['split_probes'])
        if g in ('g7', 'g8'):                       # soundness spot check on F63's inputs
            TRACE.update(on=True, pruned=[])
            capped(pruned_step, cap)(x['raw'], Counter())
            TRACE['on'] = False
            cnf = R.physical_normalize(x['raw'], Counter())
            with F42.both_sides():
                ok = 0
                for ports, _ in TRACE['pruned']:
                    k = C17.strong_kernel(cnf, ports)
                    ok += bool(k is not None and any(len(c) == 0 for c in k) and F16.strong_unsat(cnf, set(ports), Counter()))
            row['pruned_checked'], row['pruned_confirmed'] = len(TRACE['pruned']), ok
        rows.append(row)
        print(json.dumps(row), flush=True)
    # Equivalence on every split input of the tenth union (F59).
    split = {(r['panel'], r['name']) for line in (F59.OUT / 'run.jsonl').read_text().splitlines()
             if line.startswith('{"panel"') for r in [json.loads(line)] if r['new_step'] == 'f16_split'}
    eq = Counter()
    for x in F59.inputs():
        if (x['panel'], x['name']) in split:
            a, _, w = timed(capped(pruned_step, 256), x['raw'])
            eq['refuted' if a is False else 'other'] += 1
            eq['pruned'] += w['split_pruned']
            eq['kernels'] += w['split_kernels_solved']
    summary = {}
    for g in ('g7', 'g8', 'g9'):
        rs = [r for r in rows if r['set'] == g]
        a, b = sum(r['cpu_unpruned'] for r in rs), sum(r['cpu_pruned'] for r in rs)
        summary[g] = dict(inputs=len(rs), verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rs),
                          refuted_pruned=sum(r['verdicts'][1] is False for r in rs),
                          kernels_unpruned=sum(r['kernels_unpruned'] for r in rs),
                          kernels_pruned=sum(r['kernels_pruned'] for r in rs),
                          pruned=sum(r['pruned'] for r in rs), cpu_unpruned=round(a, 2), cpu_pruned=round(b, 2),
                          speedup=round(a / b, 3), max_cpu_pruned=max(r['cpu_pruned'] for r in rs),
                          pruned_checked=sum(r.get('pruned_checked', 0) for r in rs),
                          pruned_confirmed=sum(r.get('pruned_confirmed', 0) for r in rs))
    summary['f59_split_inputs'] = dict(eq)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
