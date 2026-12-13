"""Standalone certificate checker v5: verify_certificate_v4's oracle-cert-4 check with cheaper per-source work.

Usage: python3 verifier/verify_certificate_v5.py CERT.cert.json | DIR

Accepts exactly the certificates verify_certificate_v4.py accepts (same format, same checks, same order of checks);
only three costs change (X126, after X100's profile of v4 on large adder sources):
  parse      the DIMACS text is tokenized once: lines that are empty or start with c / p / % after stripping are
             dropped (as verify_certificate.read_dimacs does), the rest is split into integers, and 0 ends a clause;
             a clause may span lines and a missing final 0 closes the last clause, as before
  source set the source clauses are normalized into a set directly (tautologies dropped, literals sorted and
             deduplicated), without v4's sort of the whole clause list, which v4's capacity check never reads
  references the carrier's canonical form (canon or canon_signed) is computed once per carrier and kind, not once
             per referencing hole
canon_signed, the counters, check_rup and every acceptance condition are verify_certificate_v4.py's / verify_certificate.py's
own code (imported; v1-v4 are unchanged). Other formats are passed to verify_certificate_v4.verify.
Written by Opus (Claude Opus 5.5) for todo.md task X126.
"""
import hashlib
import json
import sys
import time
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402


def read_dimacs(path):
    text = Path(path).read_text()
    keep = []
    for line in text.split('\n'):
        s = line.strip()
        if s and s[0] not in 'cp%':
            keep.append(s)
    clauses, cur = [], []
    for v in map(int, ' '.join(keep).split()):
        if v == 0:
            clauses.append(cur)
            cur = []
        else:
            cur.append(v)
    if cur:
        clauses.append(cur)
    return clauses


def source_set(clauses):
    out = set()
    for c in clauses:
        s = set(c)
        if not any(-l in s for l in s):
            out.add(tuple(sorted(s)))
    return out


def check_capacity(cset, pigeons, holes):
    seen = set()
    for p in pigeons:
        vs = {abs(l) for l in p}
        if tuple(sorted(set(p))) not in cset or len(vs) != len(p) or vs & seen:
            return False, f'bad pigeon {p[:8]}'
        seen |= vs
    covered, total, carrier_form = set(), 0, {}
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
                signed = bool(h.get('signed'))
                cf = V4.canon_signed if signed else V1.canon
                if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                        or holes[r].get('c') != c \
                        or holes[r].get('counter', 'sequential') != h.get('counter', 'sequential'):
                    return False, f'hole {i}: bad reference'
                if (r, signed) not in carrier_form:
                    carrier_form[(r, signed)] = cf(holes[r]['lits'], holes[r].get('local') or [])
                if carrier_form[(r, signed)] != cf(lits, local):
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
        return V4.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    cnf_path = cert_path.with_name(base + '.cnf')
    if hashlib.sha256(cnf_path.read_bytes()).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'capacity_hall':
        return False, 'oracle-cert-4 supports only kind capacity_hall'
    cset = source_set(read_dimacs(cnf_path))
    if () in cset:
        return True, None
    return check_capacity(cset, cert['pigeons'], cert['holes'])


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
