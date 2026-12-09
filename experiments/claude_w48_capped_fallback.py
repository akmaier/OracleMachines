"""W48: closure with a capped full-pre-pass fallback.

W40: closure + full fallback decides the most (controls 30 vs 22 / 23) but
control CPU returns to the full pre-pass level (622 s, 91 inputs > 5 s).
Arm 'capped': closure first; if no certificate passes, the full pre-pass
and the candidates again inside a 1 s slice (V93's run_slice). Compared
with W40's recorded full / closure / fallback arms on the same inputs.

Run from the repository root: python3 -m experiments.claude_w48_capped_fallback
Written by Opus (Claude Opus 5.5) for todo.md task W48.
"""
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w40_closure_fallback as W40

OUT = Path('experiments/results/w48-capped-fallback')
CAP = 1.0


def capped_step(raw, work):
    V100.prepass_groups = W16.closure_groups
    try:
        a, m = W40.BASE(raw, work)
    finally:
        V100.prepass_groups = W40.FULL
    if a is not None:
        return a, m
    work['w48_fallback'] += 1
    res = V93.run_slice(lambda: W40.BASE(raw, work), CAP)
    return res if res is not None else (None, None)


def route(raw, work):
    W8b.modq_blind = capped_step
    try:
        return W8b.route(raw, work)
    except V93.Slice:
        return None, None
    finally:
        W8b.modq_blind = W40.BASE


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = {(r['group'], r['name']): r for r in (json.loads(l) for l in open(W40.OUT / 'run.jsonl'))}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, n, raw, t in W40.inputs():
            cnf = [tuple(c) for c in raw]
            tr = V89.safe_trial(cnf, t if t is not None else False, route)
            row = dict(prev[(g, n)], capped=tr['answer'] is not None, capped_cpu=round(tr['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in dict.fromkeys(r['group'] for r in rows):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), **{a: dict(decided=sum(r[a] for r in x), cpu=round(sum(r[f'{a}_cpu'] for r in x), 1),
                                         over5=sum(r[f'{a}_cpu'] > 5 for r in x))
                                 for a in ('full', 'closure', 'fallback', 'capped')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
