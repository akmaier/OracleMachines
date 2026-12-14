"""Certificate verifier v7: v6 plus the 'transcript_modq' kind (format oracle-cert-7).

A transcript_modq certificate claims UNSAT by a weighted sum of linear equations mod q over "cells", each cell being a
Z_q-valued quantity encoded by literals of the source:
  cell kind 'onehot'  patterns = q single literals on distinct variables; the source must contain their at-least-one
                      clause and every pairwise exclusion (-a v -b); value v <=> patterns[v] is true (the others false)
  cell kind 'bits'    patterns = q full assignments (literal lists) of one variable set V (|V| <= 4); every other
                      assignment of V must be excluded by a source clause (its negation); value v <=> patterns[v] holds
  In every model each cell has exactly one value. Cells must use pairwise disjoint variables.
  groups              each: cells (distinct indices), coefs, const, mult (integers mod q), clauses (each a source clause);
                      every value tuple of the cited cells that violates  sum coefs * values = const (mod q)  must falsify
                      some cited clause under the cells' assignment (so the clauses imply the equation; q^len <= 6561)
  conclusion          sum over groups of mult * (equation) has every cell coefficient 0 and constant nonzero (mod q):
                      0 = nonzero, so no model exists (valid for every modulus q >= 2)
Everything else is delegated to v6 unchanged (v1 - v6 are not modified).
Usage: python3 verifier/verify_certificate_v7.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task X172.
"""
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1          # noqa: E402
import verify_certificate_v6 as V6       # noqa: E402

MAX_TUPLES = 6561


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _has(cset, clause):
    return tuple(sorted(set(clause))) in cset


def check_transcript_modq(cset, cert):
    q = cert.get('q')
    if not _int(q) or not 2 <= q <= 64:
        return False, 'q must be an integer in 2..64'
    cells, seen, pats_of = [], set(), []
    for ci, cell in enumerate(cert.get('cells', [])):
        kind, pats = cell.get('kind'), cell.get('patterns')
        if not isinstance(pats, list) or len(pats) != q:
            return False, f'cell {ci}: needs exactly q patterns'
        pats = [tuple(p) for p in pats]
        if any(not p or any(not _int(l) or l == 0 for l in p) for p in pats):
            return False, f'cell {ci}: malformed literal'
        if kind == 'onehot':
            if any(len(p) != 1 for p in pats):
                return False, f'cell {ci}: one-hot patterns are single literals'
            lits = [p[0] for p in pats]
            vs = {abs(l) for l in lits}
            if len(vs) != q:
                return False, f'cell {ci}: one-hot literals must be on distinct variables'
            if not _has(cset, lits):
                return False, f'cell {ci}: missing at-least-one clause'
            if any(not _has(cset, (-a, -b)) for i, a in enumerate(lits) for b in lits[i + 1:]):
                return False, f'cell {ci}: missing pairwise exclusion'
            assign = [{abs(m): (m == l) == (m > 0) for m in lits} for l in lits]
        elif kind == 'bits':
            vs = {abs(l) for l in pats[0]}
            if len(vs) > 4:
                return False, f'cell {ci}: at most 4 variables'
            if any(len(p) != len(vs) or {abs(l) for l in p} != vs for p in pats):
                return False, f'cell {ci}: every pattern must assign each cell variable once'
            assign = [{abs(l): l > 0 for l in p} for p in pats]
            keys = [tuple(sorted(a.items())) for a in assign]
            if len(set(keys)) != q:
                return False, f'cell {ci}: patterns must be distinct'
            order = sorted(vs)
            for bits in product((False, True), repeat=len(order)):
                if tuple(zip(order, bits)) in set(keys):
                    continue
                if not _has(cset, [-v if b else v for v, b in zip(order, bits)]):
                    return False, f'cell {ci}: an assignment outside the patterns is not excluded by the source'
        else:
            return False, f'cell {ci}: unknown cell kind'
        if vs & seen:
            return False, 'cells must use pairwise disjoint variables'
        seen |= vs
        cells.append(assign)
        pats_of.append(pats)
    total, const = {}, 0
    for gi, g in enumerate(cert.get('groups', [])):
        idx, coefs, c, m = g.get('cells'), g.get('coefs'), g.get('const'), g.get('mult')
        if not isinstance(idx, list) or not isinstance(coefs, list) or len(idx) != len(coefs) or not idx:
            return False, f'group {gi}: malformed'
        if any(not _int(i) or not 0 <= i < len(cells) for i in idx) or len(set(idx)) != len(idx):
            return False, f'group {gi}: bad cell index'
        if any(not _int(a) for a in coefs) or not _int(c) or not _int(m):
            return False, f'group {gi}: coefficients, constant and multiplier must be integers'
        if q ** len(idx) > MAX_TUPLES:
            return False, f'group {gi}: too many value tuples'
        clauses = [tuple(x) for x in g.get('clauses', [])]
        if any(not x or any(not _int(l) or l == 0 for l in x) for x in clauses):
            return False, f'group {gi}: malformed clause'
        if any(not _has(cset, x) for x in clauses):
            return False, f'group {gi}: cited clause not in source'
        cited = {frozenset(x) for x in clauses}
        for vals in product(range(q), repeat=len(idx)):
            if sum(a * v for a, v in zip(coefs, vals)) % q == c % q:
                continue
            # fast path: the clause negating the tuple's defining literals is cited (it is falsified by the tuple)
            if frozenset(-l for i, v in zip(idx, vals) for l in pats_of[i][v]) in cited:
                continue
            A = {}
            for i, v in zip(idx, vals):
                A.update(cells[i][v])
            if not any(all(abs(l) in A and A[abs(l)] != (l > 0) for l in x) for x in clauses):
                return False, f'group {gi}: a violating value tuple is not excluded by the cited clauses'
        for i, a in zip(idx, coefs):
            total[i] = (total.get(i, 0) + m * a) % q
        const = (const + m * c) % q
    if any(total.values()) or const % q == 0:
        return False, 'weighted sum is not 0 = nonzero'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-7':
        return V6.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    cnf = V1.normalize(V1.read_dimacs(cert_path.with_name(base + '.cnf')))
    cset = set(cnf)
    if () in cset:
        return True, None
    if cert.get('kind') == 'transcript_modq':
        try:
            return check_transcript_modq(cset, cert)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            return False, f'malformed certificate: {type(e).__name__}'
    return False, f'unknown kind {cert.get("kind")}'


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
