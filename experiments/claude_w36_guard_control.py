"""W36: negative control for W26's refinement guard.

W26 refines (W13) only when first-occurrence keys outnumber cheap profiles.
Construction where that fires but refinement cannot help: weak PHP UNSAT in
which hole j's at-most-k encoder is Sinz over the pigeons in order for even
j and in REVERSED order for odd j. Both are correct at-most-k encoders with
identical clause-length profiles, and the components are isomorphic only by
permuting hole variables -- which V74's classes (hole variables fixed by
position) do not allow. So keys > profiles (the guard refines), and W13's
refinement still yields two classes: pure cost. Controls: all-forward Sinz
(the guard should not refine). k = 2, 3; n = 8, 16, 32; original order and
one shuffle (seed 36).
Arms (V81's capacity step alone, 10 CPU s): v81, w13 (always refine), w26
(guarded). Reported: guard decision, classes (proved holes) per arm, decided,
CPU.

Run from the repository root: python3 -m experiments.claude_w36_guard_control
Written by Opus (Claude Opus 5.5) for todo.md task W36.
"""
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w26_refine_guard as W26

OUT = Path('experiments/results/w36-guard-control')


def wphp_mixed(k, n, reverse_odd):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        if reverse_odd and j % 2:
            vs = vs[::-1]
        raw += V62.enc_sinz(vs, k, fresh)
    return raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for construction, rev in (('forward', False), ('alternating', True)):
        for k in (2, 3):
            for n in (8, 16, 32):
                base = [tuple(c) for c in wphp_mixed(k, n, rev)]
                sh = list(base)
                random.Random(36).shuffle(sh)
                for p, cnf in (('original', base), ('shuffled', sh)):
                    row = dict(construction=construction, k=k, n=n, presentation=p, guard_refines=W26.needs_refinement(cnf))
                    for tag, r in (('v81', V81.route), ('w13', W26.refined), ('w26', W26.guarded)):
                        t = V89.safe_trial(cnf, False, r)
                        row[tag] = t['answer'] is not None
                        row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                        row[f'{tag}_holes'] = t['work'].get('v74_holes')
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    s = {}
    for c in ('forward', 'alternating'):
        for p in ('original', 'shuffled'):
            g = [r for r in rows if r['construction'] == c and r['presentation'] == p]
            s[f'{c}|{p}'] = dict(n=len(g), guard_refines=sum(r['guard_refines'] for r in g),
                                 **{a: sum(r[a] for r in g) for a in ('v81', 'w13', 'w26')},
                                 cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in ('v81', 'w13', 'w26')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
