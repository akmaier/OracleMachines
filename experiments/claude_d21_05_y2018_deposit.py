"""D21-05: deposit the original Y20-18 sample files (D20-15's inventory) separately from the D20-05 / D21-01 deposit.
Scope: the 200 Y20-18 IDs of experiments/results/d20-15-c7-calls/inventory.json ('y20_18'). For each ID the inventory
lists the files that call left (cnf, model.json / cert.json, rup) with sha256 and size; D20-15 copied them content-
addressed to archive/d20-01/objects on this producer host. 02780 (the one timeout) left no file: it is indexed as
unavailable, and no file from another run (AI5's December 17 certificate, the W20 targeted call, later trials) is used
for it.
Allowlist per object: role in {cnf, model.json, cert.json, rup}; regular file (no link) named by its digest in the
archive; bytes hash to the inventory's sha256 with the inventory's size; for a cnf, the digest equals the noon
manifest's sha256 for that ID; for a witness, its cnf_sha256 (JSON field) equals it too.
Reuse: every tracked file (git ls-files; raw bytes, gzip-decompressed bytes of *.gz, members of *.tar.gz / *.tgz) is
hashed; a digest already tracked is referenced by its tracked location instead of being deposited again.
Output (experiments/results/d21-05-y2018-deposit/): objects.tar.gz (digest-named members, sorted, mode 0644, uid / gid 0,
mtime 0, no gzip name / time) and index.json (per ID: recorded result, manifest sha256, files with role / sha256 / size /
location 'bundle' or the tracked path; unavailable objects; counts).
Run from the repository root: python3 -m experiments.claude_d21_05_y2018_deposit
Written by Opus (Claude Opus 5.5) for todo.md task D21-05.
"""
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tarfile

INV = Path('experiments/results/d20-15-c7-calls/inventory.json')
ARCH = Path('archive/d20-01/objects')
OUT = Path('experiments/results/d21-05-y2018-deposit')
ROLES = {'cnf', 'model.json', 'cert.json', 'rup'}
MAX_SCAN = 200 << 20


def tracked_digests(want):
    loc = {}
    names = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, check=True).stdout.decode().split('\0')
    for n in names:
        if not n or n.startswith(str(OUT)):
            continue
        p = Path(n)
        try:
            if not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_SCAN:
                continue
            b = p.read_bytes()
        except OSError:
            continue
        h = sha256(b).hexdigest()
        if h in want:
            loc.setdefault(h, n)
        if n.endswith(('.tar.gz', '.tgz')):
            try:
                with tarfile.open(fileobj=io.BytesIO(b), mode='r:gz') as tf:
                    for m in tf.getmembers():
                        if m.isreg():
                            h = sha256(tf.extractfile(m).read()).hexdigest()
                            if h in want:
                                loc.setdefault(h, f'{n}!{m.name}')
            except (tarfile.TarError, OSError, EOFError):
                pass
        elif n.endswith('.gz'):
            try:
                h = sha256(gzip.decompress(b)).hexdigest()
            except (OSError, EOFError):
                continue
            if h in want:
                loc.setdefault(h, f'{n} (gunzip)')
    return loc


def main():
    rows = json.loads(INV.read_bytes())['y20_18']
    manifest = {r['id']: r['manifest_sha256'] for r in rows}
    want = {f['sha256'] for r in rows for f in r['files'].values()}
    tracked = tracked_digests(want)
    staged, index, rejected = {}, [], []
    for r in sorted(rows, key=lambda r: r['id']):
        ent = dict(id=r['id'], recorded_result=r['recorded']['result'], recorded_checker_output=r['recorded']['checker_output'],
                   manifest_sha256=r['manifest_sha256'], files={}, unavailable=[])
        if not r['files']:
            ent['unavailable'] = ['source copy', 'witness'] if r['recorded']['result'] != 'certified' else ['all files']
            ent['note'] = 'no file left by this call; files of other runs on this ID are not substitutes'
        for role, f in sorted(r['files'].items()):
            d = f['sha256']
            why = None
            if role not in ROLES:
                why = 'role outside allowlist'
            elif role == 'cnf' and d != manifest[r['id']]:
                why = 'source copy differs from the manifest'
            if d in tracked:
                loc = tracked[d]
            elif d in staged:
                loc = 'bundle'
            else:
                p = ARCH / d
                try:
                    st = os.lstat(p)
                except FileNotFoundError:
                    ent['unavailable'].append(role)
                    continue
                if not stat.S_ISREG(st.st_mode):
                    why = why or 'not a regular file'
                b = p.read_bytes() if why is None else b''
                if why is None and (sha256(b).hexdigest() != d or len(b) != f['size']):
                    why = 'bytes differ from the inventory'
                if why is None and role in ('model.json', 'cert.json'):
                    try:
                        cs = json.loads(b).get('cnf_sha256')
                    except ValueError:
                        cs = None
                    if cs != manifest[r['id']]:
                        why = 'witness cnf_sha256 differs from the manifest'
                if why:
                    rejected.append(dict(id=r['id'], role=role, sha256=d, reason=why))
                    ent['unavailable'].append(role)
                    continue
                staged[d] = b
                loc = 'bundle'
            ent['files'][role] = dict(sha256=d, size=f['size'], location=loc)
        index.append(ent)
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, compresslevel=9, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
            for d in sorted(staged):
                ti = tarfile.TarInfo(d)
                ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(staged[d]), 0o644, 0, 0, 0, '', ''
                tf.addfile(ti, io.BytesIO(staged[d]))
    blob = buf.getvalue()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'objects.tar.gz').write_bytes(blob)
    ref = sorted({f['location'] for e in index for f in e['files'].values() if f['location'] != 'bundle'})
    summ = dict(ids=len(index), certified=sum(e['recorded_result'] == 'certified' for e in index),
                ids_complete=sum(1 for e in index if e['files'] and not e['unavailable']),
                ids_unavailable=[e['id'] for e in index if e['unavailable']], objects=len(want),
                deposited=len(staged), reused_tracked=len({f['sha256'] for e in index for f in e['files'].values() if f['location'] != 'bundle'}),
                tracked_locations=ref, rejected=rejected, deposited_bytes=sum(map(len, staged.values())),
                bundle=dict(name='objects.tar.gz', sha256=sha256(blob).hexdigest(), bytes=len(blob)))
    (OUT / 'index.json').write_text(json.dumps(dict(summary=summ, ids=index), indent=1) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'tracked_locations'}), len(ref), 'tracked locations')


if __name__ == '__main__':
    main()
