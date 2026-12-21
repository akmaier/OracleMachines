"""D21-14: portability of the D21-01 and D21-05 deposits, checked before any file is materialised.
check(bundle, expected) reads the tar.gz member headers only (no extraction to disk) and requires:
  * every member a regular file (no directory, link, device, fifo);
  * a safe name: a bare 64-hex digest -- so no absolute path, no '..', no separator, no case variant;
  * no repeated member;
  * the member set equal to the expected manifest / index (no unexpected or missing object), sizes equal;
  * deterministic order (names sorted) and normalised headers (mode 0644, uid / gid 0, empty owner names, mtime 0);
  * the gzip header without a file name and with mtime 0.
Only after all of these pass are the bytes read (in memory) and each hashed against its name.
Negative fixtures (temporary, built in memory from a real member's bytes): duplicate member, absolute path, parent path
('../x'), nested path, symlink member, directory member, hardlink member, unexpected extra object, missing object, size
mismatch, wrong digest content, unsorted order, non-zero mtime, gzip header with a name. Each must be rejected with its
own reason and before materialisation. Nothing is written to the repository except the result summary.
Run from the repository root: python3 -m experiments.claude_d21_14_deposit_portability
Written by Opus (Claude Opus 5.5) for todo.md task D21-14.
"""
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tarfile

OUT = Path('experiments/results/d21-14-deposit-portability')
HEX = re.compile(r'[0-9a-f]{64}')


def expected_d21_01():
    m = json.loads(Path('experiments/results/d21-01-deposit/manifest.json').read_text())
    return Path('experiments/results/d21-01-deposit/objects.tar.gz').read_bytes(), {o['sha256']: o['bytes'] for o in m['objects']}, m['bundle']['sha256']


def expected_d21_05():
    m = json.loads(Path('experiments/results/d21-05-y2018-deposit/index.json').read_text())
    exp = {f['sha256']: f['size'] for e in m['ids'] for f in e['files'].values() if f['location'] == 'bundle'}
    return Path('experiments/results/d21-05-y2018-deposit/objects.tar.gz').read_bytes(), exp, m['summary']['bundle']['sha256']


def check(blob, expected, bundle_sha=None):
    if bundle_sha and sha256(blob).hexdigest() != bundle_sha:
        return False, 'bundle digest differs from its manifest'
    if blob[:2] != b'\x1f\x8b':
        return False, 'not gzip'
    flg, mtime = blob[3], int.from_bytes(blob[4:8], 'little')
    if flg & 0x08:
        return False, 'gzip header carries a file name'
    if mtime:
        return False, 'gzip header carries a time'
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
        ms = tf.getmembers()
        names = [m.name for m in ms]
        for m in ms:
            if m.issym() or m.islnk():
                return False, f'link member {m.name!r}'
            if not m.isreg():
                return False, f'non-regular member {m.name!r}'
            if m.name.startswith('/') or '..' in m.name.split('/') or '/' in m.name or '\\' in m.name:
                return False, f'unsafe path {m.name!r}'
            if not HEX.fullmatch(m.name):
                return False, f'name is not a bare digest {m.name!r}'
            if m.mode != 0o644 or m.uid or m.gid or m.uname or m.gname or m.mtime:
                return False, f'unnormalised header {m.name}'
        if len(set(names)) != len(names):
            return False, 'repeated member'
        if names != sorted(names):
            return False, 'members not in sorted order'
        if set(names) - set(expected):
            return False, f'unexpected object(s) {sorted(set(names) - set(expected))[:2]}'
        if set(expected) - set(names):
            return False, f'missing object(s) {sorted(set(expected) - set(names))[:2]}'
        for m in ms:
            if m.size != expected[m.name]:
                return False, f'size mismatch {m.name}'
        for m in ms:                           # bytes are read only after every header check passed
            if sha256(tf.extractfile(m).read()).hexdigest() != m.name:
                return False, f'content does not hash to its name {m.name}'
    return True, None


def build(members, gzname='', gzmtime=0):
    buf = io.BytesIO()
    with gzip.GzipFile(filename=gzname, mode='wb', fileobj=buf, mtime=gzmtime) as gz:
        with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
            for name, data, kw in members:
                ti = tarfile.TarInfo(name)
                ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0o644, 0, 0, 0, '', ''
                for k, v in kw.items():
                    setattr(ti, k, v)
                if ti.type == tarfile.REGTYPE:
                    ti.size = len(data)
                    tf.addfile(ti, io.BytesIO(data))
                else:
                    tf.addfile(ti)
    return buf.getvalue()


def fixtures(blob):
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
        ms = tf.getmembers()[:2]
        a, b = [(m.name, tf.extractfile(m).read()) for m in ms]
    (na, da), (nb, db) = sorted([a, b])
    exp = {na: len(da), nb: len(db)}
    good = [(na, da, {}), (nb, db, {})]
    other = b'unexpected object'
    no = sha256(other).hexdigest()
    cases = {
        'baseline (two real members)': (build(good), exp, True),
        'duplicate member': (build(good + [(nb, db, {})]), exp, False),
        'absolute path': (build([('/' + na, da, {}), (nb, db, {})]), exp, False),
        'parent path': (build([('../' + na, da, {}), (nb, db, {})]), exp, False),
        'nested path': (build([('x/' + na, da, {}), (nb, db, {})]), exp, False),
        'symlink member': (build(good + [('f' * 64, b'', dict(type=tarfile.SYMTYPE, linkname='/etc/passwd'))]), exp, False),
        'hardlink member': (build(good + [('f' * 64, b'', dict(type=tarfile.LNKTYPE, linkname=na))]), exp, False),
        'directory member': (build(good + [('d' * 64, b'', dict(type=tarfile.DIRTYPE))]), exp, False),
        'unexpected extra object': (build(sorted(good + [(no, other, {})])), exp, False),
        'missing object': (build(good[:1]), exp, False),
        'size mismatch (manifest)': (build(good), {na: len(da) + 1, nb: len(db)}, False),
        'content does not hash to its name': (build([(na, db, {}), (nb, db, {})]), {na: len(db), nb: len(db)}, False),
        'unsorted order': (build(good[::-1]), exp, False),
        'non-zero member mtime': (build([(na, da, dict(mtime=1)), (nb, db, {})]), exp, False),
        'non-default mode': (build([(na, da, dict(mode=0o755)), (nb, db, {})]), exp, False),
        'gzip header with a name': (build(good, gzname='objects.tar'), exp, False),
        'gzip header with a time': (build(good, gzmtime=1), exp, False),
    }
    return {k: dict(expected_accept=e, **dict(zip(('accepted', 'reason'), check(bl, ex)))) for k, (bl, ex, e) in cases.items()}


def main():
    res = {}
    for name, f in (('D21-01', expected_d21_01), ('D21-05', expected_d21_05)):
        blob, exp, bsha = f()
        ok, why = check(blob, exp, bsha)
        with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
            n, sz = 0, 0
            for m in tf.getmembers():
                n += 1
                sz += m.size
        rebuilt = None
        if ok:                                # determinism: rebuilding from the same members gives the same bytes
            with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tf:
                mem = [(m.name, tf.extractfile(m).read(), {}) for m in tf.getmembers()]
            rb = io.BytesIO()
            with gzip.GzipFile(filename='', mode='wb', fileobj=rb, compresslevel=9, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
                    for nm, data, _ in mem:
                        ti = tarfile.TarInfo(nm)
                        ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(data), 0o644, 0, 0, 0, '', ''
                        tf.addfile(ti, io.BytesIO(data))
            rebuilt = rb.getvalue() == blob
        res[name] = dict(accepted=ok, reason=why, members=n, member_bytes=sz, bundle_bytes=len(blob), byte_identical_rebuild=rebuilt)
    fx = fixtures(expected_d21_01()[0])
    out = dict(deposits=res, fixtures=fx, fixtures_all_as_expected=all(v['accepted'] == v['expected_accept'] for v in fx.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
