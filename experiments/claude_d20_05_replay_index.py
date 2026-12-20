"""D20-05: an offline replay index for the objects preserved by D20-01 / D20-02 / D20-03 / D20-04 / D20-10.
build: from the committed result files of those tasks, one index entry per stored object (relative published path
'<task>/<run>/<tag>.<ext>' and sha256) and one replay unit per witness that has its source (and sidecar) stored:
D20-01 (D17-02 + S19-02 tags), D20-02 (R19-02), D20-03 (D17-01 repeats; source = the tracked December 17 archive's
evidence/<sha>.cnf.gz), D20-04 (R19-01, cert + rup + cnf), D20-10 (S19-07 both runs, R19-08 rerun). Written to
experiments/results/d20-05-replay-index/index.json.
verify ARCHIVE: in a fresh temporary directory, every replay unit is materialised under its tag from ARCHIVE/objects
(each object's sha256 re-checked) or from tracked files, then checked by verifier/verify_certificate_v11.py
(certificates) or verify_model (models) in a separate process; identical units (same witness, source and sidecar
digests) are checked once. Negative controls: (1) an R19-01 rup certificate with its proof sidecar missing, (2) a
D17-02 certificate paired with a different source -- both must be rejected. Results to verify.json.
Run from the repository root: python3 -m experiments.claude_d20_05_replay_index build | verify ARCHIVE
Written by Opus (Claude Opus 5.5) for todo.md task D20-05.
"""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/d20-05-replay-index')
EVID = Path('experiments/results/cnf-opus-dec17-review/evidence')
R = 'experiments/results/'


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    objects, units = {}, []

    def add(task, run, tag, files, src_tracked=None):
        rel = {}
        for ext, f in files.items():
            p = f'{task}/{run}/{tag}.{ext}'
            objects[p] = f['sha256']
            rel[ext] = dict(path=p, sha256=f['sha256'])
        wit = next((e for e in ('cert.json', 'model.json') if e in rel), None)
        if wit and ('cnf' in rel or src_tracked):
            units.append(dict(task=task, run=run, tag=tag, witness=wit, files=rel, source_tracked=src_tracked))

    inv = json.loads(Path(R + 'd20-01-inventory/inventory.json').read_text())
    for r in inv['rows']:
        if r['files']:
            add('d20-01', r['run'], f"{r['id']}__{r['arm']}", {**r['files'], **{k: v for k, v in r['sidecars'].items()}})
    for r in json.loads(Path(R + 'd20-02-r1902-receipts/run.json').read_text())['rows']:
        if r['files']:
            add('d20-02', 'R19-02', f"{r['id']}_p{r['pair']}_{r['arm']}", r['files'])
    for r in json.loads(Path(R + 'd20-03-witness-identity/run.json').read_text())['rows']:
        if r.get('repeat'):
            ev = EVID / f"{r['source_sha256']}.cnf.gz"
            add('d20-03', 'D17-01', f"{r['id']}_p{r['pair']}_{r['arm']}", {'model.json': dict(sha256=r['repeat']['sha256'])},
                src_tracked=dict(path=str(ev), gz=True, sha256=r['source_sha256']))
    for r in json.loads(Path(R + 'd20-04-r1901-receipts/run.json').read_text())['rows']:
        tag = f"d9748eb30378b8eb__{r['arm']}__{r['round']}"
        add('d20-04', 'R19-01', tag, r['files'])
    d10 = json.loads(Path(R + 'd20-10-t1924-links/run.json').read_text())
    for r in d10['s19_07']:
        for side, run in (('original', 'S19-07'), ('rerun', 'T19-24-S19-07')):
            if r[side]['files']:
                add('d20-10', run, f"{r['id']}__{r['arm']}", r[side]['files'])
    for r in d10['r19_08']:
        if r['rerun']['files']:
            add('d20-10', 'T19-24-R19-08', r['name'], r['rerun']['files'])
    (OUT / 'index.json').write_text(json.dumps(dict(objects=dict(sorted(objects.items())), units=units,
                                                    unique_digests=len(set(objects.values()))), indent=1))
    print(len(objects), 'paths,', len(set(objects.values())), 'digests,', len(units), 'replay units')


def check(d, tag, wit):
    if wit == 'cert.json':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)',
                             str(d / f'{tag}.model.json')], capture_output=True, text=True)
    return pr.returncode == 0, (pr.stdout.strip() or pr.stderr.strip())[-160:]


def materialise(u, objs, d):
    for ext, f in u['files'].items():
        src = objs / f['sha256']
        b = src.read_bytes()
        if hashlib.sha256(b).hexdigest() != f['sha256']:
            raise ValueError(f"object {f['sha256']} does not match its digest")
        (d / f"{u['tag']}.{ext}").write_bytes(b)
    if u.get('source_tracked'):
        s = u['source_tracked']
        b = gzip.decompress(Path(s['path']).read_bytes()) if s.get('gz') else Path(s['path']).read_bytes()
        if hashlib.sha256(b).hexdigest() != s['sha256']:
            raise ValueError('tracked source does not match')
        (d / f"{u['tag']}.cnf").write_bytes(b)


def verify(archive):
    objs = Path(archive) / 'objects'
    idx = json.loads((OUT / 'index.json').read_text())
    res, seen = [], {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for u in idx['units']:
            key = tuple(sorted((e, f['sha256']) for e, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())
            if key not in seen:
                d = td / f'u{len(seen)}'
                d.mkdir()
                try:
                    materialise(u, objs, d)
                    seen[key] = check(d, u['tag'], u['witness'])
                except (OSError, ValueError) as e:
                    seen[key] = (False, f'materialise: {e}')
            ok, why = seen[key]
            res.append(dict(task=u['task'], run=u['run'], tag=u['tag'], witness=u['witness'], accepted=ok, reason=why))
        neg = {}
        u = next(x for x in idx['units'] if x['task'] == 'd20-04')
        a = next(x for x in idx['units'] if x['task'] == 'd20-01' and x['witness'] == 'cert.json' and x['tag'].startswith('02582'))
        b = next(x for x in idx['units'] if x['task'] == 'd20-01' and x['tag'].startswith('02830'))
        for label, unit, tag in (('missing sidecar (R19-01 rup proof removed)', dict(u, files={k: v for k, v in u['files'].items() if k != 'rup'}), u['tag']),
                                 ('mismatched input (02582 certificate with the 02830 source)',
                                  dict(a, files={**{k: v for k, v in a['files'].items() if k != 'cnf'}, 'cnf': b['files']['cnf']}), a['tag'])):
            d = td / f'neg{len(neg)}'
            d.mkdir()
            try:
                materialise(unit, objs, d)
                neg[label] = check(d, tag, 'cert.json')
            except (OSError, ValueError) as e:
                neg[label] = (None, f'not run: objects missing ({e.__class__.__name__})')
    out = dict(units=len(res), distinct_checks=len(seen), accepted=sum(r['accepted'] for r in res),
               rejected=[r for r in res if not r['accepted']], negative_controls={k: dict(accepted=v[0], reason=v[1]) for k, v in neg.items()},
               negative_controls_ok=all(v[0] is False for v in neg.values()), rows=res)
    (OUT / 'verify.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    build() if sys.argv[1] == 'build' else verify(sys.argv[2])
