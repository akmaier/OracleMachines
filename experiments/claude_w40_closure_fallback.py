"""W40: closure pre-pass with full-pre-pass fallback in the blind eo_modq step.

W38: split exclusions give closure 0 groups while the full pre-pass decides;
W19 / W35: closure saves 11-35 % CPU with equal or better decisions. Arms
(W8b's frozen route with only the blind step's group computation changed;
equal candidate shares as in W8b; 10 CPU s, trial()):
  full      W8b (full RUP pre-pass)
  closure   W19's closure arm
  fallback  closure first; if no candidate's certificate passes, the full
            pre-pass and the candidates again, within the step's remaining slice
Inputs: W38's split-exclusion Count_q (q = 3, 5, UNSAT + SAT, renamed),
W8b's frozen V104 / V109 / fresh / held-out / control inputs (W19's set),
W35's 192 frozen inputs.

Run from the repository root: python3 -m experiments.claude_w40_closure_fallback
Written by Opus (Claude Opus 5.5) for todo.md task W40.
"""
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w19_modq_gate as W19
import experiments.claude_w38_closure_control as W38

OUT = Path('experiments/results/w40-closure-fallback')
FULL = V100.prepass_groups
BASE = W8b.modq_blind


def fallback_step(raw, work):
    V100.prepass_groups = W16.closure_groups
    try:
        a, m = BASE(raw, work)
    finally:
        V100.prepass_groups = FULL
    if a is not None:
        return a, m
    work['w40_fallback'] += 1
    return BASE(raw, work)


def route_for(name):
    if name in ('full', 'closure'):
        return W19.route_for('w8b' if name == 'full' else 'closure')

    def route(raw, work):
        W8b.modq_blind = fallback_step
        try:
            return W8b.route(raw, work)
        finally:
            W8b.modq_blind = BASE
    return route


ARMS = ('full', 'closure', 'fallback')


def inputs():
    import experiments.claude_w35_closure_heldout as W35
    rng = random.Random(2038)
    out = []
    for q, nu in ((3, 31), (5, 51)):
        for sat in (False, True):
            n = nu if not sat else nu - nu % q
            raw = [tuple(c) for c in W38.split_count(rng, n, q, sat)]
            out.append(('w38', f'split_q{q}_{n}', raw, sat))
            out.append(('w38', f'split_q{q}_{n}_r', V88.rename(raw, f'w38:{q}:{sat}'), sat))
    out += [(g, n, raw, t) for g, p, n, raw, t in W8b.items() if g in ('v104', 'v109', 'fresh', 'heldout', 'control')]
    out += [('w35_' + g, n, raw, t) for g, f, n, raw, t in W35.items()]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, n, raw, t in inputs():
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
