"""G22-04: K20-13 retention before scratch cleanup -- full digests, prefix agreement, complete bundles, replay from a clone.
build SCRATCH: for each of the 41 calls F21-11 classed 'certified, witness available' (k20_13 rows of
  f21-11-panel-provenance/run.json), read every file K20-13 left for the call (SCRATCH/k2013/certs/<tag>.*: cert.json,
  the .cnf copy next to it, the .rup sidecar where the certificate names one) and the original source
  (SCRATCH/k2013/src/<source_tag>.cnf); record full sha256 and size per role; check (a) each full witness digest starts
  with F21-11's recorded 16-hex prefix, (b) the source equals F21-11's source_sha256 and, where listed, K20-13's tracked
  manifest, (c) the certificate's cnf_sha256 equals the .cnf next to it and the original source, (d) a named sidecar is
  present. A call is a complete bundle when cert, cnf and any named sidecar are present. Every distinct object goes into
  one D21-14-style digest-only bundle (k2013-objects.tar.gz: bare-digest names, sorted, normalised headers, gzip without
  name / time); manifest.json maps call -> role -> file name -> digest. D21-14's check() is run on the bundle bytes.
clone: in a disposable `git clone` of HEAD (temporary directory), D21-14-check the tracked bundle, materialise each
  call's files under their original names in a fresh directory and replay with the unchanged verifier v13 (as F21-11),
  from the clone's own verifier/; report per call. Nothing in SCRATCH or the checkout is touched.
K20-14 stays receipt-only (its route wrote no witness; F21-11): not part of the bundle.
Run from the repository root: python3 -m experiments.claude_g22_04_k2013_retention build SCRATCH | clone
Written by Opus (Claude Opus 5.5) for todo.md task G22-04.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/g22-04-k2013-retention')
BUNDLE = OUT / 'k2013-objects.tar.gz'


def build(scratch):
    import experiments.claude_d21_14_deposit_portability as D14
    S = Path(scratch) / 'k2013'
    f11 = json.loads(Path('experiments/results/f21-11-panel-provenance/run.json').read_text())['k20_13']
    man = {m['tag']: m['sha256'] for m in json.loads(Path('experiments/results/k20-13-base-gate/manifest.json').read_text())}
    calls, objs = [], {}
    for r in f11:
        if r['class'] != 'certified, witness available':
            continue
        tag = f"{r['source_tag']}__{r['arm']}" if r['arm'] != 'gate' else r['source_tag']
        files = {}
        for p in sorted((S / 'certs').glob(f'{tag}.*')):
            role = p.name[len(tag) + 1:]
            data = p.read_bytes()
            h = sha256(data).hexdigest()
            objs[h] = data
            files[role] = dict(name=p.name, sha256=h, size=len(data))
        sp = S / 'src' / f"{r['source_tag']}.cnf"
        src = None
        if sp.is_file():
            data = sp.read_bytes()
            h = sha256(data).hexdigest()
            objs[h] = data
            src = dict(name=sp.name, sha256=h, size=len(data))
        cert = json.loads((S / 'certs' / f'{tag}.cert.json').read_text()) if 'cert.json' in files else {}
        side = cert.get('proof') if isinstance(cert.get('proof'), str) else None
        pref = r['witness']
        calls.append(dict(
            call=tag, source_tag=r['source_tag'], arm=r['arm'], recorded=r['recorded'], recorded_replay=r['recorded_replay'], files=files, source=src,
            sidecar_named=side, sidecar_present=(side is None) or (side in {f['name'] for f in files.values()}),
            prefix_agreement={role: files[role]['sha256'].startswith(p) if role in files else None for role, p in pref.items()},
            prefix_roles_unrecorded=sorted(set(files) - set(pref) - {'cnf'}),
            source_equals_f21_11=src is not None and src['sha256'] == r['source_sha256'],
            source_equals_k20_13_manifest=(src['sha256'] == man[r['source_tag']]) if src and r['source_tag'] in man else None,
            cert_binds_cnf_copy=cert.get('cnf_sha256') == files.get('cnf', {}).get('sha256'),
            cert_binds_source=src is not None and cert.get('cnf_sha256') == src['sha256'],
            complete='cert.json' in files and 'cnf' in files and ((side is None) or side in {f['name'] for f in files.values()})))
    blob = D14.build([(h, objs[h], {}) for h in sorted(objs)])
    OUT.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_bytes(blob)
    bsha = sha256(blob).hexdigest()
    ok, why = D14.check(BUNDLE.read_bytes(), {h: len(d) for h, d in objs.items()}, bsha)
    summ = dict(calls=len(calls), complete_bundles=sum(c['complete'] for c in calls),
                full_digests_recovered=sum(len(c['files']) for c in calls), distinct_objects=len(objs),
                prefix_checks=sum(v is not None for c in calls for v in c['prefix_agreement'].values()),
                prefix_agree=sum(v is True for c in calls for v in c['prefix_agreement'].values()),
                prefix_missing_file=sum(v is None for c in calls for v in c['prefix_agreement'].values()),
                roles_without_recorded_prefix=sorted({r for c in calls for r in c['prefix_roles_unrecorded']}),
                sources_present=sum(c['source'] is not None for c in calls), sources_equal_f21_11=sum(c['source_equals_f21_11'] for c in calls),
                sources_in_k20_13_manifest=sum(c['source_equals_k20_13_manifest'] is not None for c in calls),
                sources_equal_k20_13_manifest=sum(c['source_equals_k20_13_manifest'] is True for c in calls),
                cert_binds_cnf_copy=sum(c['cert_binds_cnf_copy'] for c in calls), cert_binds_source=sum(c['cert_binds_source'] for c in calls),
                sidecars_named=sum(c['sidecar_named'] is not None for c in calls), sidecars_present=sum(c['sidecar_named'] is not None and c['sidecar_present'] for c in calls),
                bundle=dict(path=str(BUNDLE), sha256=bsha, bytes=len(blob), d21_14_check=ok, reason=why),
                k20_14='receipt only (route checked models in-process, wrote no witness; F21-11) -- not bundled')
    (OUT / 'manifest.json').write_text(json.dumps(dict(bundle_sha256=bsha, calls=calls), indent=1) + '\n')
    (OUT / 'build.json').write_text(json.dumps(summ, indent=1) + '\n')
    print(json.dumps(summ, indent=1))


def clone():
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'c'
        subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{Path.cwd()}', str(c)], check=True)
        code = r'''
import json, sys, tarfile, io, subprocess
from pathlib import Path
sys.path.insert(0, '.')
import experiments.claude_d21_14_deposit_portability as D14
m = json.loads(Path('experiments/results/g22-04-k2013-retention/manifest.json').read_text())
blob = Path('experiments/results/g22-04-k2013-retention/k2013-objects.tar.gz').read_bytes()
exp = {}
for c in m['calls']:
    for f in list(c['files'].values()) + ([c['source']] if c['source'] else []):
        exp[f['sha256']] = f['size']
ok, why = D14.check(blob, exp, m['bundle_sha256'])
res = dict(d21_14_check=ok, reason=why, calls={})
if ok:
    tf = tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz')
    data = {x.name: tf.extractfile(x).read() for x in tf.getmembers()}
    w = Path(sys.argv[1])
    for i, c in enumerate(m['calls']):
        d = w / f'c{i}'
        d.mkdir()
        for f in c['files'].values():
            (d / f['name']).write_bytes(data[f['sha256']])
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v13.py', str(d / (c['call'] + '.cert.json'))], capture_output=True, text=True)
        res['calls'][c['call']] = dict(rc=pr.returncode, out=(pr.stdout.strip().splitlines() or [''])[-1][:120])
print(json.dumps(res))
'''
        with tempfile.TemporaryDirectory() as w:
            pr = subprocess.run([sys.executable, '-c', code, w], cwd=c, capture_output=True, text=True)
        res = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.returncode == 0 and pr.stdout.strip() else dict(error=pr.stderr[-400:])
    res['head'] = head[:9]
    res['replayed_ok'] = sum(v['rc'] == 0 for v in res.get('calls', {}).values())
    res['replayed'] = len(res.get('calls', {}))
    (OUT / 'clone.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'calls'}, indent=1))


if __name__ == '__main__':
    build(sys.argv[2]) if sys.argv[1] == 'build' else clone()
