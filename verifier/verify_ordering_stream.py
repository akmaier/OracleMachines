"""Ordering-certificate verifier with a bulk byte-level fast path (oracle-cert-10, kind 'ordering'); v10 unchanged.

Accepts exactly what verifier v10 accepts: the fast path below may only ACCEPT; whenever it does not accept (a
precondition fails or a required clause is not found), the verdict is v10's full check, run unchanged.
Fast path (all conditions must hold, otherwise v10 decides):
  cert       format oracle-cert-10, kind 'ordering', the source's sha256 matches; v10's matrix conditions (n an integer
             in 2..MAX_N, an n x n matrix of integers, 0 exactly on the diagonal); additionally every off-diagonal
             entry has a distinct absolute value (so no required clause is tautological or has repeated literals)
  layout     the bytes up to and including the 'p cnf' line consist of lines starting with 'c' or 'p'; the rest (the
             body) contains only the bytes 0-9, '-', ' ', newline; every non-empty body line ends with ' 0'; no body
             line has a '0' token before its last token (no ' 0 ' and no line starting with '0 ')
             -> every non-empty body line is exactly one clause, which v10's per-line reader indexes as the set of
             its tokens (v10 takes its per-line path on such bytes)
  index      the set of frozenset(line.split()) over the body lines (each clause's tokens plus b'0'), built in C
  check      v10's three conditions with canonical decimal literals: every predecessor clause, every antisymmetry
             clause, and every transitivity clause (-lit[i][j], -lit[j][k], lit[i][k]) is in the index; the
             transitivity clauses are tested per (i, j) with one set.issuperset call over k != i, j (in C)
Why the fast path only accepts what v10 accepts: a found key is the token set of one body line that is a single
clause with canonical nonzero literals plus its terminating 0; v10 indexes that line as tuple(sorted(set(literals)))
and the required clause has distinct, non-complementary literals, so v10's 'present' holds for it too.
Usage: python3 verifier/verify_ordering_stream.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AF7.
"""
import hashlib
from itertools import repeat
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v10 as V10    # noqa: E402

ALLOWED = b'0123456789- \n'


def fast_accept(raw, cert):
    """True if the fast path accepts; otherwise (None, reason) -- the reason is informative only."""
    if cert.get('format') != 'oracle-cert-10' or cert.get('kind') != 'ordering':
        return None, 'not an oracle-cert-10 ordering'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return None, 'hash'
    n, lit = cert.get('n'), cert.get('lit')
    if not V10._int(n) or not 2 <= n <= V10.MAX_N or not isinstance(lit, list) or len(lit) != n:
        return None, 'shape'
    if any(not isinstance(r, list) or len(r) != n for r in lit):
        return None, 'shape'
    for j in range(n):
        for i in range(n):
            x = lit[j][i]
            if not V10._int(x) or (x == 0) != (i == j):
                return None, 'matrix'
    if len({abs(lit[i][j]) for i in range(n) for j in range(n) if i != j}) != n * (n - 1):
        return None, 'repeated variable'
    p = raw.find(b'p cnf')
    if p < 0 or (p > 0 and raw[p - 1:p] != b'\n'):
        return None, 'header'
    e = raw.find(b'\n', p)
    if e < 0:
        return None, 'header'
    head, body = raw[:e], raw[e + 1:]
    if any(ln[:1] not in (b'c', b'p') for ln in head.split(b'\n')):
        return None, 'header'
    if body.translate(None, ALLOWED):
        return None, 'body bytes'
    if b' 0 ' in body or body.startswith(b'0 ') or b'\n0 ' in body:
        return None, 'inner zero'
    lines = body.split(b'\n')
    if sum(map(bytes.endswith, lines, repeat(b' 0'))) + lines.count(b'') != len(lines):
        return None, 'line layout'
    idx = set(map(frozenset, map(bytes.split, lines)))
    B = [[b'%d' % x for x in r] for r in lit]
    NB = [[b'%d' % -x for x in r] for r in lit]
    z = b'0'
    for i in range(n):
        if frozenset([B[j][i] for j in range(n) if j != i] + [z]) not in idx:
            return None, f'predecessor {i}'
        for j in range(i + 1, n):
            if frozenset((NB[i][j], NB[j][i], z)) not in idx:
                return None, f'antisymmetry {i} {j}'
    sup = idx.issuperset
    for i in range(n):
        Bi, NBi = B[i], NB[i]
        for j in range(n):
            if j == i:
                continue
            Z = list(zip(repeat(NBi[j]), NB[j], Bi, repeat(z)))
            lo, hi = (i, j) if i < j else (j, i)
            if not sup(map(frozenset, Z[:lo] + Z[lo + 1:hi] + Z[hi + 1:])):
                return None, f'transitivity {i} {j}'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') == 'oracle-cert-10' and cert.get('kind') == 'ordering':
        base = cert_path.name[:-len('.cert.json')]
        raw = cert_path.with_name(base + '.cnf').read_bytes()
        try:
            ok, _ = fast_accept(raw, cert)
        except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
            ok = None
        if ok:
            return True, None
    return V10.verify(cert_path)


if __name__ == '__main__':
    import os
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}', flush=True)
    os._exit(0 if ok else 1)                         # skip freeing the ~n^3 index objects at exit (seconds at n = 160)
