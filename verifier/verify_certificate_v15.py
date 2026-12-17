"""Certificate verifier v15: split certificates whose cases are RUP refutations of the whole source, with the source
normalized once (v1-v14 unchanged; new file).

Format 'oracle-cert-15', kind 'split':
  {"format": "oracle-cert-15", "kind": "split", "cnf_sha256": ..., "sep": [v1, ..., vk],
   "cases": [{"sigma": [l1, ..., lk], "proof_lines": [[...], ...]}, ...]}
Acceptance (the same as verify_certificate_v3.check_split on a certificate whose every case lists all source clauses and
has sub-kind 'rup'):
  * sep: 1..MAX_SEP distinct source variables; every case's sigma assigns sep in order; no sigma repeats; the sigmas
    cover all 2^k sign assignments
  * per case: the proof lines are a RUP refutation (verify_rup_array.check_rup, same acceptance as v1's check_rup) of
    normalize(source) + the units of sigma.  normalize(source + units) = normalize(source) + units up to duplicates and
    order (a unit is never a tautology), and RUP acceptance does not depend on either, so normalizing once gives v3's
    verdict per case.
Usage: python3 verifier/verify_certificate_v15.py NAME.cert.json  (NAME.cnf beside it); other formats are passed to v3.
Written by Opus (Claude Opus 5.5) for todo.md task AR7.
"""
from itertools import product
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1      # noqa: E402
import verify_certificate_v3 as V3   # noqa: E402
import verify_rup_array as VRA       # noqa: E402

MAX_SEP = V3.MAX_SEP


def check_split(raw_cnf, cert):
    sep = cert.get('sep')
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(not isinstance(v, int) or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    want = {tuple(v if b else -v for v, b in zip(sep, bits)) for bits in product((0, 1), repeat=len(sep))}
    base = [list(c) for c in V1.normalize(raw_cnf)]
    seen = set()
    for k, case in enumerate(cert.get('cases', [])):
        sigma = case.get('sigma')
        if not isinstance(sigma, list) or len(sigma) != len(sep) or [abs(l) for l in sigma] != sep:
            return False, f'case {k}: sigma does not assign sep in order'
        t = tuple(sigma)
        if t in seen:
            return False, f'case {k}: repeated sigma'
        seen.add(t)
        lines = case.get('proof_lines')
        if not isinstance(lines, list):
            return False, f'case {k}: no proof lines'
        if [] in base:
            continue
        ok, why, _ = VRA.check_rup(base + [[l] for l in sigma], [list(c) for c in lines])
        if not ok:
            return False, f'case {k}: {why}'
    if seen != want:
        return False, f'sigmas cover {len(seen)} of {len(want)} assignments'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-15':
        return V3.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split':
        return False, 'kind is not split'
    return check_split([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
