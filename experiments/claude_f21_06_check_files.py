"""F21-06: can the AJ11 and Z20-23 check files be replayed? Inventory by trial (run, call tag) and digest of what each
run left in its scratch work directory, joined to the recorded results; every available witness re-checked on a COPY
with the unchanged verifiers (v11 for certificates, plus v4_fast for oracle-cert-4 as Z20-23 used it; verify_model for
models). Classes per call: recorded success with files (replayable), recorded success without files (receipt only),
recorded timeout with leftover files (artifact, no credit), recorded timeout without files. Execution-time binding:
neither run recorded a witness digest at execution (AJ11 / Z20-23 rows hold the replay verdict and checker CPU only),
so every digest here is first measured now, after the call; the files' mtimes are compared with the result commit.
Run from the repository root: python3 -m experiments.claude_f21_06_check_files SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task F21-06.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

R = Path('experiments/results')
OUT = R / 'f21-06-check-files'
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def check(d, tag, kind, verifier='verifier/verify_certificate_v11.py'):
    if kind == 'cert':
        pr = subprocess.run([sys.executable, verifier, str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', MODEL, str(d / f'{tag}.model.json')], capture_output=True, text=True)
    return 'ok' if pr.returncode == 0 else 'FAIL'


def calls():
    out = []
    a = json.loads((R / 'aj11-quiet-remainder/run.json').read_text())
    for r in a['rows']:
        for arm in ('v7k23', 'v7k23t', 'v7k25'):
            out.append(dict(run='AJ11', dir='aj11', tag=f"{r['id']}__{arm}", result=r[arm]['result'], replay=r[arm].get('replay')))
    z = json.loads((R / 'z20-23-quiet-batch/run.json').read_text())
    for c in z['w2011']['calls']:
        pass
    for j, c in enumerate(z['w2011']['calls']):
        out.append(dict(run='Z20-23/W20-11', dir='z2023/w2011', tag=f'n34_{j}', result=c['result'], replay=c.get('replay')))
    for c in z['w2015']['pairs']:
        out.append(dict(run='Z20-23/W20-15', dir='z2023/w2015', tag=f"{c['id']}__{c['arm']}", result=c['result'], replay=c.get('replay')))
    for c in z['w2016']['rows']:
        out.append(dict(run='Z20-23/W20-16', dir='z2023/w2016', tag=f"{c['name']}_{c['run']}", result=c['result'], replay=c.get('replay')))
    for j, c in enumerate(z['y2016']['rows']):
        out.append(dict(run='Z20-23/Y20-16', dir='z2023/y2016', tag=f'y{j}', result=c['result'], replay=c.get('replay')))
    return out


def main(scratch):
    S = Path(scratch)
    commit_t = {p: int(subprocess.run(['git', 'log', '-1', '--format=%ct', '--', p], capture_output=True, text=True).stdout.strip())
                for p in ('experiments/results/aj11-quiet-remainder/run.json', 'experiments/results/z20-23-quiet-batch/run.json')}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for n, c in enumerate(calls()):
            d = S / c['dir']
            files = {p.name[len(c['tag']) + 1:]: p for p in d.glob(f"{c['tag']}.*")} if d.is_dir() else {}
            ct = commit_t['experiments/results/aj11-quiet-remainder/run.json' if c['run'] == 'AJ11' else 'experiments/results/z20-23-quiet-batch/run.json']
            row = dict(c, files={r: dict(sha256=sha256(p.read_bytes()).hexdigest(), size=p.stat().st_size, mtime_before_result_commit=p.stat().st_mtime <= ct)
                                 for r, p in files.items()}, digest_first_measured='now (after the call)' if files else None)
            kind = 'cert' if 'cert.json' in files else 'model' if 'model.json' in files else None
            if kind:
                w = tmp / f'c{n}'
                w.mkdir()
                for r, p in files.items():
                    shutil.copyfile(p, w / p.name)
                row['replay_now'] = check(w, c['tag'], kind)
                if kind == 'cert' and json.loads((w / f"{c['tag']}.cert.json").read_text()).get('format') == 'oracle-cert-4':
                    row['replay_now_v4_fast'] = check(w, c['tag'], 'cert', 'verifier/verify_certificate_v4_fast.py')
            succ = c['result'] == 'certified'
            row['class'] = ('success, files available' if kind else 'success, receipt only') if succ else \
                           ('timeout, leftover files (no credit)' if kind else 'timeout, no files')
            rows.append(row)
    summ = {}
    for run in sorted({r['run'] for r in rows}):
        rs = [r for r in rows if r['run'] == run]
        summ[run] = dict(calls=len(rs), **{k: sum(r['class'] == k for r in rs) for k in ('success, files available', 'success, receipt only',
                                                                                       'timeout, leftover files (no credit)', 'timeout, no files')},
                         replay_now_ok=sum(r.get('replay_now') == 'ok' for r in rs),
                         replay_matches_recorded=sum(r.get('replay_now') == 'ok' and str(r.get('replay', '')).endswith('ok') for r in rs if r['class'].startswith('success')))
    out = dict(summary=summ, execution_time_binding='none: neither run recorded a witness digest at execution', rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
