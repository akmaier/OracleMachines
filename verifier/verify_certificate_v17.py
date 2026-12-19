"""Certificate verifier v17: split certificates whose cases are hinted (LRAT-style) refutations of the whole source
(v1-v16 unchanged; new file).

Format 'oracle-cert-17', kind 'split_hinted':
  {"format": "oracle-cert-17", "kind": "split_hinted", "cnf_sha256": ..., "sep": [v1, ..., vk],
   "cases": [{"sigma": [l1, ..., lk], "proof": [[clause, hints], ...]}, ...]}
Clause ids per case: the source's clauses in file order are 1..m, the sigma units m+1..m+k, proof lines follow, exactly
as verify_certificate_v13_hints numbers source clauses (no definitions).
Acceptance: sep, sigma order, no repeated sigma and coverage of all 2^k sign assignments as v3 / v15; every case's
proof accepted by verify_certificate_v13_hints.check_hinted on (source + sigma units) with no definitions -- a hinted
line is accepted only if unit propagation over exactly its hinted clauses reaches a conflict, and the proof must end in
the empty clause.
Usage: python3 verifier/verify_certificate_v17.py NAME.cert.json  (NAME.cnf beside it); other formats go to v16.
Written by Opus (Claude Opus 5.5) for todo.md task AT7.
"""
from itertools import product
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v16 as V16           # noqa: E402
import verify_certificate_v13_hints as V13H    # noqa: E402

MAX_SEP = V16.MAX_SEP


def check_split(raw_cnf, cert):
    sep = cert.get('sep')
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(not isinstance(v, int) or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    want = {tuple(v if b else -v for v, b in zip(sep, bits)) for bits in product((0, 1), repeat=len(sep))}
    src = [tuple(c) for c in raw_cnf]
    seen = set()
    for k, case in enumerate(cert.get('cases', [])):
        sigma = case.get('sigma')
        if not isinstance(sigma, list) or len(sigma) != len(sep) or [abs(l) for l in sigma] != sep:
            return False, f'case {k}: sigma does not assign sep in order'
        t = tuple(sigma)
        if t in seen:
            return False, f'case {k}: repeated sigma'
        seen.add(t)
        proof = case.get('proof')
        if not isinstance(proof, list):
            return False, f'case {k}: no proof'
        ok, why = V13H.check_hinted(src + [(l,) for l in sigma], dict(defs=[], proof=proof))
        if not ok:
            return False, f'case {k}: {why}'
    if seen != want:
        return False, f'sigmas cover {len(seen)} of {len(want)} assignments'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-17':
        return V16.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split_hinted':
        return False, 'kind is not split_hinted'
    return check_split([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
