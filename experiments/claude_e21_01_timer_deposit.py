"""E21-01: deposit the K20-22 (y2018 stage, 200 calls) and K20-21 (12 calls) timer evidence that D21-04 used, before
scratch cleanup. Two digest-only bundles, each checked with D21-14's header-first check before it is written.
Binding per record (one entry per call, keyed by the record's own ID / tag):
  source   K20-22 y2018: SCRATCH/k2022/y2018/<id>.cnf against the noon C7 sample manifest
           (cnf-opus-dec20-c7-audit/audit.json, an original digest fixed before the call); K20-21: SCRATCH/k2021/<tag>.cnf
           against R19-08's manifest (r19-08-skyscrapers9/manifest.json).
  witness  K20-21 recorded witness_sha256 in its row at execution: the file must hash to it ('digest witnessed at
           execution'). K20-22 recorded no witness digest: the file's digest is FIRST MEASURED NOW, after the call
           ('digest first measured after the call'); its mtime is compared with the results commit time (existence
           before the commit, not identity).
  sidecar  *.rup files beside certificates, digest first measured now for both runs.
A record whose files are absent is marked missing; no other run's file is used. K20-22's r1901 stage (9 timeouts,
leftover files) is out of scope and not deposited. Y20-18 stays separate: K20-22's y2018 stage is a fresh trial on the same
IDs; digests shared with the D21-05 Y20-18 deposit are listed, never merged.
Output: experiments/results/e21-01-timer-deposit/{k20-22-y2018,k20-21}.tar.gz and index.json.
Run from the repository root: python3 -m experiments.claude_e21_01_timer_deposit SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task E21-01.
"""
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile

R = Path('experiments/results')
OUT = R / 'e21-01-timer-deposit'
ROLES = ('cnf', 'cert.json', 'model.json', 'rup')


def bundle(objs):
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, compresslevel=9, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as tf:
            for d in sorted(objs):
                ti = tarfile.TarInfo(d)
                ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(objs[d]), 0o644, 0, 0, 0, '', ''
                tf.addfile(ti, io.BytesIO(objs[d]))
    return buf.getvalue()


def read_reg(p):
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(st.st_mode):
        return None, None
    return p.read_bytes(), st.st_mtime


def main(scratch):
    import experiments.claude_d21_14_deposit_portability as D14
    S = Path(scratch)
    commit_t = lambda f: int(subprocess.run(['git', 'log', '-1', '--format=%ct', '--', f], capture_output=True, text=True).stdout.strip())
    y18 = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())
    y18_digests = {f['sha256'] for e in y18['ids'] for f in e['files'].values()}
    out = {}

    # K20-22 y2018
    man = json.loads((R / 'cnf-opus-dec20-c7-audit/audit.json').read_text())['original_sample_sha256_via_manifest']
    rows = json.loads((R / 'k20-22-replay-cpu/run.json').read_text())['y2018']['rows']
    ct = commit_t('experiments/results/k20-22-replay-cpu/run.json')
    objs, recs = {}, []
    for r in rows:
        i = r['id']
        e = dict(id=i, recorded_result=r['result'], recorded_replay=r.get('replay'), recorded_checker_cpu=r.get('checker_cpu'),
                 original_sha256=man[i], files={}, missing=[])
        for role in ROLES:
            b, mt = read_reg(S / 'k2022' / 'y2018' / f'{i}.{role}')
            if b is None:
                if role == 'cnf' or (role in ('cert.json', 'model.json') and r.get('replay', '').startswith(role.split('.')[0])):
                    e['missing'].append(role)
                continue
            h = sha256(b).hexdigest()
            f = dict(sha256=h, size=len(b), mtime_before_results_commit=mt <= ct)
            if role == 'cnf':
                f['binding'] = 'original digest (manifest, fixed before the call)' if h == man[i] else 'DIFFERS from manifest'
            else:
                f['binding'] = 'digest first measured after the call'
                if role in ('cert.json', 'model.json'):
                    try:
                        f['cnf_sha256_is_original'] = json.loads(b).get('cnf_sha256') == man[i]
                    except ValueError:
                        f['cnf_sha256_is_original'] = False
            f['also_in_y20_18_deposit'] = h in y18_digests
            e['files'][role] = f
            objs[h] = b
        recs.append(e)
    out['k20-22-y2018'] = (objs, recs)

    # K20-21
    man21 = {m['name']: m for m in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_text())}
    rows = json.loads((R / 'k20-21-r1908-fresh/run.json').read_text())['rows']
    ct = commit_t('experiments/results/k20-21-r1908-fresh/run.json')
    objs, recs = {}, []
    for r in rows:
        tag = f"{r['name']}_{r['run']}"
        e = dict(tag=tag, name=r['name'], run=r['run'], recorded_result=r['result'], recorded_replay=r.get('replay'),
                 recorded_checker_cpu=r.get('checker_cpu'), recorded_witness_sha256=r.get('witness_sha256'),
                 original_sha256=man21[r['name']]['sha256'], files={}, missing=[])
        for role in ROLES:
            b, mt = read_reg(S / 'k2021' / f'{tag}.{role}')
            if b is None:
                continue
            h = sha256(b).hexdigest()
            f = dict(sha256=h, size=len(b), mtime_before_results_commit=mt <= ct)
            if role == 'cnf':
                f['binding'] = 'original digest (manifest, fixed before the call)' if h == e['original_sha256'] else 'DIFFERS from manifest'
            elif role in ('cert.json', 'model.json'):
                f['binding'] = ('digest witnessed at execution' if h == r.get('witness_sha256') else 'DIFFERS from the digest recorded at execution')
            else:
                f['binding'] = 'digest first measured after the call'
            e['files'][role] = f
            objs[h] = b
        kind = (r.get('replay') or '').split(':')[0]
        for role in ('cnf', f'{kind}.json'):
            if role not in e['files'] and r['result'] == 'certified':
                e['missing'].append(role)
        recs.append(e)
    out['k20-21'] = (objs, recs)

    OUT.mkdir(parents=True, exist_ok=True)
    summ = {}
    for name, (objs, recs) in out.items():
        blob = bundle(objs)
        ok, why = D14.check(blob, {h: len(b) for h, b in objs.items()})
        assert ok, why
        (OUT / f'{name}.tar.gz').write_bytes(blob)
        b = [f['binding'] for e in recs for f in e['files'].values()]
        summ[name] = dict(records=len(recs), complete=sum(1 for e in recs if not e['missing']), missing=[(e.get('id') or e.get('tag'), e['missing']) for e in recs if e['missing']],
                          objects=len(objs), object_bytes=sum(map(len, objs.values())), bundle=dict(sha256=sha256(blob).hexdigest(), bytes=len(blob)),
                          bindings={k: b.count(k) for k in sorted(set(b))},
                          cnf_sha256_not_original=sum(1 for e in recs for f in e['files'].values() if f.get('cnf_sha256_is_original') is False),
                          shared_with_y20_18_deposit=sum(1 for e in recs for f in e['files'].values() if f.get('also_in_y20_18_deposit')),
                          d21_14_check='accepted')
    (OUT / 'index.json').write_text(json.dumps(dict(summary=summ, k20_22_y2018=out['k20-22-y2018'][1], k20_21=out['k20-21'][1]), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
