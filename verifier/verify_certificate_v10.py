"""Certificate verifier v10: v9 with a faster per-line reader (format oracle-cert-10; v1 - v9 unchanged).

v10 accepts exactly what v9 (and v8) accept. Only the reading and indexing of the source changes:
  read     per line: if the line's last token is 0 and no other token is 0 (one clause per line, the usual DIMACS
           layout), the clause is tuple(sorted(set(literals))); otherwise the whole source is read with v9's general
           tokenizer (read_clause_set), unchanged
  index    every clause is indexed, tautologies included (no per-clause tautology test while reading)
  check    v8's 'ordering' conditions, where an image clause counts as present only if it is not tautological and is in
           the index; since v8 / v9 index exactly the non-tautological source clauses, 'present' means the same
Formats: oracle-cert-10 is checked as above; every other format is delegated to v9 unchanged.
Usage: python3 verifier/verify_certificate_v10.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task X222.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v9 as V9      # noqa: E402

MAX_N = 2000


def read_index(raw):
    out = set()
    add = out.add
    for line in raw.split(b'\n'):
        if not line or line[:1] in (b'c', b'p', b'%'):
            continue
        toks = line.split()
        if not toks:
            continue
        if line.lstrip()[:1] in (b'c', b'p', b'%') or toks[-1] != b'0' or b'0' in toks[:-1]:
            return V9.read_clause_set(raw), False
        add(tuple(sorted(set(map(int, toks[:-1])))))
    return out, True


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def present(idx, clause):
    s = set(clause)
    if any(-l in s for l in s):
        return False
    return tuple(sorted(s)) in idx


def check_ordering(idx, cert):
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
        if not present(idx, [lit[j][i] for j in range(n) if j != i]):
            return False, f'missing predecessor clause of element {i}'
        for j in range(i + 1, n):
            if not present(idx, (-lit[i][j], -lit[j][i])):
                return False, f'missing antisymmetry clause ({i}, {j})'
    for i in range(n):
        for j in range(n):
            if j == i:
                continue
            a = -lit[i][j]
            for k in range(n):
                if k == i or k == j:
                    continue
                b, c = -lit[j][k], lit[i][k]
                if a == -b or a == -c or b == -c:
                    return False, f'missing transitivity clause ({i}, {j}, {k})'
                if tuple(sorted({a, b, c})) not in idx:
                    return False, f'missing transitivity clause ({i}, {j}, {k})'
    return True, None


def verify_read(raw, idx, cert):
    if cert.get('format') != 'oracle-cert-10':
        return False, 'not oracle-cert-10'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if () in idx:
        return True, None
    if cert.get('kind') == 'ordering':
        try:
            return check_ordering(idx, cert)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            return False, f'malformed certificate: {type(e).__name__}'
    return False, f'unknown kind {cert.get("kind")}'


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-10':
        return V9.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    idx, _ = read_index(raw)
    return verify_read(raw, idx, cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
