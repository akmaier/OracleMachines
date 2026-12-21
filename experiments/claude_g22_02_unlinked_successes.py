"""G22-02: close the four F21-06 successes with no link to the four deposits -- AJ11's 02894 (v7k23) and Z20-23 / W20-11's
three Langford n34 calls (n34_0 / 1 / 2) -- and compare AJ11's six timeout leftovers separately.
build SCRATCH:
  * per call (from f21-06-check-files/run.json): every file now in SCRATCH/<dir>/<tag>.*, full sha256 and size, equal to
    F21-06's recorded digest; the certificate's cnf_sha256 equal to the .cnf next to it;
  * links: every full digest searched in every tracked file under experiments/results/ (manifests, indexes, receipts of
    the four deposits and anything else), and among the members of the tracked digest-only bundles (*.tar.gz whose
    members are bare digests); hits are listed by path, so 'no link' is a measured absence;
  * deposit: successes.tar.gz (the four successes' distinct objects) and, SEPARATELY, leftovers.tar.gz (the six AJ11
    timeout leftovers' distinct objects), both D21-14 digest-only bundles, D21-14-checked; manifest.json maps call ->
    role -> name -> digest, with the class kept ('success' vs 'timeout leftover, no credit'). Leftovers are compared
    byte-wise with the successes of the same source (equal / different digests); they get no timing or decision credit.
clone: in a disposable `git clone` of HEAD, D21-14-check both tracked bundles, materialise each call under its original
  names and replay with the unchanged v11 (and v4_fast for oracle-cert-4 certificates, as F21-06); report per call and class.
Run from the repository root: python3 -m experiments.claude_g22_02_unlinked_successes build SCRATCH | clone
Written by Opus (Claude Opus 5.5) for todo.md task G22-02.
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

OUT = Path('experiments/results/g22-02-unlinked-successes')
SUCC = {('AJ11', '02894__v7k23'), ('Z20-23/W20-11', 'n34_0'), ('Z20-23/W20-11', 'n34_1'), ('Z20-23/W20-11', 'n34_2')}
HEX = re.compile(r'^[0-9a-f]{64}$')


def links(digests):
    hits = {h: [] for h in digests}
    tracked = subprocess.run(['git', 'ls-files', 'experiments/results'], capture_output=True, text=True).stdout.splitlines()
    for p in tracked:
        if p.startswith(str(OUT)):
            continue
        if p.endswith('.tar.gz'):
            try:
                with tarfile.open(p, 'r:gz') as tf:
                    names = {m.name for m in tf.getmembers()}
            except Exception:
                continue
            for h in digests:
                if h in names:
                    hits[h].append(p + '!member')
            continue
        try:
            t = Path(p).read_text(errors='ignore')
        except Exception:
            continue
        for h in digests:
            if h in t:
                hits[h].append(p)
    return hits


def build(scratch):
    import experiments.claude_d21_14_deposit_portability as D14
    S = Path(scratch)
    f06 = json.loads(Path('experiments/results/f21-06-check-files/run.json').read_text())['rows']
    calls, objs = [], {'success': {}, 'leftover': {}}
    for r in f06:
        key = (r['run'], r['tag'])
        cls = 'success' if key in SUCC else 'leftover' if r['class'].startswith('timeout, leftover') and r['run'] == 'AJ11' else None
        if cls is None:
            continue
        files = {}
        for role, rec in r['files'].items():
            p = S / r['dir'] / f"{r['tag']}.{role}"
            data = p.read_bytes() if p.is_file() else None
            h = sha256(data).hexdigest() if data is not None else None
            if data is not None:
                objs[cls][h] = data
            files[role] = dict(name=p.name, sha256=h, size=len(data) if data is not None else None, equals_f21_06=h == rec['sha256'])
        cert = json.loads((S / r['dir'] / f"{r['tag']}.cert.json").read_text())
        calls.append(dict(run=r['run'], call=r['tag'], dir=r['dir'], cls='success' if cls == 'success' else 'timeout leftover (no credit)',
                          recorded=r['result'], recorded_replay=r['replay'], cert_format=cert.get('format'), files=files,
                          cert_binds_cnf=cert.get('cnf_sha256') == files.get('cnf', {}).get('sha256')))
    hits = links({f['sha256'] for c in calls for f in c['files'].values() if f['sha256']})
    for c in calls:
        for f in c['files'].values():
            f['links'] = hits.get(f['sha256'], [])
        c['linked'] = any(f['links'] for f in c['files'].values())
    by_src = {}
    for c in calls:
        if c['cls'] == 'success' and c['run'] == 'AJ11':
            by_src[c['call'].split('__')[0]] = c
    for c in calls:
        if c['cls'] != 'success':
            s = by_src.get(c['call'].split('__')[0])
            c['vs_success_same_source'] = None if s is None else {role: f['sha256'] == s['files'][role]['sha256'] for role, f in c['files'].items()}
    OUT.mkdir(parents=True, exist_ok=True)
    bundles = {}
    for cls, fn in (('success', 'successes.tar.gz'), ('leftover', 'leftovers.tar.gz')):
        blob = D14.build([(h, objs[cls][h], {}) for h in sorted(objs[cls])])
        (OUT / fn).write_bytes(blob)
        bsha = sha256(blob).hexdigest()
        ok, why = D14.check((OUT / fn).read_bytes(), {h: len(d) for h, d in objs[cls].items()}, bsha)
        bundles[cls] = dict(path=str(OUT / fn), sha256=bsha, bytes=len(blob), objects=len(objs[cls]), d21_14_check=ok, reason=why)
    summ = dict(successes=sum(c['cls'] == 'success' for c in calls), leftovers=sum(c['cls'] != 'success' for c in calls),
                all_files_present=all(f['sha256'] for c in calls for f in c['files'].values()),
                all_equal_f21_06=all(f['equals_f21_06'] for c in calls for f in c['files'].values()),
                cert_binds_cnf=sum(c['cert_binds_cnf'] for c in calls),
                successes_linked_elsewhere=[c['call'] for c in calls if c['cls'] == 'success' and c['linked']],
                leftovers_linked_elsewhere=[c['call'] for c in calls if c['cls'] != 'success' and c['linked']],
                leftovers_identical_to_success={c['call']: c['vs_success_same_source'] for c in calls if c['cls'] != 'success' and c.get('vs_success_same_source')},
                bundles=bundles)
    (OUT / 'manifest.json').write_text(json.dumps(dict(bundles={k: v['sha256'] for k, v in bundles.items()}, calls=calls), indent=1) + '\n')
    (OUT / 'build.json').write_text(json.dumps(summ, indent=1) + '\n')
    print(json.dumps(summ, indent=1))


def clone():
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    code = r'''
import json, sys, tarfile, io, subprocess
from pathlib import Path
sys.path.insert(0, '.')
import experiments.claude_d21_14_deposit_portability as D14
O = Path('experiments/results/g22-02-unlinked-successes')
m = json.loads((O / 'manifest.json').read_text())
res = dict(bundles={}, calls={})
data = {}
for cls, fn in (('success', 'successes.tar.gz'), ('leftover', 'leftovers.tar.gz')):
    blob = (O / fn).read_bytes()
    exp = {f['sha256']: f['size'] for c in m['calls'] if (c['cls'] == 'success') == (cls == 'success') for f in c['files'].values()}
    ok, why = D14.check(blob, exp, m['bundles'][cls])
    res['bundles'][cls] = dict(d21_14_check=ok, reason=why)
    if ok:
        tf = tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz')
        data.update({x.name: tf.extractfile(x).read() for x in tf.getmembers()})
w = Path(sys.argv[1])
for i, c in enumerate(m['calls']):
    d = w / f'c{i}'
    d.mkdir()
    for f in c['files'].values():
        (d / f['name']).write_bytes(data[f['sha256']])
    cert = str(d / (c['call'] + '.cert.json'))
    r = {}
    for v in ['verify_certificate_v11'] + (['verify_certificate_v4_fast'] if c['cert_format'] == 'oracle-cert-4' else []):
        pr = subprocess.run([sys.executable, f'verifier/{v}.py', cert], capture_output=True, text=True)
        r[v] = dict(rc=pr.returncode, out=(pr.stdout.strip().splitlines() or [''])[-1][:100])
    res['calls'][c['call']] = dict(cls=c['cls'], **r)
print(json.dumps(res))
'''
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'c'
        subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{Path.cwd()}', str(c)], check=True)
        with tempfile.TemporaryDirectory() as w:
            pr = subprocess.run([sys.executable, '-c', code, w], cwd=c, capture_output=True, text=True)
        res = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.returncode == 0 and pr.stdout.strip() else dict(error=pr.stderr[-400:])
    res['head'] = head[:9]
    for cls in ('success', 'timeout leftover (no credit)'):
        cs = [v for v in res.get('calls', {}).values() if v['cls'] == cls]
        res[f'accepted_{cls.split()[0]}'] = f"{sum(all(x['rc'] == 0 for k, x in v.items() if k != 'cls') for v in cs)} / {len(cs)}"
    (OUT / 'clone.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'calls'}, indent=1))


if __name__ == '__main__':
    build(sys.argv[2]) if sys.argv[1] == 'build' else clone()
