"""O23-07: copied measurements at the ten-second boundary.
Inputs (read only): N23-09's 283 timing records resolved to their own log rows (M23-07's resolve, joined to (run, call)
as in the evening review), L22-04's timing index (imported unchanged; the copies behind the 215 'fit' flags: F21-01,
H22-01 and K20-22's log), and the producers' rounding code at their result commits (git show, snippets asserted).
  precision  per reading, the stored decimals; per producer, the documented rounding (worker clock and checker difference
             rounded to 3 decimals, totals round(worker + checker, 3));
  copies     each raw reading against the copy that L22-04 used for the record's (run, call): exact Decimal equality,
             or the difference;
  stability  per record, worker + checker against 10 s with each reading known only to +-0.0005 (its documented
             rounding): stable fit, stable over, or dependent on precision that was never logged; the margin and the
             per-reading error that would flip it; and, as hypothetical coarser copies, the classification after rounding
             both readings to 2, 1 and 0 decimals (half up);
  raw        the over-budget row (K20-22 01257) and every recorded total, unchanged.
No timing is repeated; no producer, checker or solver is run.
Output: experiments/results/o23-07-boundary-precision/boundary.json
Run from the repository root: python3 -m experiments.claude_o23_07_boundary_precision
Written by Opus (Claude Opus 5.5) for todo.md task O23-07.
"""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import subprocess

from experiments.claude_m23_07_call_identity import resolve
from experiments.claude_o23_02_bundle_provenance import call_of
from experiments.claude_l22_04_selection_reconcile import timing_index

R = Path('experiments/results')
OUT = Path('experiments/results/o23-07-boundary-precision')
LIMIT = Decimal('10')
HALF = Decimal('0.0005')
ROUNDING = [
    ('ad0395385', 'experiments/claude_af12_v7k25.py', 'cpu=round(time.process_time(), 3)'),
    ('ad0395385', 'experiments/claude_x1_one_clock.py', 'cpu=round(time.process_time(), 3)'),
    ('ad0395385', 'experiments/claude_x125_policy_v7i.py', 'cpu=round(time.process_time(), 3)'),
    ('e990a4ff9', 'experiments/claude_x1_one_clock.py', 'cpu=round(time.process_time(), 3)'),
    ('e990a4ff9', 'experiments/claude_x125_policy_v7i.py', 'cpu=round(time.process_time(), 3)'),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', 'cpu = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)'),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)"),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', 'round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)'),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', "row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)"),
    ('13f524a01', 'experiments/claude_d17_01_ag1_repeats.py', 'round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)'),
    ('ad0395385', 'experiments/claude_t19_15_23.py', "r['checker_cpu'] = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)"),
]


def D(x):
    return Decimal(str(x))


def decimals(x):
    s = str(x)
    return len(s.split('.')[1]) if '.' in s else 0


def q(x, n):
    return x.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)


def main():
    for commit, path, snippet in ROUNDING:
        text = subprocess.run(['git', 'show', f'{commit}:{path}'], capture_output=True, text=True, check=True).stdout
        assert snippet in text, (commit, path, snippet)
    recs = json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    labels = {r['source']: r for r in json.loads((R / 'l22-04-selection-reconcile/selection.json').read_bytes())['rows']}
    tix = timing_index()
    rows = []
    for e in recs:
        run, call, src, raw = call_of(e, w6, prefixes)
        w, c = D(raw.get('worker_cpu', raw.get('cpu'))), D(raw['checker_cpu'])
        tot = w + c
        tk = 'total' if 'total' in raw else 'total_cpu' if 'total_cpu' in raw else None
        copy = tix.get((run, call))
        if copy is None:
            cp = dict(status='no copy in L22-04 timing index')
        elif copy[0] != 'paired':
            cp = dict(status=f'copy is {copy[0]} only', source=copy[3])
        else:
            cw, cc = D(copy[1]), D(copy[2])
            cp = dict(status='exact copy' if (cw, cc) == (w, c) else 'copy differs', source=copy[3],
                      worker_diff=str(cw - w), checker_diff=str(cc - c))
        lo, hi = tot - 2 * HALF, tot + 2 * HALF
        cls = 'stable fit' if hi <= LIMIT else 'stable over' if lo > LIMIT else 'depends on unlogged precision'
        coarse = {n: ('fit' if q(w, n) + q(c, n) <= LIMIT else 'over') for n in (2, 1, 0)}
        rows.append(dict(at=e['at'], run=run, call=call, source=src, verdict=labels[src]['verdict'],
                         worker=str(w), checker=str(c), decimals=[decimals(raw.get('worker_cpu', raw.get('cpu'))), decimals(raw['checker_cpu'])],
                         sum=str(tot), recorded_total=str(raw[tk]) if tk else None, fits_10s=raw.get('fits_10s'),
                         interval=[str(lo), str(hi)], classification=cls, margin=str(abs(LIMIT - tot)),
                         flip_per_reading=str(abs(LIMIT - tot) / 2), coarse=coarse,
                         coarse_flips=[n for n, v in coarse.items() if v != ('fit' if tot <= LIMIT else 'over')], copy=cp))
    fit = [r for r in rows if D(r['sum']) <= LIMIT]
    over = [r for r in rows if D(r['sum']) > LIMIT]
    assert len(fit) == 282 and [(r['run'], r['call'], r['sum']) for r in over] == [('K20-22', '01257', '10.135')]
    closest = sorted(rows, key=lambda r: D(r['margin']))[:6]
    srcs = {}
    for r in fit:
        srcs.setdefault(r['source'], []).append(r)
    flag = {s: labels[s]['timing'] for s in srcs}
    summary = dict(
        records=len(rows), fit=len(fit), over=len(over), originals=len(srcs),
        stored_decimals=dict(Counter(f'{max(r["decimals"])}' for r in rows)),
        classification=dict(Counter(r['classification'] for r in rows)),
        closest=[dict(run=r['run'], call=r['call'], worker=r['worker'], checker=r['checker'], sum=r['sum'], margin=r['margin'],
                      flip_per_reading=r['flip_per_reading'], classification=r['classification']) for r in closest],
        min_margin_fit=str(min(D(r['margin']) for r in fit)), max_sum_fit=str(max(D(r['sum']) for r in fit)),
        over_budget=[dict(run=r['run'], call=r['call'], worker=r['worker'], checker=r['checker'], recorded_total=r['recorded_total'],
                          fits_10s=r['fits_10s'], classification=r['classification']) for r in over],
        recorded_totals_equal_sum=sum(r['recorded_total'] is not None and D(r['recorded_total']) == D(r['sum']) for r in rows),
        recorded_totals=sum(r['recorded_total'] is not None for r in rows),
        copies=dict(Counter(f"{r['copy']['status']}{' (' + r['copy']['source'] + ')' if 'source' in r['copy'] else ''}" for r in rows)),
        coarse_flips={n: dict(records=sum(n in r['coarse_flips'] for r in rows),
                              calls=[f"{r['run']} {r['call']} {r['sum']}" for r in rows if n in r['coarse_flips']])
                      for n in (2, 1, 0)},
        originals_losing_fit_if_rounded={n: sorted(s[:12] for s, rs in srcs.items() if all(n in r['coarse_flips'] for r in rs))
                                         for n in (2, 1, 0)},
        l22_04_fit_flags=dict(Counter(flag.values())))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'boundary.json').write_text(json.dumps(dict(summary=summary, rounding_code=ROUNDING, rows=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
