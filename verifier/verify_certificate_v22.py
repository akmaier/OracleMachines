"""Certificate verifier v22: RUP lemmas followed by an XOR (Gaussian) refutation over the source plus the lemmas
(v1-v21 unchanged; new file).

Format 'oracle-cert-22', kind 'rup_xor':
  {"format": "oracle-cert-22", "kind": "rup_xor", "cnf_sha256": ..., "lemmas": [[l, ...], ...],
   "equations": [[[v1, ..., vk], b], ...]}
Acceptance:
  lemmas     non-empty clauses over source variables, each RUP over the source plus the earlier lemmas
             (verify_rup_array's semantics: the lemmas followed by the empty clause are run through check_rup, and
             acceptance requires that every lemma passed -- i.e. check_rup accepts outright, or rejects exactly at the
             final empty clause);
  equations  v1's 'xor' check (verify_certificate.check_xor, unchanged) against the clause set of source + lemmas
             (normalised as v1 does): every equation x_v1 + ... + x_vk = b (mod 2) present as all 2^(k-1) clauses
             forbidding the wrong parity, k <= MAX_K, and the equations summing to 0 = 1.
Soundness: each lemma is implied by the source (RUP); each equation is implied by the clauses that spell it out; a set
of implied equations summing to 0 = 1 has no model, so the source has none.
Usage: python3 verifier/verify_certificate_v22.py NAME.cert.json  (NAME.cnf beside it); other formats go to v21.
Written by Opus (Claude Opus 5.5) for todo.md task V20-12.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v21 as V21           # noqa: E402
import verify_rup_array as VRA                 # noqa: E402

MAX_K, MAX_LEMMAS, MAX_EQS = 20, 1 << 22, 1 << 20


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool) and x != 0


def check(raw_cnf, cert):
    cnf = [tuple(c) for c in raw_cnf]
    vars_ = {abs(l) for c in cnf for l in c}
    lemmas, eqs = cert.get('lemmas'), cert.get('equations')
    if not isinstance(lemmas, list) or len(lemmas) > MAX_LEMMAS or not isinstance(eqs, list) or not eqs or len(eqs) > MAX_EQS:
        return False, 'bad lemmas / equations'
    for c in lemmas:
        if not isinstance(c, list) or not c or any(not _int(l) or abs(l) not in vars_ for l in c):
            return False, 'bad lemma'
    ok, why, _ = VRA.check_rup(cnf, [list(c) for c in lemmas] + [[]])
    if not ok and why != 'lemma not RUP: []':
        return False, f'lemmas: {why}'
    for e in eqs:
        if not (isinstance(e, list) and len(e) == 2 and isinstance(e[0], list) and 1 <= len(e[0]) <= MAX_K):
            return False, 'bad equation'
        if any(not _int(v) or v not in vars_ for v in e[0]):
            return False, 'equation variable not in source'
    cset = set(V1.normalize([list(c) for c in cnf] + [list(c) for c in lemmas]))
    return V1.check_xor(cset, [(list(vs), b) for vs, b in eqs])


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-22':
        return V21.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'rup_xor':
        return False, 'kind is not rup_xor'
    return check([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
