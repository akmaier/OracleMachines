"""V113: scaling random 3-LIN over Z_q until CDCL fails.

V110's random 3-LIN systems (n <= 120) were within CDCL's reach. Here n grows
(q = 3: n = 200, 400, 1000; q = 5: n = 100, 200, 400) at m / n = 1.5, with
truth by exact elimination over Z_q (V110.solvable), one UNSAT instance and
one planted SAT instance per size (seed 113). Routes: V110's `linear_modq`
(checked in-run), V89 CDCL; 10 CPU s each.

Run from the repository root: python3 -m experiments.claude_v113_3lin_scaling
Written by Opus (Claude Opus 5.5) for todo.md task V113.
"""
import json
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v110_random_3lin as V110

OUT = Path('experiments/results/claude-v113-3lin-scaling')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(113)
    rows = []
    for q, ns in ((3, (200, 400, 1000)), (5, (100, 200, 400))):
        for n in ns:
            for planted in (False, True):
                raw, truth = V110.lin_instance(rng, n, round(1.5 * n), q, planted)
                row = dict(q=q, n=n, planted=planted, truth=truth, clauses=len(raw))
                for tag, r in (('linear', V110.route_for(q)), ('cdcl', V89.route)):
                    t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                    row[tag] = t['answer'] is not None
                    row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                rows.append(row)
                print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
