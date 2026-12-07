"""F40: why four y-end tables -- controlled sweep on one free group.

Base: F18's base with g = 2 (group 0 = R4 coupled, group 1 = A3 single-edge).
For every x in {a0, a1, N, P} (group 0's port) and y in {a0, a1, N, P}
(group 1's port), and k = 0..6, add k copies of the cross table
[x_0, y_1, y_1]; also k = 4 with four DIFFERENT x ports (a0, a1, N, P), to
separate the multiplicity of the y end from repetition of the same table.
Captured under F21's tie-break; recorded for group 1: number of captured
types, disagreement-graph edges, minimal covers; and for group 0 the same.

Run from the repository root: python3 -m experiments.claude_f40_threshold_sweep
Written by Opus (Claude Opus 5.5) for todo.md task F40.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f18_many_groups import base
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_r4_coupled_guards import add_table

OUT = Path('experiments/results/claude-f40-threshold-sweep')
NAMES = ['a0', 'a1', 'N', 'P']


def measure(tset):
    raw0, ports = base(2)
    raw = list(raw0)
    for x, y in tset:
        raw = add_table(raw, [ports[0][x], ports[1][y], ports[1][y]])
    with tie_break():
        groups, _ = capture_all(R.physical_normalize(raw, Counter()))
    out = {}
    for classes, anchor, _ in groups:
        st = group_structure(classes, anchor)
        vs = {abs(p) for ps in classes.values() for p in ps}
        gi = 0 if {abs(v) for v in ports[0].values()} & vs else 1
        edges = sum(len(v) for v in st['adj'].values()) // 2
        out[gi] = dict(types=len(st['orient']), edges=edges, covers=len(minimal_covers(st['adj'])))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for y in NAMES:
        for x in NAMES:
            for k in range(7):
                m = measure([(x, y)] * k)
                rows.append(dict(y=y, x=x, k=k, mixed=False, group0=m.get(0), group1=m.get(1)))
                print(json.dumps(rows[-1]), flush=True)
        m = measure([(x, y) for x in NAMES])
        rows.append(dict(y=y, x='mixed', k=4, mixed=True, group0=m.get(0), group1=m.get(1)))
        print(json.dumps(rows[-1]), flush=True)
    first = {}
    for r in rows:
        if not r['mixed'] and r['group1'] and r['group1']['covers'] > 2:
            key = f"{r['y']}|{r['x']}"
            first[key] = min(first.get(key, 99), r['k'])
    summary = dict(first_k_over_two_covers=first,
                   covers_at={f"{r['y']}|{r['x']}|k={r['k']}": r['group1']['covers'] if r['group1'] else None
                              for r in rows},
                   mixed_k4={r['y']: r['group1'] for r in rows if r['mixed']})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(dict(first_k_over_two_covers=first, mixed_k4=summary['mixed_k4']), indent=1))


if __name__ == '__main__':
    main()
