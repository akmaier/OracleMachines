"""AE12: one shared index per source, computed once, lets AC16's membership tests skip whenever a NECESSARY condition
for acceptance fails. Does that lower W6's total membership CPU by >= 30 % with no cell change?

Shared index (one pass over the parsed clauses): number of unit clauses, number of binary clauses, number of
all-positive clauses, longest clause width, and whether the all-positive clauses are pairwise variable-disjoint.
Necessary conditions (from each test's definition; asserted on every AC16 source that the test accepted):
  C1 table guard (AB1)     >= 1 unit clause (the x_0 units)
  C2 adder guard (AB2)     >= 1 unit clause
  C3 ordering (X222)       >= 1 binary clause and longest width >= 2
  C4 blind adder (X154)    >= 1 unit clause (x_0) and >= 1 binary clause (carry links)
  C5 AC4 mixed rule        >= 1 unit clause (step 1 of the rule)
  C6 capacity (X60)        none: a first version required >= 2 all-positive clauses and was wrong -- X60 / W84 orient
                           the pigeon family's signs themselves (w6:00637 / 00638 are C6 members with 1 / 0 positive
                           clauses), so C6 is never skipped
A test whose condition fails is skipped (its AC16 CPU replaced by 0; the index cost is charged once per source).
Total membership CPU = sum over sources of (index cost + CPU of the tests evaluated in AC16's order until the first
acceptance). Cells: a skipped test cannot have accepted (asserted), so cells are unchanged by construction.
The index cost is measured here on every W6 / AB3 / AC4 source (AC16's sources regenerated / read).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae12_shared_index W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AE12.
"""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ae12-shared-index')
CELLS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6')


def index(cnf):
    units = bins = pos = 0
    width = 0
    seen, disjoint = set(), True
    for c in cnf:
        L = len(c)
        width = max(width, L)
        if L == 1:
            units += 1
        elif L == 2:
            bins += 1
        if c and all(l > 0 for l in c):
            pos += 1
            vs = set(c)
            if vs & seen:
                disjoint = False
            seen |= vs
    return dict(units=units, bins=bins, pos=pos, width=width, pos_disjoint=disjoint)


def need(cell, ix):
    return {'C0': True, 'C1': ix['units'] >= 1, 'C2': ix['units'] >= 1, 'C3': ix['bins'] >= 1 and ix['width'] >= 2,
            'C4': ix['units'] >= 1 and ix['bins'] >= 1, 'C5': ix['units'] >= 1, 'C6': True}[cell]


def main(w6):
    import experiments.claude_ac16_ordered_cells as AC16
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {r['id']: r for r in map(json.loads, open('experiments/results/ac16-ordered-cells/run.jsonl'))}
    its = {sid: (p, hx) for sid, p, hx, _ in AC16.items(w6)}
    base = new = 0.0
    idx_cpu = 0.0
    changed = violations = 0
    skipped = {c: 0 for c in CELLS}
    for sid, r in rows.items():
        p, hx = its[sid]
        raw = Path(p).read_bytes() if p else bytes.fromhex(hx)
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        t0 = time.process_time()
        ix = index(cnf)
        ic = time.process_time() - t0
        idx_cpu += ic
        cell_old = cell_new = 'C7'
        for c in CELLS:                                   # AC16 order, as recorded
            base += r['mcpu'][c]
            if r['member'][c] is True:
                cell_old = c
                break
        new += ic
        for c in CELLS:
            if not need(c, ix):
                skipped[c] += 1
                if r['member'][c] is True:
                    violations += 1
                continue
            new += r['mcpu'][c]
            if r['member'][c] is True:
                cell_new = c
                break
        changed += cell_old != cell_new
    s = dict(sources=len(rows), baseline_cpu=round(base, 2), shared_index_cpu=round(new, 2), index_cost=round(idx_cpu, 2),
             saving=round(1 - new / base, 3), changed_cells=changed, necessary_condition_violations=violations, skipped=skipped)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
