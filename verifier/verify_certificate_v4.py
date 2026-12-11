"""Standalone certificate checker, format oracle-cert-4 (signed references in capacity_hall).

Usage: python3 verifier/verify_certificate_v4.py CERT.cert.json | DIR

oracle-cert-4 is oracle-cert-1's capacity_hall with one addition: a hole
may reference a proof-carrying hole r as
    {"lits": [...], "c": c, "local": [...], "ref": r, "signed": true}
meaning: this hole is a SIGNED RENAMING of hole r on its auxiliary
variables. The check compares canon_signed (below) of the two holes instead
of verify_certificate.canon; everything else is verify_certificate.py's
capacity check, unchanged in substance (copied here so that file stays
byte-identical): every pigeon and local clause must be in the source, the
carrier's proof is checked by RUP against its local clauses plus the
verifier-built counter, refs must agree in c and counter kind, and the
capacities must stay below the number of pigeons.
Every other kind and format is passed to verify_certificate.py.

canon_signed(lits, local): hole literal i is numbered i + 1 and a literal of
its variable gets the sign relative to lits[i] (as canon); every other
variable is numbered by first occurrence and its sign is normalized so that
its first occurrence is positive.
Soundness of a signed reference. If canon_signed(h) = canon_signed(r), there
is a bijection sigma between r's and h's variables that maps lits_r[i] to
lits_h[i] (as literals) and every auxiliary variable to a possibly negated
auxiliary variable, with sigma(local_r) = local_h. If an assignment alpha
satisfied local_h with more than c of lits_h true, then alpha . sigma would
satisfy local_r with more than c of lits_r true, contradicting r's checked
claim. So h's claim "at most c of lits_h" holds whenever r's does.
Written by Opus (Claude Opus 5.5) for todo.md task X43.
"""
import hashlib
import json
import sys
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402


def canon_signed(lits, local):
    idx = {abs(l): i + 1 for i, l in enumerate(lits)}
    sign = {abs(l): (1 if l > 0 else -1) for l in lits}
    out = []
    for c in local:
        row = []
        for l in c:
            v = abs(l)
            if v not in idx:
                idx[v], sign[v] = len(idx) + 1, (1 if l > 0 else -1)
            row.append(idx[v] * sign[v] * (1 if l > 0 else -1))
        out.append(tuple(row))
    return len(lits), tuple(out)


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
        if h.get('subsets'):
            for s in combinations(lits, c + 1):
                if tuple(sorted(-l for l in s)) not in cset:
                    return False, f'hole {i}: missing subset clause'
        elif 'proof' in h or 'ref' in h:
            local = h.get('local') or []
            if any(tuple(sorted(set(cl))) not in cset for cl in local):
                return False, f'hole {i}: local clause not in source'
            if 'proof' in h:
                top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
                counter = h.get('counter', 'sequential')
                if counter == 'tree':
                    prob = V1.normalize(local + V1.tree_at_least(list(lits), c + 1, top))
                elif counter == 'sequential':
                    prob = V1.normalize(local + V1.at_least(list(lits), c + 1, top))
                else:
                    return False, f'hole {i}: unknown counter'
                ok, why = V1.check_rup(prob, h['proof'])
                if not ok:
                    return False, f'hole {i}: {why}'
            else:
                r = h['ref']
                cf = canon_signed if h.get('signed') else V1.canon
                if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                        or holes[r].get('c') != c \
                        or holes[r].get('counter', 'sequential') != h.get('counter', 'sequential') \
                        or cf(holes[r]['lits'], holes[r].get('local') or []) != cf(lits, local):
                    return False, f'hole {i}: bad reference'
        else:
            return False, f'hole {i}: no justification'
        if h.get('carrier'):
            if 'proof' not in h:
                return False, f'hole {i}: carrier without proof'
            continue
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
    if cert.get('format') != 'oracle-cert-4':
        return V1.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    cnf_path = cert_path.with_name(base + '.cnf')
    if hashlib.sha256(cnf_path.read_bytes()).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'capacity_hall':
        return False, 'oracle-cert-4 supports only kind capacity_hall'
    cnf = V1.normalize(V1.read_dimacs(cnf_path))
    cset = set(cnf)
    if () in cset:
        return True, None
    return check_capacity(cnf, cset, cert['pigeons'], cert['holes'])


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.cert.json')) if p.is_dir() else [p]
    failed = 0
    for c in paths:
        t = time.process_time()
        try:
            ok, why = verify(c)
        except Exception as ex:
            ok, why = False, f'error: {ex!r}'
        failed += not ok
        print(json.dumps(dict(certificate=c.name, verified=ok, reason=why, cpu=round(time.process_time() - t, 3))), flush=True)
    print(json.dumps(dict(total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
