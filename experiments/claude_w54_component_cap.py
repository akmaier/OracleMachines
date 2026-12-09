"""W54: cap for per-component elimination (W53).

W53 decides all W51 decoys but costs controls +6 % CPU and 11 more inputs
> 5 s. Variants of W53's step (sequential budgeting within a component;
components with no candidate modulus are skipped as before):
  cap2s / cap4s   at most 2 / 4 components, smallest first
  cap2l           at most 2 components, largest first
Inside W8b's route (4 s step slice), 10 CPU s per arm. Compared with W53's
recorded equal / sequential / component arms on W53's 676 inputs.

Run from the repository root: python3 -m experiments.claude_w54_component_cap
Written by Opus (Claude Opus 5.5) for todo.md task W54.
"""
import json
from pathlib import Path
import signal

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w53_component_elimination as W53

OUT = Path('experiments/results/w54-component-cap')
VARIANTS = (('cap2s', 2, False), ('cap4s', 4, False), ('cap2l', 2, True))


def make_step(cap, largest_first):
    def step(raw, work):
        cnf = [tuple(c) for c in raw]
        gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                                [c for c in cnf if len(c) == 1]))
        comps = W53.components(gs)
        if largest_first:
            comps = comps[::-1]
        tried = 0
        for comp in comps:
            qs = W8b.modq_candidates([g for g in comp if len(g) >= 2])
            if not qs:
                continue
            tried += 1
            if tried > cap:
                break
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
                if V93.run_slice(attempt, left) is not None:
                    return False, None
        return None, None
    return step


def route_for(cap, largest_first):
    step = make_step(cap, largest_first)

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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = [json.loads(l) for l in open(W53.OUT / 'run.jsonl')]
    import experiments.claude_w35_closure_heldout as W35
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w51_sequential_control as W51
    import random
    rng = random.Random(2051)
    real = [tuple(c) for c in V109.instance(rng, 51, 5, 'sinz', 0, False)]
    top = max(abs(l) for c in real for l in c)
    xs = []
    for nd in (0, 150, 300, 600, 1200):
        raw = real + (W51.decoy(rng, nd, top) if nd else [])
        xs.append(raw)
        xs.append(V88.rename(raw, f'w53:{nd}'))
    xs += [raw for g, f, n, raw, t in W35.items() if g == 'fresh']
    xs += [raw for g, p, n, raw, t in W8b.items() if g in ('v104', 'v109', 'fresh', 'control')]
    assert len(xs) == len(prev)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for raw, p in zip(xs, prev):
            cnf = [tuple(c) for c in raw]
            row = dict(p)
            for tag, cap, lf in VARIANTS:
                tr = V89.safe_trial(cnf, p['truth'] if p['truth'] is not None else False, route_for(cap, lf))
                row[tag] = tr['answer'] is not None
                row[f'{tag}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    arms = ('equal', 'sequential', 'component') + tuple(t for t, _, _ in VARIANTS)
    s = {}
    for g in dict.fromkeys(r['group'] for r in rows):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), **{a: dict(decided=sum(r[a] for r in x), cpu=round(sum(r[f'{a}_cpu'] for r in x), 1),
                                         over5=sum(r[f'{a}_cpu'] > 5 for r in x)) for a in arms})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
