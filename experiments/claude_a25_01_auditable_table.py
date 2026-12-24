"""A25-01: a directly auditable companion CSV for U24-08's archive table (U24-08's files stay unchanged).
Inputs (read only, pinned): U24-08's archive_table.json and .csv (checked unchanged); T24-08's 282 positions (each
position's own call-level input class and field); the midnight review's audit (Dec 25: three first links that differ);
W6 ids; the tracked producer records named by the links (resolved field by field).
  qualifying   the first qualifying record (as in U24-08), and separately the qualifying records whose own input class
               equals the original's qualifying class (the records that support the class), with the field that carries
               the support and the check it passed when resolved from the tracked file:
                 digest in own row          the field holds the full source digest ($.sha256, $.exit.last_event.sha256);
                 pre-call table and check   the identity field ($.id in AG1's ledger, $.name in R19-08's manifest) that the
                                            driver hashed against the table before the call;
                 worker digest in witness   the W6 id ($.id) of a pooled K20-22 call whose witness carries the worker's
                                            source digest, hashed later;
  strongest    the strongest record overall (as in U24-08), resolved to its digest, and whether it is a qualifying
               position; the first strongest record that is also qualifying, if any;
  validate     02583, 02871, 02895 (first link is a table check, a later K20-20 record carries the digest) equal the
               midnight audit; 02830 (qualifying calls rely on a table check, the digest only in calls over 10 s);
  controls     on copies: a supporting link replaced by the first qualifying link, a wrong line, and an altered digest in
               a copied record are each rejected.
No producer, solver or checker is run.
Outputs: experiments/results/a25-01-auditable-table/archive_table_links.csv and links.json
Run from the repository root: python3 -m experiments.claude_a25_01_auditable_table
Written by Opus (Claude Opus 5.5) for todo.md task A25-01.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import tempfile

R = Path('experiments/results')
OUT = R / 'a25-01-auditable-table'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'u24-08-archive-table/archive_table.csv': '672d55a9a765384151bd3d036bc24598f7046e9f3c5bd0b3aee2a95cca5ca49d',
        't24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477',
        'cnf-opus-dec25-midnight-review/audit.json': '383510962d4297776c479dba57c650d308b945a758fa6e0cc1c99efaa8498522',
        'x251-php-table/w6/run.jsonl': '095f20990b226f8a8c320d096ee18bb085c2bfc25af7991616ee89af6524b87c'}
# the field that supports each call-level input class, by producing batch
SUPPORT = {'D17-01': ('$.sha256', 'digest', 'source digest written by the driver'),
           'R19-02': ('$.sha256', 'digest', 'source digest written by the driver'),
           'K20-20': ('$.exit.last_event.sha256', 'digest', "source digest in the worker's final event, kept by the driver"),
           'D17-02': ('$.id', 'ag1', "AG1 ledger id; the driver asserted the file's sha256 against the ledger before the call"),
           'S19-02': ('$.id', 'ag1', "AG1 ledger id; the driver asserted the file's sha256 against the ledger before the call"),
           'K20-21': ('$.name', 'r1908', "R19-08 manifest name; the driver asserted the file's sha256 against the manifest before the call"),
           'K20-22': ('$.id', 'w6', 'W6 id of a pooled call; the source digest is inside its witness, hashed later')}
TOKEN = re.compile(r'\.([A-Za-z0-9_]+)|\[(\d+)\]')


def raw(p, root=R):
    b = (root / p).read_bytes()
    if root == R and p in PINS:
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def split_link(link):
    """'file line N $.a[1].b [label]' or 'file $.a[1].b [label]' -> (file, line or None, path)"""
    link = link.split(' [', 1)[0]
    f, rest = link.split(' ', 1)
    line = None
    if rest.startswith('line '):
        _, n, rest = rest.split(' ', 2)
        line = int(n)
    assert rest.startswith('$'), link
    return f, line, rest


def get(o, path):
    assert TOKEN.sub('', path[1:]) == '', path
    for k, i in TOKEN.findall(path[1:]):
        o = o[k] if k else o[int(i)]
    return o


def resolve(link, root=R):
    f, line, path = split_link(link)
    b = raw(f, root)
    if line is not None:
        o = json.loads(b.splitlines()[line - 1])
    elif f.endswith('.jsonl'):
        o = [json.loads(x) for x in b.splitlines() if x.strip()]   # $[k] is the k-th record (U24-08's convention)
    else:
        o = json.loads(b)
    return get(o, path)


def join(position, field):
    """position 'file line N $' or 'file $.y[3]' plus a field '$.x.y' -> full link"""
    return position + field[1:]


def check_support(row, link, batch, root=R, ids=None):
    """the supporting value must identify this original: the full digest, or the table id the driver checked"""
    field, kind, _ = SUPPORT[batch]
    v = resolve(link, root)
    if kind == 'digest':
        return v == row['source']
    if kind in ('ag1', 'w6'):
        return v == row['id'] and ids.get(v) == row['source']
    if kind == 'r1908':
        return v == row['id'] == row['source'][:16]
    raise ValueError(kind)


def accepted(*a, **k):
    """a control: the link must resolve and pass; a missing field counts as rejected"""
    try:
        return check_support(*a, **k)
    except (KeyError, IndexError, TypeError):
        return False


def check_digest(row, link, root=R):
    """a strongest link with a digest path: input digests equal the source; witness digests are 64 hex characters"""
    v = resolve(link, root)
    return isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) is not None


def main():
    u08 = json.loads(raw('u24-08-archive-table/archive_table.json'))
    old_csv = raw('u24-08-archive-table/archive_table.csv').decode()
    rows = u08['rows']
    assert len(rows) == 312
    pos = json.loads(raw('t24-08-position-provenance/provenance.json'))['positions']
    assert len(pos) == 282
    at = {p['position']: p for p in pos}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, raw('x251-php-table/w6/run.jsonl').splitlines())}
    differ_audit = json.loads(raw('cnf-opus-dec25-midnight-review/audit.json'))['archive']['first_link_differs']

    # U24-08's CSV still holds the same first links
    old = {r['id']: r for r in csv.DictReader(io.StringIO(old_csv))}
    assert len(old) == 312

    out, checks = [], Counter()
    for r in rows:
        q = r['qualifying_records']
        assert old[r['id']]['first_qualifying_record'] == (q[0] if q else '')
        sup, sup_links = [], []
        if q:
            sup = [p for p in q if at[p]['input'] == r['qualifying_class']]
            assert sup, r['id']
            for p in sup:
                field = SUPPORT[at[p]['batch']][0]
                if at[p]['input_field']:
                    assert at[p]['input_field'].split(' ')[0] == field, (p, at[p]['input_field'])
                link = join(p, field)
                assert check_support(r, link, at[p]['batch'], ids=w6), link
                checks[SUPPORT[at[p]['batch']][1]] += 1
                sup_links.append(link)
        # strongest records: resolve the digest path where the link has one, and mark qualifying positions
        strong = []
        for s in r['strongest_records']:
            path = split_link(s)[2]
            bare = s.split(' [', 1)[0]
            qual = any(bare == p or bare.startswith(p + '.') or bare.startswith(p + '[') for p in q)
            direct = path.endswith('sha256')
            if direct:
                assert check_digest(r, s), s
                if r['strongest_class'].startswith('input digest'):
                    assert resolve(s) == r['source'], s
                checks['strongest digest'] += 1
            strong.append(dict(link=s, direct_digest=direct, qualifying=qual))
        first_strong_q = next((x['link'] for x in strong if x['qualifying']), '')
        out.append(dict(
            id=r['id'], source=r['source'], verdict=r['verdict'], timed=r['timed'], timing=r['timing'],
            qualifying_class=r['qualifying_class'], qualifying_records=q,
            first_qualifying_record=q[0] if q else None,
            supporting_records=sup_links,
            first_supporting_record=sup_links[0] if sup_links else None,
            supporting_field=SUPPORT[at[sup[0]]['batch']][2] if sup else None,
            first_link_supports=(sup[0] == q[0]) if q else None,
            strongest_class=r['strongest_class'], strongest_records=strong,
            first_strongest_record=r['strongest_records'][0],
            first_strongest_is_qualifying=strong[0]['qualifying'],
            first_qualifying_strongest_record=first_strong_q or None,
            notes=r['notes']))

    by = {x['id']: x for x in out}
    differ = {x['id']: x for x in out if x['first_link_supports'] is False}
    # the three cases of the midnight audit, exactly
    assert set(differ) == set(differ_audit), sorted(differ)
    for i, d in differ_audit.items():
        x = differ[i]
        assert x['first_qualifying_record'] == d['first']
        assert x['first_supporting_record'] == d['supporting'] + '.exit.last_event.sha256'
        assert x['qualifying_class'] == 'digest in own row' and x['strongest_class'] == 'input digest: producing row'
        assert x['first_strongest_is_qualifying']
    # 02830: qualifying calls rely on the table check; the digest is only in calls over 10 s
    c = by['02830']
    assert c['qualifying_class'] == 'pre-call table and check' and c['first_link_supports']
    assert [s.split(' $')[0] for s in c['supporting_records']] == [f's19-02-quiet/runs.jsonl line {n}' for n in (21, 22, 23)]
    assert c['strongest_class'] == 'input digest: producing row' and not c['first_qualifying_strongest_record']
    assert [s['link'].split(' [')[0] for s in c['strongest_records']] == [
        f'k20-20-exit-records/runs.jsonl line {n} $.exit.last_event.sha256' for n in (21, 22)]
    assert all('over 10 s' in s['link'] for s in c['strongest_records'])
    # 02582: qualifying table check; strongest from the untimed Dec 14 review
    c = by['02582']
    assert c['qualifying_class'] == 'pre-call table and check' and not c['first_strongest_is_qualifying']

    timed = [x for x in out if x['timed']]
    assert len(timed) == 215 and sum(len(x['qualifying_records']) for x in out) == 282
    nsup = sum(len(x['supporting_records']) for x in out)
    support_by_class = Counter()
    for x in timed:
        support_by_class[x['qualifying_class']] += len(x['supporting_records'])
    strongest_q = Counter((x['strongest_class'], x['first_strongest_is_qualifying']) for x in out)
    any_q = Counter(x['strongest_class'] for x in out if x['first_qualifying_strongest_record'])

    # controls on copies
    tmp = Path(tempfile.mkdtemp())
    try:
        controls = {}
        x = differ['02583']
        bad = join(x['first_qualifying_record'], '$.exit.last_event.sha256')
        ok = accepted(dict(source=x['source'], id=x['id']), bad, 'K20-20', ids=w6)
        controls['first_link_as_support'] = dict(link=bad, accepted=ok)
        assert not ok
        wrong = x['first_supporting_record'].replace('line 10 ', 'line 11 ')
        controls['wrong_line'] = dict(link=wrong, accepted=accepted(dict(source=x['source'], id=x['id']), wrong, 'K20-20', ids=w6))
        assert not controls['wrong_line']['accepted']
        f = 'k20-20-exit-records/runs.jsonl'
        (tmp / f).parent.mkdir(parents=True)
        shutil.copy(R / f, tmp / f)
        lines = (tmp / f).read_text().splitlines(keepends=True)
        lines[9] = lines[9].replace(x['source'], x['source'][::-1])
        (tmp / f).write_text(''.join(lines))
        controls['altered_digest_in_copy'] = dict(
            link=x['first_supporting_record'],
            accepted=accepted(dict(source=x['source'], id=x['id']), x['first_supporting_record'], 'K20-20', root=tmp, ids=w6))
        assert not controls['altered_digest_in_copy']['accepted']
        assert check_support(dict(source=x['source'], id=x['id']), x['first_supporting_record'], 'K20-20', ids=w6)
        # a table-check link for another original is rejected too
        s = by['02830']['supporting_records'][0]
        controls['other_original_table_id'] = dict(
            link=s, as_original='02582',
            accepted=accepted(dict(source=by['02582']['source'], id='02582'), s, 'S19-02', ids=w6))
        assert not controls['other_original_table_id']['accepted']
    finally:
        shutil.rmtree(tmp)

    summary = dict(
        originals=312, timed=len(timed), qualifying_positions=282, supporting_positions=nsup,
        supporting_by_class=dict(support_by_class), field_checks=dict(checks),
        first_link_differs={i: dict(first=differ[i]['first_qualifying_record'], supporting=differ[i]['first_supporting_record'])
                            for i in sorted(differ)},
        strongest_first_link_qualifying={f'{k} | {"qualifying" if q else "not qualifying"}': n for (k, q), n in sorted(strongest_q.items())},
        strongest_with_any_qualifying_record=dict(sorted(any_q.items())),
        controls=controls,
        u24_08_unchanged={k: PINS[k][:16] for k in PINS if k.startswith('u24-08')})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'links.json').write_text(json.dumps(dict(summary=summary, rows=out), indent=1, sort_keys=True) + '\n')
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(['id', 'source', 'verdict', 'timed', 'timing', 'qualifying_class', 'qualifying_records',
                'first_qualifying_record', 'first_link_supports_class', 'supporting_records', 'first_supporting_record',
                'supporting_field', 'strongest_class', 'strongest_records', 'first_strongest_record',
                'first_strongest_is_qualifying', 'first_qualifying_strongest_record', 'notes'])
    for x in out:
        w.writerow([x['id'], x['source'], x['verdict'], x['timed'], x['timing'] or '', x['qualifying_class'] or '',
                    len(x['qualifying_records']), x['first_qualifying_record'] or '',
                    '' if x['first_link_supports'] is None else x['first_link_supports'],
                    len(x['supporting_records']), x['first_supporting_record'] or '', x['supporting_field'] or '',
                    x['strongest_class'], len(x['strongest_records']), x['first_strongest_record'],
                    x['first_strongest_is_qualifying'], x['first_qualifying_strongest_record'] or '', ' | '.join(x['notes'])])
    (OUT / 'archive_table_links.csv').write_text(buf.getvalue())
    for k in PINS:
        raw(k)
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
