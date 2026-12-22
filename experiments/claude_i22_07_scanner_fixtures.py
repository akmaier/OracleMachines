"""I22-07: H22-04's archive scanner run on inert fixtures at its stated boundaries (no rescan of the repository).
The scanner's own functions are imported unchanged (experiments.claude_h22_04_x253_scope: scan_file, resolve_sidecar)
and pointed at fixture files in a temporary directory; its wanted-digest set is replaced by the fixtures' source digest.
Every fixture holds the same inert content -- a small DIMACS source S and a witness JSON {format: oracle-model-1 /
oracle-cert-1, cnf_sha256: sha256(S)} -- packaged differently. Per fixture: what the stated boundary says should happen,
what scan_file returned (hit kinds, error) and the class:
  found              witness hit (and source-bytes hit where S is a stream of its own)
  downgraded         the digest is seen only as a mention: the witness is not recognised, no error is recorded
  silent skip        nothing at all is reported although the witness is inside
  exception          the scanner records an error for the file (it does not crash)
  ambiguous          resolve_sidecar picks one of several same-basename sidecars without saying so
Groups: filename filters (.json / .json.gz / .jsonl / .txt / no extension; tar and zip members), digest-named members
(tar vs zip), size thresholds (JSON of 64 MiB and of 64 MiB + 1 byte; a digest across the 4 MiB read boundary),
nested members (tar in tar, zip in tar, gzip in tar, uncompressed .tar as a plain file), valid gzip with invalid JSON
(truncated, non-UTF-8, BOM, uppercase hex), corrupt containers, and same-basename sidecars in one archive.
Output: experiments/results/i22-07-scanner-fixtures/fixtures.json.
Run from the repository root: python3 -m experiments.claude_i22_07_scanner_fixtures
Written by Opus (Claude Opus 5.5) for todo.md task I22-07.
"""
from collections import Counter
import bz2
import gzip
import re
import subprocess
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile
import tempfile
import zipfile

import experiments.claude_h22_04_x253_scope as H

OUT = Path('experiments/results/i22-07-scanner-fixtures')
S = b'p cnf 3 2\n1 -2 0\n2 3 0\n'
D = sha256(S).hexdigest()
MODEL = json.dumps(dict(format='oracle-model-1', cnf_sha256=D, true=[1, 2])).encode()
CERT = json.dumps(dict(format='oracle-cert-1', cnf_sha256=D, kind='rup', proof='w.rup')).encode()


def tar_bytes(members, gz=True):
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode='w:gz' if gz else 'w') as tf:
        for n, b in members:
            ti = tarfile.TarInfo(n)
            ti.size = len(b)
            tf.addfile(ti, io.BytesIO(b))
    return bio.getvalue()


def zip_bytes(members, deflate=False):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, 'w', zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED) as z:
        for n, b in members:
            z.writestr(n, b)
    return bio.getvalue()


def pad_json(total):
    """a witness JSON of exactly `total` bytes (padding field after the witness keys)"""
    head = json.dumps(dict(format='oracle-model-1', cnf_sha256=D, true=[1, 2]))[:-1] + ', "pad": "'
    tail = '"}'
    return (head + 'x' * (total - len(head) - len(tail)) + tail).encode()


def fixtures():
    big = 64 << 20
    mid = bytearray(b' ' * (H.CHUNK + 100))
    off = H.CHUNK - 32
    mid[off:off + 64] = D.encode()
    return [
        # group, name, file name, bytes, stated expectation
        ('filename filter', 'plain .json witness', 'w.model.json', MODEL, 'found'),
        ('filename filter', 'plain .cert.json + .rup sidecar', 'w.cert.json', CERT, 'found'),
        ('filename filter', 'plain .json.gz witness', 'w.model.json.gz', gzip.compress(MODEL), 'found'),
        ('filename filter', 'witness nested inside a JSON object (rows: [witness])', 'n.model.json', json.dumps(dict(rows=[json.loads(MODEL)])).encode(), 'downgraded'),
        ('filename filter', 'plain .jsonl with the witness as a line', 'w.jsonl', MODEL + b'\n', 'downgraded'),
        ('filename filter', 'plain .txt with witness bytes', 'w.txt', MODEL, 'downgraded'),
        ('filename filter', 'plain file without extension', 'w', MODEL, 'downgraded'),
        ('filename filter', 'tar member .model.json', 'a.tar.gz', tar_bytes([('w.model.json', MODEL), ('w.cnf', S)]), 'found'),
        ('filename filter', 'tar member .model (no .json)', 'b.tar.gz', tar_bytes([('w.model', MODEL), ('w.cnf', S)]), 'downgraded'),
        ('filename filter', 'tgz extension', 'c.tgz', tar_bytes([('w.model.json', MODEL), ('w.cnf', S)]), 'found'),
        ('filename filter', 'zip member .model.json', 'd.zip', zip_bytes([('w.model.json', MODEL), ('w.cnf', S)]), 'found'),
        ('filename filter', 'tar.bz2 (not a scanned extension)', 'e.tar.bz2', bz2.compress(tar_bytes([('w.model.json', MODEL), ('w.cnf', S)], gz=False)), 'silent skip'),
        ('digest-named member', 'tar member named by its 64-hex digest', 'f.tar.gz', tar_bytes([(sha256(MODEL).hexdigest(), MODEL), (D, S)]), 'found'),
        ('digest-named member', 'zip member named by its 64-hex digest', 'g.zip', zip_bytes([(sha256(MODEL).hexdigest(), MODEL), (D, S)]), 'downgraded'),
        ('digest-named member', 'tar member named digest.json.gz (gzip inside tar)', 'h.tar.gz', tar_bytes([(sha256(MODEL).hexdigest() + '.json.gz', gzip.compress(MODEL))]), 'silent skip'),
        ('size threshold', 'JSON of exactly 64 MiB', 'big64.model.json', pad_json(big), 'found'),
        ('size threshold', 'JSON of 64 MiB + 1 byte', 'big65.model.json', pad_json(big + 1), 'downgraded'),
        ('size threshold', 'digest across the 4 MiB read boundary', 'mid.txt', bytes(mid), 'mention'),
        ('nested member', 'tar.gz inside tar.gz', 'n1.tar.gz', tar_bytes([('inner.tar.gz', tar_bytes([('w.model.json', MODEL), ('w.cnf', S)]))]), 'silent skip'),
        ('nested member', 'stored zip inside tar.gz', 'n2.tar.gz', tar_bytes([('inner.zip', zip_bytes([('w.model.json', MODEL)]))]), 'downgraded'),
        ('nested member', 'deflated zip inside tar.gz', 'n2d.tar.gz', tar_bytes([('inner.zip', zip_bytes([('w.model.json', MODEL)], deflate=True))]), 'silent skip'),
        ('nested member', 'uncompressed .tar as a plain file', 'n3.tar', tar_bytes([('w.model.json', MODEL), ('w.cnf', S)], gz=False), 'downgraded'),
        ('nested member', 'json.gz member inside tar.gz', 'n4.tar.gz', tar_bytes([('w.model.json.gz', gzip.compress(MODEL))]), 'silent skip'),
        ('invalid JSON in valid gzip', 'truncated JSON', 'j1.model.json.gz', gzip.compress(MODEL[:-5]), 'downgraded'),
        ('invalid JSON in valid gzip', 'non-UTF-8 byte inside JSON', 'j2.model.json.gz', gzip.compress(MODEL[:-1] + b', "x": "\xff"}'), 'downgraded'),
        ('invalid JSON in valid gzip', 'UTF-8 BOM before JSON', 'j3.model.json.gz', gzip.compress(b'\xef\xbb\xbf' + MODEL), 'found'),
        ('invalid JSON in valid gzip', 'top-level JSON list', 'j4.model.json.gz', gzip.compress(b'[' + MODEL + b']'), 'downgraded'),
        ('invalid JSON in valid gzip', 'digest in upper case', 'j5.model.json.gz', gzip.compress(MODEL.replace(D.encode(), D.upper().encode())), 'silent skip'),
        ('corrupt container', 'gzip truncated', 'k1.model.json.gz', gzip.compress(MODEL)[:20], 'exception'),
        ('corrupt container', 'tar.gz truncated after the first member', 'k2.tar.gz', tar_bytes([('w.model.json', MODEL), ('w.cnf', S * 2000)])[:-200], 'exception'),
        ('corrupt container', 'zip with a damaged central directory', 'k3.zip', zip_bytes([('w.model.json', MODEL)])[:-10], 'exception'),
        ('corrupt container', 'not gzip but named .gz', 'k4.model.json.gz', MODEL, 'exception'),
    ]


def exposure():
    """how many tracked files sit at each boundary (names, sizes and tar member names only; no content scan)"""
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    scanned = re.compile(r'\.(gz|tgz|zip)$')
    other_comp = [p for p in tracked if re.search(r'\.(bz2|xz|7z|zst|lz4|tar)$', p)]
    big_json = [p for p in tracked if p.endswith(('.json',)) and Path(p).stat().st_size > (64 << 20)]
    nested, upper = [], 0
    for p in tracked:
        if re.search(r'\.(tar\.gz|tgz)$', p):
            with tarfile.open(p) as tf:
                for m in tf.getmembers():
                    if m.isfile() and re.search(r'\.(gz|tgz|zip|tar|bz2|xz)$', m.name):
                        nested.append(f'{p}!{m.name}')
        elif p.endswith('.zip'):
            with zipfile.ZipFile(p) as z:
                nested += [f'{p}!{i.filename}' for i in z.infolist() if re.search(r'\.(gz|tgz|zip|tar|bz2|xz)$', i.filename)]
    x253 = set(H.x253())
    embedded = []
    for p in tracked:
        if not p.endswith(('.json', '.jsonl')) or Path(p).stat().st_size > (256 << 20):
            continue
        raw = Path(p).read_bytes()
        if b'oracle-' not in raw:
            continue
        docs = raw.splitlines() if p.endswith('.jsonl') else [raw]
        for i, doc in enumerate(docs):
            try:
                stack = [(json.loads(doc), 0)]
            except ValueError:
                continue
            while stack:
                x, depth = stack.pop()
                if isinstance(x, dict):
                    fmt = str(x.get('format', ''))
                    shaped = (isinstance(x.get('true'), list) if fmt.startswith('oracle-model') else
                              fmt.startswith('oracle-cert') and 'witness_sha256' not in x and x.get('kind') not in ('model', 'certificate'))
                    if shaped and x.get('cnf_sha256') in x253 and (depth > 0 or p.endswith('.jsonl')):
                        embedded.append(f'{p}#{i}')
                    stack += [(v, depth + 1) for v in x.values()]
                elif isinstance(x, list):
                    stack += [(v, depth + 1) for v in x]
    return dict(tracked=len(tracked), embedded_x253_witnesses_not_top_level=dict(Counter(embedded)), scanned_compressed=sum(bool(scanned.search(p)) for p in tracked),
                other_compressed_or_tar=other_comp, json_over_64MiB=big_json,
                nested_archive_members=dict(n=len(nested), examples=nested[:10]),
                jsonl_files=sum(p.endswith('.jsonl') for p in tracked))


def classify(res):
    kinds = Counter(h['hit'] for h in res['hits'])
    if res['error']:
        return 'exception'
    if kinds['witness']:
        return 'found'
    if kinds['mention'] or kinds['source bytes']:
        return 'downgraded' if any(h['hit'] == 'mention' for h in res['hits']) else 'source bytes only'
    return 'silent skip'


def main():
    H.X253 = {D}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for grp, name, fn, data, expect in fixtures():
            p = Path(tmp) / fn
            p.write_bytes(data)
            res = H.scan_file(str(p))
            got = classify(res)
            # the read-boundary fixture is a mention test only
            if expect == 'mention':
                ok = got == 'downgraded'
                got = 'mention found' if ok else got
                expect = 'mention found'
            rows.append(dict(group=grp, fixture=name, file=fn, size=len(data), expected=expect, observed=got, as_expected=got == expect,
                             hits=sorted(Counter(h['hit'] for h in res['hits']).items()), streams=res['streams'], kind=res['kind'],
                             error=res['error'], duplicate_members=res.get('duplicate_members')))
            p.unlink()
        # ambiguous basenames: two sidecars with the same basename in one archive
        amb = Path(tmp) / 'amb.tar.gz'
        amb.write_bytes(tar_bytes([('a/w.cert.json', CERT), ('a/w.rup', b'1 0\n0\n'), ('b/w.cert.json', CERT), ('b/w.rup', b'-1 0\n0\n'), ('a/w.cnf', S)]))
        res = H.scan_file(str(amb))
        picks = []
        for h in res['hits']:
            if h['hit'] == 'witness':
                w = dict(where=(str(amb), h['name']), proof=h.get('proof'))
                H.resolve_sidecar(w, set())
                picks.append(dict(witness=h['name'], picked=w['sidecar'][1] if w.get('sidecar') else None))
        same_dir = [p['witness'].rsplit('/', 1)[0] == (p['picked'] or '').rsplit('/', 1)[0] for p in picks]
        rows.append(dict(group='ambiguous basename', fixture='two w.cert.json + two w.rup in a/ and b/ of one tar', file='amb.tar.gz',
                         expected='ambiguous', observed='ambiguous' if not all(same_dir) else 'resolved by directory', picks=picks,
                         as_expected=not all(same_dir), hits=sorted(Counter(h['hit'] for h in res['hits']).items()), error=res['error']))
        # duplicate member names (H22-04 tested this on a copy of G22-11's bundle; here on a fixture)
        dup = Path(tmp) / 'dup.tar.gz'
        dup.write_bytes(tar_bytes([('w.model.json', MODEL), ('w.model.json', MODEL.replace(b'[1, 2]', b'[1]')), ('w.cnf', S)]))
        res = H.scan_file(str(dup))
        rows.append(dict(group='ambiguous basename', fixture='duplicate member name, different bytes', file='dup.tar.gz', expected='reported',
                         observed='reported' if res.get('duplicate_members') == ['w.model.json'] else 'not reported',
                         as_expected=res.get('duplicate_members') == ['w.model.json'],
                         witness_hits=sum(h['hit'] == 'witness' for h in res['hits']), distinct_witness_digests=len({h['sha256'] for h in res['hits'] if h['hit'] == 'witness'}),
                         hits=sorted(Counter(h['hit'] for h in res['hits']).items()), error=res['error']))
    summ = dict(fixtures=len(rows), as_expected=sum(r['as_expected'] for r in rows),
                not_as_expected=[(r['fixture'], r['expected'], r['observed']) for r in rows if not r['as_expected']],
                by_observed=dict(Counter(r['observed'] for r in rows)),
                silent_skips=[r['fixture'] for r in rows if r['observed'] == 'silent skip'],
                downgraded=[r['fixture'] for r in rows if r['observed'] == 'downgraded'],
                exceptions=[(r['fixture'], r['error']) for r in rows if r['observed'] == 'exception'],
                ambiguous=[r['fixture'] for r in rows if r['observed'] == 'ambiguous'])
    summ['exposure_in_tracked_files'] = exposure()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fixtures.json').write_text(json.dumps(dict(summary=summ, fixture_digest=D, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
