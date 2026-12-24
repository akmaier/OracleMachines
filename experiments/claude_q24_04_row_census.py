"""Q24-04: reconcile the 480 raw rows of the eight producer logs with the 283 selected positions.
Inputs (read only): the eight logs (each asserted equal to its result commit, as pinned by P24-03's serial_trace.json),
N23-09's records (the 283 selected positions), M23-07's identity rows (N23-09's X251 selection), P24-02's fit_outcome.json
(pinned), and the producer code at each result commit (snippets asserted).
  census     per log and part: selected / excluded rows with the exclusion reason, by outcome class
               fit        certified, numeric worker + checker reading, sum <= 10, replay label model:ok / cert:ok;
               over       certified with both readings, sum > 10;
               timeout    the producer's label 'timeout' (no final event);
               deadline   K20-20's label for no final event and an exit by SIGXCPU / SIGKILL (kept apart from timeout);
  readings   per row, what each CPU field is:
               worker     'final event' (the clock printed with the final event) or 'placeholder 10.0' (written by the
                          producer when no final event arrived: AE6.call `cpu=10.0 if to`, D17-02 / K20-20
                          `fin['cpu'] if fin else 10.0`);
               stages     solve / emission / in-process verify: recorded, null (gate route or no final event), absent;
               ag1_cpu    a reading copied from the AG1 ledger (another call), never this call's stage time;
               last event K20-20's exit record: the clock of the last event printed before the kill (a partial time);
               checker    measured (numeric checker_cpu with a model:ok / cert:ok replay of a separate process) or absent;
  totals     92 timeout and 29 deadline labels; the 17 overruns (16 excluded, 1 selected record that does not fit); the 60
             further fits (all T19-15); every placeholder and partial time is counted apart from completed measurements.
No producer, solver or checker is run.
Output: experiments/results/q24-04-row-census/census.json
Run from the repository root: python3 -m experiments.claude_q24_04_row_census
Written by Opus (Claude Opus 5.5) for todo.md task Q24-04.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess

R = Path('experiments/results')
OUT = Path('experiments/results/q24-04-row-census')
P2 = ('p24-02-fit-outcome/fit_outcome.json', 'bd3558144abd9fe53acb45c0aae558a445d731ec9f25137498db9753f98dab4a')
P3 = ('p24-03-serial-trace/serial_trace.json', '763dedca2942f162b52650d55e4b83459ef4bfd4365b4c59842e92602d7f7453')
STAGES = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')
PLACEHOLDER = [  # (commit, module, snippet): where 10.0 is written without a final event
    ('6b6bdf068', 'experiments/claude_ae6_v7k25a.py', "cpu=10.0 if to else None"),
    ('6b6bdf068', 'experiments/claude_ae6_v7k25a.py', "to = pr.returncode in (-24, -9, 152, 137)"),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', "worker_cpu=fin['cpu'] if fin else 10.0"),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', "result=fin['final'] if fin else 'timeout'"),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', "ag1_route=v['route'], ag1_cpu=v['cpu']"),
    ('04466ac3d', 'experiments/claude_k20_20_exit_records.py', "worker_cpu=fin['cpu'] if fin else 10.0"),
    ('04466ac3d', 'experiments/claude_k20_20_exit_records.py', "cls = 'final' if fin else ('deadline' if rc in (-24, -9, 152, 137) else 'error')"),
    ('04466ac3d', 'experiments/claude_k20_20_exit_records.py', "result=fin['final'] if fin else ex['cls']"),
]


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def pinned(p):
    b = (R / p[0]).read_bytes()
    assert sha256(b).hexdigest() == p[1], p[0]
    return json.loads(b)


def rows_of(path):
    b = (R / path).read_bytes()
    if path.endswith('.jsonl'):
        return [(f'{path} line {i} $', 'runs', json.loads(x, parse_float=Decimal)) for i, x in enumerate(b.splitlines(), 1)]
    d = json.loads(b, parse_float=Decimal)
    if 'rows' in d:
        return [(f'{path} $.rows[{i}]', 'rows', r) for i, r in enumerate(d['rows'])]
    out = []
    for k, part in d.items():
        tag = k if isinstance(part, list) else k + '.rows'
        out += [(f'{path} $.{tag}[{i}]', k, r) for i, r in enumerate(part if isinstance(part, list) else part['rows'])]
    return out


def main():
    p2 = {r['at']: r for r in pinned(P2)['rows']}
    logs = pinned(P3)['logs']
    for path, f in logs.items():
        assert git('show', f"{f['result_commit']}:{R}/{path}", text=False) == (R / path).read_bytes(), path
    for c, m, s in PLACEHOLDER:
        assert s in git('show', f'{c}:{m}'), (c, m, s)
    sel = {r['at']: r for r in json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']}
    m07 = {f"{x['file'].split('experiments/results/')[1]} {x['at']}": x
           for x in json.loads((R / 'm23-07-call-identity/identity.json').read_bytes())['rows']}
    rows = []
    for path in logs:
        for at, part, r in rows_of(path):
            assert at in p2, at
            res = r['result']
            w = r.get('cpu', r.get('worker_cpu'))
            c = r.get('checker_cpu')
            if res == 'certified':
                assert w is not None and c is not None and r.get('replay') in ('model:ok', 'cert:ok'), at
                cls = 'fit' if w + c <= 10 else 'over'
                worker = 'final event'
            else:
                assert res in ('timeout', 'deadline') and c is None and r.get('replay') is None, at
                assert w == Decimal('10.0'), at
                cls = res
                worker = 'placeholder 10.0'
            stages = ('absent' if not any(k in r for k in STAGES) else
                      'recorded' if all(r.get(k) is not None for k in STAGES) else 'null')
            last = r.get('exit', {}).get('last_event') if isinstance(r.get('exit'), dict) else None
            readings = dict(worker=worker, stages=stages,
                            ag1_cpu='copied from the AG1 ledger (another call)' if 'ag1_cpu' in r else 'absent',
                            last_event=('absent' if 'exit' not in r else
                                        'exit record of a completed call (final event)' if res == 'certified' else
                                        'partial: last event clock ' + str(last['cpu']) if last and 'cpu' in last else
                                        'exit record without event clock'),
                            checker='measured (separate process, replay ok)' if c is not None else 'absent')
            group = None
            if at in sel:
                group = sel[at]['group']
                reason = 'selected' + ('' if sel[at]['fit'] else ' (record kept, does not fit)')
                assert sel[at]['fit'] == (cls == 'fit'), at
            elif path.startswith('k20-22') and part != 'y2018':
                reason = f'part {part}: N23-09 reads only the y2018 rows'
            elif path.startswith('t19-15-23') and part == 'T19-15':
                reason = 'T19-15: in no group behind the 215 flags (no input digest in the row; AS9 manifest only)'
            elif at in m07:
                x = m07[at]
                reason = f"X251 input, M23-07 {x['identity']}, not fit ({cls})"
                assert not x['fit'] and cls != 'fit', at
            else:
                reason = 'input outside the twelve X251 fitting inputs (not in M23-07)'
            assert not (reason.startswith('selected') and worker != 'final event'), at
            # P24-02 agrees on the class
            q = p2[at]
            assert q['result'] == res and (q['n23_09_record'] == (at in sel))
            rows.append(dict(at=at, log=path, part=part, result=res, cls=cls, selected=at in sel, group=group,
                             reason=reason, readings=readings, id=r.get('id') or r.get('name'),
                             worker_cpu=str(w), checker_cpu=None if c is None else str(c),
                             fits_flag=r.get('fits_10s')))
    assert len(rows) == 480 and sum(r['selected'] for r in rows) == 283
    cls = Counter(r['cls'] for r in rows)
    assert cls == {'fit': 342, 'over': 17, 'timeout': 92, 'deadline': 29}, cls
    over = [r for r in rows if r['cls'] == 'over']
    extra = [r for r in rows if r['cls'] == 'fit' and not r['selected']]
    assert len(extra) == 60 and all(r['part'] == 'T19-15' for r in extra)
    census = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        census[f"{r['log']} · {r['part']}"][r['reason']][r['cls']] += 1
    readings = defaultdict(Counter)
    for r in rows:
        for k, v in r['readings'].items():
            readings[f"{r['cls']} · {k}"][v.split(': last event clock')[0] if k == 'last_event' else v] += 1
    summary = dict(
        rows=len(rows), selected=sum(r['selected'] for r in rows), by_class=dict(cls),
        selected_by_class=dict(Counter(r['cls'] for r in rows if r['selected'])),
        excluded_by_reason={k: dict(v) for k, v in sorted(
            ((reason, Counter(r['cls'] for r in rows if r['reason'] == reason)) for reason in {r['reason'] for r in rows}))},
        overruns=dict(total=len(over), selected=sum(r['selected'] for r in over),
                      flag_false=sum(r['fits_flag'] is False for r in over), flag_absent=sum(r['fits_flag'] is None for r in over),
                      by_log=dict(Counter(r['log'] for r in over)),
                      rows=[dict(at=r['at'], worker=r['worker_cpu'], checker=r['checker_cpu'], flag=r['fits_flag'],
                                 selected=r['selected']) for r in over]),
        further_fits=dict(total=len(extra), log=sorted({r['log'] + ' · ' + r['part'] for r in extra}),
                          by_replay=dict(Counter(json.dumps(r['readings']['checker']) for r in extra))),
        timeout_vs_deadline=dict(
            timeout_by_log=dict(Counter(r['log'] for r in rows if r['cls'] == 'timeout')),
            deadline_by_log=dict(Counter(r['log'] for r in rows if r['cls'] == 'deadline')),
            timeout_label_rules={'AE6.call (D17-01, R19-02, K20-22 r1901, T19-15)': 'no final event and return code in (-24, -9, 152, 137); otherwise error',
                                 'D17-02 (D17-02, S19-02)': 'no final event, whatever the return code (no exit record)',
                                 'K20-20': "no final event and return code in (-24, -9, 152, 137) -> 'deadline'; otherwise 'error'"}),
        readings={k: dict(v) for k, v in sorted(readings.items())},
        placeholders_counted_as_measurement=sum(1 for r in rows if r['selected'] and r['readings']['worker'] != 'final event'),
        certified_worker_exactly_10=sum(1 for r in rows if r['cls'] in ('fit', 'over') and Decimal(r['worker_cpu']) == 10))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'census.json').write_text(json.dumps(dict(summary=summary, census={k: {r: dict(c) for r, c in v.items()} for k, v in sorted(census.items())},
                                                     rows=rows), indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary, census={k: {r: dict(c) for r, c in v.items()} for k, v in sorted(census.items())}), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
