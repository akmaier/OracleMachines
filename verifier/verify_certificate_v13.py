"""Certificate verifier v13: v12 plus an 'extended_rup' kind -- a RUP refutation over the source and fresh AND / OR
definitions (format oracle-cert-13; v1 - v12 unchanged).

Claim: the source CNF F is unsatisfiable. The certificate lists definitions and a RUP proof:
  defs   [[y, op, lits], ...], op 'and' or 'or', lits a non-empty list (at most 64) of nonzero integers. y must be a
         positive integer larger than every variable of F and every earlier definition's y (so y is fresh), and every
         literal's variable must be smaller than y (a variable of F or an earlier definition). Each definition adds the
         clauses of y <-> op(lits):
           and: (-y v l) for each l, (y v -l_1 v .. v -l_k)        or: (y v -l) for each l, (-y v l_1 v .. v l_k)
  proof  a list of clauses (lists of nonzero integers), checked by verify_certificate.check_rup on F plus all
         definition clauses; it must end in the empty clause.
Soundness: every model of F extends to a model of F plus the definitions (set each y, in order, to op of its
literals' values, which are already fixed since every literal's variable is smaller than y); check_rup only derives
clauses implied by the clause set, so an accepted empty clause shows F has no model.
Limits: at most 2,000,000 definitions.
Formats: oracle-cert-13 kind extended_rup is checked as above; every other format is delegated to v12 unchanged.
Usage: python3 verifier/verify_certificate_v13.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AI8.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1         # noqa: E402
import verify_certificate_v12 as V12    # noqa: E402
import verify_model as VM               # noqa: E402

MAX_DEFS, MAX_ARITY = 2000000, 64


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def def_clauses(clauses, defs):
    """The definition clauses, or (None, reason) if a definition is malformed."""
    top = max((abs(l) for c in clauses for l in c), default=0)
    if not isinstance(defs, list) or len(defs) > MAX_DEFS:
        return None, 'defs must be a list of at most 2,000,000 definitions'
    out = []
    for i, d in enumerate(defs):
        if not (isinstance(d, list) and len(d) == 3):
            return None, f'definition {i}: not [y, op, lits]'
        y, op, lits = d
        if not (_int(y) and y > top):
            return None, f'definition {i}: variable not fresh'
        if op not in ('and', 'or') or not isinstance(lits, list) or not 1 <= len(lits) <= MAX_ARITY:
            return None, f'definition {i}: bad op or arity'
        if any(not _int(l) or l == 0 or abs(l) >= y for l in lits):
            return None, f'definition {i}: literal not over earlier variables'
        if op == 'and':
            out += [[-y, l] for l in lits] + [[y] + [-l for l in lits]]
        else:
            out += [[y, -l] for l in lits] + [[-y] + list(lits)]
        top = y
    return out, None


def check_extended(clauses, cert):
    extra, why = def_clauses(clauses, cert.get('defs'))
    if extra is None:
        return False, why
    proof = cert.get('proof')
    if not (isinstance(proof, list) and all(isinstance(c, list) and all(_int(l) and l != 0 for l in c) for c in proof)):
        return False, 'proof must be a list of clauses of nonzero integers'
    return V1.check_rup(V1.normalize([list(c) for c in clauses] + extra), proof)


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
        return V12.verify(cert_path)
    cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    return verify_read(cnf.read_bytes(), cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
