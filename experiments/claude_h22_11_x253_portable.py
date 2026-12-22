"""H22-11: the older X253 evidence (G22-11's deposit of four witnesses) made independently portable.
G22-11's two commands both need SCRATCH (the host scan and the deposit build); nothing re-checks the deposit from a
checkout alone. 'check' does that from repository files only:
  bundle    D21-14 check of bundles.tar.gz against deposit.json (digest, sizes, canonical form);
  labels    per entry: the deposited cnf's sha256 = X253's original digest for that source ID (x253-heldout13/j3), the
            witness's cnf_sha256 = the same digest; the answer kind (model = SAT, certificate = UNSAT) against X253's
            truth label (None = unlabelled) and against AJ5's reported answer for that source, if any;
  replay    each entry from the bundle bytes on a COPY with the unchanged verifier (v11 / verify_model);
  controls  on copies: every witness with another entry's source written under its cnf name (swapped source) must be
            rejected; every certificate without its .rup (omitted proof) must not be accepted.
'run' executes 'check' three times and compares the results: in this checkout; in a disposable clone of HEAD (git clone,
fresh temp dir, SCRATCH unset); in a minimal copy holding only DEPS (git init, nothing else). A fourth copy omits one
dependency (verifier/verify_certificate_v8.py) and must fail. Gaps found in G22-11's commands are reported.
Output: experiments/results/h22-11-x253-portable/portable.json (run) -- check prints its JSON to stdout.
Run from the repository root: python3 -m experiments.claude_h22_11_x253_portable run      (check: ... check)
Written by Opus (Claude Opus 5.5) for todo.md task H22-11.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'h22-11-x253-portable'
DEP = R / 'g22-11-aj5-replication'
DEPS = ['experiments/claude_h22_11_x253_portable.py', 'experiments/claude_d21_14_deposit_portability.py',
        'experiments/results/g22-11-aj5-replication/deposit.json', 'experiments/results/g22-11-aj5-replication/bundles.tar.gz',
        'experiments/results/x253-heldout13/j3/run.jsonl', 'experiments/results/aj5-hashseed-audit/run.jsonl',
        'verifier/verify_model.py', 'verifier/verify_certificate.py', 'verifier/verify_certificate_v4.py',
        'verifier/verify_certificate_v6.py', 'verifier/verify_certificate_v7.py', 'verifier/verify_certificate_v8.py',
        'verifier/verify_certificate_v9.py', 'verifier/verify_certificate_v10.py', 'verifier/verify_certificate_v11.py']
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def verify(kind, path):
    cmd = [sys.executable, 'verifier/verify_certificate_v11.py', str(path)] if kind == 'cert' else [sys.executable, '-c', MODEL, str(path)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    last = (p.stdout.strip().splitlines() or [''])[-1][:100]
    accepted = p.returncode == 0 and last == ('ACCEPT' if kind == 'cert' else 'None')
    return dict(rc=p.returncode, last=last, err=p.stderr.strip()[-120:], accepted=accepted)


def check():
    sys.path.insert(0, '.')
    from experiments.claude_d21_14_deposit_portability import check as d14
    dep = json.loads((DEP / 'deposit.json').read_text())
    blob = (DEP / 'bundles.tar.gz').read_bytes()
    sizes = {f['sha256']: f['size'] for e in dep['entries'] for f in e['files'].values()}
    ok, why = d14(blob, sizes, dep['bundle_sha256'])
    with tarfile.open(DEP / 'bundles.tar.gz') as tf:
        data = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
    x253 = {json.loads(l)['id']: json.loads(l) for l in (R / 'x253-heldout13/j3/run.jsonl').read_text().splitlines() if l.strip()}
    aj5 = {}
    for l in (R / 'aj5-hashseed-audit/run.jsonl').read_text().splitlines():
        r = json.loads(l)
        for a in ('v7k23r2', 'v7k23'):
            if r[a]['result'] == 'certified':
                aj5.setdefault(r['id'], set()).add(r[a]['answer'])
    entries, controls = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i, e in enumerate(dep['entries']):
            d = Path(tmp) / f'e{i}'
            d.mkdir()
            for f in e['files'].values():
                (d / f['name']).write_bytes(data[f['sha256']])
            wrole = e['kind'] + '.json'
            w = d / e['files'][wrole]['name']
            orig = x253[e['source']]['sha256']
            cnf_ok = sha256((d / e['files']['cnf']['name']).read_bytes()).hexdigest() == orig
            wit_ok = json.loads(w.read_bytes()).get('cnf_sha256') == orig
            label = 'SAT' if e['kind'] == 'model' else 'UNSAT'
            truth = x253[e['source']]['truth']
            rep = aj5.get(e['source'])
            entries.append(dict(source=e['source'], original_sha256=orig, kind=e['kind'], label=label,
                                cnf_equals_original=cnf_ok, witness_binds_original=wit_ok,
                                x253_truth=truth, agrees_with_x253_truth=None if truth is None else (truth is (label == 'SAT')),
                                aj5_reported=sorted(map(str, rep)) if rep else None,
                                agrees_with_aj5=None if not rep else rep == {label == 'SAT'},
                                replay=verify(e['kind'], w)))
        for i, e in enumerate(dep['entries']):
            for j, o in enumerate(dep['entries']):
                if i == j:
                    continue
                d = Path(tmp) / f's{i}_{j}'
                d.mkdir()
                for role, f in e['files'].items():
                    src = o['files']['cnf'] if role == 'cnf' else f
                    (d / f['name']).write_bytes(data[src['sha256']])
                r = verify(e['kind'], d / e['files'][e['kind'] + '.json']['name'])
                controls.append(dict(control='swapped source', witness=e['source'], source_from=o['source'], result=r, ok=not r['accepted']))
            if 'rup' in e['files']:
                d = Path(tmp) / f'o{i}'
                d.mkdir()
                for role, f in e['files'].items():
                    if role != 'rup':
                        (d / f['name']).write_bytes(data[f['sha256']])
                r = verify(e['kind'], d / e['files']['cert.json']['name'])
                controls.append(dict(control='omitted proof', witness=e['source'], result=r, ok=not r['accepted']))
    return dict(d21_14_check=ok, reason=why, entries=entries, controls=controls,
                all_replayed=all(x['replay']['accepted'] for x in entries),
                all_labels_bound=all(x['cnf_equals_original'] and x['witness_binds_original'] for x in entries),
                controls_ok=all(c['ok'] for c in controls), controls_n=len(controls))


def run_in(cwd):
    env = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
    p = subprocess.run([sys.executable, '-m', 'experiments.claude_h22_11_x253_portable', 'check'], cwd=cwd, capture_output=True, text=True, env=env, timeout=1800)
    try:
        return json.loads(p.stdout), p.returncode, p.stderr[-300:]
    except ValueError:
        return None, p.returncode, p.stderr[-300:]


def strip(r):
    """results comparable across locations (no temp paths)"""
    return None if r is None else json.loads(json.dumps(r).replace(str(Path.cwd()), '<root>'))


def main():
    here = check()
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / 'clone'
        subprocess.run(['git', 'clone', '-q', f'file://{Path.cwd()}', str(clone)], check=True)
        head = subprocess.run(['git', 'rev-parse', '--short=9', 'HEAD'], cwd=clone, capture_output=True, text=True).stdout.strip()
        in_clone, rc_c, err_c = run_in(clone)
        mini = Path(tmp) / 'minimal'
        for p in DEPS:
            (mini / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, mini / p)
        subprocess.run(['git', 'init', '-q', str(mini)], check=True)
        files_in_minimal = sorted(str(p.relative_to(mini)) for p in mini.rglob('*') if p.is_file() and '.git' not in p.parts)
        in_mini, rc_m, err_m = run_in(mini)
        omit = Path(tmp) / 'omit'
        shutil.copytree(mini, omit)
        (omit / 'verifier/verify_certificate_v8.py').unlink()
        in_omit, rc_o, err_o = run_in(omit)
    norm = lambda r: None if r is None else {k: v for k, v in r.items()}
    def same(a, b):
        if a is None or b is None:
            return False
        sa = [(e['source'], e['replay']['accepted'], e['cnf_equals_original'], e['witness_binds_original']) for e in a['entries']]
        sb = [(e['source'], e['replay']['accepted'], e['cnf_equals_original'], e['witness_binds_original']) for e in b['entries']]
        ca = [(c['control'], c['witness'], c.get('source_from'), c['result']['accepted']) for c in a['controls']]
        cb = [(c['control'], c['witness'], c.get('source_from'), c['result']['accepted']) for c in b['controls']]
        return sa == sb and ca == cb and a['d21_14_check'] == b['d21_14_check']
    omit_failed = in_omit is None or not in_omit['all_replayed']
    out = dict(clone_head=head,
               checkout=here, clone=dict(rc=rc_c, same_as_checkout=same(here, in_clone), err=err_c if rc_c else ''),
               minimal_copy=dict(files=files_in_minimal, n=len(files_in_minimal), rc=rc_m, same_as_checkout=same(here, in_mini), err=err_m if rc_m else ''),
               omission_control=dict(omitted='verifier/verify_certificate_v8.py', rc=rc_o, failed=omit_failed,
                                     replays=[(e['source'], e['replay']['accepted'], e['replay']['err'][-80:]) for e in in_omit['entries']] if in_omit else None,
                                     err=err_o[-200:]),
               gaps_in_g22_11=['both reproduce commands (scan, deposit) need SCRATCH; no repository-only re-check of the deposit existed',
                               'deposit.json records replay_from_bundle as the last stdout line only; random3__200_0 shows "None" (verify_model\'s ok reason), not a verdict word',
                               'the deposit does not list its verifier dependencies (v11 imports v10 -> v9 -> v8 -> v7 -> v6 -> v4 -> verify_certificate, and verify_model)'],
               summary=dict(entries=len(here['entries']), replayed=sum(e['replay']['accepted'] for e in here['entries']),
                            labels_bound=here['all_labels_bound'], d21_14=here['d21_14_check'],
                            controls=here['controls_n'], controls_ok=here['controls_ok'],
                            clone_same=same(here, in_clone), minimal_same=same(here, in_mini), omission_fails=omit_failed))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'portable.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        print(json.dumps(check()))
    else:
        main()
