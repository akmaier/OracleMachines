"""Certificate verifier v9: v8 with a faster source reader (format oracle-cert-9; v1 - v8 unchanged).

v9 accepts exactly what v8 accepts. Only the reading of the source changes:
  read     the .cnf bytes are split once; lines starting with 'c', 'p' or '%' are dropped (as v1's read_dimacs); the
           remaining tokens are converted by int() in one pass and cut into clauses at each 0 (a trailing clause without
           0 is kept, as v1)
  clauses  each clause is normalized as v1.normalize (duplicate literals removed, tautologies dropped, sorted) into a set,
           without v1's final sort of the whole clause list (the checks only need membership)
Formats: oracle-cert-9 is checked like oracle-cert-8 ('ordering') on the faster reader; every other format, including
oracle-cert-8, is delegated to v8 unchanged.
Usage: python3 verifier/verify_certificate_v9.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task X218.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v8 as V8      # noqa: E402


def read_clause_set(raw):
    lines = raw.split(b'\n')
    body = b'\n'.join(l for l in lines if l.strip() and l.lstrip()[:1] not in (b'c', b'p', b'%'))
    toks = list(map(int, body.split()))
    out, cur = set(), []
    for v in toks:
        if v == 0:
            s = set(cur)
            if not any(-l in s for l in s):
                out.add(tuple(sorted(s)))
            cur = []
        else:
            cur.append(v)
    if cur:
        s = set(cur)
        if not any(-l in s for l in s):
            out.add(tuple(sorted(s)))
    return out


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-9':
        return V8.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    cset = read_clause_set(raw)
    if () in cset:
        return True, None
    if cert.get('kind') == 'ordering':
        try:
            return V8.check_ordering(cset, cert)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            return False, f'malformed certificate: {type(e).__name__}'
    return False, f'unknown kind {cert.get("kind")}'


def verify_read(raw, cset, cert):
    """In-process use by a route that has already read `raw` with read_clause_set (the same reader): checks the hash of
    `raw` against the certificate and the 'ordering' conditions on `cset`. The standalone verify() re-reads the file."""
    if cert.get('format') != 'oracle-cert-9':
        return False, 'not oracle-cert-9'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if () in cset:
        return True, None
    if cert.get('kind') == 'ordering':
        try:
            return V8.check_ordering(cset, cert)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            return False, f'malformed certificate: {type(e).__name__}'
    return False, f'unknown kind {cert.get("kind")}'


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
