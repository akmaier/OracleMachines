"""F44: where F42's both-sides template rule changes a group's anchor.

Panel: F18's 180 and F25's 60 inputs (1,080 groups; generator as F30). For
every input, all groups are captured twice: under F21's tie-break (the
production rule) and under F42's both-sides rule. Groups are matched by
generator index (port membership). Recorded per group: whether the observed
classes are identical, whether the anchor differs, minimal covers under both,
and F30's hit flag (a port that is the y end of >= 4 tables).
Expected: the anchor changes on exactly F30's 7 hit groups.

Run from the repository root: python3 -m experiments.claude_f44_anchor_changes
Written by Opus (Claude Opus 5.5) for todo.md task F44.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f18_many_groups import base
from experiments.claude_f21_template_ties import tie_break
from experiments.claude_f30_cover_counts import panel
from experiments.claude_f42_pinned_anchor import both_sides
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_r4_coupled_guards import add_table

OUT = Path('experiments/results/claude-f44-anchor-changes')


def by_group(groups, ports, g):
    out = {}
    for classes, anchor, _ in groups:
        vs = {abs(p) for ps in classes.values() for p in ps}
        gi = next(i for i in range(g) if {abs(v) for v in ports[i].values()} & vs)
        out[gi] = (classes, tuple(anchor), len(minimal_covers(group_structure(classes, anchor)['adj'])))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, s = [], Counter()
    for source, g, n, tset in panel():
        raw0, ports = base(g)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        cnf = R.physical_normalize(raw, Counter())
        with tie_break():
            a = by_group(capture_all(cnf)[0], ports, g)
        with both_sides():
            b = by_group(capture_all(cnf)[0], ports, g)
        hit = {j for j, k in Counter((j, y) for i, x, j, y in tset).items() if k >= 4}
        hit_groups = {j for j, _ in hit}
        for gi in range(g):
            same_classes = a[gi][0] == b[gi][0]
            changed = a[gi][1] != b[gi][1]
            row = dict(source=source, g=g, n=n, group=gi, hit=gi in hit_groups, same_classes=same_classes,
                       anchor_changed=changed, covers_tie_break=a[gi][2], covers_both_sides=b[gi][2])
            rows.append(row)
            s[f"hit={row['hit']}|anchor_changed={changed}"] += 1
            s[f"covers_both_sides={b[gi][2]}"] += 1
            s['same_classes'] += same_classes
    summary = dict(groups=len(rows), counts=dict(sorted(s.items())))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
