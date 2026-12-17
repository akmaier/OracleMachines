"""Certificate verifier v16: split certificates whose cases are RUP refutations of the whole source, with the source's
watch lists and level-0 propagation built once and every case checked on top of them and undone afterwards
(v1-v15 unchanged; new file).

Format 'oracle-cert-16', kind 'split' -- the same fields as v15:
  {"format": "oracle-cert-16", "kind": "split", "cnf_sha256": ..., "sep": [v1, ..., vk],
   "cases": [{"sigma": [l1, ..., lk], "proof_lines": [[...], ...]}, ...]}
Acceptance: as v15 (and so as v3's check_split on a certificate whose every case lists all source clauses with sub-kind
'rup'): sep, sigma order, no repeated sigma, coverage of all 2^k sign assignments, and per case the proof lines are a
RUP refutation, with v1's acceptance (verify_rup_array's semantics, restated there), of normalize(source) + the units of
sigma.
Per case the state after the source is restored exactly: the case's units and lines are added as clauses on top of the
source's state; afterwards every literal assigned since the source's propagation is unassigned (in trail order) and
every clause added by the case is removed from the watch lists. The two-watched-literal invariant survives this undo
(watches are only ever moved to literals that are not false, and unassigning literals keeps that), so each case sees
the same state that checking normalize(source) + sigma from scratch would build, up to the order of propagation, on
which the verdict does not depend.
Usage: python3 verifier/verify_certificate_v16.py NAME.cert.json  (NAME.cnf beside it); other formats are passed to v15.
Written by Opus (Claude Opus 5.5) for todo.md task AS7.
"""
from itertools import product
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1       # noqa: E402
import verify_certificate_v15 as V15  # noqa: E402

MAX_SEP = V15.MAX_SEP


class State:
    def __init__(self, nv):
        N = 2 * nv + 2
        self.val = [0] * N
        self.watch = [[] for _ in range(N)]
        self.cls = []
        self.trail = []
        self.inconsistent = False

    def grow(self, nv):
        N = 2 * nv + 2
        while len(self.val) < N:
            self.val.append(0)
            self.watch.append([])

    def propagate(self, head):
        val, watch, cls, trail = self.val, self.watch, self.cls, self.trail
        while head < len(trail):
            f = trail[head] ^ 1
            head += 1
            ws = watch[f]
            i = 0
            while i < len(ws):
                ci = ws[i]
                c = cls[ci]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                if val[c[0]] == 1:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    if val[c[k]] != -1:
                        c[1], c[k] = c[k], c[1]
                        watch[c[1]].append(ci)
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if val[c[0]] == -1:
                        return False
                    x = c[0]
                    val[x], val[x ^ 1] = 1, -1
                    trail.append(x)
                    i += 1
        return True

    def add(self, c):
        if self.inconsistent:
            return
        val = self.val
        c = [2 * l if l > 0 else -2 * l + 1 for l in dict.fromkeys(c)]
        s = set(c)
        if any(x ^ 1 in s for x in c):
            return
        if any(val[x] == 1 for x in c):
            if len(c) >= 2:
                self._watch(c)
            return
        free = [x for x in c if val[x] != -1]
        if not free:
            self.inconsistent = True
            return
        if len(free) == 1:
            head = len(self.trail)
            x = free[0]
            val[x], val[x ^ 1] = 1, -1
            self.trail.append(x)
            if len(c) >= 2:
                self._watch(c)
            if not self.propagate(head):
                self.inconsistent = True
            return
        self._watch(c)

    def _watch(self, c):
        val = self.val
        c = sorted(c, key=lambda x: val[x] == -1)
        idx = len(self.cls)
        self.cls.append(c)
        self.watch[c[0]].append(idx)
        self.watch[c[1]].append(idx)

    def implied(self, c):
        if self.inconsistent:
            return True
        val, trail = self.val, self.trail
        mark = len(trail)
        ok = True
        for l in c:
            x = 2 * l if l > 0 else -2 * l + 1
            if val[x] == 1:
                ok = False
                break
            if val[x] == 0:
                y = x ^ 1
                val[y], val[x] = 1, -1
                trail.append(y)
        conflict = ok and not self.propagate(mark)
        while len(trail) > mark:
            x = trail.pop()
            val[x] = val[x ^ 1] = 0
        return conflict or not ok

    def mark(self):
        return len(self.trail), len(self.cls), self.inconsistent

    def undo(self, m):
        t0, c0, inc = m
        val, trail = self.val, self.trail
        while len(trail) > t0:
            x = trail.pop()
            val[x] = val[x ^ 1] = 0
        if len(self.cls) > c0:
            for ws in self.watch:
                if ws and max(ws) >= c0:
                    ws[:] = [ci for ci in ws if ci < c0]
            del self.cls[c0:]
        self.inconsistent = inc


def check_split(raw_cnf, cert):
    sep = cert.get('sep')
    if not isinstance(sep, list) or not sep or len(sep) > MAX_SEP or len(set(sep)) != len(sep):
        return False, 'bad sep'
    vars_ = {abs(l) for c in raw_cnf for l in c}
    if any(not isinstance(v, int) or v <= 0 or v not in vars_ for v in sep):
        return False, 'sep variable not in source'
    want = {tuple(v if b else -v for v, b in zip(sep, bits)) for bits in product((0, 1), repeat=len(sep))}
    base = V1.normalize(raw_cnf)
    st = State(max(vars_) if vars_ else 0)
    for c in base:
        st.add(c)
    m = st.mark()
    seen = set()
    for k, case in enumerate(cert.get('cases', [])):
        sigma = case.get('sigma')
        if not isinstance(sigma, list) or len(sigma) != len(sep) or [abs(l) for l in sigma] != sep:
            return False, f'case {k}: sigma does not assign sep in order'
        t = tuple(sigma)
        if t in seen:
            return False, f'case {k}: repeated sigma'
        seen.add(t)
        lines = case.get('proof_lines')
        if not isinstance(lines, list) or any(not isinstance(c, (list, tuple)) or not all(isinstance(l, int) and l != 0 for l in c) for c in lines):
            return False, f'case {k}: bad proof lines'
        st.grow(max([abs(l) for c in lines for l in c], default=0))
        for l in sigma:
            st.add([l])
        ok, why = False, 'no empty clause'
        for c in lines:
            if not st.implied(c):
                why = f'lemma not RUP: {list(c)[:8]}'
                break
            if not c:
                ok, why = True, None
                break
            st.add(c)
        st.undo(m)
        if not ok:
            return False, f'case {k}: {why}'
    if seen != want:
        return False, f'sigmas cover {len(seen)} of {len(want)} assignments'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-16':
        return V15.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'split':
        return False, 'kind is not split'
    return check_split([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
