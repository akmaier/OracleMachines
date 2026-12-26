"""J26-03: enforce row identity on the four I26-07 data CSVs before any dictionary join.
Each file is parsed with csv.reader, never straight into a dict, so a repeated column name, a ragged row, a repeated
key or a missing row cannot be collapsed or skipped silently. Per file:
  header     column names unique, and the same set as the reviewed I26-07 file (column order is free)
  rows       every row has as many fields as the header
  keys       the key column (source or digest) is unique; repeated keys are reported as identical repeats or as
             conflicting repeats; the key set equals the reference set exactly (missing and extra keys named)
  ids        id equals the reference id for the key and is unique within the file
  labels     coverage.csv and positions.csv verdict = U24-08 verdict; unresolved.csv label = P24-08 truth;
             outside_312.csv name, n, k, manifest_kind and label from the AS9 manifest; in_312 / in_22_unresolved
             agree with membership
  cross      coverage.csv and positions.csv give the same id and verdict for every key
Content: with identity intact, the rows are sorted by key and the columns by name, and compared with the reviewed
I26-07 file canonicalised the same way. A reordering of rows or columns therefore passes; any changed value is listed
by file, key and column. Identity failures and content differences are reported separately.
References: U24-08 archive table (312), AS9 manifest (12), P24-08 unknowns (22 'unavailable (no checked file)'),
and the reviewed I26-07 files, all pinned by sha256.
Controls on temporary copies: rows reordered (all four files), columns reordered, a duplicate row in each file, a
conflicting repeat, a missing row in each file, a swapped id pair, conflicting labels, a repeated column name and a
ragged row.
Outputs: experiments/results/j26-03-row-identity/{identity.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_j26_03_row_identity
Written by Opus (Claude Opus 5.5) for todo.md task J26-03.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tempfile

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'j26-03-row-identity'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'i26-07-corrected-tables/coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
        'i26-07-corrected-tables/positions.csv': '5863ea8c58467cde865ea72fd8f3f3eb3480d23255c9d85101bca5d05bc045c2',
        'i26-07-corrected-tables/outside_312.csv': '3eda2806bac0672cc0f2e88016a2d134a4e6af4715c08fc1b697d45237afe7f0',
        'i26-07-corrected-tables/unresolved.csv': '3e80921e88c7907f68277233875153ff29cd0da308fecbf49d3610afb84ef974'}
KEY = {'coverage.csv': 'source', 'positions.csv': 'source', 'outside_312.csv': 'digest', 'unresolved.csv': 'source'}
FILES = tuple(KEY)


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def parse(text):
    rows = list(csv.reader(io.StringIO(text)))
    return (rows[0], rows[1:]) if rows else ([], [])


def canonical(header, rows, key):
    cols = sorted(header)
    idx = [header.index(c) for c in cols]
    body = sorted(([r[i] for i in idx] for r in rows), key=lambda r: r[cols.index(key)])
    return cols, body


def reference():
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    as9 = {m['sha256']: m for m in json.loads(pinned('as9-futoshiki-large/manifest.json'))}
    unknowns = {m['source']: m for m in json.loads(pinned('p24-08-unknowns/unknowns.json'))['misses']
                if m['category'] == 'unavailable (no checked file)'}
    assert (len(archive), len(as9), len(unknowns)) == (312, 12, 22)
    assert not (set(archive) & set(as9)) and not (set(archive) & set(unknowns)) and not (set(as9) & set(unknowns))
    reviewed = {f: parse(pinned(f'i26-07-corrected-tables/{f}').decode()) for f in FILES}
    expect = {}
    for f in ('coverage.csv', 'positions.csv'):
        expect[f] = {h: dict(id=a['id'], verdict=a['verdict']) for h, a in archive.items()}
    expect['unresolved.csv'] = {h: dict(id=m['id'], label=m['truth'], in_312='False') for h, m in unknowns.items()}
    expect['outside_312.csv'] = {h: dict(name=m['name'], n=str(m['n']), k=str(m['k']), manifest_kind=m['kind'],
                                         label=('SAT' if m['truth'] else 'UNSAT') +
                                         ' (manifest truth, not a checked answer)',
                                         in_312='False', in_22_unresolved='False') for h, m in as9.items()}
    return dict(expect=expect, reviewed=reviewed)


def check(d, ref):
    """Return (identity problems, content differences, canonical digests)."""
    identity, content, digests = [], [], {}
    seen = {}
    for f in FILES:
        key = KEY[f]
        header, rows = parse((d / f).read_text())
        rh, rrows = ref['reviewed'][f]
        dup_cols = [c for c, n in Counter(header).items() if n > 1]
        if dup_cols:
            identity.append(f'{f}: repeated column name(s) {dup_cols}')
            continue
        if set(header) != set(rh):
            identity.append(f'{f}: columns {sorted(set(header) ^ set(rh))} added or missing')
            continue
        ragged = [i + 2 for i, r in enumerate(rows) if len(r) != len(header)]
        if ragged:
            identity.append(f'{f}: line(s) {ragged[:5]} have a field count other than {len(header)}')
            continue
        recs = [dict(zip(header, r)) for r in rows]
        exp = ref['expect'][f]
        if len(recs) != len(exp):
            identity.append(f'{f}: {len(recs)} data rows; the reference has {len(exp)}')
        by = {}
        for i, r in enumerate(recs):
            by.setdefault(r[key], []).append((i + 2, r))
        for k, rs in by.items():
            if len(rs) > 1:
                same = all(r == rs[0][1] for _, r in rs)
                identity.append(f"{f}: {key} {k[:16]} on lines {[n for n, _ in rs]} "
                                f"({'identical repeat' if same else 'conflicting repeat'})")
        missing, extra = sorted(set(exp) - set(by)), sorted(set(by) - set(exp))
        if missing:
            identity.append(f'{f}: missing {key} ' + ', '.join(f"{h[:16]} ({exp[h].get('id', exp[h].get('name'))})"
                                                             for h in missing))
        if extra:
            identity.append(f'{f}: {key} not in the reference: ' + ', '.join(h[:16] for h in extra))
        if 'id' in header:
            for i, n in Counter(r['id'] for r in recs).items():
                if n > 1:
                    identity.append(f'{f}: id {i} on {n} rows')
        for k, rs in by.items():
            if k not in exp:
                continue
            for line, r in rs:
                for c, v in exp[k].items():
                    if r.get(c) != v:
                        identity.append(f'{f} line {line}: {key} {k[:16]} {c} {r.get(c)!r}; reference {v!r}')
        seen[f] = {k: rs[0][1] for k, rs in by.items()}
        if any(p.startswith(f) for p in identity):
            continue
        cols, body = canonical(header, rows, key)
        rcols, rbody = canonical(rh, rrows, key)
        digests[f] = sha256(json.dumps([cols, body]).encode()).hexdigest()
        if body != rbody:
            ki = cols.index(key)
            for a, b in zip(body, rbody):
                for c, x, y in zip(cols, a, b):
                    if x != y:
                        content.append(f'{f}: {key} {a[ki][:16]} {c} {x!r}; reviewed {y!r}')
    if 'coverage.csv' in seen and 'positions.csv' in seen:
        for k in set(seen['coverage.csv']) & set(seen['positions.csv']):
            a, b = seen['coverage.csv'][k], seen['positions.csv'][k]
            for c in ('id', 'verdict'):
                if a[c] != b[c]:
                    identity.append(f'coverage.csv / positions.csv: {k[:16]} {c} {a[c]!r} / {b[c]!r}')
    return identity, content, digests


def rewrite(d, f, fn):
    header, rows = parse((d / f).read_text())
    header, rows = fn(header, rows)
    with (d / f).open('w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    real = {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())}
    ref = reference()
    identity, content, digests = check(TABLES, ref)
    assert not identity and not content, (identity, content)
    counts = {f: len(ref['reviewed'][f][1]) for f in FILES}
    assert counts == {'coverage.csv': 312, 'positions.csv': 312, 'outside_312.csv': 12, 'unresolved.csv': 22}

    cases = []
    tmp = Path(tempfile.mkdtemp(prefix='j26-03-'))
    try:
        def ctrl(name, edits, must_identity=(), must_content=()):
            d = tmp / f'case{len(cases)}'
            shutil.copytree(TABLES, d)
            for f, fn in edits:
                rewrite(d, f, fn)
            ident, cont, _ = check(d, ref)
            assert bool(ident) == bool(must_identity) and bool(cont) == bool(must_content), (name, ident, cont)
            for m in must_identity:
                assert any(m in x for x in ident), (name, m, ident)
            for m in must_content:
                assert any(m in x for x in cont), (name, m, cont)
            cases.append(dict(case=name, identity_failures=ident, content_differences=cont,
                              verdict='identity failure' if ident else 'content differs' if cont else 'pass'))

        def setcell(key_col, keyval, col, val):
            def fn(h, rows):
                r = next(r for r in rows if r[h.index(key_col)] == keyval)
                assert r[h.index(col)] != val
                r[h.index(col)] = val
                return h, rows
            return fn

        cov = {r[1]: r[0] for r in ref['reviewed']['coverage.csv'][1]}
        h02401 = next(h for h, i in cov.items() if i == '02401')
        h02807 = next(h for h, i in cov.items() if i == '02807')
        ctrl('positive: unchanged copy', [])
        ctrl('positive: rows reversed in all four files', [(f, lambda h, rows: (h, rows[::-1])) for f in FILES])
        ctrl('positive: columns reversed in all four files',
             [(f, lambda h, rows: (h[::-1], [r[::-1] for r in rows])) for f in FILES])
        for f in FILES:
            ctrl(f'duplicate row: first data row of {f} repeated', [(f, lambda h, rows: (h, rows + [rows[0]]))],
                 must_identity=['identical repeat', 'data rows'])
        for f in FILES:
            ctrl(f'missing row: last data row of {f} dropped', [(f, lambda h, rows: (h, rows[:-1]))],
                 must_identity=['missing'])
        ctrl('conflicting repeat: 02401 repeated in positions.csv with positions_fit 2',
             [('positions.csv', lambda h, rows: (h, rows + [[('2' if c == 'positions_fit' else v)
                                                             for c, v in zip(h, next(r for r in rows
                                                                                     if r[0] == '02401'))]]))],
             must_identity=['conflicting repeat'])
        ctrl('duplicate replaces another row: 02401 written over 02807 in coverage.csv (count unchanged)',
             [('coverage.csv', lambda h, rows: (h, [next(r for r in rows if r[0] == '02401') if r[0] == '02807'
                                                    else r for r in rows]))],
             must_identity=['identical repeat', 'missing source', '(02807)'])
        ctrl('swapped id: 02401 and 02807 exchanged in coverage.csv',
             [('coverage.csv', setcell('source', h02401, 'id', '02807')),
              ('coverage.csv', setcell('source', h02807, 'id', '02401'))],
             must_identity=["id '02807'; reference '02401'", "id '02401'; reference '02807'"])
        ctrl('swapped id: 02401 and 02807 exchanged in positions.csv only',
             [('positions.csv', setcell('source', h02401, 'id', '02807')),
              ('positions.csv', setcell('source', h02807, 'id', '02401'))],
             must_identity=['positions.csv line', 'coverage.csv / positions.csv'])
        u0 = ref['reviewed']['unresolved.csv'][1][0]
        ctrl(f'conflicting label: unresolved {u0[0]} {u0[2]} -> SAT',
             [('unresolved.csv', setcell('source', u0[1], 'label', 'SAT' if u0[2] == 'UNSAT' else 'UNSAT'))],
             must_identity=['unresolved.csv line'])
        ctrl('conflicting label: 02401 verdict SAT -> UNSAT in coverage.csv',
             [('coverage.csv', setcell('source', h02401, 'verdict', 'UNSAT'))],
             must_identity=["verdict 'UNSAT'; reference 'SAT'"])
        o0 = ref['reviewed']['outside_312.csv'][1][0]
        ctrl('conflicting label: first AS9 input relabelled UNSAT',
             [('outside_312.csv', setcell('digest', o0[1], 'label', 'UNSAT (manifest truth, not a checked answer)'))],
             must_identity=['outside_312.csv line'])
        ctrl('repeated column name: positions_fit written twice in the header of positions.csv',
             [('positions.csv', lambda h, rows: ([('positions_fit' if c == 'positions_verified' else c) for c in h],
                                                 rows))],
             must_identity=['repeated column name'])
        ctrl('ragged row: a field dropped from one coverage.csv row',
             [('coverage.csv', lambda h, rows: (h, [rows[0][:-1]] + rows[1:]))], must_identity=['field count'])
        ctrl('content only: 02401 positions_fit changed, identity intact',
             [('positions.csv', setcell('source', h02401, 'positions_fit', '9'))],
             must_content=["positions.csv: source " + h02401[:16] + " positions_fit '9'"])
    finally:
        shutil.rmtree(tmp)
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(TABLES.iterdir())} == real

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'identity.json').write_text(json.dumps(dict(
        task='J26-03', inputs=PINS, keys=KEY, rows=counts, canonical_sha256=digests,
        result=dict(identity_failures=0, content_differences=0)), indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='J26-03', tables_digests=real, tables_unchanged=True,
                                                       cases=cases), indent=1, sort_keys=True) + '\n')
    print(counts)
    for c in cases:
        first = (c['identity_failures'] or c['content_differences'] or [''])[0]
        print(f"  {c['verdict']:16} {c['case']} | {first[:90]}")


if __name__ == '__main__':
    main()
