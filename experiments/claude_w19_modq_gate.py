"""W19: cost gate for W8b's blind eo_modq.

W8b's blind step costs 86 / 300 controls > 5 s; W16 (partial, 73 most
expensive inputs): the RUP pre-pass's 'closure' variant (one propagation per
literal) costs 187 s against 710 s, never hits the 10 s cap, but finds fewer
groups. Arms (W8b's frozen route with only the blind step's group
computation changed; one 10 CPU s trial() each):
  w8b           as frozen
  gate30        the blind step runs only if plain exactly-one groups (V96)
                cover >= 30 % of the variables
  closure       V100.prepass_groups replaced by W16's closure variant
  gate_closure  full pre-pass when plain coverage >= 30 %, closure otherwise
Inputs: W8b's frozen V104, V109, fresh, held-out and V38-control inputs.
Reported: decided per set (no loss on V104 / V109 / fresh is the goal),
control CPU (total, > 5 s count, max), 0 wrong.

Run from the repository root: python3 -m experiments.claude_w19_modq_gate
Written by Opus (Claude Opus 5.5) for todo.md task W19.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16

OUT = Path('experiments/results/w19-modq-gate')
FULL = V100.prepass_groups


def coverage(cnf):
    vs = {abs(l) for c in cnf for l in c}
    gv = {abs(l) for g in V96.groups(cnf) for l in g}
    return len(gv) / max(1, len(vs))


def arm(name):
    base = W8b.modq_blind

    def step(raw, work):
        cnf = [tuple(c) for c in raw]
        if name == 'w8b':
            return base(raw, work)
        cov = coverage(cnf)
        if name == 'gate30':
            if cov < 0.3:
                work['w19_gated'] += 1
                return None, None
            return base(raw, work)
        use_closure = name == 'closure' or (name == 'gate_closure' and cov < 0.3)
        if use_closure:
            V100.prepass_groups = W16.closure_groups
        try:
            return base(raw, work)
        finally:
            V100.prepass_groups = FULL
    return step


def route_for(name):
    def route(raw, work):
        saved = W8b.modq_blind
        W8b.modq_blind = arm(name)
        try:
            return W8b.route(raw, work)
        finally:
            W8b.modq_blind = saved
    return route


ARMS = ('w8b', 'gate30', 'closure', 'gate_closure')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = [x for x in W8b.items() if x[0] in ('v104', 'v109', 'fresh', 'heldout', 'control')]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, p, n, raw, t in xs:
            cnf = [tuple(c) for c in raw]
            row = dict(group=g, panel=p, name=n, truth=t)
            for a in ARMS:
                tr = V89.safe_trial(cnf, t if t is not None else False, route_for(a))
                row[a] = tr['answer'] is not None
                row[f'{a}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in ('v104', 'v109', 'fresh', 'heldout', 'control'):
        x = [r for r in rows if r['group'] == g]
        s[g] = {a: dict(decided=sum(r[a] for r in x), cpu=round(sum(r[f'{a}_cpu'] for r in x), 1),
                        over5=sum(r[f'{a}_cpu'] > 5 for r in x), max=max(r[f'{a}_cpu'] for r in x)) for a in ARMS}
        s[g]['n'] = len(x)
        s[g]['sat_certified'] = sum(any(r[a] for a in ARMS) and r['truth'] is True for r in x)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
