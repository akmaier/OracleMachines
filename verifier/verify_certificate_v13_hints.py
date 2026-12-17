"""Certificate verifier v13 with hinted lemmas (format oracle-cert-13h, kind extended_lrat; v1 - v14 unchanged).

Claim and definitions exactly as v13 (verify_certificate_v13.def_clauses: fresh AND / OR definitions). The proof is a list
of [clause, hints]: every line names, in order, the clauses its RUP step uses (LRAT style). Clause ids: the source's
clauses in file order are 1 .. m, then the definition clauses in the order def_clauses lists them, then each proof line
in order (the line's own id is the next one).
Check of a line [C, H]: start from the assignment making every literal of C false; for each id h in H in order, the
clause with id h must not be satisfied, and must have exactly one unassigned literal -- a literal repeated in the clause
counts once -- (which is then set true) or none
(a conflict, which ends the line's check successfully); a line whose hints end without a conflict is rejected. An
accepted line is added with the next id. The proof must contain the empty clause.
Soundness: each accepted line is RUP over the clauses with smaller ids (the hinted steps are unit propagations of them),
so it is implied by the source plus the definitions, which are satisfiable whenever the source is (v13's argument).
Usage: python3 verifier/verify_certificate_v13_hints.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AL7.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v13 as V13    # noqa: E402
import verify_model as VM               # noqa: E402


def check_hinted(clauses, cert):
    extra, why = V13.def_clauses(clauses, cert.get('defs'))
    if extra is None:
        return False, why
    db = [None] + [list(c) for c in clauses] + extra          # ids from 1
    proof = cert.get('proof')
    if not isinstance(proof, list):
        return False, 'proof must be a list'
    for li, item in enumerate(proof):
        if not (isinstance(item, list) and len(item) == 2 and isinstance(item[0], list) and isinstance(item[1], list)):
            return False, f'line {li}: not [clause, hints]'
        C, H = item
        if not all(type(l) is int and l != 0 for l in C) or not all(type(h) is int and 0 < h < len(db) for h in H):
            return False, f'line {li}: malformed'
        val = {}
        for l in C:
            v = abs(l)
            if val.get(v) == (l > 0):
                break                                          # tautological line: trivially implied
            val[v] = l < 0
        else:
            ok = False
            for h in H:
                unit = None
                for l in db[h]:
                    a = val.get(abs(l))
                    if a is None:
                        if unit is not None and unit != l:      # a repeated literal counts once
                            return False, f'line {li}: hint {h} is not unit'
                        unit = l
                    elif a == (l > 0):
                        return False, f'line {li}: hint {h} is satisfied'
                if unit is None:
                    ok = True
                    break
                val[abs(unit)] = unit > 0
            if not ok:
                return False, f'line {li}: no conflict'
        if not C:
            return True, None
        db.append(list(C))
    return False, 'no empty clause'


def verify_read(raw, cert):
    if cert.get('format') != 'oracle-cert-13h' or cert.get('kind') != 'extended_lrat':
        return False, 'not oracle-cert-13h extended_lrat'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    if any(len(c) == 0 for c in clauses):
        return True, None
    return check_hinted(clauses, cert)


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-13h':
        return V13.verify(cert_path)
    cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    return verify_read(cnf.read_bytes(), cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}', flush=True)
    os._exit(0 if ok else 1)
