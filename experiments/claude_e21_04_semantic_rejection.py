"""E21-04: binding a witness to its input vs validating the witness. Hash binding (D21-02 / D21-06 controls) rejects a
witness placed on the wrong input; this checks that a wrong witness ON THE RIGHT INPUT is rejected too.
Positives: every distinct (source, witness, sidecar) set of the D20 index (objects: tracked recoveries + D21-01 bundle)
and every certified Y20-18 record (D21-05 bundle). All work happens on copies in a temporary directory; no deposit is
edited. The source bytes and the witness's cnf_sha256 are kept intact in every mutant.
Per positive: the intact copy must be accepted (verifier v11 for certificates, verify_model for models), and one mutant
must be rejected explicitly (non-zero exit, no traceback):
  model            a falsifying assignment: the original model with every literal of the source's first clause made
                   false (that clause is then falsified -- checked before the run);
  rup              the proof file replaced by the empty clause alone; used only if unit propagation on the source does not
                   already derive the empty clause (else that derivation is valid and the case is reported n/a);
  pigeon / hole kinds (capacity_hall, counting, lit_counting, hall): pigeons cut to the first one -- one pigeon fits a
                   hole, so no counting contradiction exists;
  equation kinds (xor, ek_xor, eo_xor, eo_modq, transcript_modq): equations / groups cut to the first one -- a single
                   non-empty equation implied by the source cannot be contradictory on its own.
Run from the repository root: python3 -m experiments.claude_e21_04_semantic_rejection
Written by Opus (Claude Opus 5.5) for todo.md task E21-04.
"""
from collections import Counter
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

OUT = Path('experiments/results/e21-04-semantic-rejection')
MODEL = 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)'
PIGEON = {'capacity_hall', 'counting', 'lit_counting', 'hall'}
EQUATION = {'xor': 'equations', 'ek_xor': 'groups', 'eo_xor': 'groups', 'eo_modq': 'groups', 'transcript_modq': 'groups'}


def run(d, tag, kind):
    if kind == 'cert':
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(d / f'{tag}.cert.json')], capture_output=True, text=True)
    else:
        pr = subprocess.run([sys.executable, '-c', MODEL, str(d / f'{tag}.model.json')], capture_output=True, text=True)
    out = (pr.stdout.strip().splitlines() or [''])[-1][:120]
    return pr.returncode == 0, 'Traceback' in pr.stderr, out


def first_clause(cnf):
    for ln in cnf.decode().splitlines():
        t = ln.split()
        if t and t[0] not in ('c', 'p', '%'):
            lits = [int(x) for x in t if x != '0']
            if lits:
                return lits
    return None


def up_refutes(cnf):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_model as VM
    cls = [tuple(c) for c in VM.read_dimacs(cnf)]
    return V1.check_rup(V1.normalize(cls), [[]])[0]


def mutate(files, tag):
    """returns (mutated files dict, description) or (None, reason)"""
    if 'model.json' in files:
        m = json.loads(files['model.json'])
        c = first_clause(files['cnf'])
        tr = set(m['true'])
        for l in c:
            if l > 0:
                tr.discard(l)
            else:
                tr.add(-l)
        return dict(files, **{'model.json': json.dumps(dict(m, true=sorted(tr))).encode()}), f'first clause {c[:6]} made false'
    cert = json.loads(files['cert.json'])
    k = cert.get('kind')
    if k == 'rup':
        if up_refutes(files['cnf']):
            return None, 'n/a: unit propagation refutes the source, so the empty clause alone is a valid derivation'
        return dict(files, rup=b'0\n'), 'proof = empty clause only'
    if k in PIGEON:
        return dict(files, **{'cert.json': json.dumps(dict(cert, pigeons=cert['pigeons'][:1])).encode()}), f'pigeons {len(cert["pigeons"])} -> 1'
    if k in EQUATION:
        f = EQUATION[k]
        return dict(files, **{'cert.json': json.dumps(dict(cert, **{f: cert[f][:1]})).encode()}), f'{f} {len(cert[f])} -> 1'
    return None, f'n/a: no mutation defined for kind {k}'


def write(d, tag, files, rup_name=None):
    d.mkdir()
    for role, b in files.items():
        if role == 'rup':
            (d / (rup_name or f'{tag}.rup')).write_bytes(b)
        else:
            (d / f'{tag}.{role}').write_bytes(b)


def main():
    import experiments.claude_d21_02_validate as D02
    vs = D02.load_saved()
    idx = json.loads(Path('experiments/results/d20-05-replay-index/index.json').read_text())
    pos = []
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        objs = work / 'objects'
        objs.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            vs.restore(objs, {f['sha256'] for u in idx['units'] for f in u['files'].values()})
        D02.extract(Path('experiments/results/d21-01-deposit/objects.tar.gz'), json.loads(Path('experiments/results/d21-01-deposit/manifest.json').read_text()), objs)
        seen = set()
        for u in idx['units']:
            s = vs.signature(u)
            if s in seen:
                continue
            seen.add(s)
            files = {r: (objs / h).read_bytes() for r, h in s}
            pos.append(('D20', f"{u['run']}/{u['tag']}", u['tag'], files))
        y = json.loads(Path('experiments/results/d21-05-y2018-deposit/index.json').read_text())
        with tarfile.open('experiments/results/d21-05-y2018-deposit/objects.tar.gz') as tf:
            yo = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
        for e in y['ids']:
            if e['recorded_result'] == 'certified':
                pos.append(('Y20-18', e['id'], e['id'], {r: yo[f['sha256']] for r, f in e['files'].items()}))
        rows = []
        for n, (src, label, tag, files) in enumerate(pos):
            kind = 'model' if 'model.json' in files else 'cert'
            rup_name = json.loads(files['cert.json']).get('proof') if kind == 'cert' and 'rup' in files else None
            write(work / f'i{n}', tag, files, rup_name)
            ok_i, tb_i, out_i = run(work / f'i{n}', tag, kind)
            mf, desc = mutate(files, tag)
            row = dict(set=src, positive=label, witness=kind, cert_kind=json.loads(files['cert.json']).get('kind') if kind == 'cert' else 'model',
                       intact_accepted=ok_i, intact_out=out_i, mutation=desc)
            if mf is not None:
                assert mf['cnf'] == files['cnf']
                w = json.loads(mf.get('cert.json') or mf['model.json'])
                assert w.get('cnf_sha256') == sha256(files['cnf']).hexdigest()
                write(work / f'm{n}', tag, mf, rup_name)
                ok_m, tb_m, out_m = run(work / f'm{n}', tag, kind)
                row.update(mutant_rejected=not ok_m, mutant_traceback=tb_m, mutant_out=out_m, explicit=not ok_m and not tb_m)
            rows.append(row)
    by = Counter((r['set'], r['cert_kind'], r['intact_accepted'], r.get('explicit')) for r in rows)
    out = dict(positives=len(rows), by_set=dict(Counter(r['set'] for r in rows)),
               intact_accepted=sum(r['intact_accepted'] for r in rows), mutants=sum('mutant_rejected' in r for r in rows),
               mutants_rejected_explicitly=sum(bool(r.get('explicit')) for r in rows),
               mutants_accepted=[r for r in rows if r.get('mutant_rejected') is False],
               mutants_with_traceback=[r for r in rows if r.get('mutant_traceback')],
               not_applicable=[(r['positive'], r['mutation']) for r in rows if 'mutant_rejected' not in r],
               by_kind={f'{a}|{b}|intact={c}|explicit={d}': v for (a, b, c, d), v in sorted(by.items(), key=str)}, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
