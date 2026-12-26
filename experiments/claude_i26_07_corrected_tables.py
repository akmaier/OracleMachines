"""I26-07: corrected reader tables with a change log.
A per-original replacement for H26-08's coverage table and the companion position counts, built from I26-01 (all 480
positions), I26-02 (verified positions vs selected-file matches), I26-03 (the 97 exclusions) and I26-04 (explicit
pairs), with H26-08's columns kept under the same names and new columns added. Every shared field is compared with the
frozen tables (H26-08 coverage.csv; H26-05 originals.csv; E25-05 timing_companion.csv) and every difference is written
to the change log with its source; the frozen summary counts that the review corrected (H26-04 union.json, H26-05
interpretation.json, H26-08 coverage.json) are logged the same way. Corrections:
  I26-01/03  d9748eb30378b8eb has nine K20-22 r1901 timeouts: 'no timing row' -> 'did not finish'; its comparison is
             unavailable (timeouts only), not missing; the census has 480 rows, not 399;
  I26-02     the H26-05 label '252 matched positions' counts 246 selected-file positions; both counts are given;
  I26-04/05  a comparator timeout's printed 10.0 is a placeholder, not a time; the text says so;
  I26-04     explicit pairs per original (24 on the 312), none with two certified sides, none qualifying.
Verdict subtotals are asserted. The 22 unresolved X251 labels are carried separately and unchanged (checked against
P24-08); the 12 AS9 inputs outside the 312 keep their metadata in a separate table.
Outputs: experiments/results/i26-07-corrected-tables/{coverage.csv, positions.csv, changes.csv, outside_312.csv,
         unresolved.csv, tables.json}
Run from the repository root: python3 -B -m experiments.claude_i26_07_corrected_tables
Written by Opus (Claude Opus 5.5) for todo.md task I26-07.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'i26-07-corrected-tables'
PINS = {'h26-08-coverage-table/coverage.csv': '0bcf2167d514fd1cfdc60a2ba3ff6c245d6f0b05d4d4f2ebbeb056d82bedc05b',
        'h26-08-coverage-table/coverage.json': '04d3047c0abcfa05656b9e29b9e679cb6fcdbb824a91a51244d5af7d31f158a6',
        'h26-08-coverage-table/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974',
        'h26-05-serial-interpretation/originals.csv':
            '7752722914a1abce0d03af2d43c3f3f072d65d1d407671f188582bfd079bbec0',
        'h26-05-serial-interpretation/interpretation.json':
            '4b30f79f0c8261190d131baf982a62d5f950e010a6d1609bfd36d2c0d6fa7b82',
        'h26-04-union-by-log/union.json': '3a1de635cd2a59353ef53c9f91f8f71d74d959ce04e18b323d2afa93588293a0',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/originals.csv':
            'c4911030daeb4e5635c6fc15569238488b49b2d3c40b3bd51feacf99c33f85b8',
        'i26-03-exclusions/exclusions.csv': '3cd1b7f9231d493aa67b2e721c1ee2dfdc4dd512e81ba5f340d04517793ccfe3',
        'i26-03-exclusions/t19_15.csv': '9fc30bd572308bc281fb59d212353cf05858340ed07aa715cee253e2b151ed3e',
        'i26-04-explicit-pairs/pairs.csv': 'c496f3354785f0e84cb698b4005858cee4ffe5a691fbf0a4045c662d422b73a0'}
REASONS = {'no_row': 'no timing row', 'over_10_s': 'over 10 s', 'did_not_finish': 'did not finish',
           'files_only_after_timeouts': 'timeout-only files', 'x251_other_evidence': 'X251: other evidence'}
PLACEHOLDER = 'timeout (printed 10.0 is a placeholder, no time)'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def table(p):
    return list(csv.DictReader(io.StringIO(pinned(p).decode())))


def split(rows, key='verdict'):
    c = Counter(r[key] for r in rows)
    return dict(total=len(rows), SAT=c['SAT'], UNSAT=c['UNSAT'])


def placeholder(text):
    return (text.replace(' timeout 10.0', ' ' + PLACEHOLDER)
            .replace('{"result": "timeout", "cpu": "10.0"}', '{"result": "timeout", "cpu": "10.0 (placeholder, no time)"}'))


def main():
    frozen = table('h26-08-coverage-table/coverage.csv')
    h5 = {r['source']: r for r in table('h26-05-serial-interpretation/originals.csv')}
    e25 = {r['source']: r for r in table('e25-05-timing-companion/timing_companion.csv')}
    positions = table('i26-01-log-sections/positions.csv')
    i2 = {r['source']: r for r in table('i26-02-verified-vs-selected/originals.csv')}
    i3 = {r['source']: r for r in table('i26-03-exclusions/exclusions.csv')}
    as9 = table('i26-03-exclusions/t19_15.csv')
    pairs = table('i26-04-explicit-pairs/pairs.csv')
    unresolved = table('h26-08-coverage-table/unresolved.csv')
    unknowns = json.loads(pinned('p24-08-unknowns/unknowns.json'))
    assert len(frozen) == 312 and len(i2) == 215 and len(i3) == 97 and len(positions) == 480

    rows_by = {}
    for p in positions:
        rows_by.setdefault(p['digest'], []).append(p)
    pairs_by = {}
    for p in pairs:
        pairs_by.setdefault(p['digest'], []).append(p)

    coverage, changes = [], []
    for f in frozen:
        h = f['source']
        new = dict(f)
        rs = rows_by.get(h, [])
        c = Counter(r['cls'] for r in rs)
        o2, o3, ps = i2.get(h), i3.get(h), pairs_by.get(h, [])
        if o3:
            reasons = [v for k, v in REASONS.items() if o3['reason_' + k] == 'True']
            new['timing_missing'] = ';'.join(reasons)
            if o3['category'] == 'unfinished only':
                new['comparison_observation'] = ('unavailable: only unfinished rows in the eight logs '
                                                 f"({o3['timeout']} timeouts, {o3['deadline']} deadlines; "
                                                 'printed 10.0 placeholders, no time)')
        else:
            new['comparison_observation'] = placeholder(f['comparison_observation'])
        new.update(
            timing_category='within 10 s' if o2 else o3['category'],
            rows_all_sections=len(rs), rows_fit=c['fit'], rows_over=c['over'],
            rows_unfinished=c['timeout'] + c['deadline'],
            sections_with_rows=';'.join(sorted({f"{r['log']} {r['section']}" for r in rs})),
            positions_verified=o2['verified'] if o2 else 0,
            positions_selected_files=o2['selected_files'] if o2 else 0,
            positions_selected_call=o2['selected_call'] if o2 else 0,
            positions_other_call_identical=o2['other_call_identical'] if o2 else 0,
            positions_different_files=o2['different_files'] if o2 else 0,
            positions_no_verified_record=o2['no_record'] if o2 else 0,
            explicit_pairs=len(ps),
            explicit_pairs_outcomes=';'.join(f'{k}={n}' for k, n in sorted(Counter(p['outcome'] for p in ps).items())),
            explicit_pairs_two_certified=sum(p['first_class'] in ('fit', 'over') and p['second_class'] in ('fit', 'over')
                                             for p in ps),
            explicit_pairs_qualifying=sum(p['qualifies'] == 'True' for p in ps))
        for k in f:
            if f[k] != new[k]:
                src = ('I26-01/I26-03: K20-22 r1901 rows' if k == 'timing_missing' or (o3 and k.startswith('comparison'))
                       else 'I26-04/I26-05: a timeout clock is a placeholder')
                changes.append(dict(table='h26-08-coverage-table/coverage.csv', key=f['id'], field=k, frozen=f[k],
                                    corrected=new[k], source=src))
        coverage.append(new)

    # Companion position counts per original, compared with H26-05 and E25-05.
    counts = []
    for r in coverage:
        h = r['source']
        row = dict(id=r['id'], source=h, verdict=r['verdict'], rows_all_sections=r['rows_all_sections'],
                   positions_fit=r['rows_fit'], positions_verified=r['positions_verified'],
                   positions_selected_files=r['positions_selected_files'],
                   positions_selected_call=r['positions_selected_call'],
                   positions_other_call_identical=r['positions_other_call_identical'],
                   positions_different_files=r['positions_different_files'],
                   positions_no_verified_record=r['positions_no_verified_record'])
        counts.append(row)
        if h in h5:
            assert int(h5[h]['positions']) == int(row['positions_fit'])
            assert int(h5[h]['matched']) == int(row['positions_selected_files'])
        if h in e25:
            e = e25[h]
            assert int(e['positions_exact']) == int(row['positions_selected_call'])
            assert int(e['positions_same_run_tag']) + int(e['positions_other_run_bytes']) == int(
                row['positions_other_call_identical'])
            assert int(e['positions_different_set']) == int(row['positions_different_files'])
            assert int(e['positions_unsupported']) == int(row['positions_no_verified_record'])
            assert sum(int(e[k]) for k in e if k.startswith('positions_')) == int(row['positions_fit'])
        if int(row['positions_fit']) and h not in i2:
            raise AssertionError(h)
    changes.append(dict(table='h26-05-serial-interpretation/originals.csv', key='(column)', field='matched',
                        frozen='matched (summary label: 252 matched positions)',
                        corrected='positions_selected_files (246 in all); positions_verified (252) given separately',
                        source='I26-02: the column counts selected-file matches; every value agrees'))

    # Frozen summary counts corrected by the review.
    union = json.loads(pinned('h26-04-union-by-log/union.json'))
    interp = json.loads(pinned('h26-05-serial-interpretation/interpretation.json'))
    cov = json.loads(pinned('h26-08-coverage-table/coverage.json'))
    cls = Counter(p['cls'] for p in positions)
    in312 = [p for p in positions if p['in_312'] == 'True']
    new_rows = dict(total=len(positions), fit_on_checked=sum(p['cls'] == 'fit' for p in in312),
                    fit_outside_312=sum(p['cls'] == 'fit' for p in positions if p['in_312'] == 'False'),
                    over=cls['over'], timeout=cls['timeout'], deadline=cls['deadline'])
    assert union['rows']['total'] == 399 and union['rows']['by_class']['failed'] == 100
    summary = [
        ('h26-04-union-by-log/union.json', 'rows.total', union['rows']['total'], new_rows['total'],
         'I26-01: two sections not read (K20-22 r1901 9, T19-15 72)'),
        ('h26-04-union-by-log/union.json', 'rows.by_class.failed', union['rows']['by_class']['failed'],
         new_rows['timeout'] + new_rows['deadline'], 'I26-01: + 9 r1901 timeouts + 12 T19-15 timeouts'),
        ('h26-04-union-by-log/union.json', 'rows.by_class (fit outside the 312)', 'not counted',
         new_rows['fit_outside_312'], 'I26-01/I26-03: T19-15, AS9 inputs outside the 312'),
        ('h26-05-serial-interpretation/interpretation.json', "kinds['252 matched positions'] (label)",
         '252 matched positions', '246 selected-file positions (252 verified positions)', 'I26-02'),
        ('h26-08-coverage-table/coverage.json', "totals.outside_by_missing_condition['no timing row']",
         json.dumps(cov['totals']['outside_by_missing_condition']['no timing row'], sort_keys=True), None,
         'I26-03: d9748eb30378b8eb has nine r1901 timeouts'),
        ('h26-08-coverage-table/coverage.json', "totals.outside_by_missing_condition['did not finish']",
         json.dumps(cov['totals']['outside_by_missing_condition']['did not finish'], sort_keys=True), None,
         'I26-03: d9748eb30378b8eb has nine r1901 timeouts')]
    assert '252 matched positions' in interp['kinds']
    outside = [r for r in coverage if r['timing_category'] != 'within 10 s']
    for i, (t, k, old, val, src) in enumerate(summary):
        if val is None:
            name = 'no timing row' if 'no timing row' in k else 'did not finish'
            val = json.dumps(split([r for r in outside if name in r['timing_missing'].split(';')]), sort_keys=True)
        changes.append(dict(table=t, key='(summary)', field=k, frozen=str(old), corrected=str(val), source=src))

    # Verdict subtotals.
    sub = dict(checked=split(coverage), timed=split([r for r in coverage if r['timing_category'] == 'within 10 s']),
               **{k: split([r for r in coverage if r['timing_category'] == k])
                  for k in ('missing', 'unfinished only', 'completed over budget')},
               **{'reason: ' + v: split([r for r in outside if v in r['timing_missing'].split(';')])
                  for v in REASONS.values()},
               positions_fit=sum(int(r['rows_fit']) for r in coverage),
               positions_verified=sum(int(r['positions_verified']) for r in coverage),
               positions_selected_files=sum(int(r['positions_selected_files']) for r in coverage),
               positions_selected_call=sum(int(r['positions_selected_call']) for r in coverage),
               explicit_pairs_on_312=sum(r['explicit_pairs'] for r in coverage),
               explicit_pairs_qualifying=sum(r['explicit_pairs_qualifying'] for r in coverage),
               comparison_qualifies=sum(r['comparison_qualifies'] == 'True' for r in coverage))
    assert sub['checked'] == dict(total=312, SAT=169, UNSAT=143)
    assert sub['timed'] == dict(total=215, SAT=123, UNSAT=92)
    assert sub['missing'] == dict(total=92, SAT=45, UNSAT=47)
    assert sub['unfinished only'] == dict(total=1, SAT=0, UNSAT=1)
    assert sub['completed over budget'] == dict(total=4, SAT=1, UNSAT=3)
    assert (sub['positions_fit'], sub['positions_verified'], sub['positions_selected_files'],
            sub['positions_selected_call']) == (282, 252, 246, 213)
    assert sub['explicit_pairs_on_312'] == 24 and sub['explicit_pairs_qualifying'] == sub['comparison_qualifies'] == 0
    for r in coverage:
        assert (r['timing'].startswith('within')) == (r['timing_category'] == 'within 10 s')

    # Rows outside the 312: the 12 AS9 inputs (metadata kept) and the 22 unresolved labels (unchanged).
    out312 = [dict(kind='AS9 input (T19-15 rows; digest from the AS9 manifest)', digest=a['sha256'], name=a['name'],
                   n=a['n'], k=a['k'], manifest_kind=a['kind'], label=('SAT' if a['truth'] == 'True' else 'UNSAT')
                   + ' (manifest truth, not a checked answer)', rows=a['rows'], fit=a['fit'], timeout=a['timeout'],
                   explicit_pairs=len(pairs_by.get(a['sha256'], [])), in_312=False, in_22_unresolved=False)
              for a in as9]
    assert {p['digest'] for p in positions if p['in_312'] == 'False'} == {r['digest'] for r in out312}
    misses = {m['source']: m for m in unknowns['misses'] if m['category'] == 'unavailable (no checked file)'}
    assert set(misses) == {u['source'] for u in unresolved}
    for u in unresolved:
        assert u['label'] == misses[u['source']]['truth'] and u['in_312'] == 'False'
    assert Counter(u['label'] for u in unresolved) == dict(SAT=8, UNSAT=14)

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('coverage.csv', coverage), ('positions.csv', counts), ('changes.csv', changes),
                       ('outside_312.csv', out312), ('unresolved.csv', unresolved)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    assert (OUT / 'unresolved.csv').read_bytes() == pinned('h26-08-coverage-table/unresolved.csv')
    files = {n: sha256((OUT / n).read_bytes()).hexdigest()
             for n in ('coverage.csv', 'positions.csv', 'changes.csv', 'outside_312.csv', 'unresolved.csv')}
    by_source = Counter(c['source'] for c in changes)
    by_field = Counter(f"{c['table']} {c['field']}" for c in changes)
    (OUT / 'tables.json').write_text(json.dumps(dict(
        task='I26-07', inputs=PINS, subtotals=sub, census=new_rows, changes=dict(total=len(changes),
                                                                                 by_source=dict(by_source),
                                                                                 by_field=dict(by_field)),
        unchanged_fields=[k for k in frozen[0] if not any(c['field'] == k and c['table'].endswith('coverage.csv')
                                                          for c in changes)],
        outside_312=dict(as9_inputs=len(out312), unresolved=len(unresolved), unresolved_labels=dict(SAT=8, UNSAT=14)),
        files=files), indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(subtotals=sub, by_source=by_source, by_field=by_field), indent=1, default=dict))


if __name__ == '__main__':
    main()
