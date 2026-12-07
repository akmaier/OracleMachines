"""F36: what decides 3 or 4 minimal covers in a hit group.

Hit group (F30): a group with a port that is the y end of at least four cross
tables. Cases: the 7 hit groups of F30's panel (F18's 180 + F25's 60 inputs)
and the 20 of F32's hit set; cover counts are read from F30's and F32's
committed outputs, the tables are regenerated (F30) or read (F32).
Recorded per hit group: the hit port's name, multiplicity, x ends and source
groups of its tables, other tables on the group. Rule tested: covers = 4 iff
the hit port is N or P, 3 iff it is a0 or a1 (port names of claude_f7_two_groups.endpoints).

Run from the repository root: python3 -m experiments.claude_f36_three_or_four
Written by Opus (Claude Opus 5.5) for todo.md task F36.
"""
from collections import Counter
import json
from pathlib import Path
import random

from experiments.claude_f30_cover_counts import tables

OUT = Path('experiments/results/claude-f36-three-or-four')


def cases():
    f30 = json.loads(Path('experiments/results/claude-f30-cover-counts/run.json').read_text())['rows']
    f32 = json.loads(Path('experiments/results/claude-f32-rule-predictor/run.json').read_text())['rows']
    tab = {}
    rng = random.Random(20261210)
    for g in (3, 4, 5):
        for n in range(60):
            tab[('F18', g, n)] = tables(rng, g)
    rng = random.Random(20261213)
    for n in range(60):
        tab[('F25', 6, n)] = tables(rng, 6)
    for r in f30:
        if r['covers'] > 2:
            yield f"{r['source']}_g{r['g']}_{r['n']}", r['group'], r['covers'], tab[(r['source'], r['g'], r['n'])]
    for r in f32:
        if r['kind'] == 'hit':
            gi = max(range(6), key=lambda i: r['covers'][i])
            yield 'F32_' + r['name'], gi, r['covers'][gi], [tuple(t) for t in r['tables']]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, table = [], Counter()
    for name, gi, covers, ts in cases():
        (j, y), k = Counter((j, y) for i, x, j, y in ts if j == gi).most_common(1)[0]
        assert k >= 4
        xs = sorted((i, x) for i, x, jj, yy in ts if (jj, yy) == (j, y))
        predicted = 4 if y in ('N', 'P') else 3
        rows.append(dict(name=name, group=gi, covers=covers, hit_port=y, multiplicity=k, x_ends=xs,
                         distinct_x=len({x for _, x in xs}), distinct_sources=len({i for i, _ in xs}),
                         predicted=predicted, ok=predicted == covers))
        table[(y, covers)] += 1
    summary = dict(cases=len(rows), rule_ok=sum(r['ok'] for r in rows),
                   by_port={f'{y}|covers={c}': v for (y, c), v in sorted(table.items())},
                   distinct_x_by_covers={c: sorted(Counter(r['distinct_x'] for r in rows if r['covers'] == c).items())
                                         for c in (3, 4)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, default=str))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == '__main__':
    main()
