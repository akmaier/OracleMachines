"""F21-03: the two sample file sets that differ between the Y20-18 deposit (D21-05) and the K20-22 y2018 deposit (E21-01).
Per ID (all 200): role -> digest in each deposit; classified as identical (same roles, same digests), differing roles, or
differing digests per role. For 02156 both archived models are validated independently on copies: each against the
same source bytes by verify_model (separate process) and by an in-process clause-by-clause evaluation written here
(no shared code with verify_model beyond the DIMACS reader); their assignments are compared variable by variable.
02780: the Y20-18 record (timeout, no file) is reported on its own; the K20-22 certificate is checked on a copy by
verifier v11 and reported as a separate, later trial -- it is never attached to the Y20-18 record.
Run from the repository root: python3 -m experiments.claude_f21_03_sample_diff
Written by Opus (Claude Opus 5.5) for todo.md task F21-03.
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'f21-03-sample-diff'
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'


def members(p):
    with tarfile.open(p) as tf:
        return {m.name: tf.extractfile(m).read() for m in tf.getmembers()}


def main():
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    y = json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())
    k = json.loads((R / 'e21-01-timer-deposit/index.json').read_text())
    yo = members(R / 'd21-05-y2018-deposit/objects.tar.gz')
    ko = members(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz')
    Y = {e['id']: {r: f['sha256'] for r, f in e['files'].items()} for e in y['ids']}
    K = {e['id']: {r: f['sha256'] for r, f in e['files'].items()} for e in k['k20_22_y2018']}
    assert set(Y) == set(K) == set(Y) and len(Y) == 200
    rows, cls = [], {}
    for i in sorted(Y):
        a, b = Y[i], K[i]
        if a == b:
            c = 'identical'
        elif set(a) != set(b):
            c = 'differing roles'
        else:
            c = 'differing digests'
        cls[c] = cls.get(c, 0) + 1
        if c != 'identical':
            rows.append(dict(id=i, cls=c, y20_18={r: h[:16] for r, h in a.items()}, k20_22={r: h[:16] for r, h in b.items()},
                             y20_18_record=next(e for e in y['ids'] if e['id'] == i)['recorded_result'],
                             k20_22_record=next(e for e in k['k20_22_y2018'] if e['id'] == i)['recorded_result']))
    res = dict(ids=200, classes=cls, differing=rows)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # 02156: two models on one source
        src = yo[Y['02156']['cnf']]
        assert ko[K['02156']['cnf']] == src
        cnf = [tuple(c) for c in VM.read_dimacs(src)]
        mods = {}
        for label, store, files in (('Y20-18', yo, Y['02156']), ('K20-22', ko, K['02156'])):
            d = tmp / label
            d.mkdir()
            (d / 'x.cnf').write_bytes(src)
            mb = store[files['model.json']]
            (d / 'x.model.json').write_bytes(mb)
            pr = subprocess.run([sys.executable, '-c', MODEL, str(d / 'x.model.json')], capture_output=True, text=True)
            m = json.loads(mb)
            true = set(m['true'])
            nv = max(abs(l) for c in cnf for l in c)
            sat = all(any((l > 0) == (abs(l) in true) for l in c) for c in cnf)
            mods[label] = dict(model_sha256=files['model.json'], verify_model=pr.returncode == 0, verify_model_out=pr.stdout.strip()[-80:],
                               independent_clause_check=sat, cnf_sha256_matches=m.get('cnf_sha256') == sha256(src).hexdigest(),
                               true_vars=len(true), vars=nv, _true=true)
        t1, t2 = mods['Y20-18'].pop('_true'), mods['K20-22'].pop('_true')
        res['02156'] = dict(source_sha256=sha256(src).hexdigest(), models=mods, variables_differing=len(t1 ^ t2),
                            both_valid=all(v['verify_model'] and v['independent_clause_check'] for v in mods.values()))
        # 02780: separate records
        ye = next(e for e in y['ids'] if e['id'] == '02780')
        ke = next(e for e in k['k20_22_y2018'] if e['id'] == '02780')
        d = tmp / 'k02780'
        d.mkdir()
        (d / 'x.cnf').write_bytes(ko[K['02780']['cnf']])
        (d / 'x.cert.json').write_bytes(ko[K['02780']['cert.json']])
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / 'x.cert.json')], capture_output=True, text=True)
        res['02780'] = dict(y20_18_record=dict(result=ye['recorded_result'], files=ye['files'], unavailable=ye['unavailable']),
                            k20_22_later_trial=dict(result=ke['recorded_result'], certificate_sha256=K['02780']['cert.json'],
                                                    v11_on_copy=pr.returncode == 0, v11_out=pr.stdout.strip()[-80:]),
                            kept_separate=not ye['files'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
