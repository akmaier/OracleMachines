"""C27-05: the full record lists of U24-08's JSON against the first-record fields of its CSV.
For all 312 originals: the CSV's qualifying_records / strongest_records counts equal the JSON list lengths and its
first_qualifying_record / first_strongest_record equal the first JSON entries.
For the 215 timed originals: J26-02's selected call is located in the full qualifying and strongest lists (index, or
absent); strongest entries name a call row or a field under it, with an optional ' [...]' annotation; each is resolved to
its call row among the 480 I26-01 positions, or to none (a review file or other record). Lists with several
records are counted. The pair whose first qualifying record is not the selected call and the pair whose selected call
has a receipt only by identical content (I26-02) are derived independently and compared.
Controls on in-memory copies of the JSON: a permutation that moves the first entry, a permutation behind the first
entry, a lost member behind the first entry, and the lost selected member; each is checked separately by
the count field, the first-record field, membership of the selected call, and the digest of the full list against
the pinned JSON.
Outputs: experiments/results/c27-05-lists/{originals.csv, summary.json, controls.json}
Run from the repository root:  python3 -B -m experiments.claude_c27_05_lists
Written by Opus (Claude Opus 5.5) for todo.md task C27-05.
"""
from collections import Counter
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys

R = Path('experiments/results')
OUT = R / 'c27-05-lists'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'b27-05-classes/originals.csv': '4e8f3140a3032ef5be90b4182477d8c9b858c8695981b5678003ba071c66a142'}
OTHER = 'verified, selected files, another call with identical bytes'
ANNOT = re.compile(r' \[[^\]]*\]$')


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        d[p] = b
    return d


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode())))


def digest(lst):
    return sha256(json.dumps(lst).encode()).hexdigest()


def checks(jrows, csvrows, selected, ref):
    """Per original: the four independent checks of its qualifying list."""
    c = {r['id']: r for r in csvrows}
    out = {}
    for r in jrows:
        q, s, x = r['qualifying_records'], r['strongest_records'], c[r['id']]
        f = dict(count=int(x['qualifying_records']) == len(q) and int(x['strongest_records']) == len(s),
                 first=(x['first_qualifying_record'] == (q[0] if q else '')) and
                       (x['first_strongest_record'] == (s[0] if s else '')),
                 selected_member=r['id'] not in selected or selected[r['id']] in q,
                 list_digest=digest(q) == ref[r['id']][0] and digest(s) == ref[r['id']][1])
        out[r['id']] = f
    return out


def main():
    d = load()
    J = json.loads(d['u24-08-archive-table/archive_table.json'])['rows']
    C = table(d['u24-08-archive-table/archive_table.csv'])
    sel = {j['id']: j['timing_call'] for j in table(d['j26-02-selected-times/originals.csv'])
           if j['timing_category'] == 'within 10 s'}
    I = {r['position']: r for r in table(d['i26-02-verified-vs-selected/positions.csv'])}
    b5 = {r['id']: r for r in table(d['b27-05-classes/originals.csv'])}
    calls = {p['position'] for p in table(d['i26-01-log-sections/positions.csv'])}

    def call_row(entry):
        """The call row (one of the 480 positions) an entry names, itself or a field under it; else ''."""
        e = ANNOT.sub('', entry)
        while e:
            if e in calls:
                return e
            cut = max(e.rfind('.'), e.rfind('['))
            if cut <= e.find(' $'):
                return ''
            e = e[:cut]
        return ''
    assert len(J) == len(C) == 312 and len(sel) == 215
    ref = {r['id']: (digest(r['qualifying_records']), digest(r['strongest_records'])) for r in J}
    base = checks(J, C, sel, ref)
    rows = []
    for r in J:
        i = r['id']
        q, s = r['qualifying_records'], [call_row(x) for x in r['strongest_records']]
        row = dict(id=i, verdict=r['verdict'], timed=i in sel, selected=sel.get(i, ''),
                   qualifying_records=len(q), selected_index_in_qualifying=q.index(sel[i]) if i in sel and sel[i] in q
                   else ('' if i not in sel else 'absent'),
                   first_qualifying_is_selected=i in sel and bool(q) and q[0] == sel[i],
                   strongest_records=len(s), selected_index_in_strongest=s.index(sel[i]) if i in sel and sel[i] in s
                   else ('' if i not in sel else 'absent'),
                   selected_relation=I[sel[i]]['relation'] if i in sel else '',
                   csv_count_matches=base[i]['count'], csv_first_matches=base[i]['first'])
        if i in sel and sel[i] not in s:
            row['strongest_where'] = 'another call row' if any(s) else 'not a call row'
            row['strongest_first'] = r['strongest_records'][0] if s else ''
        rows.append(row)
    timed = [r for r in rows if r['timed']]
    verdict = {r['id']: r['verdict'] for r in rows}

    def sp(ids):
        c = Counter(verdict[i] for i in ids)
        return dict(total=len(ids), SAT=c['SAT'], UNSAT=c['UNSAT'], ids=sorted(ids) if len(ids) <= 12 else
                    f'{len(ids)} ids, see originals.csv')

    first_elsewhere = [r['id'] for r in timed if not r['first_qualifying_is_selected']]
    by_content = [r['id'] for r in timed if r['selected_relation'] == OTHER]
    strongest_absent = [r for r in timed if r['selected_index_in_strongest'] == 'absent']
    summary = dict(
        task='C27-05', originals=len(rows), csv_count_field_matches=sum(r['csv_count_matches'] for r in rows),
        csv_first_field_matches=sum(r['csv_first_matches'] for r in rows),
        selected_in_qualifying_list=sp([r['id'] for r in timed if r['selected_index_in_qualifying'] != 'absent']),
        selected_index_in_qualifying=dict(Counter(str(r['selected_index_in_qualifying']) for r in timed)),
        multiple_qualifying_records=dict(all=sp([r['id'] for r in rows if r['qualifying_records'] > 1]),
                                         timed=sp([r['id'] for r in timed if r['qualifying_records'] > 1])),
        multiple_strongest_records=dict(all=sp([r['id'] for r in rows if r['strongest_records'] > 1]),
                                        timed=sp([r['id'] for r in timed if r['strongest_records'] > 1])),
        selected_in_strongest_list=sp([r['id'] for r in timed if r['selected_index_in_strongest'] != 'absent']),
        selected_not_in_strongest_list={r['id']: dict(where=r['strongest_where'], first=r['strongest_first'])
                                        for r in strongest_absent},
        first_qualifying_not_selected=sp(first_elsewhere), receipt_by_identical_content=sp(by_content),
        pairs_overlap=sorted(set(first_elsewhere) & set(by_content)),
        pairs_union=sorted(set(first_elsewhere) | set(by_content)),
        b27_05_agrees=dict(
            first_qualifying=sorted(i for i, r in b5.items() if r['qualifying_is_selected'] == 'False') ==
            sorted(first_elsewhere),
            by_content=sorted(i for i, r in b5.items() if r['receipt'].startswith('receipt by content')) ==
            sorted(by_content)))
    # controls on in-memory copies
    multi = next(r for r in J if r['id'] in sel and len(r['qualifying_records']) >= 3
                 and r['qualifying_records'][0] == sel[r['id']])

    def edit(fn):
        jj = copy.deepcopy(J)
        r = next(x for x in jj if x['id'] == multi['id'])
        fn(r['qualifying_records'])
        got = checks(jj, C, sel, ref)
        return {k: not all(v[k] for v in got.values()) for k in ('count', 'first', 'selected_member', 'list_digest')}

    q = multi['qualifying_records']
    ctl = {
        'unchanged': edit(lambda l: None),
        'permutation moving the first entry (first two swapped)': edit(lambda l: l.__setitem__(slice(0, 2), l[1::-1])),
        'permutation behind the first entry (last two swapped)': edit(lambda l: l.__setitem__(slice(-2, None),
                                                                                                l[:-3:-1])),
        'lost member behind the first entry (last removed)': edit(lambda l: l.pop()),
        'lost selected member (first removed; it is the selected call)': edit(lambda l: l.pop(0)),
    }
    controls = dict(task='C27-05', original=multi['id'], list_length=len(q), selected_index=q.index(sel[multi['id']]),
                    detected_by=ctl)
    OUT.mkdir(parents=True, exist_ok=True)
    fields = ['id', 'verdict', 'timed', 'selected', 'qualifying_records', 'selected_index_in_qualifying',
              'first_qualifying_is_selected', 'strongest_records', 'selected_index_in_strongest', 'strongest_where',
              'strongest_first', 'selected_relation', 'csv_count_matches', 'csv_first_matches']
    with (OUT / 'originals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(rows)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1, sort_keys=True) + '\n')
    for k, v in summary.items():
        print(k, v)
    for k, v in ctl.items():
        print('control', k, v)
    ok = (summary['csv_count_field_matches'] == summary['csv_first_field_matches'] == 312
          and all(summary['b27_05_agrees'].values()) and not any(ctl['unchanged'].values())
          and all(any(v.values()) for k, v in ctl.items() if k != 'unchanged'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
