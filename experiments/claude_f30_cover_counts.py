"""F30: when does a repaired group have more than two minimal covers?

Panel: F18's 180 inputs (g = 3, 4, 5; seed 20261210) and F25's 60 (g = 6;
seed 20261213), same generator and order: 1,080 groups. For every input the
groups are captured under F21's tie-break (as F23 does); for every group the
disagreement graph (group_structure adj) and its inclusion-minimal vertex
covers are computed. Each captured group is mapped to its generator group by
port membership. Recorded per group: generator kind (group 0 = R4 coupled,
others A3 single-edge), graph shape (vertices, edges, degree sequence),
minimal-cover count, and the cross-table multiplicities on the group: the
largest number of tables that use one port as the y (second, doubled) end,
and as the x end.
Rule tested: more than two minimal covers <=> some y port of the group is
the y end of at least four cross tables.

Run from the repository root: python3 -m experiments.claude_f30_cover_counts
Written by Opus (Claude Opus 5.5) for todo.md task F30.
"""
from collections import Counter
import json
from pathlib import Path
import random

import networkx as nx

import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f18_many_groups import base
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_r4_coupled_guards import add_table

OUT = Path('experiments/results/claude-f30-cover-counts')
NAMES = ['a0', 'a1', 'N', 'P']
Y_THRESHOLD = 4


def tables(rng, g):
    k = rng.randint(g - 1, 2 * g)
    out = []
    for _ in range(k):
        i, j = sorted(rng.sample(range(g), 2))
        out.append((i, rng.choice(NAMES), j, rng.choice(NAMES)))
    return out


def panel():
    rng = random.Random(20261210)
    for g in (3, 4, 5):
        for n in range(60):
            yield 'F18', g, n, tables(rng, g)
    rng = random.Random(20261213)
    for n in range(60):
        yield 'F25', 6, n, tables(rng, 6)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, shapes, confusion = [], Counter(), Counter()
    for source, g, n, tset in panel():
        raw0, ports = base(g)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        with tie_break():
            groups, _ = capture_all(R.physical_normalize(raw, Counter()))
        assert len(groups) == g, (source, g, n)
        for classes, anchor, _ in groups:
            st = group_structure(classes, anchor)
            vs = {abs(p) for ps in classes.values() for p in ps}
            gi = next(i for i in range(g) if {abs(v) for v in ports[i].values()} & vs)
            G = nx.Graph()
            G.add_nodes_from(st['orient'])
            G.add_edges_from((u, v) for u in st['adj'] for v in st['adj'][u])
            covers = len(minimal_covers(st['adj']))
            ymax = max(Counter(y for i, x, j, y in tset if j == gi).values(), default=0)
            xmax = max(Counter(x for i, x, j, y in tset if i == gi).values(), default=0)
            kind = 'coupled' if gi == 0 else 'free'
            shape = (G.number_of_nodes(), G.number_of_edges(), sorted((d for _, d in G.degree()), reverse=True)[:4])
            shapes[(kind, json.dumps(shape), covers)] += 1
            predicted = ymax >= Y_THRESHOLD
            confusion[f'predicted_{predicted}|measured_{covers > 2}'] += 1
            rows.append(dict(source=source, g=g, n=n, group=gi, kind=kind, covers=covers, vertices=shape[0],
                             edges=shape[1], top_degrees=shape[2], y_max=ymax, x_max=xmax))
    by_mult = Counter((r['y_max'], r['covers']) for r in rows)
    summary = dict(groups=len(rows), confusion=dict(sorted(confusion.items())),
                   covers_by_y_max={f'y_max={k[0]}|covers={k[1]}': v for k, v in sorted(by_mult.items())},
                   shapes=[dict(kind=k[0], shape=json.loads(k[1]), covers=k[2], groups=v)
                           for k, v in sorted(shapes.items(), key=str)])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
