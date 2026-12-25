"""B25-03: inventory every input, model, certificate and proof location read by the accepted Dec 24 noon replay of all
312 originals, and compare it with the 45 deposit files named by I22-05.
The Dec 24 noon review's checker pass has three parts (2026-12-24-noon-review.md, 'What survives replay'):
  dec23    the Dec 23 noon replay.py main(): one answer per original with a call record (258), read from the last I22-05
           location of each role or from the Dec 14 container;
  extra    the Dec 24 noon check_reviews.py: nine Dec 14 trials, the Dec 16 cold runs and one Dec 16 noon model for each of
           38 further SAT originals (54 checks);
  proofs   the Dec 16 noon check_saved.check(): twelve bare RUP proofs on their own source bytes.
Method: the two replay scripts are executed unchanged, in this process, with two substitutions only. Every read of a
deposit (payload() and archive() of the Dec 23 replay, shared by check_reviews.py through runpy) is logged with its file,
member and sha256, and subprocess.run answers each checker call with the checker's success output instead of running
it. Every hash assertion of verify() still runs on the bytes read. The printed outputs must equal the committed
replay.json and extra.json byte for byte, which shows the same records were followed. The proof part reads the paths that
check() reads and asserts the digests of proof-audit.jsonl. No checker, producer or solver is run; acceptance rests on
the pinned review outputs.
Comparison: the files read are compared with I22-05's 45 files (paths), and every role digest read outside them is looked
up by content in the 45 (identical bytes at another path, or bytes held only outside I22-05). I22-05's own references for
each original are compared with the replayed roles.
Output: experiments/results/b25-03-replay-inventory/inventory.json
Run from the repository root: python3 -m experiments.claude_b25_03_replay_inventory
Written by Opus (Claude Opus 5.5) for todo.md task B25-03.
"""
from collections import Counter, defaultdict
import contextlib
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'b25-03-replay-inventory'
DEC23 = R / 'cnf-opus-dec23-noon-review/replay.py'
EXTRA = R / 'cnf-opus-dec24-noon-review/check_reviews.py'
NOON16 = R / 'cnf-opus-dec16-noon'
PINS = {'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec24-noon-review/extra.json': 'eaa4888b4ac3bcce80fce6e2d054d5bef4968d775ea22c96534253473a699574',
        'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec16-noon/proof-checks.json': 'cfab529b5865229e5e0388120e864bced1ff0653b9bede5e335aaed59d2ce249',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rel(p):
    return str(Path(p)).removeprefix(str(R) + '/').removeprefix('experiments/results/')


class Log(dict):
    """an archive's member map that logs every member read"""
    def __init__(self, data, path, log):
        super().__init__(data)
        self.path, self.log = path, log

    def __getitem__(self, k):
        v = super().__getitem__(k)
        self.log.append((rel(self.path), k, sha256(v).hexdigest()))
        return v


def fake_run(args, **kw):
    """the checker's success output, in the form each replay asserts"""
    name = Path(args[2]).name
    if name == 'verify_model.py' or name == 'verify_certificate_v4.py':
        out = json.dumps({'verified': True}) + '\n' + json.dumps({'total': 1, 'failed': 0}) + '\n'
    else:
        assert name.startswith('verify_certificate_v1'), name
        out = 'ACCEPT\n'
    return subprocess.CompletedProcess(args, 0, out, '')


def follow():
    """run the two replay scripts with logged reads; return the role reads per verified record"""
    g = runpy.run_path(str(DEC23))
    mod = g['main'].__globals__
    log, records = [], []
    original_archive, original_payload, original_verify = mod['archive'], mod['payload'], mod['verify']

    def archive(path):
        return Log(original_archive(path), path, log)

    def payload(path):
        file, sep, member = path.partition('!')
        if sep:
            return archive(file)[member]
        b = original_payload(path)
        log.append((rel(file), None, sha256(b).hexdigest()))
        return b

    def verify(h, label, bodies, expected, version='v11'):
        res = original_verify(h, label, bodies, expected, version)
        reads = {}
        for role, d in expected.items():
            hits = [(f, m) for f, m, x in log if x == d]
            assert hits, (h, role)
            reads[role] = dict(sha256=d, file=hits[-1][0], member=hits[-1][1])
        records.append(dict(source=h, label=label, verifier=res['verifier'], roles=reads))
        return res

    mod['archive'], mod['payload'], mod['verify'] = archive, payload, verify
    real_run, real_run_path = subprocess.run, runpy.run_path
    subprocess.run = fake_run
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            mod['main']()
        assert buf.getvalue().encode() == raw('cnf-opus-dec23-noon-review/replay.json')
        dec23 = [dict(r, part='dec23') for r in records]
        records.clear()

        # check_reviews.py loads the Dec 23 replay with runpy; hand it the logged namespace
        runpy.run_path = lambda p, *a, **k: mod if Path(p) == DEC23 else real_run_path(p, *a, **k)
        v4 = []

        def run(args, **kw):
            if Path(args[2]).name == 'verify_certificate_v4.py':
                tmp = Path(kw['cwd'])
                cnf, cert = (tmp / 'w.cnf').read_bytes(), (tmp / 'w.cert.json').read_bytes()
                src = sha256(cnf).hexdigest()
                roles = {}
                for role, d in (('cnf', src), ('cert.json', sha256(cert).hexdigest())):
                    f, m = [(f, m) for f, m, x in log if x == d][-1]
                    roles[role] = dict(sha256=d, file=f, member=m)
                v4.append(dict(source=src, label='UNSAT', verifier='verify_certificate_v4.py', part='extra', roles=roles))
            return fake_run(args, **kw)
        subprocess.run = run
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            real_run_path(str(EXTRA), run_name='__main__')
        assert buf.getvalue().encode() == raw('cnf-opus-dec24-noon-review/extra.json')
    finally:
        subprocess.run, runpy.run_path = real_run, real_run_path
        mod['archive'], mod['payload'], mod['verify'] = original_archive, original_payload, original_verify
    extra = [dict(r, part='extra') for r in records]
    extra += v4                             # the v4 certificate checks bypass verify(); bound at the checker call
    log.clear()

    proofs = []
    for line in raw('cnf-opus-dec16-noon/proof-audit.jsonl').decode().splitlines():
        row = json.loads(line)
        cnf = (NOON16 / 'proofs' / (row['id'] + '.cnf')).read_bytes()
        rup = gzip.decompress((NOON16 / 'proofs' / (row['id'] + '.rup.gz')).read_bytes())
        assert sha256(cnf).hexdigest() == row['sha256'] and sha256(rup).hexdigest() == row['proof_sha256']
        proofs.append(dict(source=row['sha256'], label='UNSAT', verifier='check_saved.check (check_rup)', part='proofs',
                           roles=dict(cnf=dict(sha256=row['sha256'], file=rel(NOON16 / 'proofs' / (row['id'] + '.cnf')), member=None),
                                      rup=dict(sha256=row['proof_sha256'], file=rel(NOON16 / 'proofs' / (row['id'] + '.rup.gz')), member=None))))
    checks = json.loads(raw('cnf-opus-dec16-noon/proof-checks.json'))
    assert sorted(c['sha256'] for c in checks) == sorted(p['source'] for p in proofs) and len(proofs) == 12
    assert all(c['positive'] and c['sat_control_rejected'] and c['bare_empty_rejected'] for c in checks)
    return dec23, extra, proofs


def bodies_of(path):
    p = R / path
    if p.name.endswith(('.tar.gz', '.tgz', '.tar')):
        with tarfile.open(p) as t:
            for m in t:
                if m.isfile():
                    b = t.extractfile(m).read()
                    yield m.name, gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b
    else:
        b = p.read_bytes()
        yield None, gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b


def main():
    dec23, extra, proofs = follow()
    assert len(dec23) == 258 and len(extra) == 54 and len(proofs) == 12
    archive = {r['source']: r for r in json.loads(raw('u24-08-archive-table/archive_table.json'))['rows']}
    records = dec23 + extra + proofs
    for r in records:
        assert archive[r['source']]['verdict'] == r['label']
    sources = {r['source'] for r in records}
    assert sources == archive.keys() and len(sources) == 312

    index = json.loads(raw('i22-05-aggregate-index/index.json'))['rows']
    f45 = sorted({rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index for x in r['refs']
                  for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(f45) == 45
    i22 = defaultdict(set)                   # source -> every role digest I22-05 references
    for r in index:
        for x in r['refs']:
            i22[r['source']] |= set(x['roles'].values())
    read_files = sorted({role['file'] for r in records for role in r['roles'].values()})
    additional = [f for f in read_files if f not in f45]
    assert not additional                    # every file the replay reads is one of the 45
    tracked = subprocess.run(['git', 'ls-files', '--error-unmatch', *[str(R / f) for f in f45]],
                             capture_output=True, text=True)
    assert tracked.returncode == 0 and len(tracked.stdout.split()) == 45   # all 45 are tracked files

    # the content of all 45 files: digest -> every (file, member) holding those bytes
    content = defaultdict(set)
    for f in f45:
        for m, b in bodies_of(f):
            content[sha256(b).hexdigest()].add((f, m))
    loc45 = defaultdict(set)                 # digest -> the (file, member) paths I22-05 lists for it
    for r in index:
        for x in r['refs']:
            for role, locs in x.get('deposits', {}).items():
                for loc in locs:
                    f, _, m = loc.removesuffix(' (gzip)').partition('!')
                    loc45[x['roles'][role]].add((rel(f), m or None))
    for d, ps in loc45.items():
        assert ps <= content[d], d          # every listed path holds the listed bytes

    rows, cls = [], Counter()
    per_source = defaultdict(list)
    for r in records:
        per_source[r['source']].append(r)
    read_digests = set()
    for src in sorted(sources, key=lambda s: archive[s]['id']):
        reads = []
        for r in per_source[src]:
            for role, x in sorted(r['roles'].items()):
                path = (x['file'], x['member'])
                assert path in content[x['sha256']]  # the bytes read are where the log says
                read_digests.add(x['sha256'])
                where = ('I22-05 path' if path in loc45[x['sha256']] else
                         'path not in I22-05, identical bytes at an I22-05 path' if loc45[x['sha256']] else
                         'path not in I22-05, digest not in I22-05')
                cls[where] += 1
                reads.append(dict(part=r['part'], verifier=r['verifier'], role=role, sha256=x['sha256'], file=x['file'],
                                  member=x['member'], where=where, digest_in_i22_05_refs=x['sha256'] in i22[src],
                                  other_paths_same_bytes=sorted(f'{f}!{m}' if m else f for f, m in content[x['sha256']] - {path})))
        kinds = {x['where'] for x in reads}
        rows.append(dict(id=archive[src]['id'], source=src, verdict=archive[src]['verdict'], checks=len(per_source[src]),
                         parts=sorted({r['part'] for r in per_source[src]}), reads=reads,
                         status='every read at an I22-05 path' if kinds == {'I22-05 path'} else
                         'some read at a path and digest I22-05 does not list'))
    status = Counter(r['status'] for r in rows)
    unindexed = [r for r in rows if r['status'] != 'every read at an I22-05 path']
    unindexed_roles = sorted({(r['id'], x['role'], x['sha256'], x['member']) for r in unindexed for x in r['reads']
                              if x['where'] != 'I22-05 path'})
    # the same bytes read at several paths, and paths with the same bytes elsewhere
    paths_per_digest = defaultdict(set)
    for r in rows:
        for x in r['reads']:
            paths_per_digest[x['sha256']].add((x['file'], x['member']))
    multi = {d: sorted(f'{f}!{m}' if m else f for f, m in ps) for d, ps in paths_per_digest.items() if len(ps) > 1}
    copies_elsewhere = sum(1 for d in read_digests if len(content[d]) > 1)
    # the I22-05 files the replay never reads, by content
    unread = []
    for f in f45:
        if f in read_files:
            continue
        ds = {d for d, ps in content.items() if any(p[0] == f for p in ps)}
        unread.append(dict(file=f, digests=len(ds), read_by_replay_at_another_path=len(ds & read_digests),
                           not_read_anywhere=len(ds - read_digests)))
    summary = dict(
        originals=len(rows), verdicts=dict(Counter(r['verdict'] for r in rows)),
        checks=dict(dec23=len(dec23), extra=len(extra), proofs=len(proofs)),
        role_reads=sum(cls.values()), distinct_digests_read=len(read_digests), reads_by_location=dict(cls),
        originals_by_status=dict(status),
        unindexed=dict(originals=sorted(r['id'] for r in unindexed),
                       roles=[dict(id=i, role=ro, sha256=d, member=m) for i, ro, d, m in unindexed_roles]),
        digests_read_at_several_paths=multi, read_digests_with_identical_bytes_elsewhere_in_45=copies_elsewhere,
        files_read=len(read_files), i22_05_files=45, additional_files=additional, i22_05_files_not_read=unread,
        replay_outputs_reproduced=['cnf-opus-dec23-noon-review/replay.json', 'cnf-opus-dec24-noon-review/extra.json'])
    out = dict(summary=summary, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'inventory.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
