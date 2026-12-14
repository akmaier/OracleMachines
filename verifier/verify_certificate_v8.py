"""Certificate verifier v8: v7 plus the 'ordering' kind (format oracle-cert-8).

An ordering certificate claims UNSAT by exhibiting the ordering principle (without totality) inside the source:
  n     an integer >= 2
  lit   an n x n matrix of literals, lit[j][i] for j != i (the diagonal must be 0): the literal playing x(j, i),
        "j precedes i"
The source must contain, as clauses (after the usual normalization: duplicate literals removed, sorted), the image of
  antisymmetry   (-x(i, j) v -x(j, i))                for all i < j
  transitivity   (-x(i, j) v -x(j, k) v x(i, k))      for all pairwise distinct i, j, k
  predecessor    (OR_{j != i} x(j, i))                 for every i
Soundness: the substitution x(j, i) := lit[j][i] maps every one of these clauses onto a source clause, so a model of
the source would give a model of these clauses. They are unsatisfiable for every n >= 2: with B_m(i) = OR_{j < m, j != i}
x(j, i), the B_n(i) are the predecessor clauses, B_{m-1}(i) follows by resolution from B_m(i), B_m(m-1), transitivity
and antisymmetry (V95's derivation; assume every x(j, i), j < m - 1, false: B_m(i) forces x(m-1, i), transitivity
then falsifies x(j, m-1) for j != i, antisymmetry falsifies x(i, m-1), so B_m(m-1) is falsified), down to
B_1(0) = (). The check needs no proof lines: n(n-1)(n-2) + n(n-1)/2 + n clause lookups.
The literals need not be distinct or on distinct variables (the substitution argument does not use it); an image
clause that is tautological or has repeated literals is normalized like the source, and must then still be present.
Everything else is delegated to v7 unchanged (v1 - v7 are not modified).
Usage: python3 verifier/verify_certificate_v8.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task X192.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1          # noqa: E402
import verify_certificate_v7 as V7       # noqa: E402

MAX_N = 2000


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _key(clause):
    return tuple(sorted(set(clause)))


def check_ordering(cset, cert):
    n, lit = cert.get('n'), cert.get('lit')
    if not _int(n) or not 2 <= n <= MAX_N:
        return False, f'n must be an integer in 2..{MAX_N}'
    if not isinstance(lit, list) or len(lit) != n or any(not isinstance(r, list) or len(r) != n for r in lit):
        return False, 'lit must be an n x n matrix'
    for j in range(n):
        for i in range(n):
            x = lit[j][i]
            if not _int(x) or (x == 0) != (i == j):
                return False, f'lit[{j}][{i}]: a nonzero integer off the diagonal, 0 on it'
    for i in range(n):
        if _key(lit[j][i] for j in range(n) if j != i) not in cset:
            return False, f'missing predecessor clause of element {i}'
        for j in range(i + 1, n):
            if _key((-lit[i][j], -lit[j][i])) not in cset:
                return False, f'missing antisymmetry clause ({i}, {j})'
    for i in range(n):
        for j in range(n):
            if j == i:
                continue
            a = -lit[i][j]
            for k in range(n):
                if k == i or k == j:
                    continue
                if _key((a, -lit[j][k], lit[i][k])) not in cset:
                    return False, f'missing transitivity clause ({i}, {j}, {k})'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-8':
        return V7.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    cnf = V1.normalize(V1.read_dimacs(cert_path.with_name(base + '.cnf')))
    cset = set(cnf)
    if () in cset:
        return True, None
    if cert.get('kind') == 'ordering':
        try:
            return check_ordering(cset, cert)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            return False, f'malformed certificate: {type(e).__name__}'
    return False, f'unknown kind {cert.get("kind")}'


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
