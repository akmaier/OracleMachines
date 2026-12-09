"""W53: per-component elimination in the blind eo_modq step.

W51: a satisfiable decoy Count_3 (n' = 600) next to a real Count_5 makes 3
the top occurrence count and slows every candidate's elimination (all groups
are included), so both budgeting policies decline. Here: split the groups
(closure pre-pass + plain + units) into variable-connected components; for
each component (smallest first) run the candidate moduli of that component
under sequential budgeting; the first passing certificate decides. Sound:
a certificate over a subset of groups is checked like any other (V109.check
/ V101.check). Compared with W39's sequential and equal steps on W51's
construction and on W39's sets (W35 fresh, W8b V104 / V109 / fresh /
controls), all inside W8b's route (4 s step slice).

Run from the repository root: python3 -m experiments.claude_w53_component_elimination
Written by Opus (Claude Opus 5.5) for todo.md task W53.
"""
from collections import defaultdict
import json
from pathlib import Path
import random
import signal

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w39_candidate_budget as W39
import experiments.claude_w51_sequential_control as W51

OUT = Path('experiments/results/w53-component-elimination')


def components(gs):
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for g in gs:
        vs = [abs(l) for l in g]
        for v in vs[1:]:
            parent[root(v)] = root(vs[0])
    comp = defaultdict(list)
    for g in gs:
        comp[root(abs(g[0]))].append(g)
    return sorted(comp.values(), key=len)


def step(raw, work):
    cnf = [tuple(c) for c in raw]
    gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                            [c for c in cnf if len(c) == 1]))
    comps = components(gs)
    work['w53_components'] += len(comps)
    for comp in comps:
        qs = W8b.modq_candidates([g for g in comp if len(g) >= 2])
        for q in qs:
            def attempt(q=q, comp=comp):
                if V104.is_prime(q):
                    saved = V101.Q
                    V101.Q = q
                    try:
                        combo = V101.solve([V101.group_equation(g) for g in comp])
                    finally:
                        V101.Q = saved
                    if combo is None:
                        return None
                    cert = dict(q=q, rup_exclusions=True, groups=[[list(comp[j]), c] for j, c in sorted(combo.items())])
                    return cert if V109.check(cnf, cert) else None
                cert = V104.find_q(cnf, q)
                return cert if cert is not None and V101.check(cnf, cert) else None
            left = signal.getitimer(signal.ITIMER_PROF)[0] or 4.0
            cert = V93.run_slice(attempt, left)
            if cert is not None:
                work[f'w53_q{q}'] += 1
                return False, None
    return None, None


def route_for(name):
    if name != 'component':
        return W39.route_for(name)

    def route(raw, work):
        saved = W8b.modq_blind
        W8b.modq_blind = step
        try:
            return W8b.route(raw, work)
        except V93.Slice:
            return None, None
        finally:
            W8b.modq_blind = saved
    return route


ARMS = ('equal', 'sequential', 'component')


def main():
    import experiments.claude_w35_closure_heldout as W35
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2051)
    real = [tuple(c) for c in V109.instance(rng, 51, 5, 'sinz', 0, False)]
    top = max(abs(l) for c in real for l in c)
    xs = []
    for nd in (0, 150, 300, 600, 1200):
        raw = real + (W51.decoy(rng, nd, top) if nd else [])
        xs.append(('w51', f'decoy_{nd}', raw, False))
        xs.append(('w51', f'decoy_{nd}_r', V88.rename(raw, f'w53:{nd}'), False))
    xs += [('w35_fresh', n, raw, t) for g, f, n, raw, t in W35.items() if g == 'fresh']
    xs += [(g, n, raw, t) for g, p, n, raw, t in W8b.items() if g in ('v104', 'v109', 'fresh', 'control')]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, n, raw, t in xs:
            cnf = [tuple(c) for c in raw]
            row = dict(group=g, name=n, truth=t)
            for a in ARMS:
                tr = V89.safe_trial(cnf, t if t is not None else False, route_for(a))
                row[a] = tr['answer'] is not None
                row[f'{a}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in dict.fromkeys(r['group'] for r in rows):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), **{a: dict(decided=sum(r[a] for r in x), cpu=round(sum(r[f'{a}_cpu'] for r in x), 1),
                                         over5=sum(r[f'{a}_cpu'] > 5 for r in x)) for a in ARMS},
                    sat_certified=sum(any(r[a] for a in ARMS) and r['truth'] is True for r in x))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
