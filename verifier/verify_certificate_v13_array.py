"""Certificate verifier v13 with AG4's array-indexed RUP checker (same acceptance as verify_certificate_v13.py).

oracle-cert-13 kind extended_rup is checked exactly as v13 does (verify_certificate_v13.def_clauses for the definitions,
the same normalized clause set), except that the RUP proof is checked by verify_rup_array.check_rup instead of
verify_certificate.check_rup; verify_rup_array is an independent implementation with the same acceptance (AG4). Every
other format is delegated to verify_certificate_v13.verify unchanged.
Usage: python3 verifier/verify_certificate_v13_array.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AK9.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1          # noqa: E402
import verify_certificate_v13 as V13     # noqa: E402
import verify_model as VM                # noqa: E402
import verify_rup_array as VRA           # noqa: E402


def check_extended(clauses, cert):
    extra, why = V13.def_clauses(clauses, cert.get('defs'))
    if extra is None:
        return False, why
    proof = cert.get('proof')
    if not (isinstance(proof, list) and all(isinstance(c, list) and all(V13._int(l) and l != 0 for l in c) for c in proof)):
        return False, 'proof must be a list of clauses of nonzero integers'
    ok, reason, _ = VRA.check_rup(V1.normalize([list(c) for c in clauses] + extra), proof)
    return ok, reason


def verify_read(raw, cert):
    if cert.get('format') != 'oracle-cert-13' or cert.get('kind') != 'extended_rup':
        return False, 'not oracle-cert-13 extended_rup'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    if any(len(c) == 0 for c in clauses):
        return True, None
    return check_extended(clauses, cert)


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-13':
        return V13.verify(cert_path)
    cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    return verify_read(cnf.read_bytes(), cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
