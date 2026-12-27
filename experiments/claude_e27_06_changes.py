"""E27-06: the eight change-log entries D27-06 could only locate, audited from retained rows.
The entries are the K26-01 change log rows (k26-01-complete-changes/changes.csv) that D27-06 marked 'not recounted':
six numeric or structured corrections of H26-04's union.json, and two editorial label changes in H26-05.
Numeric and structured: each corrected value is recounted from the retained position rows, without reading the change
log first:
  I26-01 positions.csv (the 480 positions; in_312, cls, log, row_key), I26-02 positions.csv (relation of the 282
  in-budget positions on checked originals), U24-08 archive_table.csv (the 312 and their verdicts), J26-02
  originals.csv (timing category: the 97 without a qualifying time).
H26-04's classes of a position, read from its frozen files: fit with a verified record -> matched, fit without one ->
unmatched, over -> over 10 s, timeout or deadline -> failed; a (log, original) pair takes the first of matched,
unmatched, over 10 s, failed present among its positions. The rule is checked first: on the 399 rows H26-04 read
(I26-01 without K20-22 r1901 and T19-15) it must give H26-04's frozen values. Only then is the recount compared, separately, with the
frozen value (read from the frozen H26-04 file) and with the change log's corrected value.
Editorial: the label is located in the frozen file and in the module that wrote it; the numbers under the label are
recounted from I26-02 so that the label's two readings (selected-file positions 246, verified positions 252) can be
told apart.
Outputs: experiments/results/e27-06-changes/{entries.csv, summary.json}
Run from the repository root:  python3 -B -m experiments.claude_e27_06_changes   (about 1 s)
Exit 0 when every numeric correction is recounted and equals the corrected value and both labels are traced; 1 if a
corrected value differs from the recount or a label cannot be traced; 2 if an input is missing.
Written by Opus (Claude Opus 5.5) for todo.md task E27-06.
"""
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'e27-06-changes'
INPUTS = ('i26-01-log-sections/positions.csv', 'i26-02-verified-vs-selected/positions.csv',
          'u24-08-archive-table/archive_table.csv', 'j26-02-selected-times/originals.csv',
          'h26-04-union-by-log/union.json', 'h26-04-union-by-log/log_originals.csv',
          'h26-05-serial-interpretation/originals.csv', 'h26-05-serial-interpretation/interpretation.json',
          'k26-01-complete-changes/changes.csv', 'd27-06-origins/changes.csv')
ORDER = ('matched', 'unmatched', 'over 10 s', 'failed')
D = 'd9748eb30378b8eb'


def table(rel):
    return list(csv.DictReader(io.StringIO((R / rel).read_text())))


# the two sections H26-04 did not read (I26-01); leaving them out must give H26-04's frozen values
NOT_READ = {('k20-22-replay-cpu/run.json', 'r1901.rows'), ('t19-15-23/run.json', 'T19-15')}


def recount(skip=()):
    """The six corrected values, from the retained rows only (skip: sections left out)."""
    P = [p for p in table(INPUTS[0]) if (p['log'], p['section']) not in skip]
    rel = {r['position']: r['relation'] for r in table(INPUTS[1])}
    U = {r['id']: r for r in table(INPUTS[2])}
    J = {r['id']: r for r in table(INPUTS[3])}
    by_digest = {u['source']: i for i, u in U.items()}
    assert len(P) == 480 - (81 if skip else 0) and len(rel) == 282 and len(U) == 312

    def klass(p):
        if p['cls'] == 'fit':
            return 'unmatched' if rel[p['position']] == 'no verified record' else 'matched'
        return 'over 10 s' if p['cls'] == 'over' else 'failed'

    chk = [dict(p, oid=p['row_key'] or by_digest[p['digest']]) for p in P if p['in_312'] == 'True']
    pairs = defaultdict(Counter)
    for p in chk:
        pairs[(p['log'], p['oid'])][klass(p)] += 1
    status = {k: next(s for s in ORDER if c[s]) for k, c in pairs.items()}
    observed = {o for _, o in pairs}
    untimed = {i for i, j in J.items() if j['timing_category'] != 'within 10 s'}
    assert len(untimed) == 97
    not_obs = [i for i in U if i not in observed]
    detail = {}
    for (log, o), c in sorted(pairs.items()):
        if o in untimed:
            d = {('over_10_s' if k == 'over 10 s' else k): v for k, v in sorted(c.items())}
            d['status'] = status[(log, o)]
            detail.setdefault(o, {})[log] = d
    return {
        'rows.by_class (fit outside the 312)': sum(p['in_312'] == 'False' and p['cls'] == 'fit' for p in P),
        'log_originals.by_status.failed': sum(s == 'failed' for s in status.values()),
        'log_originals.pairs': len(pairs),
        'outside_union.not_observed_in_any_log.UNSAT': sum(U[i]['verdict'] == 'UNSAT' for i in not_obs),
        'outside_union.not_observed_in_any_log.total': len(not_obs),
        f'outside_union.observed_detail.{D}': detail.get(D, 'absent'),
    }, dict(detail=detail, status=status, not_observed=sorted(not_obs), untimed=untimed)


def frozen_value(union, field):
    """The value at the field's path in H26-04's frozen union.json."""
    if field == 'rows.by_class (fit outside the 312)':
        return 'not counted' if not any('outside' in k for k in union['rows']['by_class']) else union['rows']
    path = field.split('.')
    if path[0] == 'outside_union' and path[1] == 'observed_detail':
        return union['outside_union']['observed_detail'].get(path[2], 'absent')
    v = union
    for k in path:
        v = v[k]
    return v


def same(a, b):
    if isinstance(a, (dict, list)) or isinstance(b, (dict, list)):
        try:
            a = json.loads(a) if isinstance(a, str) else a
            b = json.loads(b) if isinstance(b, str) else b
        except ValueError:
            return False
        return a == b
    return str(a) == str(b)


def main():
    miss = [f for f in INPUTS if not (R / f).is_file()]
    if miss:
        print('missing input:', ', '.join(miss))
        return 2
    rc, aux = recount()           # recounted before the change log is read
    rc_frozen, _ = recount(NOT_READ)
    union = json.loads((R / INPUTS[4]).read_text())
    # the same rule on the 399 rows H26-04 read must give its frozen values (a check of the rule, not of the log)
    rule = {k: same(v, frozen_value(union, k)) for k, v in rc_frozen.items()
            if k != 'rows.by_class (fit outside the 312)'}
    print('rule reproduces the frozen H26-04 values on the rows it read:', rule)
    log = table(INPUTS[8])
    located = [r for r in table(INPUTS[9]) if r['corrected'] == 'not recounted']
    assert len(located) == 8, len(located)
    entries, ok = [], True
    for d6 in located:
        e = next(r for r in log if (r['table'], r['key'], r['field']) == (d6['table'], d6['key'], d6['field']))
        row = dict(table=e['table'], key=e['key'], field=e['field'], frozen_logged=e['frozen'],
                   corrected_logged=e['corrected'], source=e['source'])
        if e['field'] in rc:
            got = rc[e['field']]
            fz = frozen_value(union, e['field'])
            row.update(kind='numeric or structured',
                       recount=json.dumps(got, sort_keys=True) if isinstance(got, dict) else got,
                       frozen_in_file=json.dumps(fz, sort_keys=True) if isinstance(fz, dict) else fz,
                       frozen_file_equals_log=same(fz, e['frozen']),
                       recount_equals_corrected=same(got, e['corrected']),
                       recount_differs_from_frozen=not same(got, fz))
            row['status'] = ('recounted, equals the corrected value' if row['recount_equals_corrected'] else
                             'recounted, differs from the corrected value')
            row['rule_on_rows_h26_04_read'] = rc_frozen[e['field']] if not isinstance(
                rc_frozen[e['field']], dict) else json.dumps(rc_frozen[e['field']], sort_keys=True)
            row['rule_reproduces_frozen'] = rule.get(e['field'], '')
            ok &= row['recount_equals_corrected'] and row['frozen_file_equals_log'] and rule.get(e['field'], True)
        else:
            row.update(kind='editorial label')
            entries.append(row)
            continue
        entries.append(row)
    # editorial: locate the label and recount what stands under it
    I = table(INPUTS[1])
    sel_files = Counter(r['id'] for r in I if r['relation'].startswith('verified, selected files'))
    verified = Counter(r['id'] for r in I if r['relation'] != 'no verified record')
    h5 = table(INPUTS[6])
    interp = json.loads((R / INPUTS[7]).read_text())
    col_sum = sum(int(r['matched']) for r in h5)
    col_eq_sel = all(int(r['matched']) == sel_files[r['id']] for r in h5)
    col_eq_ver = all(int(r['matched']) == verified[r['id']] for r in h5)
    differ_ids = sorted(r['id'] for r in h5 if sel_files[r['id']] != verified[r['id']])
    label = '252 matched positions'
    under = interp['kinds'].get(label)
    for row in entries:
        if row['kind'] != 'editorial label':
            continue
        if row['field'] == 'matched':
            row.update(recount=f'column sum {col_sum}; per original equals selected-file positions: {col_eq_sel}; '
                              f'equals verified positions: {col_eq_ver}',
                       frozen_in_file='column matched present' if 'matched' in h5[0] else 'absent',
                       label_traced='matched' in h5[0],
                       status='label traced; values are selected-file positions' if col_eq_sel and not col_eq_ver
                       else 'label traced; values ambiguous' if col_eq_sel and col_eq_ver else 'label not supported')
        else:
            row.update(recount=f'selected-file positions {sum(sel_files.values())}, verified positions '
                              f'{sum(verified.values())}; kinds under the label equal those of all 282: '
                              f"{under == interp['kinds'].get('all 282 qualifying positions')}",
                       frozen_in_file='label present' if under is not None else 'absent',
                       label_traced=under is not None,
                       status='label traced; the count in it (252) is the verified positions, the per-original '
                              'column it summarises counts selected-file positions (246)')
        ok &= row['label_traced']
    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in entries for k in r))
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=keys, lineterminator='\n')
    w.writeheader()
    w.writerows(entries)
    (OUT / 'entries.csv').write_text(b.getvalue())
    summary = dict(task='E27-06', entries=len(entries), kinds=dict(Counter(r['kind'] for r in entries)),
                   status=dict(Counter(r['status'] for r in entries)),
                   observed_detail_recounted={o: v for o, v in sorted(aux['detail'].items())},
                   observed_detail_frozen_plus_d9748=dict(sorted(dict(
                       union['outside_union']['observed_detail'], **{D: rc[f'outside_union.observed_detail.{D}']})
                       .items())) == {o: v for o, v in sorted(aux['detail'].items())},
                   rule_reproduces_frozen_on_the_399_rows_read=rule,
                   not_observed=dict(total=len(aux['not_observed']),
                                     UNSAT=rc['outside_union.not_observed_in_any_log.UNSAT']),
                   selected_file_positions=sum(sel_files.values()), verified_positions=sum(verified.values()),
                   originals_where_the_two_differ=differ_ids, matched_column_sum=col_sum,
                   inputs=list(INPUTS), reproduce='python3 -B -m experiments.claude_e27_06_changes')
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    for r in entries:
        print(f"{r['field']}: {r['status']} | recount {str(r.get('recount'))[:90]} | logged {r['frozen_logged'][:40]}"
              f" -> {r['corrected_logged'][:70]}")
    print('observed detail = frozen + d9748 entry:', summary['observed_detail_frozen_plus_d9748'])
    print('exit', 0 if ok else 1)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
