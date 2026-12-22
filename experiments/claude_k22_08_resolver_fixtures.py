"""K22-08: J22-02's strict proof resolver tested beyond tar basenames, and a stricter resolver for the cases it misses.
J22-02's resolve_strict (unchanged, imported) decides by the archive's file name (only '.zip' is treated differently, and
a zip member falls through to the plain-file route next to the zip), matches the proof by basename anywhere in the
archive, counts every member type, and lets the name route ignore manifests. resolve_k22 is a separate resolver:
  container      tar or zip recognised from the bytes (gzip / bz2 / xz around a tar allowed);
  beside         a candidate is the member at the normalised path dirname(witness member)/proof (posix normpath, './'
                 removed) or that path + '.gz'; same-basename members elsewhere are listed, never chosen;
  outcomes       unique | missing | only elsewhere | duplicate path (two members normalise to one path) | nonregular
                 member (symlink, hard link, directory, device) | loose and gzip copies | ambiguous manifest | manifest
                 conflict (a manifest digest for the proof name differs from the chosen bytes, or names no member) |
                 unreadable; 'unique' carries 'bound' when a manifest digest confirms the bytes, else 'unbound';
  plain files    a witness on disk: <dir>/<proof> and <dir>/<proof>.gz among the tracked files; both -> loose and gzip
                 copies; manifests next to it bind or conflict as above.
Inert fixtures (temporary directory): zip members (beside, with a loose copy next to the zip, duplicate zip names),
duplicate tar paths ('w.rup' and './w.rup'; 'a/w.rup' and 'a//w.rup'), nonregular members (symlink, hard link,
directory named w.rup), unrelated siblings (proof only in another directory; a loose sibling of a plain witness with no
binding and with a manifest digest that differs), loose and gzip copies (tar and plain), and manifest records (two
manifests disagree on a digest-named bundle; a manifest digest that differs from the name route's member; a manifest
digest absent from the members; one name listed twice with one digest). Every archive fixture is built in stored and in
reversed member order and resolved under PYTHONHASHSEED 0 and 1; each resolver's outcome and choice must be constant.
Every choice J22-02 makes where resolve_k22 does not resolve uniquely is reported as an ambiguous choice.
The nine checked tar links (I22-02 ledger) are resolved by both: each must stay 'unique', the ledger member, its digest.
Output: experiments/results/k22-08-resolver-fixtures/fixtures.json.
Run from the repository root: python3 -m experiments.claude_k22_08_resolver_fixtures
Written by Opus (Claude Opus 5.5) for todo.md task K22-08.
"""
import bz2
from collections import Counter
import gzip
from hashlib import sha256
import io
import json
import lzma
import os
import posixpath
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from experiments.claude_j22_02_strict_sidecar import resolve_strict, ledger_refs, member_sha
from experiments.claude_i22_07_scanner_fixtures import CERT, S

OUT = Path('experiments/results/k22-08-resolver-fixtures')
SEEDS = (0, 1)
RUP_A, RUP_B = b'1 0\n0\n', b'-1 0\n0\n'
HA, HB = sha256(RUP_A).hexdigest(), sha256(RUP_B).hexdigest()


def norm(p):
    p = posixpath.normpath(p)
    return p[2:] if p.startswith('./') else p


def manifests(directory):
    """basename -> set of digests from every tracked-style JSON object with 'name' and 'sha256' in the directory"""
    out = {}
    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get('name'), str) and isinstance(x.get('sha256'), str):
                out.setdefault(Path(x['name']).name, set()).add(x['sha256'])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for q in sorted(Path(directory).glob('*.json')):
        try:
            walk(json.loads(q.read_text()))
        except (ValueError, OSError):
            pass
    return out


def open_members(path):
    """[(name, type, bytes or None)] from the bytes: tar (optionally gzip / bz2 / xz wrapped) or zip"""
    raw = Path(path).read_bytes()
    if raw[:4] == b'PK\x03\x04':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            return [(i.filename, 'dir' if i.is_dir() else 'file', None if i.is_dir() else z.read(i)) for i in z.infolist()]
    inner = gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else bz2.decompress(raw) if raw[:3] == b'BZh' else \
        lzma.decompress(raw) if raw[:6] == b'\xfd7zXZ\x00' else raw
    out = []
    with tarfile.open(fileobj=io.BytesIO(inner), mode='r:') as tf:
        for m in tf.getmembers():
            t = 'file' if m.isfile() else 'symlink' if m.issym() else 'hardlink' if m.islnk() else 'dir' if m.isdir() else 'other'
            out.append((m.name, t, tf.extractfile(m).read() if m.isfile() else None))
    return out


def decide(cands, elsewhere, digests, content_of):
    """cands: [(path, type)] beside the witness; digests: manifest digests for the proof name"""
    if len(digests) > 1:
        return dict(outcome='ambiguous manifest', pick=None, candidates=sorted(digests))
    paths = Counter(p for p, _ in cands)
    if any(c > 1 for c in paths.values()):
        return dict(outcome='duplicate path', pick=None, candidates=sorted(p for p, _ in cands))
    if not cands:
        return dict(outcome='only elsewhere' if elsewhere else 'missing', pick=None, candidates=sorted(elsewhere))
    if any(t != 'file' for _, t in cands):
        return dict(outcome='nonregular member', pick=None, candidates=sorted(f'{p} ({t})' for p, t in cands))
    if len(cands) > 1:
        return dict(outcome='loose and gzip copies', pick=None, candidates=sorted(p for p, _ in cands))
    (p, _), = cands
    body = content_of(p)
    if digests:
        d, = digests
        if sha256(body).hexdigest() != d:
            return dict(outcome='manifest conflict', pick=None, candidates=[p, d])
        return dict(outcome='unique', binding='bound', pick=p, candidates=[p])
    return dict(outcome='unique', binding='unbound', pick=p, candidates=[p])


def resolve_k22(w, tracked_set):
    if not w.get('proof'):
        return dict(outcome='no proof named', pick=None, candidates=[])
    where, member = w['where']
    name = Path(w['proof']).name
    digests = manifests(Path(where).parent).get(name, set())
    if member is not None:
        try:
            ms = open_members(where)
        except (OSError, EOFError, ValueError, tarfile.TarError, zipfile.BadZipFile, lzma.LZMAError) as e:
            return dict(outcome='unreadable', pick=None, candidates=[], error=type(e).__name__)
        body = {}
        for n, t, b in ms:
            body.setdefault(norm(n), b)
        if re.fullmatch(r'[0-9a-f]{64}', Path(member).name):           # digest-named bundle: the manifest gives the member
            if len(digests) > 1:
                return dict(outcome='ambiguous manifest', pick=None, candidates=sorted(digests))
            if not digests:
                return dict(outcome='missing', pick=None, candidates=[])
            d, = digests
            target = norm(posixpath.join(posixpath.dirname(norm(member)), d))
            cands = [(norm(n), t) for n, t, _ in ms if norm(n) == target]
            if not cands:
                return dict(outcome='manifest conflict', pick=None, candidates=[d])
            return decide(cands, [], digests, lambda p: body[p])
        base = norm(posixpath.join(posixpath.dirname(norm(member)), name))
        cands = [(norm(n), t) for n, t, _ in ms if norm(n) in (base, base + '.gz')]
        elsewhere = [n for n, t, _ in ms if Path(n).name in (name, name + '.gz') and norm(n) not in (base, base + '.gz')]
        content = lambda p: gzip.decompress(body[p]) if p.endswith('.gz') else body[p]
        return decide(cands, elsewhere, digests, content)
    p = Path(where).parent / name
    cands = [(str(q), 'file') for q in (p, Path(str(p) + '.gz')) if str(q) in tracked_set]
    content = lambda q: gzip.decompress(Path(q).read_bytes()) if q.endswith('.gz') else Path(q).read_bytes()
    return decide(cands, [], digests, content)


# ---------------------------------------------------------------- fixtures

def tarb(entries):
    """entries: (name, bytes) regular, or (name, ('symlink' | 'hardlink', target)), or (name, 'dir')"""
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode='w:gz') as tf:
        for n, b in entries:
            ti = tarfile.TarInfo(n)
            ti.mtime = 0
            if b == 'dir':
                ti.type = tarfile.DIRTYPE
                tf.addfile(ti)
            elif isinstance(b, tuple):
                ti.type = tarfile.SYMTYPE if b[0] == 'symlink' else tarfile.LNKTYPE
                ti.linkname = b[1]
                tf.addfile(ti)
            else:
                ti.size = len(b)
                tf.addfile(ti, io.BytesIO(b))
    return bio.getvalue()


def zipb(entries):
    import warnings
    bio = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')                 # duplicate names are the point of one fixture
        with zipfile.ZipFile(bio, 'w') as z:
            for n, b in entries:
                z.writestr(zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0)), b)
    return bio.getvalue()


def man(pairs):
    return json.dumps(dict(entries=[dict(name=n, sha256=h) for n, h in pairs])).encode()


def fixtures(tmp):
    """(name, container, entries, witness member, loose files {name: bytes}, manifests {file: bytes}, expected k22, tracked loose)"""
    cdig = sha256(CERT).hexdigest()
    F = [
        ('zip: proof beside the witness', 'zip', [('a/w.cert.json', CERT), ('a/w.rup', RUP_A), ('a/w.cnf', S)], 'a/w.cert.json', {}, {}, 'unique'),
        ('zip: proof only as a loose file next to the zip', 'zip', [('w.cert.json', CERT), ('w.cnf', S)], 'w.cert.json', {'w.rup': RUP_A}, {}, 'missing'),
        ('zip: duplicate member name w.rup', 'zip', [('w.cert.json', CERT), ('w.rup', RUP_A), ('w.rup', RUP_B)], 'w.cert.json', {}, {}, 'duplicate path'),
        ("tar: duplicate path 'w.rup' and './w.rup'", 'tar', [('w.cert.json', CERT), ('w.rup', RUP_A), ('./w.rup', RUP_B)], 'w.cert.json', {}, {}, 'duplicate path'),
        ("tar: duplicate path 'a/w.rup' and 'a//w.rup'", 'tar', [('a/w.cert.json', CERT), ('a/w.rup', RUP_A), ('a//w.rup', RUP_B)], 'a/w.cert.json', {}, {}, 'duplicate path'),
        ('tar: w.rup is a symlink to x.rup', 'tar', [('w.cert.json', CERT), ('x.rup', RUP_A), ('w.rup', ('symlink', 'x.rup'))], 'w.cert.json', {}, {}, 'nonregular member'),
        ('tar: w.rup is a hard link to x.rup', 'tar', [('w.cert.json', CERT), ('x.rup', RUP_A), ('w.rup', ('hardlink', 'x.rup'))], 'w.cert.json', {}, {}, 'nonregular member'),
        ('tar: w.rup is a directory', 'tar', [('w.cert.json', CERT), ('w.rup', 'dir')], 'w.cert.json', {}, {}, 'nonregular member'),
        ('tar: proof only in an unrelated directory (a/ witness, b/w.rup)', 'tar', [('a/w.cert.json', CERT), ('b/w.rup', RUP_B)], 'a/w.cert.json', {}, {}, 'only elsewhere'),
        ('tar: w.rup and w.rup.gz both beside the witness', 'tar', [('w.cert.json', CERT), ('w.rup', RUP_A), ('w.rup.gz', gzip.compress(RUP_A, mtime=0))], 'w.cert.json', {}, {}, 'loose and gzip copies'),
        ('tar: only w.rup.gz beside the witness', 'tar', [('w.cert.json', CERT), ('w.rup.gz', gzip.compress(RUP_A, mtime=0))], 'w.cert.json', {}, {}, 'unique'),
        ('tar: name route, manifest digest of w.rup differs from the member', 'tar', [('w.cert.json', CERT), ('w.rup', RUP_A)], 'w.cert.json', {}, {'m.json': man([('w.rup', HB)])}, 'manifest conflict'),
        ('tar: name route, manifest digest matches (bound)', 'tar', [('w.cert.json', CERT), ('w.rup', RUP_A)], 'w.cert.json', {}, {'m.json': man([('w.rup', HA)])}, 'unique'),
        ('tar: digest-named bundle, two manifests disagree', 'tar', [(cdig, CERT), (HA, RUP_A), (HB, RUP_B)], cdig, {}, {'m1.json': man([('w.rup', HA)]), 'm2.json': man([('w.rup', HB)])}, 'ambiguous manifest'),
        ('tar: digest-named bundle, manifest digest absent from the members', 'tar', [(cdig, CERT), (HB, RUP_B)], cdig, {}, {'m.json': man([('w.rup', HA)])}, 'manifest conflict'),
        ('tar: digest-named bundle, one name listed twice with one digest', 'tar', [(cdig, CERT), (HA, RUP_A)], cdig, {}, {'m.json': man([('w.rup', HA), ('w.rup', HA)])}, 'unique'),
        ('plain: unrelated loose sibling w.rup, no manifest', 'plain', None, None, {'w.rup': RUP_B}, {}, 'unique'),
        ('plain: loose sibling w.rup, manifest digest differs', 'plain', None, None, {'w.rup': RUP_B}, {'m.json': man([('w.rup', HA)])}, 'manifest conflict'),
        ('plain: w.rup and w.rup.gz both', 'plain', None, None, {'w.rup': RUP_A, 'w.rup.gz': gzip.compress(RUP_A, mtime=0)}, {}, 'loose and gzip copies'),
    ]
    out = []
    for i, (name, kind, entries, wm, loose, mans, exp) in enumerate(F):
        for order in ('stored', 'reversed'):
            d = Path(tmp) / f'f{i}_{order}'
            d.mkdir()
            for f, b in mans.items():
                (d / f).write_bytes(b)
            lk = list(loose.items()) if order == 'stored' else list(loose.items())[::-1]
            for f, b in lk:
                (d / f).write_bytes(b)
            tracked = {str(d / f) for f, _ in lk}
            if kind == 'plain':
                (d / 'w.cert.json').write_bytes(CERT)
                w = dict(where=(str(d / 'w.cert.json'), None), proof='w.rup')
            else:
                es = entries if order == 'stored' else entries[::-1]
                arch = d / ('b.zip' if kind == 'zip' else 'b.tar.gz')
                arch.write_bytes(zipb(es) if kind == 'zip' else tarb(es))
                w = dict(where=(str(arch), wm), proof='w.rup')
            out.append(dict(fixture=name, order=order, expected=exp, w=w, tracked=tracked))
    return out


def worker(tmp):
    res = []
    for f in fixtures(tmp):
        try:
            j = resolve_strict(f['w'], f['tracked'])
            jo, jp = j['outcome'], j['sidecar'] and [Path(j['sidecar'][0]).name, j['sidecar'][1]]
        except Exception as e:                 # J22-02 may not cope with a container type; that is a result
            jo, jp = f'exception: {type(e).__name__}', None
        k = resolve_k22(f['w'], f['tracked'])
        kp = k['pick'] and (Path(k['pick']).name if k['pick'].startswith('/') else k['pick'])
        res.append(dict(fixture=f['fixture'], order=f['order'], expected=f['expected'], j22_02=jo, j22_02_pick=jp,
                        k22=k['outcome'], k22_binding=k.get('binding'), k22_pick=kp,
                        k22_candidates=[Path(c).name if c.startswith('/') else c for c in k['candidates']]))
    refs = []
    for x in ledger_refs():
        w = dict(where=(x['archive'], x['member']), proof=x['proof_name'])
        j, k = resolve_strict(w, set()), resolve_k22(w, set())
        refs.append(dict(archive=x['archive'], witness=x['member'], ledger_member=x['proof_member'], ledger_sha256=x['proof_sha256'],
                         j22_02=j['outcome'], j22_02_member=j['sidecar'] and j['sidecar'][1], k22=k['outcome'], k22_binding=k.get('binding'), k22_member=k['pick']))
    return dict(seed=os.environ.get('PYTHONHASHSEED'), fixtures=res, refs=refs)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == 'worker':
        print(json.dumps(worker(sys.argv[2])))
        return
    runs = []
    for seed in SEEDS:
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_k22_08_resolver_fixtures', 'worker', tmp], capture_output=True, text=True,
                               env=dict(os.environ, PYTHONHASHSEED=str(seed)), check=True)
            runs.append(json.loads(p.stdout))
    table = {}
    for r in runs:
        for x in r['fixtures']:
            t = table.setdefault(x['fixture'], dict(fixture=x['fixture'], expected=x['expected'], j22_02=set(), j22_02_pick=set(), k22=set(), k22_pick=set(),
                                                    k22_binding=set(), k22_candidates=x['k22_candidates']))
            t['j22_02'].add(x['j22_02'])
            t['j22_02_pick'].add(json.dumps(x['j22_02_pick']))
            t['k22'].add(x['k22'])
            t['k22_pick'].add(json.dumps(x['k22_pick']))
            t['k22_binding'].add(str(x['k22_binding']))
    rows = []
    for t in table.values():
        jo, ko = sorted(t['j22_02']), sorted(t['k22'])
        jp = [json.loads(s) for s in sorted(t['j22_02_pick'])]
        rows.append(dict(fixture=t['fixture'], expected=t['expected'], k22=ko, k22_binding=sorted(t['k22_binding']), k22_pick=[json.loads(s) for s in sorted(t['k22_pick'])],
                         k22_candidates=t['k22_candidates'], j22_02=jo, j22_02_pick=jp,
                         as_expected=ko == [t['expected']], constant=len(ko) == 1 and len(t['k22_pick']) == 1 and len(jo) == 1 and len(jp) == 1,
                         j22_02_ambiguous_choice=any(p is not None for p in jp) and (ko != ['unique'] or t['k22_binding'] == {'unbound'})
                         and not (ko == ['unique'] and jp and jp[0] and jp[0][1] == json.loads(sorted(t['k22_pick'])[0]))))
    refs = {}
    for r in runs:
        for x in r['refs']:
            e = refs.setdefault((x['archive'], x['witness']), dict(x, j22_02=set(), k22=set(), k22_member=set(), j22_02_member=set()))
            e['j22_02'].add(x['j22_02'])
            e['k22'].add(x['k22'])
            e['k22_member'].add(x['k22_member'])
            e['j22_02_member'].add(x['j22_02_member'])
    ref_rows = []
    for e in refs.values():
        got = member_sha(e['archive'], e['ledger_member'])
        ref_rows.append(dict(archive=e['archive'], witness=e['witness'], ledger_member=e['ledger_member'], k22=sorted(e['k22']), k22_binding=e['k22_binding'],
                             k22_member=sorted(e['k22_member']), j22_02=sorted(e['j22_02']),
                             preserved=e['k22'] == {'unique'} == e['j22_02'] and e['k22_member'] == {e['ledger_member']} == e['j22_02_member'] and got == e['ledger_sha256']))
    summ = dict(seeds=list(SEEDS), orders=['stored', 'reversed'], fixtures=len(rows), k22_as_expected=sum(r['as_expected'] for r in rows),
                all_constant=all(r['constant'] for r in rows), k22_outcomes=dict(Counter(r['k22'][0] for r in rows)),
                j22_02_ambiguous_choices=[dict(fixture=r['fixture'], j22_02=r['j22_02'][0], picked=r['j22_02_pick'][0], k22=r['k22'][0],
                                               k22_binding=r['k22_binding'][0]) for r in rows if r['j22_02_ambiguous_choice']],
                j22_02_misses=[dict(fixture=r['fixture'], j22_02=r['j22_02'][0], k22=r['k22'][0]) for r in rows
                               if r['k22'] == ['unique'] and r['j22_02'][0] != 'unique'],
                ledger_references=len(ref_rows), preserved=sum(r['preserved'] for r in ref_rows),
                ledger_bindings=dict(Counter(str(r['k22_binding']) for r in ref_rows)))
    assert summ['k22_as_expected'] == len(rows) and summ['all_constant'] and summ['preserved'] == 9, summ
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fixtures.json').write_text(json.dumps(dict(summary=summ, fixtures=rows, ledger_references=ref_rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
