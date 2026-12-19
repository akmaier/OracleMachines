"""D17-11: can another reviewer reject a well-formed but false SAT witness and an invalid UNSAT proof from the archived
December 16 noon random panel?
SAT: s00__v7k23.model.json with its CNF (random3__200_0) from cnf-opus-dec16-noon/paired-evidence.tar.gz. Mutation:
  flip the first variable (in increasing order) whose flip falsifies some clause; the file stays oracle-model-1 with the
  same cnf_sha256.
UNSAT: proofs/random3__164_15.cnf with its RUP proof (random3__164_15.rup.gz), wrapped as an oracle-cert-1 'rup'
  certificate. Mutation: delete one proof line -- lines are tried from the last non-empty line backwards, and the first
  whose deletion makes verify_rup_array reject is the 'necessary' line used; cnf_sha256 unchanged.
Each artifact (valid control and mutant) is written beside its unchanged CNF and checked in a separate process: models
by verifier/verify_model.py's verify, certificates by verifier/verify_certificate_v11.py; return codes and output
recorded with the input hash.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_11_mutations WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-11.
"""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

OUT = Path('experiments/results/d17-11-mutations')
NOON = Path('experiments/results/cnf-opus-dec16-noon')


def check_model(p):
    pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(p)],
                        capture_output=True, text=True)
    return dict(command='verify_model.verify', returncode=pr.returncode, output=pr.stdout.strip()[:200])


def check_cert(p):
    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(p)], capture_output=True, text=True)
    return dict(command='verifier/verify_certificate_v11.py', returncode=pr.returncode, output=pr.stdout.strip()[:200])


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_rup_array as VRA
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    out = {}
    with tarfile.open(NOON / 'paired-evidence.tar.gz') as tf:
        raw = tf.extractfile('s00__v7k23.cnf').read()
        model = json.loads(tf.extractfile('s00__v7k23.model.json').read())
    h = hashlib.sha256(raw).hexdigest()
    assert model['cnf_sha256'] == h
    cnf = VM.read_dimacs(raw)
    t = set(model['true'])
    sat = lambda tt: all(any((l > 0) == (abs(l) in tt) for l in c) for c in cnf)
    assert sat(t)
    flip = next(v for v in sorted({abs(l) for c in cnf for l in c}) if not sat(t ^ {v}))
    mut = dict(model, true=sorted(t ^ {flip}))
    for tag, m in (('valid', model), ('mutant', mut)):
        (work / f'sat_{tag}.cnf').write_bytes(raw)
        (work / f'sat_{tag}.model.json').write_text(json.dumps(m))
        out[f'sat_{tag}'] = dict(cnf_sha256=h, **check_model(work / f'sat_{tag}.model.json'))
    out['sat_mutation'] = dict(source='random3__200_0 (s00, v7k23 model)', flipped_variable=flip,
                               falsified=[i for i, c in enumerate(cnf) if not any((l > 0) == (abs(l) in mut['true']) for l in c)][:5])
    raw = (NOON / 'proofs' / 'random3__164_15.cnf').read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    lines = [[int(x) for x in ln.split()[:-1]] for ln in gzip.decompress((NOON / 'proofs' / 'random3__164_15.rup.gz').read_bytes()).decode().splitlines() if ln.strip() and not ln.startswith('c')]
    cnf = VM.read_dimacs(raw)
    assert VRA.check_rup([list(c) for c in cnf], lines)[0]
    drop = None
    for i in range(len(lines) - 1, -1, -1):
        if lines[i] and not VRA.check_rup([list(c) for c in cnf], lines[:i] + lines[i + 1:])[0]:
            drop = i
            break
    assert drop is not None
    for tag, pl in (('valid', lines), ('mutant', lines[:drop] + lines[drop + 1:])):
        (work / f'unsat_{tag}.cnf').write_bytes(raw)
        (work / f'unsat_{tag}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in pl))
        (work / f'unsat_{tag}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'unsat_{tag}.rup')))
        out[f'unsat_{tag}'] = dict(cnf_sha256=h, lines=len(pl), **check_cert(work / f'unsat_{tag}.cert.json'))
    out['unsat_mutation'] = dict(source='random3__164_15', deleted_line_index=drop, deleted_line=lines[drop], proof_lines=len(lines))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
