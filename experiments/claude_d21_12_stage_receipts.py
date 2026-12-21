"""D21-12: S19-02's stage correction (D20-09, December 21 review) cross-checked receipt by receipt.
Receipts: experiments/results/s19-02-quiet/runs.jsonl (38 calls: 33 certified, 5 timeouts), each also matched with the
D20-01 inventory row (run S19-02, id, arm): same result and worker CPU.
Triple = (solve_cpu, emission_cpu, inprocess_verify_cpu). classify(): 'complete' if all three are numbers, 'absent' if all
three are null, 'partial' otherwise (must not occur; tested on mutated copies). A recorded 0.0 is a true zero, never
confused with null.
Per complete row: pre-route = worker - sum(triple), with its rounding bound (four values rounded to 0.001 -> +-0.002);
whether pre-route is the largest component (counting the bound); total_cpu - (worker + checker) residual. Absent rows: no
interval is computed. D20-09's per-ID ranges are recomputed from the receipts and compared.
Run from the repository root: python3 -m experiments.claude_d21_12_stage_receipts
Written by Opus (Claude Opus 5.5) for todo.md task D21-12.
"""
from collections import Counter
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'd21-12-stage-receipts'
STAGES = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')
BOUND = 0.002


def classify(r):
    v = [r.get(k) for k in STAGES]
    if all(isinstance(x, (int, float)) for x in v):
        return 'complete'
    if all(x is None for x in v):
        return 'absent'
    return 'partial'


def main():
    rows = [json.loads(l) for l in (R / 's19-02-quiet/runs.jsonl').read_text().splitlines() if l.strip()]
    inv = {(r['id'], r['arm']): r for r in json.loads((R / 'd20-01-inventory/inventory.json').read_text())['rows'] if r['run'] == 'S19-02'}
    out_rows, cnt, receipt_ok = [], Counter(), True
    for r in rows:
        b = inv.get((r['id'], r['arm']))
        same = b is not None and b['recorded_result'] == r['result'] and b['worker_cpu'] == r['worker_cpu']
        receipt_ok &= same
        c = classify(r)
        cnt[(r['result'], c)] += 1
        o = dict(id=r['id'], arm=r['arm'], result=r['result'], route=r['route'], worker=r['worker_cpu'], triple=c,
                 inventory_match=same, true_zeros=[k for k in STAGES if r.get(k) == 0])
        if c == 'complete':
            parts = [r[k] for k in STAGES]
            pre = round(r['worker_cpu'] - sum(parts), 3)
            o.update(solve=parts[0], emission=parts[1], verify=parts[2], pre_route=pre, pre_route_bound=[round(pre - BOUND, 3), round(pre + BOUND, 3)],
                     pre_largest=pre > max(parts),
                     pre_largest_robust=(pre - BOUND > max(parts)) if pre > max(parts) else (pre + BOUND < max(parts)))
        if r['result'] == 'certified':
            o.update(checker=r.get('checker_cpu'), total=r.get('total_cpu'), fits=r.get('fits_10s'),
                     total_residual=round(r['total_cpu'] - (r['worker_cpu'] + r['checker_cpu']), 6) if r.get('total_cpu') is not None else None)
        out_rows.append(o)
    comp = [o for o in out_rows if o['triple'] == 'complete']
    ranges = {}
    for o in comp:
        g = ranges.setdefault(o['id'], dict(arms=[], route=o['route']))
        g['arms'].append(o['arm'])
        for k in ('worker', 'pre_route', 'solve', 'emission', 'verify', 'checker', 'total'):
            g.setdefault(k, []).append(o[k])
    ranges = {i: {k: ([min(v), max(v)] if isinstance(v, list) and k not in ('arms',) else v) for k, v in g.items()} for i, g in ranges.items()}
    d2009 = {   # D20-09's table, as published (ranges)
        '02298': dict(worker=[9.852, 9.852], pre_route=[3.782, 3.782], solve=[2.393, 2.393], emission=[2.399, 2.399], verify=[1.278, 1.278], checker=[1.296, 1.296]),
        '02774': dict(worker=[6.069, 6.093], pre_route=[0.940, 0.950], solve=[2.318, 2.324], emission=[2.075, 2.096], verify=[0.725, 0.738], checker=[0.624, 0.629]),
        '02776': dict(worker=[5.891, 6.136], pre_route=[0.921, 0.974], solve=[2.275, 2.363], emission=[2.017, 2.123], verify=[0.672, 0.710], checker=[0.574, 0.603]),
        '02910': dict(worker=[8.932, 8.952], pre_route=[5.942, 5.944], solve=[1.473, 1.479], emission=[1.200, 1.220], verify=[0.311, 0.317], checker=[0.311, 0.321]),
        '03446': dict(worker=[9.192, 9.237], pre_route=[5.513, 5.537], solve=[3.673, 3.696], emission=[0.000, 0.001], verify=[0.003, 0.005], checker=[0.063, 0.065]),
    }
    table_residual = {i: {k: [round(ranges[i][k][0] - v[0], 6), round(ranges[i][k][1] - v[1], 6)] for k, v in t.items()} for i, t in d2009.items()}
    table_max_residual = max(abs(x) for t in table_residual.values() for p in t.values() for x in p)
    # partial-triple test on mutated copies
    base = next(r for r in rows if classify(r) == 'complete')
    tests = {f'{k} set to null': classify(dict(base, **{k: None})) for k in STAGES}
    tests['two set to null'] = classify(dict(base, solve_cpu=None, emission_cpu=None))
    tests['a true zero kept'] = classify(dict(base, emission_cpu=0.0))
    certified = [o for o in out_rows if o['result'] == 'certified']
    summ = dict(
        calls=len(rows), certified=len(certified), timeouts=sum(o['result'] == 'timeout' for o in out_rows),
        counts={f'{a}/{b}': v for (a, b), v in sorted(cnt.items())}, inventory_receipts_match=receipt_ok,
        complete=len(comp), complete_by_route=dict(Counter(o['route'] for o in comp)), absent_successes=sum(o['triple'] == 'absent' for o in certified),
        absent_by_route=dict(Counter(o['route'] for o in certified if o['triple'] == 'absent')),
        partial=sum(o['triple'] == 'partial' for o in out_rows),
        pre_largest=sum(o['pre_largest'] for o in comp), pre_largest_robust_to_rounding=sum(o['pre_largest'] and o['pre_largest_robust'] for o in comp),
        true_zeros=[(o['id'], o['arm'], o['true_zeros']) for o in out_rows if o['true_zeros']],
        over_budget_complete=[(o['id'], o['arm'], o['total']) for o in comp if o.get('fits') is False],
        over_budget_all=[(o['id'], o['arm'], o['total']) for o in certified if o.get('fits') is False],
        total_residual_max=max(abs(o['total_residual']) for o in certified if o.get('total_residual') is not None),
        d20_09_table_max_residual=table_max_residual,
        timeouts_detail=[(o['id'], o['arm'], o['worker'], o['triple']) for o in out_rows if o['result'] == 'timeout'],
        row_02298=[o for o in out_rows if o['id'] == '02298'], partial_tests=tests)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, ranges=ranges, d20_09_table_residual=table_residual, rows=out_rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
