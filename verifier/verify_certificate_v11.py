"""Certificate verifier v11: v10 plus an 'adder_chain' kind, a layered reachability certificate (format oracle-cert-11;
v1 - v10 unchanged).

Claim: the source CNF F is unsatisfiable. The certificate names s, t, literal lists X[0..t] (s literals each, the bits of
the chain's layer values, least significant first), branch literals C[1..t] (one per layer; any literal), and clause
index lists init, layer[1..t], final into F's clause list (read by verify_model.read_dimacs, in file order).
The checker computes over-approximations of the values the X[j] can take in any model of F:
  S_0     = { v : UP(init + X[0] = v) has no conflict }                 (v enumerated by branching on X[0], see below)
  S_j     = union over a in S_(j-1) of expand(layer[j], X[j-1] = a, branch on C[j] then X[j])
  accept  iff for every v in S_t, UP(final + X[t] = v) reaches a conflict.
expand(clauses, fixed, branch): unit propagation on the clauses from the fixed literals; on a conflict no value; else
branch on the first branch literal not yet assigned (both values, each followed by unit propagation), and return the
X values of all conflict-free leaves where all of X[j] is assigned.
Soundness: every clause set used is a subset of F, so in any model M of F the restriction of M satisfies it and every
literal unit propagation derives from literals true in M is true in M; hence M's value of X[0] is in S_0, M's value of
X[j] is in S_j by induction (M's value of C[j] is one of the two branches), and UP(final + X[t] = M's value) cannot
reach a conflict. So acceptance implies no model exists. Nothing about the structure (disjoint layers, adder
semantics) is assumed; a certificate for a satisfiable F is rejected, and a poor one merely fails.
Limits: s <= 20, t <= 100,000, |S_j| <= 2^20 (checked while computing).
Formats: oracle-cert-11 kind adder_chain is checked as above; every other format is delegated to v10 unchanged.
Usage: python3 verifier/verify_certificate_v11.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task X234.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate_v10 as V10    # noqa: E402
import verify_model as VM               # noqa: E402

MAX_S, MAX_T, MAX_SET = 20, 100000, 1 << 20


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


class UP:
    def __init__(self, clauses):
        self.clauses = [tuple(c) for c in clauses]
        self.occ = defaultdict(list)
        for i, c in enumerate(self.clauses):
            for l in c:
                self.occ[-l].append(i)

    def run(self, val, lits):
        """Extend the dict val (var -> bool) by the literals and unit propagation; False on a conflict."""
        q = []
        for l in lits:
            v, b = abs(l), l > 0
            if v in val:
                if val[v] != b:
                    return False
                continue
            val[v] = b
            q.append(l)
        i = 0
        while i < len(q):
            l = q[i]
            i += 1
            for ci in self.occ[l]:
                unit, n = None, 0
                for x in self.clauses[ci]:
                    w = val.get(abs(x))
                    if w is None:
                        n += 1
                        unit = x
                        if n > 1:
                            break
                    elif w == (x > 0):
                        n = -1
                        break
                if n == -1 or n > 1:
                    continue
                if n == 0:
                    return False
                val[abs(unit)] = unit > 0
                q.append(unit)
        return True


def expand(up, fixed, branch, X):
    """Values of X (ints, bit b = X[b]) over the conflict-free leaves; branching on `branch` in order."""
    out = set()
    stack = [(dict(), list(fixed))]
    while stack:
        val, lits = stack.pop()
        if not up.run(val, lits):
            continue
        nxt = next((l for l in branch if abs(l) not in val), None)
        if nxt is None:
            out.add(sum(1 << b for b, l in enumerate(X) if val[abs(l)] == (l > 0)))
            if len(out) > MAX_SET:
                raise OverflowError
            continue
        stack.append((dict(val), [nxt]))
        stack.append((val, [-nxt]))
    return out


def eq(X, v):
    return [l if (v >> b) & 1 else -l for b, l in enumerate(X)]


def check_chain(clauses, cert):
    s, t, X, C = cert.get('s'), cert.get('t'), cert.get('X'), cert.get('C')
    init, layer, final = cert.get('init'), cert.get('layer'), cert.get('final')
    if not (_int(s) and 1 <= s <= MAX_S and _int(t) and 1 <= t <= MAX_T):
        return False, 's / t out of range'
    if not (isinstance(X, list) and len(X) == t + 1 and all(isinstance(r, list) and len(r) == s and all(_int(l) and l != 0 for l in r) for r in X)):
        return False, 'X must be t + 1 lists of s nonzero integers'
    if not (isinstance(C, list) and len(C) == t and all(_int(l) and l != 0 for l in C)):
        return False, 'C must be t nonzero integers'
    for r in X:
        if len({abs(l) for l in r}) != s:
            return False, 'repeated variable in an X list'
    m = len(clauses)
    idx_ok = lambda L: isinstance(L, list) and all(_int(i) and 0 <= i < m for i in L)
    if not (idx_ok(init) and idx_ok(final) and isinstance(layer, list) and len(layer) == t and all(idx_ok(L) for L in layer)):
        return False, 'clause index lists malformed or out of range'
    pick = lambda L: [clauses[i] for i in L]
    try:
        S = expand(UP(pick(init)), [], X[0], X[0])
        for j in range(1, t + 1):
            up = UP(pick(layer[j - 1]))
            nxt = set()
            for a in S:
                nxt |= expand(up, eq(X[j - 1], a), [C[j - 1]] + X[j], X[j])
                if len(nxt) > MAX_SET:
                    return False, 'reachable set too large'
            S = nxt
    except OverflowError:
        return False, 'reachable set too large'
    upf = UP(pick(final))
    for v in sorted(S):
        if upf.run({}, eq(X[t], v)):
            return False, f'final clauses do not refute reachable value {v}'
    return True, None


def verify_read(raw, cert):
    if cert.get('format') != 'oracle-cert-11' or cert.get('kind') != 'adder_chain':
        return False, 'not oracle-cert-11 adder_chain'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    clauses = [tuple(c) for c in VM.read_dimacs(raw)]
    if any(len(c) == 0 for c in clauses):
        return True, None
    return check_chain(clauses, cert)


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-11':
        return V10.verify(cert_path)
    cnf = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    return verify_read(cnf.read_bytes(), cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
