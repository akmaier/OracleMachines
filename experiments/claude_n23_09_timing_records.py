"""N23-09: timing completeness at the record level for the three groups behind the 215 original timing flags.
Groups (the afternoon review's disjoint sets, joined by full source digest):
  K20-22   k20-22-replay-cpu/run.json y2018 rows that fit (199 originals); source digest from E21-01's cnf entry;
  K20-21   k20-21-r1908-fresh/run.json rows (12 rows, 4 originals that fit); source digest from E21-01's index;
  X251     the 71 qualifying executions of M23-07 (re-read at their locators; 12 originals); source digest from the
           W6 table (x251-php-table/w6/run.jsonl) by ID.
The four December 16 partial times (M23-04) are not part of any group and are not read.
Per record:
  worker     the worker reading: cpu / worker_cpu (CPU of the worker process, as the producer recorded it);
  checker    a separate checker reading: checker_cpu numeric together with a replay outcome of a separate process
             ('model:ok' / 'cert:ok'); a checker_cpu without such a replay is 'checker reading, process not recorded';
  phases     solve_cpu, emission_cpu, inprocess_verify_cpu: 'recorded', 'null' (the producer notes a gate route
             without stage events) or 'absent' (the producer has no phase fields);
  implied    readings that are not measurements in the row: a total computed here because the row has none, a
             fits flag computed here, a recorded total that differs from worker + checker;
  witness    where the witness bytes behind the row can be found: 'digest in the row' (the producer recorded it),
             'later deposit only' (bytes deposited after the run, tied by ID / run / tag), 'none located'.
Counts by group, by verdict (L22-04's per-original label) and by source digest; the union must be the 215 flags.
Output: experiments/results/n23-09-timing-records/records.json.
Run from the repository root: python3 -m experiments.claude_n23_09_timing_records
Written by Opus (Claude Opus 5.5) for todo.md task N23-09.
"""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import subprocess

from experiments.claude_m23_07_call_identity import resolve

R = Path('experiments/results')
OUT = R / 'n23-09-timing-records'
LIMIT = Decimal('10')
PHASES = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')


def jl(p):
    return json.loads((R / p).read_bytes())


def num(x):
    return Decimal(str(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def first_commit(path):
    out = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%h %as', '--', path], capture_output=True, text=True).stdout.split('\n')
    return [x for x in out if x][-1] if any(out) else None


def record(group, src, row, worker_key, witness, where, run_commit):
    w, c = num(row.get(worker_key)), num(row.get('checker_cpu'))
    replay = row.get('replay')
    checker = ('separate process' if c is not None and replay in ('model:ok', 'cert:ok') else
               'checker reading, process not recorded' if c is not None else 'absent')
    phases = {p: ('absent' if p not in row else 'null' if row[p] is None else 'recorded') for p in PHASES}
    total_key = 'total' if 'total' in row else 'total_cpu' if 'total_cpu' in row else None
    implied = []
    if total_key is None:
        implied.append('total computed here (row has none)')
    elif num(row[total_key]) != (w + c if w is not None and c is not None else None):
        implied.append('recorded total differs from worker + checker')
    if 'fits_10s' not in row:
        implied.append('fits flag computed here')
    fit = row.get('result') == 'certified' and w is not None and c is not None and w + c <= LIMIT
    return dict(group=group, source=src, at=where, run_commit=run_commit, worker=str(w) if w is not None else None,
                checker_cpu=str(c) if c is not None else None, checker=checker, replay=replay, phases=phases,
                phase_status=('all recorded' if all(v == 'recorded' for v in phases.values()) else
                              'none recorded (gate route)' if all(v == 'null' for v in phases.values()) else
                              'no phase fields' if all(v == 'absent' for v in phases.values()) else 'partial'),
                implied=implied, witness=witness, fit=fit)


def main():
    labels = {r['source']: r['verdict'] for r in jl('l22-04-selection-reconcile/selection.json')['rows']}
    flags = {r['source'] for r in jl('l22-04-selection-reconcile/selection.json')['rows'] if r['timing'] == 'fit'}
    e21 = jl('e21-01-timer-deposit/index.json')
    recs = []
    # K20-22
    c22 = first_commit('experiments/results/k20-22-replay-cpu/run.json')
    by_id = {e['id']: e for e in e21['k20_22_y2018']}
    for i, r in enumerate(jl('k20-22-replay-cpu/run.json')['y2018']['rows']):
        e = by_id[r['id']]
        recs.append(record('K20-22', e['files']['cnf']['sha256'], r, 'cpu', 'later deposit only (E21-01, by ID)',
                           f'k20-22-replay-cpu/run.json $.y2018.rows[{i}]', c22))
    # K20-21
    c21 = first_commit('experiments/results/k20-21-r1908-fresh/run.json')
    k21 = {(e['name'], e['run']): e for e in e21['k20_21']}
    for i, r in enumerate(jl('k20-21-r1908-fresh/run.json')['rows']):
        e = k21[(r['name'], r['run'])]
        recs.append(record('K20-21', e['original_sha256'], r, 'cpu',
                           'digest in the row (witness_sha256), bytes in a later deposit (E21-01)' if r.get('witness_sha256') else 'later deposit only (E21-01)',
                           f'k20-21-r1908-fresh/run.json $.rows[{i}]', c21))
    # X251 executions
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    units = {(u['run'], u['tag']) for u in jl('d20-05-replay-index/index.json')['units']}
    run_of = {'d17-01-ag1-repeats': 'D17-01', 'd17-02-budget': 'D17-02', 's19-02-quiet': 'S19-02', 'r19-02-low-load': 'R19-02'}
    ident = jl('m23-07-call-identity/identity.json')['rows']
    for x in ident:
        if x['identity'] not in ('original receipt', 'repeated execution') or not x['fit']:
            continue
        r = resolve(x['file'], x['at'])
        run = run_of.get(x['producer'])
        tag = f"{r['id']}_p{r['pair']}_{r['arm']}" if 'pair' in r else f"{r['id']}__{r['arm']}"
        wit = ('later deposit only (D20-05 unit, by run and tag)' if run and (run, tag) in units else 'none located')
        recs.append(record('X251', w6[r['id']], r, 'worker_cpu' if 'worker_cpu' in r else 'cpu', wit,
                           f"{x['file'].split('experiments/results/')[1]} {x['at']}", first_commit(x['file'])))
    fit = [r for r in recs if r['fit']]
    union = {r['source'] for r in fit}
    assert union == flags and len(union) == 215, (len(union), len(flags))
    groups = defaultdict(set)
    for r in fit:
        groups[r['group']].add(r['source'])
    assert sum(len(v) for v in groups.values()) == 215

    def tab(rs, key):
        return dict(sorted(Counter(f"{r['group']} · {labels[r['source']]} · {key(r)}" for r in rs).items()))
    summ = dict(
        records=len(recs), fitting_records=len(fit), originals=len(union),
        originals_by_group={g: dict(total=len(v), **dict(sorted(Counter(labels[s] for s in v).items()))) for g, v in sorted(groups.items())},
        fitting_records_by_group=dict(Counter(r['group'] for r in fit)),
        checker=tab(fit, lambda r: r['checker']), phases=tab(fit, lambda r: r['phase_status']),
        implied=tab(fit, lambda r: '; '.join(r['implied']) or 'none'), witness=tab(fit, lambda r: r['witness']),
        by_source_file=dict(Counter(f"{r['group']} · {r['at'].split(' ')[0].split('$')[0].strip()}" for r in fit)),
        originals_whose_every_fitting_record_lacks_phases={g: sum(1 for s in v if all(r['phase_status'] != 'all recorded' for r in fit if r['source'] == s and r['group'] == g))
                                                           for g, v in sorted(groups.items())},
        originals_with_witness_only_in_later_deposit_or_none={g: dict(sorted(Counter(
            'none located' if all(r['witness'] == 'none located' for r in fit if r['source'] == s and r['group'] == g) else
            'digest in the row' if any(r['witness'].startswith('digest in the row') for r in fit if r['source'] == s and r['group'] == g) else
            'later deposit only' for s in sorted(v)).items())) for g, v in sorted(groups.items())},
        run_commits=dict(Counter(f"{r['group']} · {r['run_commit']}" for r in fit)),
        december_16_partial_times='not read (kept out of this comparison)')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'records.json').write_text(json.dumps(dict(summary=summ, records=recs), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
