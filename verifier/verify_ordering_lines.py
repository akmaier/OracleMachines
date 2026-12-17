"""Ordering-certificate verifier with line-indexed required clauses (oracle-cert-10, kind 'ordering', plus 'lines');
v10 unchanged.

Accepts exactly what verifier v10 accepts: the fast path below may only ACCEPT; whenever it does not accept (no
'lines' field, a precondition fails, a named line is not the required clause), the verdict is v10's full check, run
unchanged on the same certificate (v10 ignores the 'lines' field).
'lines' (all line numbers count the body lines after the 'p cnf' line, from 0):
  pred   n entries: the line holding element i's predecessor clause (its tokens are compared as a multiset)
  anti   n x n matrix, entry [i][j] for i < j: the line of the antisymmetry clause (-lit[i][j], -lit[j][i]) (compared
         likewise); other entries 0
  trans  n x n matrix, entry [i][j] (i != j) = [L, O]: L lists, for k = 0 .. n-1 without i, j in increasing order, the
         line of (-lit[i][j], -lit[j][k], lit[i][k]); O is a string of n - 2 digits, digit o = the order in which that
         clause's three literals are written: ORDERS[o] lists which of (-lit[i][j], -lit[j][k], lit[i][k]) stands at
         positions 1, 2, 3
Fast path (all must hold):
  cert, layout  AF7's preconditions (verify_ordering_stream.fast_accept): oracle-cert-10 ordering, hash, v10's matrix
         conditions, distinct absolute values off the diagonal; header lines start with c / p; the body has only the
         bytes 0-9, '-', ' ', newline, every non-empty body line ends with ' 0' and has no other '0' token -> every
         non-empty body line is exactly one clause and v10 reads the body per line
  pred / anti   the named line's sorted tokens equal the required clause's canonical decimal literals plus b'0'
  trans  the named line's bytes equal the three canonical literals in the named order, space-separated, plus b' 0' --
         compared for all n - 2 clauses of an (i, j) at once with C-level maps (no clause index is built); a block with
         a single order digit is built by byte concatenation of precomputed columns
Why it only accepts what v10 accepts: a named body line equal to the required clause (as tokens) is a single clause of
canonical nonzero literals, which v10's per-line reader indexes as tuple(sorted(set(literals))); the required clause
has distinct, non-complementary literals (distinct absolute values), so v10's 'present' holds.
Usage: python3 verifier/verify_ordering_lines.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md tasks AH10 / AI10.
"""
import hashlib
from itertools import repeat
import json
from operator import call, itemgetter
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v10 as V10    # noqa: E402

ALLOWED = b'0123456789- \n'
ORDERS = [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]
GET = [itemgetter(*o) for o in ORDERS]
GETC = {str(o): g for o, g in enumerate(GET)}
DIGITS = set('012345')
JOIN = b' '.join


def preconditions(raw, cert):
    """AF7's certificate and layout conditions; returns (body lines, None) or (None, reason)."""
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
    if body.count(b' 0\n') + body.endswith(b' 0') + lines.count(b'') != len(lines):   # lines ending ' 0' + empty
        return None, 'line layout'
    return lines, None


def _line(lines, x):
    if not V10._int(x) or x < 0 or x >= len(lines):
        raise IndexError
    return lines[x]


def fast_accept(raw, cert):
    """True if the fast path accepts; otherwise (None, reason) -- the reason is informative only."""
    L = cert.get('lines')
    if not isinstance(L, dict):
        return None, 'no lines'
    lines, why = preconditions(raw, cert)
    if lines is None:
        return None, why
    n, lit = cert['n'], cert['lit']
    pred, anti, trans = L.get('pred'), L.get('anti'), L.get('trans')
    try:
        if len(pred) != n or len(anti) != n or len(trans) != n:
            return None, 'lines shape'
        B = [[b'%d' % x for x in r] for r in lit]
        NB = [[b'%d' % -x for x in r] for r in lit]
        z = b'0'
        for i in range(n):
            if sorted(_line(lines, pred[i]).split()) != sorted([B[j][i] for j in range(n) if j != i] + [z]):
                return None, f'predecessor {i}'
            for j in range(i + 1, n):
                if sorted(_line(lines, anti[i][j]).split()) != sorted((NB[i][j], NB[j][i], z)):
                    return None, f'antisymmetry {i} {j}'
        nl = len(lines)
        SP = [[x + b' ' for x in r] for r in NB]                 # -lit[j][k] + ' '  /  + ' 0'
        S0 = [[x + b' 0' for x in r] for r in NB]
        BS = [[x + b' ' for x in r] for r in B]                  # lit[i][k] + ' '  /  + ' 0'
        B0 = [[x + b' 0' for x in r] for r in B]
        cut = lambda r, lo, hi: r[:lo] + r[lo + 1:hi] + r[hi + 1:]  # k = 0 .. n-1 without i, j, in order
        for i in range(n):
            Ti = trans[i]
            for j in range(n):
                if j == i:
                    continue
                L, O = Ti[j]
                if not isinstance(L, list) or len(L) != n - 2 or not isinstance(O, str) or len(O) != n - 2:
                    return None, f'transitivity {i} {j}: shape'
                if set(map(type, L)) != {int} or min(L) < 0 or max(L) >= nl or not set(O) <= DIGITS:
                    return None, f'transitivity {i} {j}: line'
                lo, hi = (i, j) if i < j else (j, i)
                got = list(map(lines.__getitem__, L))
                a = NB[i][j]
                if O == O[0] * len(O):                             # one order for the whole block
                    o = ORDERS[int(O[0])]
                    cols = [None, cut(SP[j], lo, hi) if o.index(1) < 2 else cut(S0[j], lo, hi),
                            cut(BS[i], lo, hi) if o.index(2) < 2 else cut(B0[i], lo, hi)]
                    cols[0] = repeat(a + (b' ' if o.index(0) < 2 else b' 0'))
                    want = map(bytes.__add__, map(bytes.__add__, cols[o[0]], cols[o[1]]), cols[o[2]])
                else:
                    lits = map(call, map(GETC.__getitem__, O), zip(repeat(a), cut(NB[j], lo, hi), cut(B[i], lo, hi)))
                    want = map(bytes.__add__, map(JOIN, lits), repeat(b' 0'))
                if got != list(want):
                    return None, f'transitivity {i} {j}'
    except (TypeError, IndexError, KeyError, AttributeError, ValueError) as ex:
        return None, f'malformed lines: {type(ex).__name__}'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    raw = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf').read_bytes()
    ok, _ = fast_accept(raw, cert)
    if ok:
        return True, None
    return V10.verify(cert_path)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}', flush=True)
    os._exit(0 if ok else 1)                     # skip freeing the per-line objects (as AF7's CLI)
