"""Standalone certificate checker, format oracle-cert-3 (split certificates).

Usage: python3 verifier/verify_certificate_v3.py CERT.cert.json | DIR

oracle-cert-3 adds one kind, "split"; every other kind and every
oracle-cert-1 / oracle-cert-2 file is passed to verify_certificate_v2.py
(which passes oracle-cert-1 to verify_certificate.py), both unchanged.

  {"format": "oracle-cert-3", "cnf_sha256": ..., "kind": "split",
   "sep": [v_1, .., v_s],                       distinct source variables, s <= 16
   "cases": [{"sigma": [l_1, .., l_s],          one literal of each sep variable
              "clauses": [i, ..],               indices into the source's clause list
                                                (DIMACS order, 0-based)
              "sub": {"kind": K, ...}}, ..]}    a certificate of kind K in
                                                oracle-cert-1's fields; for K = "rup"
                                                the lines are inline: "proof_lines"

Rule. The sigmas must be exactly the 2^s assignments of sep, each once. For
each case, the sub-CNF is the listed source clauses plus the unit clauses
of sigma; the sub-certificate must refute the sub-CNF under
verify_certificate.py's own check for kind K (RUP lines are checked by its
check_rup). Nested "split" is not allowed.
Soundness. Each sub-CNF is a subset of F plus the units of sigma, so a
refutation of it shows F and sigma unsatisfiable. Every total assignment
of F's variables agrees on sep with exactly one sigma; if it satisfied F
it would satisfy that case's sub-CNF. So F is unsatisfiable. The checker
reads only the source bytes (hash-checked) and the certificate.
Written by Opus (Claude Opus 5.5) for todo.md task X17.
"""
import hashlib
from itertools import product
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402
import verify_certificate_v2 as V2   # noqa: E402

MAX_SEP = 16


def check_sub(sub_cnf, sub):
    cnf = V1.normalize(sub_cnf)
    cset = set(cnf)
    if () in cset:
        return True, None
    kind = sub.get('kind')
    if kind == 'rup':
        return V1.check_rup(cnf, [tuple(c) for c in sub['proof_lines']])
    if kind == 'xor':
        return V1.check_xor(cset, sub['equations'])
    if kind in ('counting', 'hall', 'lit_counting'):
        return V1.check_pigeons(cnf, cset, kind, sub['pigeons'], sub['holes'])
    if kind == 'eo_xor':
        return V1.check_eo_xor(cnf, cset, sub['groups'], bool(sub.get('rup_exclusions')))
    if kind == 'eo_modq':
        return V1.check_eo_modq(cnf, cset, sub.get('q'), sub['groups'], bool(sub.get('rup_exclusions')))
    if kind == 'linear_modq':
        return V1.check_linear_modq(cset, sub)
    if kind == 'ek_xor':
        return V1.check_ek_xor(cset, sub['groups'])
    if kind == 'capacity_hall':
        return V1.check_capacity(cnf, cset, sub['pigeons'], sub['holes'])
    return False, f'unknown or disallowed sub kind {kind}'


def check_split(raw_cnf, cert):
    sep = cert.get('sep')
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(not isinstance(v, int) or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    want = {tuple(v if b else -v for v, b in zip(sep, bits)) for bits in product((0, 1), repeat=len(sep))}
    seen = set()
    for k, case in enumerate(cert.get('cases', [])):
        sigma = case.get('sigma')
        if not isinstance(sigma, list) or len(sigma) != len(sep) or [abs(l) for l in sigma] != sep:
            return False, f'case {k}: sigma does not assign sep in order'
        t = tuple(sigma)
        if t in seen:
            return False, f'case {k}: repeated sigma'
        seen.add(t)
        idx = case.get('clauses', [])
        if any(not isinstance(i, int) or i < 0 or i >= len(raw_cnf) for i in idx):
            return False, f'case {k}: clause index out of range'
        sub = case.get('sub', {})
        if sub.get('kind') == 'split':
            return False, f'case {k}: nested split'
        ok, why = check_sub([raw_cnf[i] for i in idx] + [(l,) for l in sigma], sub)
        if not ok:
            return False, f'case {k}: {why}'
    if seen != want:
        return False, f'sigmas cover {len(seen)} of {len(want)} assignments'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-3':
        return V2.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split':
        return False, 'oracle-cert-3 supports only kind split'
    raw_cnf = [tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))]
    return check_split(raw_cnf, cert)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.cert.json')) if p.is_dir() else [p]
    failed, tally = 0, Counter()
    for c in paths:
        t = time.process_time()
        try:
            ok, why = verify(c)
        except Exception as ex:
            ok, why = False, f'error: {ex!r}'
        failed += not ok
        tally[ok] += 1
        print(json.dumps(dict(certificate=c.name, verified=ok, reason=why, cpu=round(time.process_time() - t, 3))), flush=True)
    print(json.dumps(dict(total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
