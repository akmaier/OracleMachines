"""Certificate verifier v27: v21's DRUP check with deletion steps ignored by design (v1-v26 unchanged; new file).

Format 'oracle-cert-27', kind 'drup': v21's (NAME.cert.json with cnf_sha256 and a plain-file-name 'proof'; proof lines are
clauses ending in 0, 'd ...' lines are deletions). Acceptance: v21's check_drup run on the addition steps only -- every
addition must be RUP over the source plus all earlier additions, the empty clause must be derived. Ignoring a deletion
only keeps more clauses available, so every certificate v21 accepts is accepted here, and an acceptance here is a
DRUP refutation without deletions (sound by the same argument as v21). Producers whose deletions are unreliable (z3's
logs delete clauses still needed, Z20-09 / K20-10) can be checked as they are. Cost: no clause is ever freed.
Usage: python3 verifier/verify_certificate_v27.py NAME.cert.json  (NAME.cnf beside it); other formats go to v26.
Written by Opus (Claude Opus 5.5) for todo.md task K20-11.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v21 as V21           # noqa: E402
import verify_certificate_v26 as V26           # noqa: E402


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-27':
        return V26.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'drup':
        return False, 'kind is not drup'
    pf = cert.get('proof')
    if not isinstance(pf, str) or not pf or Path(pf).name != pf:
        return False, 'proof must be a plain file name'
    try:
        steps = V21.read_steps(cert_path.with_name(pf))
    except ValueError as e:
        return False, str(e)
    ok, why, _ = V21.check_drup([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], [s for s in steps if s[0] != 'd'])
    return ok, why


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
