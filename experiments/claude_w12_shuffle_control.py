"""W12: negative control -- is V74's hole recovery independent of clause order?

For each V62 / V72 UNSAT weak-PHP original (n <= 32, to keep the run short),
run V81's capacity step alone (10 CPU s, trial()) on the original and on 10
random clause shuffles (seeds 0-9). Also record, per presentation, the
number of hole components V74's builder recognizes and their capacities
(W5's recorder), so a change in decided can be traced to recognition (a
different component set) or to proof cost (same components, more time).

Run from the repository root: python3 -m experiments.claude_w12_shuffle_control
Written by Opus (Claude Opus 5.5) for todo.md task W12.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w5_growing_family as W5

OUT = Path('experiments/results/w12-shuffle-control')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                holes = W5.holes_of(cnf)
                tr = V89.safe_trial(cnf, False, V81.route)
                row = dict(source=src, family=f, k=k, n=n, seed=seed, decided=tr['answer'] is not None,
                           status=tr['status'], cpu=round(tr['cpu_seconds'], 3), holes=len(holes),
                           hole_sizes=sorted(len(v) for v, _ in holes), capacities=sorted(c for _, c in holes))
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = {}
    for key in dict.fromkeys((r['source'], r['family'], r['k'], r['n']) for r in rows):
        g = [r for r in rows if (r['source'], r['family'], r['k'], r['n']) == key]
        o, sh = g[0], g[1:]
        s['|'.join(map(str, key))] = dict(
            original=o['decided'], original_cpu=o['cpu'], shuffles_decided=sum(r['decided'] for r in sh),
            cpu_min=min(r['cpu'] for r in sh), cpu_max=max(r['cpu'] for r in sh),
            distinct_hole_sets=len({(tuple(r['hole_sizes']), tuple(r['capacities'])) for r in g}),
            hole_set_differs_on_failure=sum(r['hole_sizes'] != o['hole_sizes'] or r['capacities'] != o['capacities']
                                            for r in sh if not r['decided']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
