"""Certificate verifier v21: DRUP refutations -- RUP additions with clause deletions honoured (v1-v20 unchanged; new
file). Format 'oracle-cert-21', kind 'drup':
  NAME.cert.json  {"format": "oracle-cert-21", "kind": "drup", "cnf_sha256": ..., "proof": FILE}
  FILE            (same directory, plain file name) DRAT syntax: one line per step, literals ending in 0; a line starting
                  with 'd' deletes one clause equal (as a set of literals) to it; other lines are additions. No RAT:
                  every addition must be RUP (verify_rup_array's semantics) over the clauses currently present.
Acceptance: verify_rup_array.check_rup's, with deletions: a deleted clause no longer takes part in unit propagation (its
watches are dropped lazily); deleting a clause that is not present is ignored; literals already fixed at level 0 stay
fixed (as drat-trim, unit deletions do not retract level-0 assignments). Soundness: each added clause is RUP over a
subset of the clauses present, all of which are implied by the source (by induction), so it is implied as well;
deleting clauses only shrinks that set, and level-0 literals were implied when fixed. An implied empty clause accepts.
Usage: python3 verifier/verify_certificate_v21.py NAME.cert.json  (NAME.cnf beside it); other formats go to v20.
Written by Opus (Claude Opus 5.5) for todo.md task V20-03.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v20 as V20           # noqa: E402


def check_drup(cnf, steps):
    nv = 0
    for c in cnf:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    for _, c in steps:
        for l in c:
            if abs(l) > nv:
                nv = abs(l)
    N = 2 * nv + 2
    val = [0] * N
    watch = [[] for _ in range(N)]
    cls = []
    dead = []
    byk = {}
    trail = []
    st = dict(propagated=0, watch_visits=0, added=0)
    inconsistent = False
    li = lambda l: 2 * l if l > 0 else -2 * l + 1

    def propagate(head):
        visits = 0
        while head < len(trail):
            f = trail[head] ^ 1                         # the literal that just became false
            head += 1
            ws = watch[f]
            i = 0
            while i < len(ws):
                visits += 1
                ci = ws[i]
                if dead[ci]:
                    ws[i] = ws[-1]
                    ws.pop()
                    continue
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
                        st['watch_visits'] += visits
                        return False
                    x = c[0]
                    val[x], val[x ^ 1] = 1, -1
                    trail.append(x)
                    i += 1
        st['watch_visits'] += visits
        return True

    def add(c):
        nonlocal inconsistent
        if inconsistent:
            return
        c = [li(l) for l in dict.fromkeys(c)]
        s = set(c)
        if any(x ^ 1 in s for x in c):
            return
        st['added'] += 1
        if any(val[x] == 1 for x in c):
            if len(c) >= 2:
                _watch(c)
            return
        free = [x for x in c if val[x] != -1]
        if not free:
            inconsistent = True
            return
        if len(free) == 1:
            head = len(trail)
            x = free[0]
            val[x], val[x ^ 1] = 1, -1
            trail.append(x)
            if len(c) >= 2:
                _watch(c)
            if not propagate(head):
                inconsistent = True
            return
        _watch(c)

    def _watch(c):
        c = sorted(c, key=lambda x: val[x] == -1)
        idx = len(cls)
        cls.append(c)
        dead.append(False)
        byk.setdefault(tuple(sorted(c)), []).append(idx)
        watch[c[0]].append(idx)
        watch[c[1]].append(idx)

    def implied(c):
        if inconsistent:
            return True
        mark = len(trail)
        ok = True
        for l in c:
            x = li(l)
            if val[x] == 1:
                ok = False
                break
            if val[x] == 0:
                y = x ^ 1
                val[y], val[x] = 1, -1
                trail.append(y)
        conflict = ok and not propagate(mark)
        st['propagated'] += len(trail) - mark
        while len(trail) > mark:
            x = trail.pop()
            val[x] = val[x ^ 1] = 0
        return conflict or not ok

    for c in cnf:
        add(c)
    for kind, c in steps:
        if kind == 'd':
            if inconsistent:
                continue
            ids = byk.get(tuple(sorted(li(l) for l in dict.fromkeys(c))))
            while ids:
                k = ids.pop()
                if not dead[k]:
                    dead[k] = True
                    st['deleted'] = st.get('deleted', 0) + 1
                    break
            continue
        if not implied(c):
            return False, f'lemma not RUP: {list(c)[:8]}', st
        if not c:
            return True, None, st
        add(c)
    return False, 'no empty clause', st


def read_steps(path):
    out = []
    with open(path) as f:
        for ln in f:
            p = ln.split()
            if not p:
                continue
            kind = 'd' if p[0] == 'd' else 'a'
            nums = [int(x) for x in (p[1:] if kind == 'd' else p)]
            if not nums or nums[-1] != 0 or 0 in nums[:-1]:
                raise ValueError('bad proof line')
            out.append((kind, nums[:-1]))
    return out


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-21':
        return V20.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    raw = cert_path.with_name(base + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'drup':
        return False, 'kind is not drup'
    pf = cert.get('proof')
    if not isinstance(pf, str) or not pf or Path(pf).name != pf:
        return False, 'proof must be a plain file name'
    try:
        steps = read_steps(cert_path.with_name(pf))
    except ValueError as e:
        return False, str(e)
    ok, why, _ = check_drup([tuple(c) for c in V1.read_dimacs(cert_path.with_name(base + '.cnf'))], steps)
    return ok, why


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
