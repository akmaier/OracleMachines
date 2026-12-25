"""F25-02: corrected timing fields for the 282 qualifying positions and the 215 chosen calls, beside E25-05.
E25-05's `match_total_cpu` copied only the field `total_cpu`; K20-21 and K20-22 print their total as `total`, and
D17-01, R19-02 and T19-23 print no total at all. This module re-reads every position from its original log (each equal
to its D25-02 history revision) with numbers kept as printed (json parse_float=Decimal), and records:
  clock     the field C25-05 uses (`cpu`, or `worker_cpu` for D17-02, S19-02, K20-20) and its printed value;
  checker   `checker_cpu` as printed;
  total     the source's own field name (`total_cpu`, `total` or none) and its printed value;
  sum       clock + checker at the printed precision, compared with the logged total (difference reported);
  other     every further *_cpu field of the row, with its source name and printed value (not reconciled);
  pooled    C25-05's clock class, unchanged (199 K20-22 positions pooled).
The validator is semantic: clock and checker present and positive; at most one total field; a logged total positive and
equal to clock + checker at the printed precision; for a companion row, its run, tag and every timing cell equal the log
at its own position, which must be a qualifying position (certified, in-run replay ok, fits 10 s). Controls run on
disposable copies of a log or of the new companion: conflicting totals, a missing component, a swapped run (02582's
S19-02 time credited to its D17-02 receipt run, and 02582/02830 crossed) and zero fields.
E25-05's files are pinned and not rewritten. No producer, solver or checker is run and no time is measured.
Outputs: experiments/results/f25-02-timing-fields/{timing_fields.csv, companion_totals.csv, timing_fields.json}
Run from the repository root: python3 -m experiments.claude_f25_02_timing_fields
Written by Opus (Claude Opus 5.5) for todo.md task F25-02.
"""
from collections import Counter
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

R = Path('experiments/results')
OUT = R / 'f25-02-timing-fields'
PINS = {'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'e25-05-timing-companion/companion.json': 'a3ae9f58f044a3690b4427cbf0380ab5342138980d31a29aa365108e57a74e32',
        'e25-06-exit-witness/fields.csv': '4fabb9d31d35fa527154bfa05bcee414d987d707ed05e2bec5fcc6feda3e6e78',
        'c25-05-timing-inputs/timing_inputs.json': '2a49578c591a7be192d13ea6f1ec26cb8b58deb1aa79d4f8bd77ac12996d563d',
        'cnf-opus-dec25-evening-review/audit.json': '3edb6e4956ad2566d3043301f5765d11e04e85c2fb2b2c220744adb468cf1cd2',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
WORKER = ('d17-02-budget/runs.jsonl', 's19-02-quiet/runs.jsonl', 'k20-20-exit-records/runs.jsonl')
TOTALS = ('total_cpu', 'total')
NAMES = {'total_cpu': 'total_cpu', 'total': 'total', None: 'components only'}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p, key=None):
    rows = list(csv.DictReader(io.StringIO(pinned(p).decode())))
    return rows if key is None else {r[key]: r for r in rows}


def parse(log, data):
    if log.endswith('.jsonl'):
        return {f'{log} line {i} $': json.loads(x, parse_float=Decimal) for i, x in enumerate(data.splitlines(), 1)}
    obj = json.loads(data, parse_float=Decimal)
    label, rows = (('y2018.rows', obj['y2018']['rows']) if 'y2018' in obj else
                   ('T19-23', obj['T19-23']) if 'T19-23' in obj else ('rows', obj['rows']))
    return {f'{log} $.{label}[{i}]': r for i, r in enumerate(rows)}


def rows_of(obj):
    return obj['y2018']['rows'] if 'y2018' in obj else obj['T19-23'] if 'T19-23' in obj else obj['rows']


def printed(v):
    return '' if v is None else str(v)


def places(v):
    return max(0, -Decimal(v).as_tuple().exponent)


def fields(row, log):
    """Timing fields of one row as printed, and the semantic errors found."""
    errors = []
    clock = 'worker_cpu' if log in WORKER else 'cpu'
    c, k = row.get(clock), row.get('checker_cpu')
    for name, v in ((clock, c), ('checker_cpu', k)):
        if v is None:
            errors.append(f'component {name} missing')
        elif v <= 0:
            errors.append(f'component {name} is {v}, not a positive reading')
    present = [t for t in TOTALS if t in row]
    if len(present) > 1:
        errors.append('conflicting total fields ' + ' and '.join(f'{t}={row[t]}' for t in present) +
                      (' (values differ)' if len({row[t] for t in present}) > 1 else ''))
    total_field = present[0] if present else None
    total = row.get(total_field) if total_field else None
    s = c + k if c is not None and k is not None else None
    diff = ''
    if total_field:
        if total is None or total <= 0:
            errors.append(f'{total_field} is {total}, not a positive reading')
        elif s is None:
            errors.append(f'{total_field} {total} cannot be reconciled: a component is missing')
        else:
            d = total - s
            diff = printed(d.quantize(Decimal(1).scaleb(-max(places(total), places(c), places(k)))))
            if d != 0:
                errors.append(f'{total_field} {total} differs from {clock} + checker_cpu = {s} by {d}')
        for t in present[1:]:
            if s is not None and row[t] != s:
                errors.append(f'{t} {row[t]} differs from {clock} + checker_cpu = {s}')
    if row.get('fits_10s') is False or (s is not None and s > 10):
        errors.append('not a qualifying call: more than 10 s')
    if row.get('result') != 'certified' or not str(row.get('replay', '')).endswith(':ok'):
        errors.append('not a qualifying call: not certified with in-run replay ok')
    other = {f: printed(v) for f, v in row.items() if f.endswith('_cpu') and f not in (clock, 'checker_cpu') + TOTALS}
    return dict(clock_field=clock, clock_value=printed(c), checker_field='checker_cpu', checker_value=printed(k),
                total_field=NAMES[total_field], total_value=printed(total), component_sum=printed(s),
                total_minus_sum=diff, other_cpu_fields=json.dumps(other, sort_keys=True)), errors


def validate_companion(comp, raw, positions):
    errs = {}
    for c in comp:
        e = []
        loc = c['match_position']
        if loc not in raw:
            e.append('match_position not in the logs')
        else:
            p = positions[loc]
            f, fe = fields(raw[loc], p['log'])
            e += fe
            if (c['match_run'], c['match_tag']) != (p['run'], p['tag']):
                e.append(f"run/tag {c['match_run']}/{c['match_tag']} is not the log's {p['run']}/{p['tag']} at "
                         'match_position')
            for k in ('clock_field', 'clock_value', 'checker_value', 'total_field', 'total_value', 'component_sum'):
                if c[k] != f[k]:
                    e.append(f'{k} {c[k]!r} differs from the log {f[k]!r}')
            if c['pooled'] != p['clock']:
                e.append('pooled flag changed')
        if e:
            errs[c['id']] = e
    return errs


def main():
    positions = table('e25-05-timing-companion/positions.csv', 'position')
    companion = table('e25-05-timing-companion/timing_companion.csv')
    old_fields = table('e25-06-exit-witness/fields.csv', 'position')
    c25 = {p['position']: p for p in json.loads(pinned('c25-05-timing-inputs/timing_inputs.json'))['positions']}
    e25 = json.loads(pinned('e25-05-timing-companion/companion.json'))
    evening = json.loads(pinned('cnf-opus-dec25-evening-review/audit.json'))
    history = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']
    logs = sorted({p['log'] for p in positions.values()})
    raw, log_pins = {}, {}
    for log in logs:
        e, = [v for v in history if v['path'] == str(R / log)]
        data = (R / log).read_bytes()
        assert data == subprocess.run(['git', 'show', f"{e['commit']}:{R / log}"], capture_output=True,
                                      check=True).stdout, log
        log_pins[log] = sha256(data).hexdigest()
        raw.update(parse(log, data))
    assert log_pins == evening['log_sha256'] and len(positions) == 282 and len(companion) == 215

    out, errs = [], {}
    for loc, p in positions.items():
        f, e = fields(raw[loc], p['log'])
        if e:
            errs[loc] = e
        assert f['clock_value'] == p['final_cpu'] == c25[loc]['final_cpu'] and f['checker_value'] == p['checker_cpu']
        assert p['total_cpu'] == (f['total_value'] if f['total_field'] == 'total_cpu' else '')
        assert old_fields[loc]['exec_total'] == f['total_value'] and old_fields[loc]['exec_clock_field'] == f['clock_field']
        out.append(dict(position=loc, id=p['id'], log=p['log'], run=p['run'], tag=p['tag'], cls=p['cls'],
                        pooled=p['clock'], chosen='yes' if any(c['match_position'] == loc for c in companion) else 'no',
                        **f, e25_05_total_cpu=p['total_cpu']))
    assert not errs, errs
    totals = Counter(r['total_field'] for r in out)
    assert totals == evening['totals']
    assert all(r['total_minus_sum'] in ('0.000', '0.00', '0.0', '0') for r in out if r['total_value'])
    assert sum(r['pooled'].startswith('pooled') for r in out) == evening['pooled'] == 199
    precision = Counter((r['total_field'], places(r['total_value'])) for r in out if r['total_value'])
    by = {r['position']: r for r in out}

    comp = []
    for c in companion:
        r = by[c['match_position']]
        status = ('unchanged: total_cpu copied by E25-05' if r['total_field'] == 'total_cpu' else
                  'filled: source field total, blank in E25-05' if r['total_field'] == 'total' else
                  'no logged total: components only')
        assert c['match_total_cpu'] == r['e25_05_total_cpu'] and c['match_final_cpu'] == r['clock_value']
        comp.append(dict(id=c['id'], source=c['source'], verdict=c['verdict'], match=c['match'],
                         match_run=c['match_run'], match_tag=c['match_tag'], match_position=c['match_position'],
                         pooled=r['pooled'], clock_field=r['clock_field'], clock_value=r['clock_value'],
                         checker_value=r['checker_value'], total_field=r['total_field'], total_value=r['total_value'],
                         component_sum=r['component_sum'], e25_05_match_total_cpu=c['match_total_cpu'],
                         correction=status))
    assert Counter(c['total_field'] for c in comp) == evening['selected_totals']
    assert not validate_companion(comp, raw, positions)
    blank = [c for c in comp if not c['e25_05_match_total_cpu']]
    assert len(blank) == 206 and sum(c['total_field'] == 'total' for c in blank) == 203
    serial_chosen = sum(not c['pooled'].startswith('pooled') for c in comp)

    # controls
    def log_control(label, loc, change):
        log = positions[loc]['log']
        tmp = Path(tempfile.mkdtemp(prefix='f25-02-'))
        try:
            dst = tmp / log
            dst.parent.mkdir(parents=True)
            shutil.copyfile(R / log, dst)
            data = dst.read_bytes()
            if log.endswith('.jsonl'):
                lines = data.splitlines()
                i = int(loc.split()[-2]) - 1
                row = json.loads(lines[i], parse_float=Decimal)
                change(row)
                lines[i] = json.dumps(row, default=str).encode()
                dst.write_bytes(b'\n'.join(lines) + b'\n')
            else:
                obj = json.loads(data, parse_float=Decimal)
                i = int(loc.rsplit('[', 1)[1][:-1])
                change(rows_of(obj)[i])
                dst.write_text(json.dumps(obj, default=str))
            craw = parse(log, dst.read_bytes())
            # numbers written back by default=str become strings; read them again as printed decimals
            craw = {k: {f: (Decimal(v) if isinstance(v, str) and (f.endswith('cpu') or f in TOTALS) else v)
                        for f, v in r.items()} for k, r in craw.items()}
        finally:
            shutil.rmtree(tmp)
        bad = {k: fields(r, log)[1] for k, r in craw.items() if k in positions}
        bad = {k: v for k, v in bad.items() if v}
        rejected_companion = validate_companion([c for c in comp if positions[c['match_position']]['log'] == log],
                                                {**raw, **craw}, positions)
        assert list(bad) == [loc], bad
        return dict(control=label, copy='log', position=loc, errors=bad[loc],
                    companion_rows_rejected=sorted(rejected_companion))

    def comp_control(label, change):
        tmp = Path(tempfile.mkdtemp(prefix='f25-02-'))
        try:
            path = tmp / 'companion_totals.csv'
            buf = io.StringIO()
            w = csv.DictWriter(buf, list(comp[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(comp)
            path.write_text(buf.getvalue())
            rows = list(csv.DictReader(path.open()))
            change({r['id']: r for r in rows})
            cerrs = validate_companion(rows, raw, positions)
        finally:
            shutil.rmtree(tmp)
        assert cerrs
        return dict(control=label, copy='companion', errors=cerrs)

    k22 = next(c['match_position'] for c in comp if c['total_field'] == 'total' and c['pooled'].startswith('pooled'))
    k21 = next(p for p in positions if p.startswith('k20-21'))
    comp_only = next(c['match_position'] for c in comp if c['total_field'] == 'components only')
    rq = e25['receipt_not_qualifying']

    def both_totals(r):
        r['total_cpu'] = r['total'] + Decimal('0.1')

    def drop_checker(r):
        del r['checker_cpu']

    def zero_total(r):
        r['total'] = Decimal('0')

    def zero_checker(r):
        r['checker_cpu'] = Decimal('0.0')

    def to_receipt_run(rows):
        r = rows['02582']
        r['match_run'], r['match_tag'] = 'D17-02', rq['02582']['tag']

    def receipt_time(rows):
        r = rows['02582']
        d = rq['02582']['D17_02_receipt']
        r['clock_value'], r['checker_value'], r['total_value'] = d['worker_cpu'], d['checker_cpu'], d['total_cpu']
        r['component_sum'] = str(Decimal(d['worker_cpu']) + Decimal(d['checker_cpu']))

    def crossed(rows):
        a, b = rows['02582'], rows['02830']
        for k in ('clock_value', 'checker_value', 'total_value', 'component_sum'):
            a[k], b[k] = b[k], a[k]

    def zero_cell(rows):
        r = next(r for r in rows.values() if r['total_field'] == 'components only')
        r['total_value'] = '0'

    controls = [log_control('conflicting totals: total_cpu added beside total, 0.1 s apart', k22, both_totals),
                log_control('missing component: checker_cpu removed from a row with a total', k21, drop_checker),
                comp_control('swapped run: 02582 credited to its D17-02 receipt run and tag', to_receipt_run),
                comp_control("swapped run: 02582 given its D17-02 receipt run's times", receipt_time),
                comp_control('swapped run: 02582 and 02830 times crossed', crossed),
                log_control('zero field: total printed as 0', k22, zero_total),
                log_control('zero field: checker_cpu printed as 0.0', comp_only, zero_checker),
                comp_control('zero field: empty total of a components-only row written as 0', zero_cell)]
    for c in controls:
        assert c['errors']

    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('timing_fields.csv', out), ('companion_totals.csv', comp)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    result = dict(
        task='F25-02', inputs=PINS, log_sha256=log_pins,
        positions=dict(total_field=dict(totals), total_precision={f'{a}, {b} places': n for (a, b), n in
                                                                  sorted(precision.items())},
                       differences_at_printed_precision=sum(r['total_minus_sum'].strip('0.') != '' for r in out
                                                            if r['total_value']),
                       pooled=sum(r['pooled'].startswith('pooled') for r in out),
                       other_cpu_fields=dict(Counter(f for r in out for f in json.loads(r['other_cpu_fields']))),
                       zero_other_fields=[dict(position=r['position'], fields={f: v for f, v in
                                                                               json.loads(r['other_cpu_fields']).items()
                                                                               if v and Decimal(v) == 0})
                                          for r in out if any(v and Decimal(v) == 0 for v in
                                                              json.loads(r['other_cpu_fields']).values())]),
        chosen=dict(total_field=dict(Counter(c['total_field'] for c in comp)),
                    correction=dict(Counter(c['correction'] for c in comp)),
                    e25_05_blank=len(blank), serial=serial_chosen,
                    pooled=sum(c['pooled'].startswith('pooled') for c in comp)),
        receipt_runs_not_credited={k: dict(tag=v['tag'], d17_02_total_cpu=v['D17_02_receipt']['total_cpu'],
                                           credited_s19_02_total_cpu=v['S19_02_qualifying']['total_cpu'],
                                           companion_total=next(c['total_value'] for c in comp if c['id'] == k))
                                   for k, v in rq.items()},
        controls=controls)
    for k, v in result['receipt_runs_not_credited'].items():
        assert v['companion_total'] == v['credited_s19_02_total_cpu']
    (OUT / 'timing_fields.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(positions=result['positions']['total_field'], chosen=result['chosen'],
                          controls=len(controls)), indent=1))


if __name__ == '__main__':
    main()
