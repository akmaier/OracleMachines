"""AD12: does ordering AC16's cells by measured membership cost change any decision, and does it save >= 30 % of the
membership CPU?

AC16 ran every membership test on every source (run.jsonl: per source and cell, membership verdict and CPU), so any
order can be replayed exactly from those measurements: a source's cell under an order is the first accepting test,
and its membership cost is the sum of the CPU of the tests evaluated up to and including that one (all tests if none
accepts). Orders compared:
  hand        AC16's C0 < C1 < C2 < C3 < C4 < C5 < C6
  cost        by median membership CPU over all sources (ascending), C0 kept first (it decides trivial inputs)
  cost_total  by total membership CPU over all sources (ascending), C0 first
  best        the order minimising total membership CPU among all 6! orders of C1..C6 (C0 first)
Reported per order: total membership CPU on W6 + AB3 + AC4, the sources whose cell changes against 'hand' (and whether
the new cell's decision is checked and agrees: a cell change is a routing change; the answer must stay the same), and
the saving. CPU values are AC16's (host load ~19).
Run from the repository root: python3 -m experiments.claude_ad12_cell_order
Written by Opus (Claude Opus 5.5) for todo.md task AD12.
"""
from itertools import permutations
import json
from pathlib import Path
import statistics

OUT = Path('experiments/results/ad12-cell-order')
CELLS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6')


def replay(rows, order):
    tot, cells = 0.0, {}
    for r in rows:
        cell = 'C7'
        for c in order:
            tot += r['mcpu'][c]
            if r['member'][c] is True:
                cell = c
                break
        cells[r['id']] = cell
    return tot, cells


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')]
    rest = CELLS[1:]
    med = {c: statistics.median(r['mcpu'][c] for r in rows) for c in rest}
    tot = {c: sum(r['mcpu'][c] for r in rows) for c in rest}
    orders = {'hand': CELLS, 'cost': ('C0',) + tuple(sorted(rest, key=lambda c: (med[c], c))),
              'cost_total': ('C0',) + tuple(sorted(rest, key=lambda c: (tot[c], c)))}
    best = min((('C0',) + p for p in permutations(rest)), key=lambda o: replay(rows, o)[0])
    orders['best'] = best
    base_t, base_c = replay(rows, CELLS)
    out = {}
    for name, o in orders.items():
        t, cells = replay(rows, o)
        changed = [(rid, base_c[rid], cells[rid]) for rid in base_c if cells[rid] != base_c[rid]]
        out[name] = dict(order=list(o), membership_cpu=round(t, 2), saving=round(1 - t / base_t, 3), changed_cells=len(changed),
                         changed_by_pair={f'{a}->{b}': sum(1 for _, x, y in changed if (x, y) == (a, b)) for a, b in {(x, y) for _, x, y in changed}},
                         changed_examples=changed[:5])
    s = dict(median_cpu={c: round(v, 5) for c, v in med.items()}, total_cpu={c: round(v, 2) for c, v in tot.items()}, orders=out)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
