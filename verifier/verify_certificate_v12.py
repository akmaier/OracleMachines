"""Certificate verifier v12: v11 plus a 'group' counter for capacity_hall holes (format oracle-cert-12; v1 - v11 unchanged).

oracle-cert-12 kind capacity_hall is oracle-cert-4's capacity_hall (pigeons, holes with lits / c / local, a proof per
carrier hole or a signed reference, sum of capacities below the number of pigeons), checked by v4's check_capacity
logic, with one more counter kind a hole may name:
  counter 'group', group_size g >= 1: the hole's literals lits are cut, in the listed order, into consecutive groups of
  g (the last may be shorter). Fresh registers above the hole's top:
    q[h][s]  "at least s of group h", s = 1 .. min(|G_h|, c + 1), with the clauses
             (-q[h][s] v OR T) for every T subset of G_h with |T| = |G_h| - s + 1
    p[h][s]  "at least s among groups 0 .. h", s = 1 .. min(|G_0| + .. + |G_h|, c + 1); p[0] = q[0] (same registers);
             for h >= 1, with A = p[h - 1], B = q[h] and every i + j = s - 1:
             (-p[h][s] v A[i] v B[j])   where A[i] means "at least i + 1" (the literal omitted when i >= |A|, and
             likewise for B; a clause that would keep only -p[h][s] is not added -- as verify_certificate.tree_at_least)
    and the unit (p[last][c + 1]).
Soundness (as for v4's counters): the counter is satisfiable whenever at least c + 1 of lits are true -- set every
register to whether the count it names is reached: each group clause holds (at least s of G_h true means fewer than
|G_h| - s + 1 are false, so every such T has a true literal), each running clause holds (at least s among groups 0..h
implies, for every split i + j = s - 1, at least i + 1 among 0..h-1 or at least j + 1 in group h), and the unit holds.
Hence a RUP refutation of local + counter proves: local implies at most c of lits -- the hole's claim. References are
compared with v4's canon_signed and must name the same counter kind and group size.
Every other format is delegated to v11 unchanged.
Usage: python3 verifier/verify_certificate_v12.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AE2.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402
import verify_certificate_v11 as V11   # noqa: E402


def group_at_least(lits, c, top, g):
    nxt = [top]

    def fresh():
        nxt[0] += 1
        return nxt[0]
    out = []
    groups = [lits[i:i + g] for i in range(0, len(lits), g)]
    q = []
    for G in groups:
        regs = [fresh() for _ in range(min(len(G), c))]
        for s, r in enumerate(regs, start=1):
            for T in combinations(G, len(G) - s + 1):
                out.append([-r] + list(T))
        q.append(regs)
    p = q[0]
    total = len(groups[0])
    for h in range(1, len(groups)):
        a, b = p, q[h]
        total += len(groups[h])
        r = [fresh() for _ in range(min(total, c))]
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                n = i + j + 1
                if n > len(r):
                    continue
                cl = [-r[n - 1]] + ([a[i]] if i < len(a) else []) + ([b[j]] if j < len(b) else [])
                if len(cl) > 1:
                    out.append(cl)
        p = r
    if len(p) < c:
        return [[]]
    out.append([p[c - 1]])
    return out


def check_capacity(cnf, cset, pigeons, holes):
    seen = set()
    for p in pigeons:
        vs = {abs(l) for l in p}
        if tuple(sorted(set(p))) not in cset or len(vs) != len(p) or vs & seen:
            return False, f'bad pigeon {p[:8]}'
        seen |= vs
    covered, total = set(), 0
    for i, h in enumerate(holes):
        lits, c = h.get('lits'), h.get('c')
        if not isinstance(c, int) or c < 1 or not lits or len({abs(l) for l in lits}) != len(lits):
            return False, f'hole {i}: malformed'
        local = h.get('local') or []
        if any(tuple(sorted(set(cl))) not in cset for cl in local):
            return False, f'hole {i}: local clause not in source'
        counter = h.get('counter', 'sequential')
        if 'proof' in h:
            top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
            if counter == 'group':
                g = h.get('group_size')
                if not isinstance(g, int) or g < 1:
                    return False, f'hole {i}: bad group_size'
                prob = V1.normalize(local + group_at_least(list(lits), c + 1, top, g))
            elif counter == 'tree':
                prob = V1.normalize(local + V1.tree_at_least(list(lits), c + 1, top))
            elif counter == 'sequential':
                prob = V1.normalize(local + V1.at_least(list(lits), c + 1, top))
            else:
                return False, f'hole {i}: unknown counter'
            ok, why = V1.check_rup(prob, h['proof'])
            if not ok:
                return False, f'hole {i}: {why}'
        elif 'ref' in h:
            r = h['ref']
            if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] or holes[r].get('c') != c \
                    or holes[r].get('counter', 'sequential') != counter or holes[r].get('group_size') != h.get('group_size') \
                    or V4.canon_signed(holes[r]['lits'], holes[r].get('local') or []) != V4.canon_signed(lits, local):
                return False, f'hole {i}: bad reference'
        else:
            return False, f'hole {i}: no justification'
        covered |= set(lits)
        total += c
    if any(l not in covered for p in pigeons for l in p):
        return False, 'pigeon literal outside every hole'
    if total >= len(pigeons):
        return False, 'capacities not below #pigeons'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-12':
        return V11.verify(cert_path)
    cnf_path = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')
    if hashlib.sha256(cnf_path.read_bytes()).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'capacity_hall':
        return False, 'oracle-cert-12 supports only kind capacity_hall'
    cnf = V1.normalize(V1.read_dimacs(cnf_path))
    cset = set(cnf)
    if () in cset:
        return True, None
    return check_capacity(cnf, cset, cert['pigeons'], cert['holes'])


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}')
    sys.exit(0 if ok else 1)
