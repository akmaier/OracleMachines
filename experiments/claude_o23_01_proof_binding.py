"""O23-01: finding a proof versus verifying it.
Inputs (read only): I22-05's index (307 sources, 661 refs), K22-04's Dec 14 trials, the deposits they name, and the
unchanged checkers (verify_model, verify_certificate_v11 / v13, verify_certificate.check_rup as check_saved.py calls it).
  roles      every witness and proof role in the 661 refs and 9 Dec 14 trials, classed by what binds it to the statement
             (the cnf): the role's own bytes (cnf_sha256 inside the witness, proof inline), or only a file name in the
             certificate plus the index record, or only the index record;
  evening    the 00675 / 01846 substitution, rerun with the evening review's own sidecar_checks (unchanged);
  bundles    every distinct bundle (cnf, cert, rup digests and checker) that carries a separate proof file, checked three
             ways by the retained checker in a temporary directory:
               original     the deposited files as recorded;
               substituted  the rup replaced by another input's deposited proof, with its digest and location (the
                            copy is consistent metadata: every location rehashes to its digest);
               missing      the rup role and its location removed;
             and, for each copy, N23-01's file verdict and gated credit (metadata only).
Copies live in memory and temporary directories; no record, deposit or checker is changed. No solver is run.
Output: experiments/results/o23-01-proof-binding/binding.json
Run from the repository root: python3 -m experiments.claude_o23_01_proof_binding     (serial)
Written by Opus (Claude Opus 5.5) for todo.md task O23-01.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid

ROOT = Path.cwd().resolve()
R = Path('experiments/results')
OUT = Path('experiments/results/o23-01-proof-binding')
RUP = r'''
import sys
sys.path.insert(0, sys.argv[1])
from verifier.verify_model import read_dimacs
from verifier.verify_certificate import normalize, check_rup
raw = open(sys.argv[2], "rb").read()
proof = open(sys.argv[3], "rb").read()
lines = [list(map(int, line.split()))[:-1] for line in proof.splitlines()]
ok, why = check_rup(normalize(read_dimacs(raw)), lines)
print("ACCEPT" if ok else f"REJECT: {why}")
sys.exit(0 if ok else 1)
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def outcome(p):
    if p.returncode == 0 and not p.stderr and p.stdout.strip().splitlines()[-1:] in (['ACCEPT'], ):
        return 'ACCEPT'
    if p.returncode == 1 and not p.stderr and p.stdout.startswith('REJECT'):
        return p.stdout.strip()
    last = (p.stderr.strip().splitlines() or ['(no stderr)'])[-1]
    return f'checker error (exit {p.returncode}): {last[:160]}'


def check(kind, version, bodies, proof):
    """run the retained checker on a temporary layout; proof None leaves the sidecar out"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / 'w.cnf').write_bytes(bodies['cnf'])
        if kind == 'cert':
            cert = json.loads(bodies['cert.json'])
            name = cert['proof']
            assert Path(name).name == name and name.endswith('.rup')
            (base / 'w.cert.json').write_bytes(bodies['cert.json'])
            if proof is not None:
                (base / name).write_bytes(proof)
            cmd = [sys.executable, '-I', str(ROOT / 'verifier' / f'verify_certificate_{version}.py'), 'w.cert.json']
        else:
            if proof is not None:
                (base / 'w.rup').write_bytes(proof)
            cmd = [sys.executable, '-I', '-c', RUP, str(ROOT), 'w.cnf', 'w.rup']
        p = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=600)
    return outcome(p).replace(tmp, '<tmp>')


def roles(i05, k04, store):
    """binding of each witness / proof role to the statement, from the bytes themselves"""
    seen, out = {}, Counter()
    for r in i05:
        for x in r['refs']:
            for role, d in x['roles'].items():
                if role == 'cnf':
                    cls = 'statement (cnf): the digest is the identity'
                elif role == 'model.json':
                    cls = 'model: cnf_sha256 inside the witness; the assignment is the witness'
                elif role == 'cert.json':
                    if d not in seen:
                        seen[d] = json.loads(store.get(x['deposits'][role][-1]))
                    proof = seen[d].get('proof')
                    cls = ('certificate naming a proof file: cnf_sha256 inside; the proof is named by file name only, no digest'
                           if isinstance(proof, str) else
                           'certificate with inline proof lines: cnf_sha256 inside; proof inside the certificate'
                           if isinstance(proof, list) else
                           'structured certificate (no proof file): cnf_sha256 inside; the whole argument inside')
                    assert seen[d]['cnf_sha256'] == r['source']
                elif role == 'rup':
                    cls = ('rup sidecar of a certificate: bound to the certificate by file name only, to the statement by the record only'
                           if 'cert.json' in x['roles'] else
                           'bare rup proof: bound to the statement by the record only')
                else:
                    raise AssertionError(role)
                out[cls] += 1
    trials = Counter('model: cnf_sha256 inside the witness; the assignment is the witness (Dec 14 trial)'
                     for t in k04 if t['completed'] and t['witness_sha256'])
    return dict(sorted(out.items())), dict(trials)


def credit(ref, src, store):
    v, _ = valid.validate_ref(ref, src, store)
    g = valid.gated([dict(source=src, refs=[ref])], [], store)[0][0]
    return dict(file_verdict=v, n23_01_credit=g['in_completed'] or g['in_inclusive'])


def bundles(i05, store):
    by = defaultdict(list)
    for r in i05:
        for x in r['refs']:
            if 'rup' in x['roles']:
                kind = 'cert' if 'cert.json' in x['roles'] else 'bare'
                version = 'v13' if x['verifier'].startswith('v13 ') else 'v11'
                by[(kind, version if kind == 'cert' else 'check_rup', r['source'],
                    tuple(sorted(x['roles'].items())))].append(x)
    keys = sorted(by)
    out = []
    for k in keys:
        kind, checker, src, roles_ = k
        refs = by[k]
        ref = refs[0]
        bodies = {role: store.get(ref['deposits'][role][-1]) for role in ref['roles']}
        assert {role: sha(b) for role, b in bodies.items()} == ref['roles'] and bodies['cnf'] is not None
        # donor: the next bundle of the same kind (cyclic, sorted) with another source
        same = [j for j in keys if j[0] == kind]
        i = same.index(k)
        donor_key = next(j for j in same[i + 1:] + same[:i] if j[2] != src)
        donor = by[donor_key][0]
        dbytes = store.get(donor['deposits']['rup'][-1])
        assert sha(dbytes) == donor['roles']['rup'] != ref['roles']['rup']
        sub = deepcopy(ref)
        sub['roles']['rup'], sub['deposits']['rup'] = donor['roles']['rup'], deepcopy(donor['deposits']['rup'])
        miss = deepcopy(ref)
        del miss['roles']['rup']
        del miss['deposits']['rup']
        out.append(dict(
            source=src, kind=kind, checker=checker, refs=[f"{x['run']} {x['call']}" for x in refs],
            digests=dict(roles_),
            original=dict(credit(ref, src, store), checked=check(kind, checker, bodies, bodies['rup'])),
            substituted=dict(credit(sub, src, store), donor_source=donor_key[2], donor_rup=donor['roles']['rup'],
                             checked=check(kind, checker, bodies, dbytes)),
            missing=dict(credit(miss, src, store), checked=check(kind, checker, bodies, None))))
    return out


def summarize(rows):
    s = {}
    for case in ('original', 'substituted', 'missing'):
        s[case] = dict(
            file_verdict=dict(sorted(Counter(r[case]['file_verdict'] for r in rows).items())),
            n23_01_credit=sum(r[case]['n23_01_credit'] for r in rows),
            checked=dict(sorted(Counter(r[case]['checked'].split(':')[0] for r in rows).items())))
    s['credited_and_rejected'] = {case: sum(r[case]['n23_01_credit'] and r[case]['checked'] != 'ACCEPT' for r in rows)
                                  for case in ('original', 'substituted', 'missing')}
    return s


def main():
    store = valid.Store()
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    k04 = json.loads((R / 'k22-04-dec14-index/index.json').read_bytes())['trials']
    role_classes, trial_classes = roles(i05, k04, store)
    ev = runpy.run_path(str(R / 'cnf-opus-dec23-evening-review/audit.py'))
    evening = ev['sidecar_checks'](i05)
    rows = bundles(i05, store)
    by_kind = {k: summarize([r for r in rows if r['kind'] == k]) for k in ('cert', 'bare')}
    for k in by_kind:
        by_kind[k]['bundles'] = sum(r['kind'] == k for r in rows)
        by_kind[k]['refs'] = sum(len(r['refs']) for r in rows if r['kind'] == k)
        by_kind[k]['sources'] = len({r['source'] for r in rows if r['kind'] == k})
    out = dict(role_classes=role_classes, trial_classes=trial_classes, evening_00675=evening,
               summary=by_kind, bundles=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'binding.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(role_classes=role_classes, evening_00675=evening, summary=by_kind), indent=1))


if __name__ == '__main__':
    main()
