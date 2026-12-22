"""J22-09: the scope of I22-07's negative findings for the 154 X253 inputs without a checked answer (tracked files only).
I22-07 found the H22-04 scanner silently skips upper-case digests, nested archives (tar in tar, zip / gzip in tar, .bz2)
and downgrades witnesses nested in JSON, in .jsonl lines, in .txt or extension-less files to mentions. This module is a
separate, wider scanner (H22-04 / I22-07 unchanged) run over every tracked file for the 154 X253 originals that I22-01
lists without a checked answer:
  containers   opened by their bytes, not their names: gzip, bz2, xz, zip, tar (plain or compressed), nested up to depth 4;
               a stream whose bytes announce another format (7z, zstd, lz4, rar) is listed as unsupported, a container that
               fails to open as unreadable;
  digests      every 64-hex window, any letter case, in every leaf stream; the case of each hit is recorded;
  source bytes the leaf stream's own sha256 equals a wanted digest;
  JSON layouts a leaf with a hit is parsed as one JSON document, else as JSON lines; every object in it (any depth) is
               tested: witness-shaped = an object naming a wanted digest (any case) under cnf_sha256 / cnf / source_sha256 /
               sha256 / original_sha256 and carrying a model ('true' list) or a certificate ('format' oracle-cert*, 'kind',
               'proof'); usable = witness-shaped with format oracle-model-1 and a 'true' list, or format oracle-cert-* whose
               named proof resolves to exactly one member / file beside it (J22-02's strict resolver for archives).
Per input: mentions (lower / upper / mixed case, files), source-byte locations, witness-shaped objects, usable witnesses.
Inert fixtures (temporary directory, digest of a 3-variable CNF): upper-case and mixed-case digests, nested JSON
(rows: [witness]), JSON lines, .txt, tar in tar, gzip in tar, zip in tar, bz2, xz, a 7z-magic file, truncated gzip.
Nothing is recovered or generated for the 154 inputs: only what the tracked files contain is reported.
Output: experiments/results/j22-09-negative-scope/scope.json; 'parts' then scans the split gzip files (tracked as
<name>.part-NNNN, unreadable one part at a time) joined from their parts -> parts.json.
Run from the repository root: python3 -m experiments.claude_j22_09_negative_scope         (scan, about 20 min, 4 workers)
                              python3 -m experiments.claude_j22_09_negative_scope parts
Written by Opus (Claude Opus 5.5) for todo.md task J22-09.
"""
import bz2
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
import lzma
from multiprocessing import Pool
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import zipfile

R = Path('experiments/results')
OUT = R / 'j22-09-negative-scope'
HEXRUN = re.compile(rb'[0-9a-fA-F]{64,}')
DEPTH = 4
MAXJSON = 64 << 20
MAXLEAF = 512 << 20
KEYS = ('cnf_sha256', 'cnf', 'source_sha256', 'sha256', 'original_sha256')
UNSUPPORTED = {b'7z\xbc\xaf\x27\x1c': '7z', b'\x28\xb5\x2f\xfd': 'zstd', b'\x04\x22\x4d\x18': 'lz4', b'Rar!': 'rar'}
WANT = set()


def init(w):
    global WANT
    WANT = set(w)


def kind_of(b):
    if b[:2] == b'\x1f\x8b':
        return 'gzip'
    if b[:3] == b'BZh':
        return 'bz2'
    if b[:6] == b'\xfd7zXZ\x00':
        return 'xz'
    if b[:4] == b'PK\x03\x04':
        return 'zip'
    if len(b) > 262 and b[257:262] == b'ustar':
        return 'tar'
    for m, n in UNSUPPORTED.items():
        if b.startswith(m):
            return 'unsupported:' + n
    return 'leaf'


def hits_in(data):
    out = {}
    for m in HEXRUN.finditer(data):
        run = m.group()
        for i in range(len(run) - 63):
            w = run[i:i + 64]
            lw = w.lower().decode()
            if lw in WANT:
                case = 'lower' if w == w.lower() else 'upper' if w == w.upper() else 'mixed'
                out.setdefault(lw, set()).add(case)
    return out


def objects(x):
    stack = [x]
    while stack:
        y = stack.pop()
        if isinstance(y, dict):
            yield y
            stack.extend(y.values())
        elif isinstance(y, list):
            stack.extend(y)


def witness_shape(o):
    names = {}
    for k in KEYS:
        v = o.get(k)
        if isinstance(v, str) and v.lower() in WANT:
            names[v.lower()] = k
    if not names:
        return []
    fmt = o.get('format') if isinstance(o.get('format'), str) else None
    model = isinstance(o.get('true'), list)
    cert = (fmt or '').startswith('oracle-cert') or 'proof' in o or o.get('kind') in ('rup', 'drat', 'lrat')
    if not (model or cert):
        return []
    return [dict(digest=d, key=k, format=fmt, model=model, proof=o.get('proof') if isinstance(o.get('proof'), str) else None,
                 exact_key=(k == 'cnf_sha256' and o.get(k) == d)) for d, k in names.items()]


def json_docs(data):
    try:
        return 'json', [json.loads(data)]
    except (ValueError, UnicodeDecodeError, RecursionError):
        pass
    docs = []
    for line in data.splitlines():
        line = line.strip()
        if line[:1] in (b'{', b'['):
            try:
                docs.append(json.loads(line))
            except (ValueError, UnicodeDecodeError, RecursionError):
                pass
    return ('jsonl', docs) if docs else (None, [])


def scan_bytes(where, data, depth, out, siblings):
    k = kind_of(data[:300])
    out['streams'] += 1
    try:
        if k == 'gzip':
            return scan_bytes(where + '|gunzip', gzip.decompress(data), depth, out, siblings)
        if k == 'bz2':
            return scan_bytes(where + '|bunzip2', bz2.decompress(data), depth, out, siblings)
        if k == 'xz':
            return scan_bytes(where + '|unxz', lzma.decompress(data), depth, out, siblings)
        if k in ('zip', 'tar'):
            if depth >= DEPTH:
                out['unsupported'].append(dict(where=where, reason=f'nested deeper than {DEPTH}'))
                return
            members = {}
            if k == 'zip':
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for i in z.infolist():
                        if not i.is_dir():
                            members.setdefault(i.filename, []).append(z.read(i))
            else:
                with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tf:
                    for m in tf:
                        if m.isfile():
                            members.setdefault(m.name, []).append(tf.extractfile(m).read())
            for name, bodies in members.items():
                for b in bodies:
                    scan_bytes(f'{where}!{name}', b, depth + 1, out, members)
            return
        if k.startswith('unsupported:'):
            out['unsupported'].append(dict(where=where, reason=k.split(':')[1]))
            return
    except (OSError, EOFError, ValueError, tarfile.TarError, zipfile.BadZipFile, lzma.LZMAError, MemoryError) as e:
        out['unreadable'].append(dict(where=where, error=f'{type(e).__name__}: {str(e)[:80]}'))
        return
    d = sha256(data).hexdigest()
    if d in WANT:
        out['source_bytes'].append(dict(where=where, digest=d, size=len(data)))
    hs = hits_in(data)
    for dg, cases in hs.items():
        out['mentions'].append(dict(where=where, digest=dg, cases=sorted(cases)))
    if hs and len(data) <= MAXJSON:
        layout, docs = json_docs(data)
        for doc in docs:
            for o in objects(doc):
                for w in witness_shape(o):
                    proof_res = None
                    if w['proof']:
                        base = Path(w['proof']).name
                        if siblings is not None:
                            c = [n for n in siblings if Path(n).name == base]
                            proof_res = ('missing' if not c else 'multiple basenames' if len(c) > 1 else
                                         'duplicate full name' if len(siblings[c[0]]) > 1 else 'unique')
                        else:
                            p = Path(where.split('|')[0]).parent / base
                            proof_res = 'unique' if p.exists() or Path(str(p) + '.gz').exists() else 'missing'
                    usable = ((w['format'] or '').startswith('oracle-model') and w['model']) or \
                             ((w['format'] or '').startswith('oracle-cert') and proof_res == 'unique')
                    out['witness_shaped'].append(dict(where=where, layout=layout, nested=o is not doc, **w, proof_resolution=proof_res, usable=bool(usable)))


def scan_file(p):
    out = dict(path=p, streams=0, source_bytes=[], mentions=[], witness_shaped=[], unsupported=[], unreadable=[])
    try:
        size = Path(p).stat().st_size
        if size > MAXLEAF:
            out['unreadable'].append(dict(where=p, error=f'larger than {MAXLEAF} bytes, not read'))
            return out
        scan_bytes(p, Path(p).read_bytes(), 0, out, None)
    except OSError as e:
        out['unreadable'].append(dict(where=p, error=f'{type(e).__name__}: {e}'))
    return out


# ---------------------------------------------------------------- fixtures

S = b'p cnf 3 2\n1 -2 0\n2 3 0\n'
D = sha256(S).hexdigest()


def tar(members, gz=False):
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode='w:gz' if gz else 'w') as tf:
        for n, b in members:
            ti = tarfile.TarInfo(n)
            ti.size = len(b)
            tf.addfile(ti, io.BytesIO(b))
    return bio.getvalue()


def zipb(members):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, 'w') as z:
        for n, b in members:
            z.writestr(n, b)
    return bio.getvalue()


def fixtures():
    model = lambda d: json.dumps(dict(format='oracle-model-1', cnf_sha256=d, true=[1, 2])).encode()
    cert = json.dumps(dict(format='oracle-cert-1', cnf_sha256=D, kind='rup', proof='w.rup')).encode()
    M = model(D)
    return [
        ('lower-case digest, plain JSON', 'w.model.json', M, dict(witness=1, usable=1, cases=['lower'])),
        ('upper-case digest', 'u.model.json', model(D.upper()), dict(witness=1, usable=1, cases=['upper'])),
        ('mixed-case digest', 'm.model.json', model(D[:32].upper() + D[32:]), dict(witness=1, usable=1, cases=['mixed'])),
        ('nested JSON (rows: [witness])', 'n.json', json.dumps(dict(rows=[json.loads(M)])).encode(), dict(witness=1, usable=1, nested=True)),
        ('JSON lines', 'w.jsonl', M + b'\n' + M + b'\n', dict(witness=2, usable=2, layout='jsonl')),
        ('.txt holding a witness', 'w.txt', M, dict(witness=1, usable=1)),
        ('mention only (no witness payload)', 'r.json', json.dumps(dict(cnf_sha256=D, note='x')).encode(), dict(witness=0, mentions=1)),
        ('source bytes', 'w.cnf', S, dict(source=1)),
        ('tar in tar', 'tt.tar', tar([('inner.tar', tar([('w.model.json', M)]))]), dict(witness=1, usable=1)),
        ('gzip in tar', 'gt.tar', tar([('w.model.json.gz', gzip.compress(M))]), dict(witness=1, usable=1)),
        ('zip in tar.gz', 'zt.tar.gz', tar([('a.zip', zipb([('w.model.json', M)]))], gz=True), dict(witness=1, usable=1)),
        ('bz2', 'w.model.json.bz2', bz2.compress(M), dict(witness=1, usable=1)),
        ('xz', 'w.model.json.xz', lzma.compress(M), dict(witness=1, usable=1)),
        ('certificate with its proof beside it in a tar', 'c.tar', tar([('w.cert.json', cert), ('w.rup', b'0\n')]), dict(witness=1, usable=1)),
        ('certificate without its proof', 'c2.tar', tar([('w.cert.json', cert)]), dict(witness=1, usable=0)),
        ('certificate with two same-basename proofs', 'c3.tar', tar([('w.cert.json', cert), ('a/w.rup', b'0\n'), ('b/w.rup', b'0\n')]), dict(witness=1, usable=0)),
        ('7z magic', 'x.7z', b'7z\xbc\xaf\x27\x1c' + b'\0' * 40, dict(unsupported=1)),
        ('truncated gzip', 't.json.gz', gzip.compress(M)[:20], dict(unreadable=1)),
        ('depth 5 nesting', 'deep.tar', tar([('1.tar', tar([('2.tar', tar([('3.tar', tar([('4.tar', tar([('w.model.json', M)]))]))]))]))]), dict(unsupported=1)),
    ]


def run_fixtures():
    init([D])
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, fn, data, exp in fixtures():
            p = Path(tmp) / fn
            p.write_bytes(data)
            r = scan_file(str(p))
            got = dict(witness=len(r['witness_shaped']), usable=sum(w['usable'] for w in r['witness_shaped']), mentions=len(r['mentions']),
                       source=len(r['source_bytes']), unsupported=len(r['unsupported']), unreadable=len(r['unreadable']),
                       cases=sorted({c for m in r['mentions'] for c in m['cases']}), nested=any(w['nested'] for w in r['witness_shaped']),
                       layout=sorted({w['layout'] for w in r['witness_shaped']}))
            ok = all((got[k] == v) if k not in ('layout',) else (v in got['layout']) for k, v in exp.items())
            rows.append(dict(fixture=name, file=fn, expected=exp, observed=got, as_expected=ok))
    return rows


def main(workers=4):
    fx = run_fixtures()
    assert all(r['as_expected'] for r in fx), [r for r in fx if not r['as_expected']]
    table = json.loads((R / 'i22-01-x253-table/table.json').read_bytes())['rows']
    unchecked = {r['sha256']: r for r in table if not r.get('checked_answer')}
    assert len(unchecked) == 154
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    with Pool(workers, initializer=init, initargs=(list(unchecked),)) as pool:
        res = pool.map(scan_file, tracked, chunksize=32)
    per = {d: dict(id=r['id'], family=r['family'], prior=r['prior'], mentions=Counter(), mention_files=set(), source_bytes=[], witness_shaped=[], usable=[])
           for d, r in unchecked.items()}
    unsupported, unreadable = [], []
    for r in res:
        unsupported += r['unsupported']
        unreadable += r['unreadable']
        for m in r['mentions']:
            e = per[m['digest']]
            for c in m['cases']:
                e['mentions'][c] += 1
            e['mention_files'].add(m['where'].split('|')[0].split('!')[0])
        for s in r['source_bytes']:
            per[s['digest']]['source_bytes'].append(s['where'])
        for w in r['witness_shaped']:
            per[w['digest']]['witness_shaped'].append(w)
            if w['usable']:
                per[w['digest']]['usable'].append(w['where'])
    out = {}
    for d, e in per.items():
        out[d] = dict(id=e['id'], family=e['family'], prior=str(e['prior']), mentions=dict(e['mentions']), mention_files=sorted(e['mention_files']),
                      source_bytes=sorted(e['source_bytes']), witness_shaped=e['witness_shaped'], usable=sorted(e['usable']))
    summ = dict(inputs=len(out), files_scanned=len(res), streams=sum(r['streams'] for r in res),
                inputs_with_mentions=sum(bool(v['mentions']) for v in out.values()),
                inputs_with_upper_or_mixed_case=sorted(v['id'] for v in out.values() if v['mentions'].get('upper') or v['mentions'].get('mixed')),
                mention_cases=dict(sum((Counter(v['mentions']) for v in out.values()), Counter())),
                inputs_with_source_bytes=sum(bool(v['source_bytes']) for v in out.values()),
                source_byte_locations=sum(len(v['source_bytes']) for v in out.values()),
                inputs_with_witness_shaped=sorted(v['id'] for v in out.values() if v['witness_shaped']),
                inputs_with_usable_witness=sorted(v['id'] for v in out.values() if v['usable']),
                by_prior={p: dict(inputs=sum(v['prior'] == p for v in out.values()), with_source_bytes=sum(v['prior'] == p and bool(v['source_bytes']) for v in out.values()),
                                  with_mentions=sum(v['prior'] == p and bool(v['mentions']) for v in out.values()))
                          for p in sorted({str(v['prior']) for v in out.values()})},
                unsupported=dict(Counter(u['reason'] for u in unsupported)), unreadable=len(unreadable),
                fixtures=dict(n=len(fx), as_expected=sum(r['as_expected'] for r in fx)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summ, fixtures=fx, unsupported=unsupported, unreadable=unreadable, inputs=out), indent=1, default=sorted) + '\n')
    print(json.dumps(summ, indent=1))


def parts():
    """'parts': the split gzip files (<name>.part-0000, -0001, ...) that the scan lists as unreadable are concatenated from
    their tracked parts in order, in memory, and scanned as one stream like any other file -> parts.json."""
    table = json.loads((R / 'i22-01-x253-table/table.json').read_bytes())['rows']
    init([r['sha256'] for r in table if not r.get('checked_answer')])
    tracked = [p for p in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0') if p]
    groups = {}
    for p in tracked:
        m = re.fullmatch(r'(.*)\.part-(\d{4})', p)
        if m:
            groups.setdefault(m.group(1), []).append(p)
    rows = []
    for base, ps in sorted(groups.items()):
        ps.sort()
        data = b''.join(Path(p).read_bytes() for p in ps)
        out = dict(path=base + ' (joined)', streams=0, source_bytes=[], mentions=[], witness_shaped=[], unsupported=[], unreadable=[])
        scan_bytes(base + ' (joined)', data, 0, out, None)
        rows.append(dict(split_file=base, parts=len(ps), joined_bytes=len(data), streams=out['streams'], mentions=len(out['mentions']),
                         source_bytes=len(out['source_bytes']), witness_shaped=len(out['witness_shaped']), unreadable=out['unreadable'],
                         unsupported=out['unsupported']))
    res = dict(split_files=len(rows), parts=sum(r['parts'] for r in rows), readable_when_joined=sum(not r['unreadable'] for r in rows),
               with_any_hit=[r['split_file'] for r in rows if r['mentions'] or r['source_bytes'] or r['witness_shaped']], rows=rows)
    (OUT / 'parts.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    import sys
    parts() if sys.argv[1:] == ['parts'] else main()
