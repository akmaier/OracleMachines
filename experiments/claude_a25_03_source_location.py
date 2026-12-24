"""A25-03: an explicit location for the input digest of every producing-row original (70) and the one header case.
Inputs (read only, pinned): S24-03's located invocations (call path, producing row, digest field); U24-01 (the K20-20
rows and the four originals they moved); U24-03 (the earlier invocation-only view); U24-08's table (ids, classes);
the producer records themselves, read field by field.
  location   for each original, every tracked field that holds its full source digest, and whether that field sits
             on the call itself or on an enclosing input row shared by several call entries; the K20-20 final events
             (on the call itself, in a log no inventory entry references) are listed with the call and its budget;
  header     R19-01's file header ($.sha256) kept as its own class, with the calls it covers;
  arms       for each enclosing row, the call entries (arms) it actually holds and which of them the index names for
             this original; an enclosing row with one arm is equivalent to the call itself, one with several is shared;
  checks     every listed field resolves to the source; 70 = 4 call + 4 K20-20 + 62 enclosing; the earlier view
             (U24-03) is reproduced for the 66 indexed originals and shows the four K20-20 originals as absent.
No producer, solver or checker is run.
Outputs: experiments/results/a25-03-source-location/locations.json and locations.csv
Run from the repository root: python3 -m experiments.claude_a25_03_source_location
Written by Opus (Claude Opus 5.5) for todo.md task A25-03.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from experiments.claude_a25_02_record_links import get

R = Path('experiments/results')
OUT = R / 'a25-03-source-location'
PINS = {'s24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d',
        'u24-03-file-boundaries/boundaries.json': '797da9c68eb197700b03430019eeeb73e4659d30e69bd9c6abfb6ef86bbb5583',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}
K2020 = 'k20-20-exit-records/runs.jsonl'
_cache = {}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def doc(f, line=None):
    if f not in _cache:
        _cache[f] = (R / f).read_bytes()
    b = _cache[f]
    return json.loads(b.splitlines()[line - 1]) if line is not None else json.loads(b)


def at(f, pos):
    """'line N $.x' or '$.x' in file f"""
    if pos.startswith('line '):
        _, n, path = pos.split(' ', 2)
        return get(doc(f, int(n)), path)
    return get(doc(f), pos)


def arms(node):
    """the call entries an input row holds: keys whose value is a call record"""
    return sorted(k for k, v in node.items() if isinstance(v, dict) and 'result' in v)


def main():
    s3 = js('s24-03-input-rows/input_rows.json')['invocations']
    u01 = js('u24-01-02830-check/check.json')
    u03 = js('u24-03-file-boundaries/boundaries.json')
    u08 = {r['source']: r for r in js('u24-08-archive-table/archive_table.json')['rows']}
    moved = {h: i for i, h in u01['moved_to_producing_row'].items()}

    by = defaultdict(list)
    for i in s3:
        by[i['source']].append(i)
    prod = {h for h, v in by.items() if any(i['cls'] == 'producing row' for i in v)}
    header = {h for h, v in by.items() if h not in prod and any(i['cls'].endswith('file header') for i in v)}
    assert len(prod) == 66 and len(header) == 1 and not prod & set(moved)
    seventy = prod | set(moved)
    assert len(seventy) == 70 and seventy == {h for h, r in u08.items() if r['strongest_class'] == 'input digest: producing row'}

    rows = []
    for h in sorted(seventy | header, key=lambda x: u08[x]['id']):
        fields, calls, enclosing = [], [], {}
        for i in by.get(h, []):
            f = i['record'].removeprefix('experiments/results/')
            if i['cls'] == 'producing row':
                for fld in i['field']:
                    assert at(f, fld) == h, (f, fld)
                    fields.append(f'{f} {fld}')
                if i['field_inside_call_entry']:
                    calls.append(dict(call=f"{i['run']} {i['call']}", path=f"{f} {i['call_path']}", digest_on='the call itself'))
                else:
                    row = at(f, i['producing_row'])
                    a = arms(row)
                    sub = i['call_path'][len(i['producing_row']):].lstrip('.')
                    assert sub in a, (i['call_path'], a)
                    key = f"{f} {i['producing_row']}"
                    enclosing.setdefault(key, dict(row=key, arms_in_row=a, arms_indexed=[]))['arms_indexed'].append(sub)
                    calls.append(dict(call=f"{i['run']} {i['call']}", path=f"{f} {i['call_path']}", digest_on=f'enclosing row {key}'))
            elif i['cls'].endswith('file header'):
                for fld in i['header_fields']:
                    assert at(f, fld) == h
                    fields.append(f'{f} {fld} (file header)')
                calls.append(dict(call=f"{i['run']} {i['call']}", path=f"{f} {i['producing_row']}", digest_on='file header'))
            else:
                calls.append(dict(call=f"{i['run']} {i['call']}", path=None, digest_on=i['cls']))
        k20 = []
        for r in u01['rows']:
            if r['digest'] == h:
                fld = f"line {r['line']} $.exit.last_event.sha256"
                assert at(K2020, fld) == h
                k20.append(dict(call=f"K20-20 {r['id']}__{r['arm']}", path=f'{K2020} {fld}', digest_on='the call itself',
                                budget='within 10 s' if r['fits_10s'] else f"over 10 s ({r['total_cpu']} s)",
                                returncode=r['returncode']))
        fields = sorted(set(fields), key=lambda x: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', x)])
        for e in enclosing.values():
            e['arms_indexed'] = sorted(set(e['arms_indexed']))
            e['multiple_arms'] = len(e['arms_in_row']) > 1
            f, pos = e['row'].split(' ', 1)
            node = at(f, pos)
            e['arms_not_indexed'] = {a: node[a]['result'] for a in e['arms_in_row'] if a not in e['arms_indexed']}
        if h in header:
            loc = 'file header'
        elif any(c['digest_on'] == 'the call itself' for c in calls):
            loc = 'the call itself'
        elif h in moved:
            loc = 'the call itself (K20-20 final event only)'
        else:
            loc = 'enclosing input row'
        rows.append(dict(id=u08[h]['id'], source=h, verdict=u08[h]['verdict'], strongest_class=u08[h]['strongest_class'],
                         location=loc, digest_fields=fields + [k['path'] for k in k20], indexed_calls=calls,
                         k20_20_events=k20, enclosing_rows=list(enclosing.values()),
                         u24_03_view=u03['originals'][h]['strongest_referenced']))

    loc = Counter(r['location'] for r in rows)
    assert loc == {'enclosing input row': 62, 'the call itself': 4, 'the call itself (K20-20 final event only)': 4,
                   'file header': 1}, loc
    u03s = u03['summary']['producing_row_70']['by_location']
    assert u03s == {'enclosing input row': 62, 'the call itself': 4,
                    'the call itself (K20-20 exit event, unreferenced log)': 4}
    # the earlier invocation-only view: the four K20-20 originals show as absent
    four = [r for r in rows if r['location'].endswith('final event only)')]
    assert {r['id'] for r in four} == set(u01['moved_to_producing_row'])
    assert all(r['u24_03_view'] == 'absent' for r in four), [r['u24_03_view'] for r in four]
    assert all(not r['digest_fields'][:-len(r['k20_20_events'])] for r in four)
    assert all(r['u24_03_view'] == 'the call itself' for r in rows if r['location'] == 'the call itself')
    assert all(r['u24_03_view'] == 'enclosing input row' for r in rows if r['location'] == 'enclosing input row')
    assert [r['u24_03_view'] for r in rows if r['location'] == 'file header'] == ['file header']
    hdr = [r for r in rows if r['location'] == 'file header'][0]
    assert hdr['strongest_class'] == 'input digest: elsewhere in the producing record: file header'

    # enclosing rows: one arm or several
    enc = [r for r in rows if r['location'] == 'enclosing input row']
    multi = Counter()
    per_row = Counter()
    for r in enc:
        m = [e['multiple_arms'] for e in r['enclosing_rows']]
        multi['all rows hold several arms' if all(m) else 'all rows hold one arm' if not any(m) else 'mixed'] += 1
        for e in r['enclosing_rows']:
            per_row[(e['row'].split(' ')[0], tuple(e['arms_in_row']), tuple(e['arms_indexed']),
                     tuple(sorted(e['arms_not_indexed'].items())))] += 1
    distinct = {e['row'] for r in enc for e in r['enclosing_rows']}
    assert all(len(r['enclosing_rows']) == 1 for r in enc) and len(distinct) == 62   # one row per original, none shared
    rows_table = [dict(file=f, arms_in_row=list(a), arms_indexed=list(i), arms_not_indexed=dict(x), rows=n)
                  for (f, a, i, x), n in sorted(per_row.items())]
    by_run = Counter((r['enclosing_rows'][0]['row'].split(' ')[0], r['verdict']) for r in enc)

    out = dict(
        summary=dict(originals=dict(loc), verdicts={k: dict(Counter(r['verdict'] for r in rows if r['location'] == k))
                                                    for k in loc},
                     enclosing=dict(originals=len(enc), by_file_and_verdict={f'{f} / {v}': n for (f, v), n in sorted(by_run.items())},
                                    arms=dict(multi), distinct_rows=len(distinct), rows_by_arms=rows_table),
                     k20_20=[dict(id=r['id'], events=[(e['path'], e['budget']) for e in r['k20_20_events']]) for r in four],
                     header=dict(id=hdr['id'], fields=hdr['digest_fields'], calls=len(hdr['indexed_calls']))),
        rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'locations.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(['id', 'source', 'verdict', 'location', 'first_digest_field', 'digest_fields', 'enclosing_rows',
                'enclosing_rows_with_several_arms', 'k20_20_events', 'u24_03_view'])
    for r in rows:
        w.writerow([r['id'], r['source'], r['verdict'], r['location'], r['digest_fields'][0], len(r['digest_fields']),
                    len(r['enclosing_rows']), sum(e['multiple_arms'] for e in r['enclosing_rows']),
                    ' | '.join(f"{e['path']} ({e['budget']})" for e in r['k20_20_events']), r['u24_03_view']])
    (OUT / 'locations.csv').write_text(buf.getvalue())
    print(json.dumps(out['summary'], indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
