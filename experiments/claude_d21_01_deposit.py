"""D21-01: deposit the D20 objects that the December 21 review could not recover (replayed.json 'missing', 42 digests)
from this producer host's archive/d20-01/objects.
Allowlist: an object is staged only if its digest is in 'missing', the archive entry is a regular file (not a link) named
by its digest, its bytes hash to that digest, and the D20-05 index gives it a research role (cnf, cert.json, model.json,
rup). Members are named by digest only, sorted, with mode 0644, uid / gid 0, empty owner names and mtime 0; the gzip
header carries no name or time. Nothing else from the archive or the host is read.
Output (experiments/results/d21-01-deposit/): objects.tar.gz and manifest.json (per digest: sha256, bytes, roles,
index units; the digests still missing; the bundle's own sha256 / bytes).
Run from the repository root: python3 -m experiments.claude_d21_01_deposit
Written by Opus (Claude Opus 5.5) for todo.md task D21-01.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import tarfile

ARCH = Path('archive/d20-01/objects')
REVIEW = Path('experiments/results/cnf-opus-dec21-review/replayed.json')
INDEX = Path('experiments/results/d20-05-replay-index/index.json')
OUT = Path('experiments/results/d21-01-deposit')
ROLES = {'cnf', 'cert.json', 'model.json', 'rup'}


def main():
    missing = sorted(json.loads(REVIEW.read_bytes())['missing'])
    units = json.loads(INDEX.read_bytes())['units']
    roles, used = defaultdict(set), defaultdict(list)
    for u in units:
        for role, f in u['files'].items():
            roles[f['sha256']].add(role)
            used[f['sha256']].append(f"{u['run']}/{u['tag']}")
    staged, still, rejected = [], [], []
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, compresslevel=9, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
            for d in missing:
                p = ARCH / d
                try:
                    st = os.lstat(p)
                except FileNotFoundError:
                    still.append(d)
                    continue
                if not stat.S_ISREG(st.st_mode):
                    rejected.append(dict(sha256=d, reason='not a regular file'))
                    continue
                data = p.read_bytes()
                if sha256(data).hexdigest() != d:
                    rejected.append(dict(sha256=d, reason='content digest differs from name'))
                    continue
                if not roles[d] or not roles[d] <= ROLES:
                    rejected.append(dict(sha256=d, reason=f'role outside allowlist: {sorted(roles[d])}'))
                    continue
                ti = tarfile.TarInfo(d)
                ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(data), 0o644, 0, 0, 0, '', ''
                tf.addfile(ti, io.BytesIO(data))
                staged.append(dict(sha256=d, bytes=len(data), roles=sorted(roles[d]), units=sorted(used[d])))
    blob = buf.getvalue()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'objects.tar.gz').write_bytes(blob)
    man = dict(source='archive/d20-01/objects (producer host)', requested=len(missing), staged=len(staged),
               still_missing=still, rejected=rejected, staged_bytes=sum(s['bytes'] for s in staged),
               bundle=dict(name='objects.tar.gz', sha256=sha256(blob).hexdigest(), bytes=len(blob)), objects=staged)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1) + '\n')
    print(json.dumps({k: v for k, v in man.items() if k != 'objects'}))


if __name__ == '__main__':
    main()
