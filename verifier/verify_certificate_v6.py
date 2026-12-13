"""Verifier v6: verify_certificate_v4's acceptance conditions with a faster RUP checker (X165).

check_rup here has the semantics of verify_certificate.check_rup (v1): the source clauses are added to a two-watched-
literal unit propagator, every proof line must be implied by unit propagation from the clauses so far (assign the
negation of the line, propagate, a conflict must occur; a line containing a literal already true at level 0 counts as
implied, as in v1), the line is then added, and the proof is accepted at the first empty line. Differences are only in
representation: variable values in a list indexed by variable, watch lists indexed by literal code (2 v + sign),
clauses as lists, and the propagation loop with local bindings. Everything else (certificate format, hole checks,
references, capacities) is verify_certificate_v4's code, called with this check_rup in place of v1's.
Usage: python3 verifier/verify_certificate_v6.py CERT
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402


class FastRUP:
    def __init__(self, nv):
        self.val = [0] * (nv + 1)          # 0 unassigned, 1 true, -1 false
        self.trail = []
        self.watch = [[] for _ in range(2 * nv + 2)]
        self.cls = []
        self.inconsistent = False

    def add(self, c):
        if self.inconsistent:
            return
        c = list(dict.fromkeys(c))
        s = set(c)
        if any(-l in s for l in c):
            return
        val = self.val
        tv = [(val[l] if l > 0 else -val[-l]) for l in c]
        if 1 in tv:
            if len(c) >= 2:
                self._watch(c, tv)
            return
        free = [l for l, t in zip(c, tv) if t != -1]
        if not free:
            self.inconsistent = True
            return
        if len(free) == 1:
            head = len(self.trail)
            self._assign(free[0])
            if len(c) >= 2:
                self._watch(c, tv)
            if not self.propagate(head):
                self.inconsistent = True
            return
        self._watch(c, tv)

    def _watch(self, c, tv):
        order = sorted(range(len(c)), key=lambda i: tv[i] == -1)          # stable: v1 sorts by "is false at level 0"
        c = [c[i] for i in order]
        idx = len(self.cls)
        self.cls.append(c)
        a, b = c[0], c[1]
        self.watch[2 * a if a > 0 else -2 * a + 1].append(idx)
        self.watch[2 * b if b > 0 else -2 * b + 1].append(idx)

    def _assign(self, l):
        if l > 0:
            self.val[l] = 1
        else:
            self.val[-l] = -1
        self.trail.append(l)

    def propagate(self, head):
        val, trail, watch, cls = self.val, self.trail, self.watch, self.cls
        while head < len(trail):
            f = -trail[head]
            head += 1
            ws = watch[2 * f if f > 0 else -2 * f + 1]
            i = 0
            while i < len(ws):
                c = cls[ws[i]]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                l0 = c[0]
                v0 = val[l0] if l0 > 0 else -val[-l0]
                if v0 == 1:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    lk = c[k]
                    if (val[lk] if lk > 0 else -val[-lk]) != -1:
                        c[1], c[k] = lk, c[1]
                        watch[2 * lk if lk > 0 else -2 * lk + 1].append(ws[i])
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if v0 == -1:
                        return False
                    if l0 > 0:
                        val[l0] = 1
                    else:
                        val[-l0] = -1
                    trail.append(l0)
                    i += 1
        return True

    def implied(self, c):
        if self.inconsistent:
            return True
        val, trail = self.val, self.trail
        mark = len(trail)
        ok = True
        for l in c:
            x = val[l] if l > 0 else -val[-l]
            if x == 1:
                ok = False
                break
            if x == 0:
                self._assign(-l)
        conflict = ok and not self.propagate(mark)
        while len(trail) > mark:
            val[abs(trail.pop())] = 0
        return conflict or not ok


def check_rup(cnf, proof):
    nv = 0
    for c in cnf:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    for c in proof:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    e = FastRUP(nv)
    for c in cnf:
        e.add(c)
    for c in proof:
        if not e.implied(c):
            return False, f'lemma not RUP: {c[:8]}'
        if not c:
            return True, None
        e.add(c)
    return False, 'no empty clause'


def verify(cert_path):
    saved = V1.check_rup
    V1.check_rup = check_rup
    try:
        return V4.verify(cert_path)
    finally:
        V1.check_rup = saved


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
