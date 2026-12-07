"""F41: the template-flip threshold when the R4 coupled group is the y end.

F40: a group's anchor is its most frequent demand/complement pair; each cross
table [x, y, y] adds 2 members to y's class (1 + 2k), and the anchor flips to
y's pair once 1 + 2k exceeds the base pair's count (8 for the A3 group, k = 4).
Here the mirror: base(2), tables [x_1, y_0, y_0] (y on the R4 coupled group 0,
x on the A3 group 1). Prediction, computed from the k = 0 capture only: for
each y, the threshold is the smallest k with (base size of y's pair) + 2k
greater than the anchor pair's count. Then k = 0..8 measured: anchor on y's
class or not, types, edges, minimal covers.

Run from the repository root: python3 -m experiments.claude_f41_coupled_threshold
Written by Opus (Claude Opus 5.5) for todo.md task F41.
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

OUT = Path('experiments/results/claude-f41-coupled-threshold')
NAMES = ['a0', 'a1', 'N', 'P']


def coupled_group(k, x, y):
    raw0, ports = base(2)
    raw = list(raw0)
    for _ in range(k):
        raw = add_table(raw, [ports[1][x], ports[0][y], ports[0][y]])
    with tie_break():
        groups, _ = capture_all(R.physical_normalize(raw, Counter()))
    for classes, anchor, _ in groups:
        vs = {abs(p) for ps in classes.values() for p in ps}
        if {abs(v) for v in ports[0].values()} & vs:
            return classes, tuple(anchor), ports[0][y]
    return None


def pair_sizes(classes, port):
    """Members of the demand/complement pair containing `port`, and of the anchor pair (by support, as preferred_template)."""
    def pair(t):
        pos, neg = t
        return pos | neg, min(pos, neg)
    score = Counter()
    for t, m in classes.items():
        score[pair(t)] += len(m)
    yt = next(t for t, m in classes.items() if port in m)
    return score, pair(yt)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    predicted, rows = {}, []
    for y in NAMES:
        classes, anchor, port = coupled_group(0, 'a0', y)
        score, ypair = pair_sizes(classes, port)
        best = max(score.values())
        k = 0
        while score[ypair] + 2 * k <= best:
            k += 1
        predicted[y] = dict(y_pair_size=score[ypair], anchor_pair_size=best, threshold=k)
    for y in NAMES:
        for x in NAMES:
            for k in range(9):
                classes, anchor, port = coupled_group(k, x, y)
                st = group_structure(classes, anchor)
                yt = next(t for t, m in classes.items() if port in m)
                rows.append(dict(y=y, x=x, k=k, anchor_on_y=yt == anchor or (yt[1], yt[0]) == anchor,
                                 types=len(st['orient']), edges=sum(len(v) for v in st['adj'].values()) // 2,
                                 covers=len(minimal_covers(st['adj']))))
                print(json.dumps(rows[-1]), flush=True)
    measured = {}
    for r in rows:
        if r['anchor_on_y']:
            key = f"{r['y']}|{r['x']}"
            measured[key] = min(measured.get(key, 99), r['k'])
    summary = dict(predicted=predicted, measured_first_flip=measured,
                   prediction_ok=all(measured.get(f'{y}|{x}') == predicted[y]['threshold'] for y in NAMES for x in NAMES),
                   covers_after_flip={y: sorted({r['covers'] for r in rows if r['y'] == y and r['anchor_on_y']})
                                      for y in NAMES},
                   covers_before_flip={y: sorted({r['covers'] for r in rows if r['y'] == y and not r['anchor_on_y']})
                                       for y in NAMES})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
