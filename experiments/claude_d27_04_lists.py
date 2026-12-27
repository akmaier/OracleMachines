"""D27-04: the three list-based ledger rows recounted from the full U24-08 record lists.
Rows (B27-05 summary, traced to their key only by C27-03):
  first qualifying record not on the selected call     2 (0 SAT / 2 UNSAT)
  strongest record on another call on the digest       4 (3 / 1)
  strongest record not a call row                      1 (0 / 1)
B27-05 classified only the first entry of each list (the U24-08 CSV fields). Here every entry of every list in the
U24-08 JSON (312 originals) is located on the 480 I26-01 positions (the longest position the record string extends,
followed by its end, '.' or ' ['), and each timed original (J26-02 timing_call, 215) is classified twice:
  by first entry      as B27-05 defines the rows (order-dependent)
  by membership       whether any entry is the selected call (order-free); where no entry is, whether some entry is
                      another call on the digest or none is a call row
Identities: every located call must carry the original's digest (I26-01), and the verdict is the U24-08 verdict,
which must equal J26-02's and the I26-01 label of every located position. Ties: originals whose strongest list has
several entries, and for the classified originals whether the class depends on which tied entry comes first.
Controls on in-memory copies: a changed order (an entry moved to the front) and a lost record (the selected call's
entry removed), each in a qualifying and a strongest list, told apart by length and sorted content.
Outputs: experiments/results/d27-04-lists/{originals.csv, summary.json, controls.json}
Run from the repository root:  python3 -B -m experiments.claude_d27_04_lists     (reads committed tables, seconds)
Written by Opus (Claude Opus 5.5) for todo.md task D27-04.
"""
import copy
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'd27-04-lists'
INPUTS = ('u24-08-archive-table/archive_table.json', 'i26-01-log-sections/positions.csv',
          'j26-02-selected-times/originals.csv', 'b27-05-classes/summary.json')
# ledger row: (recount key, B27-05 summary key path as read by B27-08)
ROWS = {'first qualifying record not on the selected call': ('first_qualifying_elsewhere',
                                                             ['qualifying_record_is_selected', 'False']),
        'strongest record on another call on the digest': ('strongest_another_call',
                                                           ['strongest_where', 'another call on the digest']),
        'strongest record not a call row': ('strongest_not_a_call_row',
                                            ['strongest_where', 'not a call row of the 480'])}


def table(rel):
    return list(csv.DictReader(io.StringIO((R / rel).read_text())))


def locate(record, positions):
    rec = record.split(' [')[0]
    best = ''
    for p in positions:
        if rec.startswith(p) and (len(rec) == len(p) or rec[len(p)] == '.') and len(p) > len(best):
            best = p
    return best


def load():
    u = json.loads((R / INPUTS[0]).read_text())['rows']
    pos = {r['position']: r for r in table(INPUTS[1])}
    j = {r['source']: r for r in table(INPUTS[2])}
    assert len(u) == 312 and len(pos) == 480 and len(j) == 312
    return u, pos, j


def classify(u, pos, j):
    rows, problems = [], []
    for a in u:
        h, sel = a['source'], j[a['source']]['timing_call']
        if j[h]['verdict'] != a['verdict'] or j[h]['id'] != a['id']:
            problems.append(f"{a['id']}: J26-02 and U24-08 disagree on id or verdict")
        q = [locate(x, pos) for x in a['qualifying_records']]
        s = [locate(x, pos) for x in a['strongest_records']]
        for p in {x for x in q + s if x}:
            if pos[p]['digest'] != h:
                problems.append(f"{a['id']}: a record locates to {p}, which is not on its digest")
            if pos[p]['label'] != a['verdict']:
                problems.append(f"{a['id']}: label {pos[p]['label']} at {p} against verdict {a['verdict']}")
        if not a['timed']:
            continue
        assert sel and pos[sel]['digest'] == h

        def where(p):
            return 'selected call' if p == sel else 'another call on the digest' if p else 'not a call row'

        s_where = sorted({where(p) for p in s})
        rows.append(dict(
            id=a['id'], verdict=a['verdict'], selected=sel,
            qualifying_records=len(q), strongest_records=len(s),
            first_qualifying=where(q[0]) if q else 'no record', first_strongest=where(s[0]) if s else 'no record',
            selected_in_qualifying=sel in q, selected_in_strongest=sel in s,
            qualifying_index_of_selected=q.index(sel) if sel in q else '',
            strongest_index_of_selected=s.index(sel) if sel in s else '',
            strongest_locations=json.dumps(s_where),
            strongest_membership=('selected call' if sel in s else 'another call on the digest' if any(s) else
                                  'not a call row'),
            strongest_tied=len(s) > 1,
            # the first-entry class would change under some reordering of the list
            qualifying_order_dependent=len({where(p) for p in q}) > 1,
            strongest_order_dependent=len({where(p) for p in s}) > 1,
            qualifying_list_sha256=sha256(json.dumps(a['qualifying_records']).encode()).hexdigest()[:16],
            strongest_list_sha256=sha256(json.dumps(a['strongest_records']).encode()).hexdigest()[:16]))
    return rows, problems


def split(rows):
    c = Counter(r['verdict'] for r in rows)
    return dict(total=len(rows), SAT=c['SAT'], UNSAT=c['UNSAT'], ids=sorted(r['id'] for r in rows))


def counts(rows):
    return dict(
        by_first_entry=dict(
            first_qualifying_elsewhere=split([r for r in rows if r['first_qualifying'] != 'selected call']),
            strongest_another_call=split([r for r in rows if r['first_strongest'] == 'another call on the digest']),
            strongest_not_a_call_row=split([r for r in rows if r['first_strongest'] == 'not a call row'])),
        by_membership=dict(
            first_qualifying_elsewhere=split([r for r in rows if not r['selected_in_qualifying']]),
            strongest_another_call=split([r for r in rows if r['strongest_membership'] ==
                                          'another call on the digest']),
            strongest_not_a_call_row=split([r for r in rows if r['strongest_membership'] == 'not a call row'])))


def controls(u, pos, j, base):
    out = []
    by_id = {a['id']: a for a in u}

    def run(name, oid, field, fn, expect_changed):
        uu = copy.deepcopy(u)
        a = next(x for x in uu if x['id'] == oid)
        before = list(a[field])
        a[field] = fn(a[field], j[a['source']]['timing_call'])
        rows, _ = classify(uu, pos, j)
        c = counts(rows)
        changed = sorted(f'{m}.{k}' for m in c for k in c[m] if c[m][k]['ids'] != base[m][k]['ids'])
        kind = ('order changed' if len(before) == len(a[field]) and sorted(before) == sorted(a[field]) else
                'record lost' if len(a[field]) < len(before) else 'other')
        out.append(dict(control=name, original=oid, list=field, length=[len(before), len(a[field])],
                        same_sorted_content=sorted(before) == sorted(a[field]), detected_as=kind,
                        counts_changed=changed, expected=expect_changed, as_expected=changed == expect_changed))

    def front(lst, sel):  # move the last entry that is not the selected call to the front
        k = max(i for i, x in enumerate(lst) if locate(x, pos) != sel)
        return [lst[k]] + lst[:k] + lst[k + 1:]

    def drop(lst, sel):
        return [x for x in lst if locate(x, pos) != sel]

    # an original with several qualifying records, the selected call first
    q2 = next(a['id'] for a in u if a['timed'] and len(a['qualifying_records']) > 1
              and locate(a['qualifying_records'][0], pos) == j[a['source']]['timing_call']
              and any(locate(x, pos) != j[a['source']]['timing_call'] for x in a['qualifying_records']))
    run(f'qualifying order changed ({q2}: another record moved before the selected call)', q2, 'qualifying_records',
        front, ['by_first_entry.first_qualifying_elsewhere'])
    run(f'qualifying record lost ({q2}: the selected call removed)', q2, 'qualifying_records', drop,
        ['by_first_entry.first_qualifying_elsewhere', 'by_membership.first_qualifying_elsewhere'])
    # an original whose strongest list is tied, the selected call first, another call on the digest also listed
    s2 = next(a['id'] for a in u if a['timed'] and len(a['strongest_records']) > 1
              and locate(a['strongest_records'][0], pos) == j[a['source']]['timing_call']
              and any(locate(x, pos) not in ('', j[a['source']]['timing_call']) for x in a['strongest_records']))
    run(f'strongest order changed ({s2}: a tied record of another call moved first)', s2, 'strongest_records',
        lambda lst, sel: [next(x for x in lst if locate(x, pos) not in ('', sel))] +
        [x for x in lst if x != next(y for y in lst if locate(y, pos) not in ('', sel))],
        ['by_first_entry.strongest_another_call'])
    run(f'strongest record lost ({s2}: the selected call removed)', s2, 'strongest_records', drop,
        ['by_first_entry.strongest_another_call', 'by_membership.strongest_another_call'])
    # the only not-a-call-row original: reorder its strongest list, and lose its only entry
    assert by_id['02582']
    run('strongest order changed (02582: list reversed)', '02582', 'strongest_records', lambda lst, sel: lst[::-1],
        [] if len({locate(x, pos) for x in by_id['02582']['strongest_records']}) == 1 else ['?'])
    return out


def write_csv(path, rows):
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path.write_text(b.getvalue())


def main():
    pins = {k: sha256((R / k).read_bytes()).hexdigest() for k in INPUTS}
    u, pos, j = load()
    rows, problems = classify(u, pos, j)
    assert len(rows) == 215
    c = counts(rows)
    b5 = json.loads((R / INPUTS[3]).read_text())
    # B27-05's committed values, compared after the recount (not used to compute it)
    committed = {}
    for k, path in ROWS.values():
        v = b5
        for x in path:
            v = v[x]
        committed[k] = {f: v[f] for f in ('total', 'SAT', 'UNSAT')}
    ties = Counter((r['strongest_tied'], r['strongest_membership']) for r in rows)
    order_dep = {f: sorted(r['id'] for r in rows if r[f'{f}_order_dependent']) for f in ('qualifying', 'strongest')}
    ctl = controls(u, pos, j, c)
    summary = dict(
        task='D27-04', pins=pins, timed=len(rows), identity_problems=problems,
        recount=c, b27_05_committed=committed,
        first_entry_matches_b27_05={k: (committed[k] or {}).get('total') == c['by_first_entry'][k]['total']
                                    and (committed[k] or {}).get('SAT') == c['by_first_entry'][k]['SAT']
                                    and (committed[k] or {}).get('UNSAT') == c['by_first_entry'][k]['UNSAT']
                                    for k, _ in ROWS.values()},
        strongest_tied={f'{"tied" if t else "single"}, {m}': n for (t, m), n in sorted(ties.items())},
        qualifying_tied=sum(r['qualifying_records'] > 1 for r in rows),
        order_dependent_classes=order_dep,
        selected_index_in_qualifying=dict(Counter(str(r['qualifying_index_of_selected']) for r in rows)),
        selected_index_in_strongest=dict(Counter(str(r['strongest_index_of_selected']) for r in rows)),
        controls_as_expected=sum(x['as_expected'] for x in ctl), controls=len(ctl))
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / 'originals.csv', rows)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='D27-04', controls=ctl), indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'pins'}, indent=1))
    for x in ctl:
        print('OK ' if x['as_expected'] else 'BAD', x['control'], x['detected_as'], x['counts_changed'])
    ok = not problems and all(summary['first_entry_matches_b27_05'].values()) and all(x['as_expected'] for x in ctl)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
