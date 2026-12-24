"""A25-02: define and check the record links of the archive table (U24-08) from the tracked files.
Inputs (read only, pinned): U24-08's archive_table.json (618 strongest links on 312 originals, 282 qualifying links);
T24-08's positions (producer tags); the noon review's 40 witness matches; the midnight audit's link counts; the identity
tables W6, AG1's ledger, R19-08's and V20-20's manifests; every producer record a link names.
  conventions  'file line N $<path>': line N (from 1) of a JSONL file, then a path in that record;
               'file $[k]<path>' on a JSONL file: the k-th non-blank record (from 0);
               'file $<path>' on a JSON file: a path from the root; '.key' is an object key (arm names such as .v7k23
               are keys), '[k]' a list index (from 0); ' [run call, note]' after the path is a label, not part of it;
  direct       145 input-digest links resolve to the full source digest; 40 witness-digest links resolve to the digest
               of the noon review's match for the labelled call, whose source is the original;
  indirect     433 links point to a call record without a digest: for each, the identity field actually read (on the
               record or on its enclosing row), the table that maps it to a digest, and the result: resolved (the table's
               digest is the source and the record's call equals the label) or unresolved (no table: K20-13 short labels);
  qualifying   282 positions: the record exists, its identity fields reproduce T24-08's producer tag, and the table (or
               its own digest field) gives the source;
  controls     on copies: a wrong line, a sibling-arm key, two sibling lines swapped in a copied log, and a sibling arm
               in a copied row are rejected; identical sibling witness digests are reported as indistinguishable.
No producer, solver or checker is run.
Output: experiments/results/a25-02-record-links/links.json
Run from the repository root: python3 -m experiments.claude_a25_02_record_links
Written by Opus (Claude Opus 5.5) for todo.md task A25-02.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tempfile

from experiments.claude_a25_01_auditable_table import split_link

R = Path('experiments/results')
OUT = R / 'a25-02-record-links'
W6, AG1 = 'x251-php-table/w6/run.jsonl', 'ag1-complement-ledger/ledger.jsonl'
R1908, V2020 = 'r19-08-skyscrapers9/manifest.json', 'v20-20-langford/manifest.json'
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        't24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477',
        'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
        'cnf-opus-dec25-midnight-review/audit.json': '383510962d4297776c479dba57c650d308b945a758fa6e0cc1c99efaa8498522',
        W6: '095f20990b226f8a8c320d096ee18bb085c2bfc25af7991616ee89af6524b87c',
        AG1: 'f1875191d2ce5759a6ff59520de25183b1fdb3f48baf7e9251680528f34fc73f'}


TOKEN = re.compile(r'\.([A-Za-z0-9_-]+)|\[(\d+)\]')   # keys may contain '-' ($.T19-23[0])


def get(o, path):
    assert path.startswith('$') and TOKEN.sub('', path[1:]) == '', path
    for k, i in TOKEN.findall(path[1:]):
        o = o[k] if k else o[int(i)]
    return o


class Files:
    """read-only access to the tracked records, or to copies under another root"""
    def __init__(self, root=R):
        self.root, self.cache = root, {}

    def raw(self, p):
        if p not in self.cache:
            b = (self.root / p).read_bytes()
            if self.root == R and p in PINS:
                assert sha256(b).hexdigest() == PINS[p], p
            self.cache[p] = b
        return self.cache[p]

    def doc(self, f, line=None):
        b = self.raw(f)
        if line is not None:
            return json.loads(b.splitlines()[line - 1])
        if f.endswith('.jsonl'):
            return [json.loads(x) for x in b.splitlines() if x.strip()]
        return json.loads(b)


def tables(fs):
    return {'W6': {r['id']: r['bytes_sha256'] for r in fs.doc(W6)},
            'AG1 ledger': {r['id']: r['sha256'] for r in fs.doc(AG1)},
            'R19-08 manifest': {m['name']: m['sha256'] for m in fs.doc(R1908)},
            'V20-20 manifest': {m['name']: m['sha256'] for m in fs.doc(V2020)}}


# did the producer hash the input against the table before the call? (S24-04 / T24-08, code asserted there)
HASHED = {'s19-02-quiet/runs.jsonl': True, 'd17-02-budget/runs.jsonl': True, 'k20-20-exit-records/runs.jsonl': True,
          'aj11-quiet-remainder/run.json': True, 'z20-23-quiet-batch/run.json': True, 'k20-21-r1908-fresh/run.json': True,
          'd17-01-ag1-repeats/runs.jsonl': True, 'r19-02-low-load/runs.jsonl': True,
          'k20-22-replay-cpu/run.json': False, 'y20-18-c7-union/run.json': False, 't19-15-23/run.json': False,
          'k20-13-base-gate/run.json': False}


def parent(path):
    """'$.rows[3].v7k23' -> ('$.rows[3]', 'v7k23')"""
    i = path.rfind('.')
    return path[:i], path[i + 1:]


def identity(fs, tab, f, line, path):
    """the identity fields of the call record at (f, line, path): which fields were read, the call tag they make, the
    table that maps them to a digest and that digest (None when no table exists)"""
    node = get(fs.doc(f, line), path)
    if f in ('s19-02-quiet/runs.jsonl', 'd17-02-budget/runs.jsonl', 'k20-20-exit-records/runs.jsonl'):
        return dict(fields=['$.id', '$.arm'], call=f"{node['id']}__{node['arm']}", table='AG1 ledger',
                    digest=tab['AG1 ledger'].get(node['id']))
    if f in ('d17-01-ag1-repeats/runs.jsonl', 'r19-02-low-load/runs.jsonl'):
        return dict(fields=['$.sha256', '$.id', '$.pair', '$.arm'], call=f"{node['id']}_p{node['pair']}_{node['arm']}",
                    table='own field $.sha256', digest=node['sha256'])
    if f in ('k20-22-replay-cpu/run.json', 'y20-18-c7-union/run.json'):
        return dict(fields=[path + '.id'], call=node['id'], table='W6', digest=tab['W6'].get(node['id']))
    if f == 'aj11-quiet-remainder/run.json':
        up, arm = parent(path)
        row = get(fs.doc(f), up)
        assert isinstance(node, dict) and arm in row['ag1']
        return dict(fields=[up + '.id', f'{up}.<arm> (arm key: {arm})'], call=f"{row['id']}__{arm}", table='AG1 ledger',
                    digest=tab['AG1 ledger'].get(row['id']))
    if f == 'z20-23-quiet-batch/run.json':
        assert path.startswith('$.w2011.calls[')
        batch = get(fs.doc(f), '$.w2011')
        j = int(path[len('$.w2011.calls['):-1])
        return dict(fields=['$.w2011.source', f'{path} (list index)'], call=f"n{batch['n']}_{j}", table='V20-20 manifest',
                    digest=tab['V20-20 manifest'].get(batch['source']))
    if f == 'k20-21-r1908-fresh/run.json':
        return dict(fields=[path + '.name', path + '.run'], call=f"{node['name']}_{node['run']}", table='R19-08 manifest',
                    digest=tab['R19-08 manifest'].get(node['name']))
    if f == 't19-15-23/run.json':
        return dict(fields=[path + '.id', path + '.run'], call=f"{node['id']}_{node['run']}",
                    table='W6 (intended path w6/src/<id>.cnf, not hashed at launch)', digest=tab['W6'].get(node['id']))
    if f == 'k20-13-base-gate/run.json':
        return dict(fields=[path + '.name'], call=f"ak6_{node['name']}", table=None, digest=None)
    raise ValueError(f)


def shape(fields):
    return ' + '.join(re.sub(r' \(arm key: \w+\)', ' (arm key)', re.sub(r'\[\d+\]', '[k]', x)) for x in fields)


def label(link):
    """' [run call, note]' -> (run, call)"""
    lab = link.split(' [', 1)[1].rstrip(']')
    head = lab.split(', ')[0]
    run, call = head.rsplit(' ', 1)
    return run, call


def check_indirect(fs, tab, link, source):
    f, line, path = split_link(link)
    try:
        i = identity(fs, tab, f, line, path)
    except (KeyError, IndexError, TypeError, AssertionError):
        return dict(ok=False, why='record or identity field missing')
    run, call = label(link)
    if i['table'] is None:
        return dict(i, ok=None, why='no table maps this name to a digest' if i['call'] == call else 'call differs from label')
    if i['call'] != call:
        return dict(i, ok=False, why='call differs from label')
    return dict(i, ok=i['digest'] == source, why=None if i['digest'] == source else 'table digest differs from source')


def check_direct(fs, link, source, kind, matches):
    f, line, path = split_link(link)
    try:
        v = get(fs.doc(f, line), path)
    except (KeyError, IndexError, TypeError):
        return dict(ok=False, why='field missing')
    if kind == 'input':
        return dict(field=path, ok=v == source)
    run, call = label(link)
    m = matches.get((run, call))
    return dict(field=path, ok=m is not None and m['source'] == source and v == m['digest'])


def main():
    fs = Files()
    tab = tables(fs)
    u08 = json.loads(fs.raw('u24-08-archive-table/archive_table.json'))['rows']
    pos = {p['position']: p for p in json.loads(fs.raw('t24-08-position-provenance/provenance.json'))['positions']}
    noon = json.loads(fs.raw('cnf-opus-dec24-noon-review/audit.json'))['matches']
    matches = {(m['run'], m['call']): m for m in noon}
    assert len(matches) == len(noon) == 40
    mid = json.loads(fs.raw('cnf-opus-dec25-midnight-review/audit.json'))['archive']['strongest_links']

    strongest, kinds, unresolved = [], Counter(), []
    for r in u08:
        for s in r['strongest_records']:
            path = split_link(s)[2]
            if path.endswith('sha256'):
                kind = 'input' if r['strongest_class'].startswith('input digest') else 'witness'
                c = check_direct(fs, s, r['source'], kind, matches)
                assert c['ok'], s
            else:
                kind = 'indirect'
                c = check_indirect(fs, tab, s, r['source'])
                assert c['ok'] is not False, (s, c)
                if c['ok'] is None:
                    unresolved.append(dict(id=r['id'], link=s, field=c['fields'][0], why=c['why']))
            kinds[kind] += 1
            strongest.append(dict(id=r['id'], link=s, kind=kind, **{k: v for k, v in c.items() if k not in ('digest',)}))
    assert len(strongest) == 618 and dict(kinds) == mid, (kinds, mid)
    assert len(unresolved) == 5 and {u['id'] for u in unresolved} == {r['id'] for r in u08 if r['strongest_class'] == 'neither: short label'}

    # the field actually read for each indirect group
    groups = Counter()
    for s in strongest:
        if s['kind'] == 'indirect':
            f = s['link'].split(' ')[0]
            groups[(f, shape(s['fields']), s['table'] or 'none (unresolved)')] += 1
    indirect_fields = [dict(file=f, fields=fl, table=t, links=n, input_hashed_against_table_before_call=HASHED[f])
                        for (f, fl, t), n in sorted(groups.items())]
    assert sum(g['links'] for g in indirect_fields) == 433

    # the 282 qualifying links
    qual, qrules = [], Counter()
    for r in u08:
        for p in r['qualifying_records']:
            f, line, path = split_link(p)
            i = identity(fs, tab, f, line, path)
            t = pos[p]
            assert i['call'] == t['producer_tag'], (p, i['call'], t['producer_tag'])
            assert i['digest'] == r['source'] == t['source'], p
            qrules[(t['batch'], shape(i['fields']), i['table'])] += 1
            qual.append(dict(id=r['id'], link=p, call=i['call'], fields=i['fields'], table=i['table']))
    assert len(qual) == 282
    qfile = {pos[q['link']]['batch']: q['link'].split(' ')[0] for q in qual}
    qualifying_fields = [dict(batch=b, fields=fl, table=t, links=n, input_hashed_before_call=HASHED[qfile[b]])
                         for (b, fl, t), n in sorted(qrules.items())]

    # controls on copies
    controls = {}
    s19 = next(s for s in strongest if s['link'].startswith('s19-02-quiet/runs.jsonl line 1 $ '))
    src = next(r['source'] for r in u08 if r['id'] == s19['id'])
    wrong = s19['link'].replace('line 1 $', 'line 4 $')
    controls['wrong_line'] = dict(link=wrong, result=check_indirect(fs, tab, wrong, src))
    aj = next(s for s in strongest if s['link'].startswith('aj11-quiet-remainder/run.json $.rows[0].v7k23 '))
    src_aj = next(r['source'] for r in u08 if r['id'] == aj['id'])
    sib = aj['link'].replace('.v7k23 [', '.v7k25 [', 1)
    controls['sibling_arm_key'] = dict(link=sib, result=check_indirect(fs, tab, sib, src_aj))
    tmp = Path(tempfile.mkdtemp())
    try:
        f = 's19-02-quiet/runs.jsonl'
        (tmp / f).parent.mkdir(parents=True)
        lines = (R / f).read_bytes().splitlines(keepends=True)
        lines[0], lines[1] = lines[1], lines[0]
        (tmp / f).write_bytes(b''.join(lines))
        cp = Files(tmp)
        controls['sibling_lines_swapped_in_copy'] = dict(link=s19['link'], result=check_indirect(cp, tables(fs), s19['link'], src))
        f = 'aj11-quiet-remainder/run.json'
        (tmp / f).parent.mkdir(parents=True)
        d = json.loads((R / f).read_bytes())
        d['rows'][0]['v7k23'], d['rows'][0]['v7k25'] = d['rows'][0]['v7k25'], d['rows'][0]['v7k23']
        del d['rows'][0]['v7k23']
        (tmp / f).write_text(json.dumps(d))
        controls['sibling_arm_removed_in_copy'] = dict(link=aj['link'], result=check_indirect(Files(tmp), tables(fs), aj['link'], src_aj))
    finally:
        shutil.rmtree(tmp)
    for k, v in controls.items():
        assert v['result']['ok'] is False, k
        v['result'] = {x: y for x, y in v['result'].items() if x in ('ok', 'why', 'call')}
    assert check_indirect(fs, tab, s19['link'], src)['ok'] and check_indirect(fs, tab, aj['link'], src_aj)['ok']
    # sibling witness arms with the same digest cannot be told apart by the digest
    w = [s for s in strongest if s['kind'] == 'witness']
    same = Counter()
    for s in w:
        run, call = label(s['link'])
        same[(run, call.split('__')[0], matches[(run, call)]['digest'])] += 1
    shared = [dict(run=k[0], id=k[1], digest=k[2][:16], arms=n) for k, n in sorted(same.items()) if n > 1]
    controls['sibling_witness_with_equal_digest'] = dict(
        cases=shared, reading='the arm key in the path and the label must agree; a copy that exchanged two such arms '
                              'would still resolve to the same bytes, so the exchange is undetectable and immaterial')

    out = dict(
        conventions={
            'file line N $<path>': 'line N of a JSONL file, counted from 1, then a path inside that record',
            'file $[k]<path> (JSONL)': 'the k-th non-blank record of a JSONL file, counted from 0',
            'file $<path> (JSON)': 'a path from the document root',
            '.key': 'an object key; arm names such as .v7k23, .v7j are keys',
            '[k]': 'a list index, counted from 0',
            ' [run call, note]': 'a label after the path, not part of it; the call must equal the record\'s identity'},
        strongest=dict(total=len(strongest), kinds=dict(kinds), midnight=mid, unresolved=unresolved,
                       indirect_fields=indirect_fields),
        qualifying=dict(total=len(qual), fields=qualifying_fields),
        controls=controls, links=dict(strongest=strongest, qualifying=qual))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'links.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'links'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
