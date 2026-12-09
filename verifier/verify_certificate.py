#!/usr/bin/env python3
"""Standalone verifier for OracleMachines UNSAT certificates (todo.md V51).

Standard library only; imports nothing from the router or the experiments.

Files, per source NAME (in one directory):
  NAME.cnf        the source, DIMACS CNF.
  NAME.cert.json  {"format": "oracle-cert-1", "kind": K, "cnf_sha256": sha256 of
                  NAME.cnf's bytes, ...}; K is one of
    "rup"           "proof": file name of a RUP proof (DRAT syntax, additions
                    only: one clause per line, literals ending in 0). Every
                    clause must be RUP with respect to the source and the
                    earlier lines; the proof must derive the empty clause.
    "xor"           "equations": [[[v1, ..., vk], b], ...]. Each equation
                    x_v1 + ... + x_vk = b (mod 2) must be present in the
                    source as all 2^(k-1) clauses forbidding the wrong
                    parity; the equations must sum to 0 = 1.
    "counting", "hall", "lit_counting"
                    "pigeons": [[lits], ...], "holes": [[lits], ...].
                    Pigeons are source clauses with pairwise disjoint
                    variables (and no repeated variable); every pigeon
                    literal lies in some hole; any two literals of a hole
                    exclude each other: the clause (-a -b) is in the source,
                    or -- for "lit_counting" only -- is RUP with respect to
                    the source; and #pigeons > #holes. (Any model makes one
                    literal per pigeon true, on distinct variables; each lies
                    in a hole holding at most one true literal: an injection
                    of pigeons into holes, impossible.) "counting" further
                    requires positive pigeons and holes partitioning them,
                    as in V41.
Source clauses are compared after the router's normalization: literals
deduplicated, tautologies dropped.

Usage:
  python3 verifier/verify_certificate.py DIR            verify every NAME.cert.json
  python3 verifier/verify_certificate.py NAME.cert.json  verify one
Exit status 0 iff every certificate verifies. Prints one JSON line per
certificate and a summary.
"""
import hashlib
import json
import sys
import time
from collections import Counter
from itertools import combinations
from pathlib import Path


def read_dimacs(path):
    clauses, cur = [], []
    for line in Path(path).read_text().split('\n'):
        line = line.strip()
        if not line or line[0] in 'cp%':
            continue
        for tok in line.split():
            v = int(tok)
            if v == 0:
                clauses.append(cur)
                cur = []
            else:
                cur.append(v)
    if cur:
        clauses.append(cur)
    return clauses


def normalize(clauses):
    out = set()
    for c in clauses:
        s = set(c)
        if not any(-l in s for l in s):
            out.add(tuple(sorted(s)))
    return sorted(out)


class RUP:
    """Unit propagation with two watched literals; clauses are added incrementally."""

    def __init__(self, clauses):
        self.val, self.trail, self.watch, self.cls = {}, [], {}, []
        self.inconsistent = False
        for c in clauses:
            self.add(c)

    def lit(self, l):
        x = self.val.get(abs(l))
        return None if x is None else (x == (l > 0))

    def assign(self, l):
        self.val[abs(l)] = l > 0
        self.trail.append(l)

    def propagate(self, head):
        while head < len(self.trail):
            f = -self.trail[head]
            head += 1
            ws = self.watch.get(f, [])
            i = 0
            while i < len(ws):
                c = self.cls[ws[i]]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                if self.lit(c[0]) is True:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    if self.lit(c[k]) is not False:
                        c[1], c[k] = c[k], c[1]
                        self.watch.setdefault(c[1], []).append(ws[i])
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if self.lit(c[0]) is False:
                        return False
                    self.assign(c[0])
                    i += 1
        return True

    def add(self, c):
        if self.inconsistent:
            return
        c = [l for l in dict.fromkeys(c)]
        if any(-l in c for l in c):
            return
        free = [l for l in c if self.lit(l) is not False]
        if any(self.lit(l) is True for l in c):
            if len(c) >= 2:
                self._watch(c)
            return
        if not free:
            self.inconsistent = True
            return
        if len(free) == 1:
            head = len(self.trail)
            self.assign(free[0])
            if len(c) >= 2:
                self._watch(c)
            if not self.propagate(head):
                self.inconsistent = True
            return
        self._watch(c)

    def _watch(self, c):
        # watch two literals that are not false at level 0 when possible
        c = sorted(c, key=lambda l: self.lit(l) is False)
        idx = len(self.cls)
        self.cls.append(c)
        self.watch.setdefault(c[0], []).append(idx)
        self.watch.setdefault(c[1], []).append(idx)

    def implied(self, c):
        """True iff assigning the negation of c and propagating yields a conflict."""
        if self.inconsistent:
            return True
        mark = len(self.trail)
        ok = True
        for l in c:
            x = self.lit(l)
            if x is True:
                ok = False
                break
            if x is None:
                self.assign(-l)
        conflict = ok and not self.propagate(mark)
        while len(self.trail) > mark:
            del self.val[abs(self.trail.pop())]
        return conflict or not ok


def check_rup(cnf, proof):
    e = RUP(cnf)
    for c in proof:
        if not e.implied(c):
            return False, f'lemma not RUP: {c[:8]}'
        if not c:
            return True, None
        e.add(c)
    return False, 'no empty clause'


def check_xor(cset, equations):
    acc, rhs = set(), 0
    for vs, b in equations:
        if len(set(vs)) != len(vs):
            return False, 'repeated variable'
        for mask in range(1 << len(vs)):
            if bin(mask).count('1') % 2 != 1 - b:
                continue
            c = tuple(sorted(-v if mask >> j & 1 else v for j, v in enumerate(vs)))
            if c not in cset:
                return False, f'missing XOR clause {c}'
        acc ^= set(vs)
        rhs ^= b
    if acc or rhs != 1:
        return False, 'equations do not sum to 0 = 1'
    return True, None


def check_pigeons(cnf, cset, kind, pigeons, holes):
    seen = set()
    for p in pigeons:
        vs = {abs(l) for l in p}
        if tuple(sorted(set(p))) not in cset or len(vs) != len(p) or vs & seen:
            return False, f'bad pigeon {p[:8]}'
        seen |= vs
    in_holes = {l for h in holes for l in h}
    if any(l not in in_holes for p in pigeons for l in p):
        return False, 'pigeon literal outside every hole'
    if kind == 'counting':
        lits = sorted(l for p in pigeons for l in p)
        if any(l <= 0 for l in lits) or sorted(l for h in holes for l in h) != lits:
            return False, 'counting holes do not partition positive pigeons'
    engine = None
    for h in holes:
        for a, b in combinations(h, 2):
            if tuple(sorted((-a, -b))) in cset:
                continue
            if kind != 'lit_counting':
                return False, f'missing exclusion ({-a} {-b})'
            engine = engine or RUP(cnf)
            if not engine.implied((-a, -b)):
                return False, f'exclusion ({-a} {-b}) not RUP'
    if len(pigeons) <= len(holes):
        return False, 'not more pigeons than holes'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    base = cert_path.name[:-len('.cert.json')]
    cnf_path = cert_path.with_name(base + '.cnf')
    raw = cnf_path.read_bytes()
    if cert.get('format') != 'oracle-cert-1':
        return False, 'unknown format'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    cnf = normalize(read_dimacs(cnf_path))
    cset = set(cnf)
    if () in cset:
        return True, None
    kind = cert.get('kind')
    if kind == 'rup':
        return check_rup(cnf, read_dimacs(cert_path.with_name(cert['proof'])))
    if kind == 'xor':
        return check_xor(cset, cert['equations'])
    if kind in ('counting', 'hall', 'lit_counting'):
        return check_pigeons(cnf, cset, kind, cert['pigeons'], cert['holes'])
    return False, f'unknown kind {kind}'


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.cert.json')) if p.is_dir() else [p]
    tally, failed = Counter(), 0
    cpu = Counter()
    for c in paths:
        kind = json.loads(c.read_text()).get('kind')
        t = time.process_time()
        try:
            ok, why = verify(c)
        except Exception as ex:                       # malformed input is a failure, not a crash
            ok, why = False, f'error: {ex!r}'
        dt = time.process_time() - t
        cpu[kind] += dt
        tally[(kind, ok)] += 1
        failed += not ok
        print(json.dumps(dict(certificate=c.name, kind=kind, verified=ok, reason=why, cpu=round(dt, 3))), flush=True)
    summary = {k: dict(verified=tally[(k, True)], failed=tally[(k, False)], cpu=round(cpu[k], 2))
               for k in sorted({k for k, _ in tally})}
    print(json.dumps(dict(summary=summary, total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
