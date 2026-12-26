"""H26-08: one reader-facing coverage table for the 312 checked originals.
Joins, by digest, the reviewed archive table (U24-08) with H26-04 (logs per original), H26-05 (kind and relation of
the selected timing), H26-06 (missing timing conditions of the 97) and H26-07 (comparators), plus F25-08's selected
call. Four columns of evidence are kept apart:
  replayable answer        the checked answer and its replay (all 312 were replayed in the Dec 24 noon review);
                           U24-08's strongest evidence class and first record;
  historical timing        the selected historical call within 10 s (clock + checker as printed), pooled or serial,
                           or the missing timing condition(s);
  directly attributable    whether that timing call is the receipt's own call (same call) or a call with equal bytes
  check                    (by content);
  matched comparison       the comparator observation (paired same run, same log, copied, missing) and whether a pair
                           qualifies under H26-07's rule (none does).
Totals are checked against the 312 (169 SAT, 143 UNSAT), 215 timed (123 / 92) and 97 outside (46 / 51). The 22 X251
misses without a checked file are reported separately (not among the 312). The output carries one trace per verdict
(every link for one SAT and one UNSAT original) and one excluded example. Inputs are pinned and not rewritten.
Outputs: experiments/results/h26-08-coverage-table/{coverage.csv, unresolved.csv, coverage.json}
Run from the repository root: python3 -B -m experiments.claude_h26_08_coverage_table
Written by Opus (Claude Opus 5.5) for todo.md task H26-08.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'h26-08-coverage-table'
PINS = {'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'h26-04-union-by-log/log_originals.csv': '56141114765e7dda9161ad93a5fd7a2b19b61abdcda2119e5e55eb822190c89b',
        'h26-05-serial-interpretation/originals.csv':
            '7752722914a1abce0d03af2d43c3f3f072d65d1d407671f188582bfd079bbec0',
        'h26-06-outside-union/outside.csv': '4a978ecd01168a728c75ed3e0cb5e09ae8a1f9cfaae5ae75050a4c7ffbc46158',
        'h26-06-outside-union/x251_unavailable.csv': '24f6dc4029df9e9777904559c64ebd8fe80ecaa05dc729c243fb3bd7a1012e60',
        'h26-07-comparable-budget/comparators.csv': 'ea5c084571c4c3c6dd6000996c5eb6f3e51e0cfa7d36404fda2c9a2fa7b341e2'}
TRACES = {'SAT': '02401', 'UNSAT': '02774'}
EXCLUDED = '01257'


def rows(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return list(csv.DictReader(io.StringIO(b.decode())))


def split(xs, key='verdict'):
    c = Counter(x[key] for x in xs)
    return dict(total=len(xs), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    archive = rows('u24-08-archive-table/archive_table.csv')
    companion = {r['source']: r for r in rows('f25-08-companion/companion.csv')}
    logs = {}
    for lo in rows('h26-04-union-by-log/log_originals.csv'):
        logs.setdefault(lo['source'], []).append(lo)
    h5 = {r['source']: r for r in rows('h26-05-serial-interpretation/originals.csv')}
    h6 = {r['source']: r for r in rows('h26-06-outside-union/outside.csv')}
    x251 = rows('h26-06-outside-union/x251_unavailable.csv')
    h7 = {r['id']: r for r in rows('h26-07-comparable-budget/comparators.csv')}
    assert len(archive) == 312 and len(companion) == len(h5) == len(h7) == 215 and len(h6) == 97
    assert set(companion) == set(h5) and not set(companion) & set(h6)
    assert set(companion) | set(h6) == {a['source'] for a in archive}

    table = []
    for a in sorted(archive, key=lambda a: a['id']):
        d = a['source']
        c, o5, o6, o7 = companion.get(d), h5.get(d), h6.get(d), h7.get(a['id'])
        assert a['replay'] == 'replayed (noon review, Dec 24)'
        lo = logs.get(d, [])
        row = dict(id=a['id'], source=d, verdict=a['verdict'],
                   answer_replayed=a['replay'], answer_evidence=a['strongest_class'],
                   answer_record=a['first_strongest_record'])
        if c:
            assert o7['position'] == c['position'] and o5['verdict'] == c['verdict'] == a['verdict']
            row.update(timing='within 10 s, ' + o5['selected'], timing_call=c['position'],
                       timing_clock_plus_checker=o7['clock_plus_checker'],
                       timing_missing='',
                       timing_logs=';'.join(sorted(l['log'] for l in lo if l['status'] == 'matched')),
                       check='receipt from the same call' if o5['selected_relation'] == 'same call' else
                       'receipt by content (another call, equal bytes)',
                       check_receipt=f"{c['receipt_run']} {c['receipt_call']}",
                       comparison=o7['comparator'],
                       comparison_observation=(f"{o7['comparator_where']} {o7['comparator_arm']} "
                                               f"{o7['comparator_result']} {o7['comparator_clock']}").strip()
                       if o7['comparator_where'] else o7['copied_fields'],
                       comparison_same_fields=o7['same_required_fields'],
                       comparison_qualifies=o7['pair_qualifies'])
        else:
            row.update(timing='none within 10 s', timing_call='', timing_clock_plus_checker='',
                       timing_missing=o6['reasons'], timing_logs='',
                       check='no timing call to attribute', check_receipt='',
                       comparison='not applicable (no timing call)',
                       comparison_observation=o6['ten_second_comparison'],
                       comparison_same_fields='False', comparison_qualifies='False')
        table.append(row)

    timed = [r for r in table if r['timing'].startswith('within')]
    totals = dict(
        checked=split(table), replayed=split([r for r in table if r['answer_replayed']]),
        timing={k: split([r for r in table if r['timing'] == k]) for k in sorted({r['timing'] for r in table})},
        timed=split(timed),
        outside_by_missing_condition={k: split([r for r in table if k in r['timing_missing'].split(';')])
                                      for k in ('no timing row', 'over 10 s', 'did not finish', 'timeout-only files',
                                                'X251: other evidence')},
        check={k: split([r for r in table if r['check'] == k]) for k in sorted({r['check'] for r in table})},
        comparison={k: split([r for r in table if r['comparison'] == k])
                    for k in sorted({r['comparison'] for r in table})},
        comparison_same_fields=split([r for r in table if r['comparison_same_fields'] == 'True']),
        comparison_qualifying=split([r for r in table if r['comparison_qualifies'] == 'True']))
    assert totals['checked'] == dict(total=312, SAT=169, UNSAT=143)
    assert totals['timed'] == dict(total=215, SAT=123, UNSAT=92)
    assert totals['timing']['none within 10 s'] == dict(total=97, SAT=46, UNSAT=51)
    assert totals['comparison_qualifying']['total'] == 0

    unresolved = [dict(id=x['id'], source=x['source'], label=x['label'], checked_answer='none (no checked file)',
                       in_312=x['in_312'], timing='unavailable', comparison='unavailable') for x in x251]
    assert len(unresolved) == 22 and Counter(u['label'] for u in unresolved) == Counter(SAT=8, UNSAT=14)
    assert all(u['in_312'] == 'False' for u in unresolved)

    by_id = {r['id']: r for r in table}
    traces = {}
    for v, i in TRACES.items():
        r = by_id[i]
        assert r['verdict'] == v and r['timing'].startswith('within')
        traces[v] = dict(row=r, h26_04_log_rows=[{k: l[k] for k in ('log', 'status', 'matched', 'unmatched',
                                                                      'over_10_s', 'failed', 'first_row')}
                                                  for l in logs[r['source']]],
                         h26_05=h5[r['source']], h26_07=h7[i], f25_08_receipt=companion[r['source']]['receipt_path'])
    ex = by_id[EXCLUDED]
    assert not ex['timing'].startswith('within')
    excluded = dict(row=ex, h26_06=h6[ex['source']],
                    h26_04_log_rows=[{k: l[k] for k in ('log', 'status', 'over_10_s', 'failed', 'first_row')}
                                     for l in logs[ex['source']]])

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('coverage.csv', table), ('unresolved.csv', unresolved)):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    out = dict(task='H26-08', inputs=PINS, totals=totals,
               unresolved=dict(total=22, labels=dict(Counter(u['label'] for u in unresolved)), in_312=0),
               traces=traces, excluded_example=excluded,
               files={n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('coverage.csv', 'unresolved.csv')})
    (OUT / 'coverage.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(totals, indent=1))


if __name__ == '__main__':
    main()
