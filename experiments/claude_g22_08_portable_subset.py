"""G22-08: does checking only the documented portable subset reproduce the full replay?
Documented files: G22-03's minimal portable set (experiments/results/g22-03-offline-deps/joint.json, 31 paths); their
sha256 must equal G22-03's recorded digests before anything runs.
Arms (each a disposable directory, `git init` + one commit, bytecode writes disabled):
  full      a fresh `git clone` of HEAD (the whole repository);
  portable  an EMPTY directory holding only the 31 documented files;
  omitted   the portable set minus one documented file, for two choices: a required module
            (experiments/claude_d21_03_child_cpu.py) and a required evidence object (the 99dd29fe….cnf.gz).
In each arm E21-11 runs through a wrapper kept OUTSIDE the arm (so the arm's tree is unchanged) that imports E21-11 and
captures the bytes of the summary.json it writes into its temporary directory; that summary holds the per-input outcomes
(90 D20 units, 200 Y20-18 records). Compared between full and portable: the E21-11 verdict, the output summary digest
(against expected.json's archived 008d9d6f…), the two archived bundle digests E21-11 binds (D21-01 manifest
bundle.sha256, D21-05 index summary.bundle.sha256: recomputed from the arm's bundle bytes), and every per-input outcome.
For the omitted arms the failure text is kept and whether it names the omitted path (or its object) is reported.
Output: experiments/results/g22-08-portable-subset/run.json.
Run from the repository root: python3 -m experiments.claude_g22_08_portable_subset
Written by Opus (Claude Opus 5.5) for todo.md task G22-08.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

OUT = Path('experiments/results/g22-08-portable-subset')
G03 = Path('experiments/results/g22-03-offline-deps')
OMIT = ['experiments/claude_d21_03_child_cpu.py',
        'experiments/results/cnf-opus-dec17-review/evidence/99dd29fe2144db7cc987b6d6c19d233543e80e610a3efb63517e517fe7e855d2.cnf.gz']
WRAP = r'''
import json, sys
from pathlib import Path
sys.path.insert(0, '.')
cap = {}
_wb = Path.write_bytes
def wb(self, data):
    if self.name == 'summary.json':
        cap['summary'] = data
    return _wb(self, data)
Path.write_bytes = wb
import experiments.claude_e21_11_offline_check as E
try:
    r = E.run()
    res = dict(verdict='PASS', result=r)
except E.Fail as e:
    res = dict(verdict='FAIL', reason=str(e)[:400])
except Exception as e:
    res = dict(verdict='ERROR', reason=f'{type(e).__name__}: {e}'[:400])
if 'summary' in cap:
    res['summary'] = json.loads(cap['summary'])
    import hashlib
    res['summary_sha256'] = hashlib.sha256(cap['summary']).hexdigest()
m1 = Path('experiments/results/d21-01-deposit/objects.tar.gz'); m5 = Path('experiments/results/d21-05-y2018-deposit/objects.tar.gz')
res['bundle_sha256'] = {k: (hashlib_ := __import__('hashlib')).sha256(p.read_bytes()).hexdigest() if p.is_file() else None for k, p in (('d21_01', m1), ('d21_05', m5))}
print('G2208' + json.dumps(res))
'''


def git(cwd, *a):
    return subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True, check=True)


def commit(d):
    git(d, 'init', '-q')
    git(d, 'add', '-A')
    git(d, '-c', 'user.name=g22-08', '-c', 'user.email=g22-08@invalid', 'commit', '-qm', 'arm')


def run_arm(d, wrapper):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    pr = subprocess.run([sys.executable, wrapper], cwd=d, capture_output=True, text=True, env=env)
    line = next((l for l in pr.stdout.splitlines() if l.startswith('G2208')), None)
    return json.loads(line[5:]) if line else dict(verdict='ERROR', reason=pr.stderr.strip()[-400:])


def main():
    doc = json.loads((G03 / 'joint.json').read_text())['minimal_portable_set']
    rec = {r['path']: r['sha256'] for k in ('required', 'merely_read') for r in json.loads((G03 / 'deps.json').read_text())[k]}
    digest_ok = {p: sha256(Path(p).read_bytes()).hexdigest() == rec[p] for p in doc}
    assert all(digest_ok.values()), [p for p, v in digest_ok.items() if not v]
    exp = json.loads(Path('experiments/results/e21-11-offline-check/expected.json').read_text())
    m1 = json.loads(Path('experiments/results/d21-01-deposit/manifest.json').read_text())['bundle']['sha256']
    y5 = json.loads(Path('experiments/results/d21-05-y2018-deposit/index.json').read_text())['summary']['bundle']['sha256']
    res = dict(documented=len(doc), documented_digests_match_g22_03=True, archived=dict(output_summary_sha256=exp['output_summary_sha256'],
                                                                                         d21_01_bundle_sha256=m1, d21_05_bundle_sha256=y5))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        wrapper = tmp / 'wrap.py'
        wrapper.write_text(WRAP)
        full = tmp / 'full'
        subprocess.run(['git', 'clone', '-q', '--depth', '1', f'file://{Path.cwd()}', str(full)], check=True)
        res['head'] = git(full, 'rev-parse', '--short=9', 'HEAD').stdout.strip()
        arms = {'full': full}
        for name, skip in [('portable', None)] + [(f'omitted:{o}', o) for o in OMIT]:
            d = tmp / f'a{len(arms)}'
            for p in doc:
                if p == skip:
                    continue
                q = d / p
                q.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, q)
            commit(d)
            arms[name] = d
        out = {k: run_arm(d, str(wrapper)) for k, d in arms.items()}
        res['files_in_arm'] = {k: int(git(d, 'ls-files').stdout.count('\n')) for k, d in arms.items()}
    f, p = out['full'], out['portable']
    per = lambda r, k: (r.get('summary') or {}).get(k, {}).get('per_unit' if k == 'd20' else 'per_record', {})
    diff = {k: sorted(x for x in set(per(f, k)) | set(per(p, k)) if per(f, k).get(x) != per(p, k).get(x)) for k in ('d20', 'y20_18')}
    res['arms'] = {k: dict(verdict=v['verdict'], reason=v.get('reason'), summary_sha256=v.get('summary_sha256'), bundle_sha256=v.get('bundle_sha256'),
                           outcomes={s: (v.get('summary') or {}).get(s, {}).get('outcomes') for s in ('d20', 'y20_18')}) for k, v in out.items()}
    res['comparison'] = dict(
        both_pass=f['verdict'] == p['verdict'] == 'PASS',
        output_digest_full_eq_archived=f.get('summary_sha256') == exp['output_summary_sha256'],
        output_digest_portable_eq_archived=p.get('summary_sha256') == exp['output_summary_sha256'],
        bundle_digests_eq_archived={a: (r.get('bundle_sha256') or {}).get('d21_01') == m1 and (r.get('bundle_sha256') or {}).get('d21_05') == y5 for a, r in (('full', f), ('portable', p))},
        per_input=dict(d20_units=len(per(f, 'd20')), y20_18_records=len(per(f, 'y20_18')), differing=diff,
                       identical=not diff['d20'] and not diff['y20_18'] and len(per(f, 'd20')) == 90 and len(per(f, 'y20_18')) == 200))
    res['omitted'] = {o: dict(verdict=out[f'omitted:{o}']['verdict'], reason=out[f'omitted:{o}'].get('reason'),
                              names_path=(Path(o).stem in (out[f'omitted:{o}'].get('reason') or '')) or (Path(o).name.split('.')[0][:12] in (out[f'omitted:{o}'].get('reason') or '')))
                      for o in OMIT}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
