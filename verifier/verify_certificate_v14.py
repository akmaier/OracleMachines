"""Certificate verifier v14: v13 plus a 'gf2_cover' kind -- XOR equations of the source summed over GF(2) to linear
constraints on a few variables, whose every solution falsifies a source clause (format oracle-cert-14; v1 - v13
unchanged).

Claim: the source CNF F is unsatisfiable. The certificate gives
  eqs      [[vars, rhs], ...]: XOR equations (XOR of the variables = rhs), distinct positive variables, 1 <= |vars| <= 8,
           rhs 0 or 1. Each must be implied by F syntactically: every clause of its expansion (all 2^(|vars| - 1)
           assignments violating the equation, each excluded by one clause; for one variable the unit) is a clause of F
           (compared as literal sets).
  derived  [[i, ...], ...]: each a list of indices into eqs; its equation is the GF(2) sum of the listed equations
           (an index listed twice cancels). Every derived equation's variables must lie in X.
  X        distinct positive variables, |X| <= 64.
The checker reduces the derived system (Gaussian elimination over GF(2)); if it is inconsistent F is unsatisfiable;
otherwise it enumerates every assignment of X that satisfies it (at most 2^20, else reject) and requires each to
falsify some clause of F whose variables all lie in X.
Soundness: each equation in eqs holds in every model of F (all its violating assignments are excluded by clauses of F);
sums of equations that hold also hold; so a model's values on X satisfy the derived system, hence are one of the
enumerated assignments, each of which falsifies a clause of F -- no model exists.
Formats: oracle-cert-14 kind gf2_cover is checked as above; every other format is delegated to v13 unchanged.
Usage: python3 verifier/verify_certificate_v14.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AK2.
"""
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v13 as V13    # noqa: E402
import verify_model as VM               # noqa: E402

MAX_ARITY, MAX_X, MAX_SOLUTIONS = 8, 64, 1 << 20


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def check_cover(clauses, cert):
    eqs, derived, X = cert.get('eqs'), cert.get('derived'), cert.get('X')
    if not (isinstance(X, list) and 1 <= len(X) <= MAX_X and all(_int(v) and v > 0 for v in X) and len(set(X)) == len(X)):
        return False, 'X must be at most 64 distinct positive variables'
    if not (isinstance(eqs, list) and isinstance(derived, list)):
        return False, 'eqs / derived must be lists'
    cset = {frozenset(c) for c in clauses}
    masks = []                                         # per equation: (set of variables, rhs)
    for i, e in enumerate(eqs):
        if not (isinstance(e, list) and len(e) == 2 and isinstance(e[0], list) and e[1] in (0, 1) and not isinstance(e[1], bool)):
            return False, f'equation {i}: not [vars, rhs]'
        vs, rhs = e
        if not (1 <= len(vs) <= MAX_ARITY and all(_int(v) and v > 0 for v in vs) and len(set(vs)) == len(vs)):
            return False, f'equation {i}: variables'
        for bits in product((0, 1), repeat=len(vs)):
            if sum(bits) % 2 != rhs:                    # a violating assignment: the clause excluding it
                if frozenset(-v if b else v for v, b in zip(vs, bits)) not in cset:
                    return False, f'equation {i}: clause missing from the source'
        masks.append((frozenset(vs), rhs))
    pos = {v: k for k, v in enumerate(X)}
    rows = []
    for i, d in enumerate(derived):
        if not (isinstance(d, list) and all(_int(k) and 0 <= k < len(masks) for k in d)):
            return False, f'derived {i}: bad indices'
        acc, rhs = set(), 0
        for k in d:
            acc ^= masks[k][0]
            rhs ^= masks[k][1]
        if not acc <= pos.keys():
            return False, f'derived {i}: variable outside X'
        rows.append((sum(1 << pos[v] for v in acc), rhs))
    # Gaussian elimination
    piv = {}
    for m, r in rows:
        for p, (pm, pr) in piv.items():
            if m >> p & 1:
                m, r = m ^ pm, r ^ pr
        if m == 0:
            if r:
                return True, None                       # 0 = 1 derived
            continue
        p = m.bit_length() - 1
        for q in list(piv):
            qm, qr = piv[q]
            if qm >> p & 1:
                piv[q] = (qm ^ m, qr ^ r)
        piv[p] = (m, r)
    free = [k for k in range(len(X)) if k not in piv]
    if len(free) > 20:
        return False, 'too many solutions to enumerate'
    final = [c for c in clauses if all(abs(l) in pos for l in c)]
    full = {sum(1 << pos[abs(l)] for l in c if l < 0) for c in final if {abs(l) for l in c} == pos.keys()}
    narrow = [c for c in final if {abs(l) for l in c} != pos.keys()]   # a full-width clause falsified only at one point
    for bits in product((0, 1), repeat=len(free)):
        val = dict(zip(free, bits))
        for p, (m, r) in piv.items():
            val[p] = r ^ (sum(val[k] for k in free if m >> k & 1) & 1)
        point = sum(1 << k for k in range(len(X)) if val[k])
        if point in full:
            continue
        if not any(all(((point >> pos[abs(l)]) & 1) != (l > 0) for l in c) for c in narrow):
            return False, 'a solution of the derived system falsifies no source clause over X'
    return True, None


def verify_read(raw, cert):
    if cert.get('format') != 'oracle-cert-14' or cert.get('kind') != 'gf2_cover':
        return False, 'not oracle-cert-14 gf2_cover'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    if any(len(c) == 0 for c in clauses):
        return True, None
    return check_cover(clauses, cert)


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-14':
        return V13.verify(cert_path)
    cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    return verify_read(cnf.read_bytes(), cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
