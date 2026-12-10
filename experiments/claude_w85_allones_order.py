"""W85: component order by all-ones consistency (sign-invariant, no element count).

W77: clause-count proxies for a component's element count are off by one
somewhere, and the closure pre-pass adds genuine exactly-one groups over
auxiliaries, so no generator-free "element count" exists. What can be
tested exactly is the cheapest certificate: the sum of all of a
component's group equations, sum_v deg(v) x_v = |G| (mod q). If every
degree is divisible by q and |G| is too, this combination is consistent
(the typical satisfiable exact cover: decoys); such components go LAST.
(If every degree is divisible by q and |G| is not, the all-ones
combination itself refutes; none occurred on the inputs inspected.)
Order: (all-ones consistent, size); cap 4 as cap4s.
Arms interleaved in one process: nodiv (W65), allones (this). W8b's route,
4 s blind step slice, 10 CPU s. Inputs: W59's 240 and W60's 40.

Run from the repository root: python3 -m experiments.claude_w85_allones_order
Written by Opus (Claude Opus 5.5) for todo.md task W85.
"""
from collections import Counter
import json
from pathlib import Path
import signal

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v101_count3 as V101
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w53_component_elimination as W53
import experiments.claude_w59_cap4s_heldout as W59
import experiments.claude_w60_cap4s_control as W60
import experiments.claude_w65_component_order as W65
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w85-allones-order')
ARMS = ('nodiv', 'allones')


def consistent(comp, q):
    G = [g for g in comp if len(g) >= 2]
    deg = Counter(abs(l) for g in G for l in g)
    return all(d % q == 0 for d in deg.values()) and len(G) % q == 0


def step(raw, work):
    cnf = [tuple(c) for c in raw]
    gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                            [c for c in cnf if len(c) == 1]))
    comps = []
    for comp in W53.components(gs):
        qs = W8b.modq_candidates([g for g in comp if len(g) >= 2])
        if qs:
            comps.append((comp, qs))
    comps.sort(key=lambda cq: (consistent(cq[0], cq[1][0]), len(cq[0])))
    for i, (comp, qs) in enumerate(comps[:4]):
        for q in qs:
            left = signal.getitimer(signal.ITIMER_PROF)[0] or 4.0
            if V93.run_slice(W65.attempt_for(cnf, comp, q), left) is not None:
                work[f'w85_rank{i + 1}'] += 1
                return False, None
    return None, None


def route(raw, work):
    saved = W8b.modq_blind
    W8b.modq_blind = step
    try:
        return W8b.route(raw, work)
    except V93.Slice:
        return None, None
    finally:
        W8b.modq_blind = saved


ROUTES = dict(nodiv=W65.route_for('nodiv'), allones=route)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(W59.MANIFEST.read_text())['inputs']
    xs = []
    for (f, q, m, sat, k, sz, pres, raw), mi in zip(W59.items(), man):
        cnf = [tuple(c) for c in raw]
        assert source_hash(R.physical_normalize(cnf, Counter())) == mi['sha256']
        xs.append(('w59', cnf, sat, dict(family=f, q=q, n=m, kind=k, presentation=pres)))
    for name, q, s, large, rank, ncand, pres, raw in W60.items():
        xs.append(('w60', [tuple(c) for c in raw], False, dict(name=name, q=q, kind='decoys', presentation=pres, real_rank=rank)))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, cnf, sat, meta in xs:
            row = dict(source=src, truth=sat, **meta)
            for a in ARMS:
                try:
                    t = V89.safe_trial(cnf, sat, ROUTES[a])
                except V93.Slice:
                    t = dict(answer=None, cpu_seconds=10.0, work=Counter())
                row[a] = t['answer'] is not None
                row[f'{a}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{a}_wrong'] = t['answer'] is not None and t['answer'] != sat
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in ('w59', 'w60'):
        for sat in (False, True):
            for k in ('plain', 'decoys'):
                for pres in ('original', 'renamed'):
                    g = [r for r in rows if r['source'] == src and r['truth'] == sat and r['kind'] == k and r['presentation'] == pres]
                    if g:
                        s[f'{src}|{"SAT" if sat else "UNSAT"}|{k}|{pres}'] = dict(
                            n=len(g), **{a: dict(decided=sum(r[a] for r in g), cpu=round(sum(r[f'{a}_cpu'] for r in g), 1))
                                         for a in ARMS})
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
