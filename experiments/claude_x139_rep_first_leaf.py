"""X139: one search per invariant class, with the representative stopped at its first leaf.

X135 / X139 measurement: X103's search (first-largest, early exit on known forms) already maps class members onto a
known form at their first leaf (33-61 refinements per member on X130's renamed k = 3, n = 48 holes), but each class
representative runs the full canonical search (1,235-3,171 refinements), about half of all ordering CPU. Within one
instance the classes need a consistent form, not a canonical one: equal leaf forms imply isomorphic holes.
order_holes_fast: for each hole, in source order, with signature (pigeons, local clauses):
  - if forms are stored for its signature, run X103's search with those forms as the known set (stop at the first
    leaf equal to one of them); if none is reached, the search completes and its canonical best form is stored
  - otherwise (a new signature) run X103's search with the leaf budget set to 1 and store that first-leaf form
Output: per hole an ordered (lits, local) pair; classes = holes grouped by form. Compared with X103 on the same holes:
the class partition (hole indices grouped by form) must be identical; ordering CPU and refinements per instance.
Inputs: X130's renamed holes, G1-G3 at k = 3, n = 24, 32, 40, 48 (seed 130130), and X133's residual inputs.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x139_rep_first_leaf X133PANEL
Written by Opus (Claude Opus 5.5) for todo.md task X139.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

import experiments.claude_x103_target_cells as X103

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x139-rep-first-leaf')


def order_holes_fast(holes, stats):
    forms = defaultdict(set)
    out = []
    for h in holes:
        sig = (len(h['lits']), len(h['local']))
        if forms[sig]:
            kn = set(forms[sig])
            o = X103.order_hole(h['lits'], h['local'], stats, kn)
            forms[sig] |= kn                                   # a completed search adds its canonical best form
        else:
            saved = X103.LEAVES
            X103.LEAVES = 1
            try:
                o = X103.order_hole(h['lits'], h['local'], stats, None)
            finally:
                X103.LEAVES = saved
            forms[sig].add(repr(V4.canon_signed(*o)))
        out.append(o)
    return out


def order_holes_x103(holes, stats):
    kn = set()
    return [X103.order_hole(h['lits'], h['local'], stats, kn) for h in holes]


def partition(out):
    g = defaultdict(list)
    for i, o in enumerate(out):
        g[repr(V4.canon_signed(*o))].append(i)
    return sorted(sorted(v) for v in g.values())


def holes_of_file(path):
    import experiments.claude_x60_shape_classes as X60
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    return X60.holes_of(cnf)[1]


def main(x133panel):
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x118_mixed_frontier as X118
    OUT.mkdir(parents=True, exist_ok=True)
    X103.RULE[0] = 'first_largest'
    items = []
    for g, fs in X118.FAMILIES.items():
        for n in (24, 32, 40, 48):
            cnf = X58.php(3, n, [fs[j % len(fs)] for j in range(n)])
            items.append((f'x130_{g}_n{n}', X60.holes_of([tuple(c) for c in X75.transform(cnf, 130130)])[1]))
    res = json.loads(Path('experiments/results/x133-v5-holdout/run.json').read_text())['summary']['residual']
    for sid in res:
        items.append((f'x133_{sid}', holes_of_file(Path(x133panel) / 'src' / f'{sid}.cnf')))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for j, (name, holes) in enumerate(items):
            r = dict(input=name, holes=len(holes), m=len(holes[0]['lits']) if holes else 0, local_max=max(len(h['local']) for h in holes) if holes else 0)
            outs = {}
            for arm, fn in ((('x103', order_holes_x103), ('x139', order_holes_fast)) if j % 2 == 0 else (('x139', order_holes_fast), ('x103', order_holes_x103))):
                st = Counter()
                t = time.process_time()
                outs[arm] = fn(holes, st)
                r[arm] = dict(cpu=round(time.process_time() - t, 3), refines=st['refines'], known_hits=st['known_hits'], budget_hits=st['budget_hit'])
            p1, p2 = partition(outs['x103']), partition(outs['x139'])
            r.update(classes=(len(p1), len(p2)), partition_identical=p1 == p2, speedup=round(r['x103']['cpu'] / r['x139']['cpu'], 2) if r['x139']['cpu'] else None)
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(r), flush=True)
    s = dict(inputs=len(rows), partition_identical=sum(r['partition_identical'] for r in rows),
             cpu=dict(x103=round(sum(r['x103']['cpu'] for r in rows), 2), x139=round(sum(r['x139']['cpu'] for r in rows), 2)),
             refines=dict(x103=sum(r['x103']['refines'] for r in rows), x139=sum(r['x139']['refines'] for r in rows)),
             n48={r['input']: (r['x103']['cpu'], r['x139']['cpu']) for r in rows if r['input'].endswith('n48')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
