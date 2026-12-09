"""W17: phase portfolio.

W14: majority-polarity phases speed up structured SAT but lose renamed
random 3-SAT. Arms (one 10 CPU s trial() each):
  default    V89 (initial phase false)
  majority   W9's majority-polarity phases
  portfolio  default for 5 s (V93's run_slice), then majority for the rest
Inputs: W9's 76 inputs and W14's 116 frozen inputs.

Run from the repository root: python3 -m experiments.claude_w17_phase_portfolio
Written by Opus (Claude Opus 5.5) for todo.md task W17.
"""
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w9_phase_renaming as W9
import experiments.claude_w14_phase_heldout as W14

OUT = Path('experiments/results/w17-phase-portfolio')


def portfolio(raw, work):
    res = V93.run_slice(lambda: W9.phase_route('default')(raw, work), 5.0)
    if res is not None and res[0] is not None:
        return res
    return W9.phase_route('majority')(raw, work)


ARMS = (('default', W9.phase_route('default')), ('majority', W9.phase_route('majority')), ('portfolio', portfolio))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = [('w9', fam, f'{name}:{p}', p, raw, True) for fam, name, p, raw in W9.inputs()]
    man = json.loads(W14.MANIFEST.read_text())
    xs += [('w14', f, f'{n}:{p}', p, raw, t) for f, n, p, raw, t in W14.items(man['truths'])]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, fam, name, p, raw, t in xs:
            row = dict(source=src, family=fam, name=name, presentation=p, truth=t)
            for tag, r in ARMS:
                tr = V89.safe_trial([tuple(c) for c in raw], t, r)
                row[tag] = tr['answer'] is not None
                row[f'{tag}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in ('w9', 'w14'):
        for t in (True, False):
            for p in ('original', 'renamed'):
                g = [r for r in rows if r['source'] == src and r['truth'] == t and r['presentation'] == p]
                if g:
                    s[f'{src}|{"SAT" if t else "UNSAT"}|{p}'] = dict(n=len(g), **{a: sum(r[a] for r in g) for a, _ in ARMS},
                                                                     cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a, _ in ARMS})
    s['total'] = {a: sum(r[a] for r in rows) for a, _ in ARMS}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
