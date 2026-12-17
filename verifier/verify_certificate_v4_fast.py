"""Standalone certificate checker, format oracle-cert-4, fast path (same acceptance as verify_certificate_v4.py).

Usage: python3 verifier/verify_certificate_v4_fast.py CERT.cert.json | DIR

Accepts exactly the certificates verify_certificate_v4.py accepts; only the bookkeeping differs:
  * the source is indexed once: every non-tautological clause goes into a set of frozensets (v4 builds the sorted,
    deduplicated tuple list V1.normalize and a set of its tuples). A clause cl is "in the source" iff frozenset(cl) is
    in that set -- the same relation as v4's tuple(sorted(set(cl))) in cset, since both compare literal sets and both
    exclude tautologies (a tautological cl never equals a stored non-tautological set);
  * the DIMACS text is tokenised in one pass (same lines skipped, same int() parse, same clause boundaries as
    V1.read_dimacs, including a trailing clause without 0);
  * a referenced hole's canonical form is computed once and cached (v4 recomputes it for every reference); signed
    references compare canon_flat, a flat form of v4's canon_signed that is equal for two holes iff canon_signed is
    (holes where the two numberings could differ fall back to v4's function).
The proof check (verifier-built counter, V1.normalize, V1.check_rup) is v4's, unchanged. Other formats go to V1.
Written by Opus (Claude Opus 5.5) for todo.md task AJ9.
"""
import hashlib
import json
from operator import neg, not_
import re
import sys
import time
from itertools import chain, combinations, compress, count, repeat
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

SKIP = re.compile(r'^[^\S\n]*[cp%][^\n]*', re.M)     # V1.read_dimacs's skipped lines: first non-blank char in c / p / %


def canon_flat(lits, local):
    """canon_signed in a flat form: (len(lits), clause lengths, the renamed literals in order), equal for two holes iff
    verify_certificate_v4.canon_signed is (it is the same renaming, without the clause nesting). Variables are numbered
    by one dict pass in first-occurrence order instead of a per-literal loop. Returns None (the caller then compares
    with v4's own function) for a hole with a literal 0 or a repeated hole variable, where v4's numbering differs."""
    flat = list(chain.from_iterable(local))
    if 0 in lits or 0 in flat or len({abs(l) for l in lits}) != len(lits):
        return None
    lm = {}
    for i, l in enumerate(lits):
        lm[l], lm[-l] = i + 1, -(i + 1)
    first = dict(zip(map(abs, reversed(flat)), reversed(flat)))     # variable -> its first literal
    idx = len(lits)
    for v in dict.fromkeys(map(abs, flat)):
        l = first[v]
        if l not in lm:
            idx += 1
            lm[l], lm[-l] = idx, -idx
    return len(lits), tuple(map(len, local)), tuple(map(lm.__getitem__, flat))


def read_index(path):
    """(set of the non-tautological clauses as frozensets, whether the empty clause occurs); clause boundaries are
    the zero tokens, found and sliced in C (compress / map) instead of a per-clause loop."""
    ints = list(map(int, SKIP.sub('', Path(path).read_text()).split()))
    n = len(ints)
    ends = list(compress(count(), map(not_, ints)))
    if not ends or ends[-1] != n - 1:
        ends.append(n)                                  # trailing clause without 0 (V1.read_dimacs keeps it)
    starts = [0] + [e + 1 for e in ends[:-1]]
    sets = list(map(frozenset, map(ints.__getitem__, map(slice, starts, ends))))
    if ends[-1] == n and starts[-1] == n:               # 'trailing clause' empty: nothing after the last 0
        sets.pop()
    empty = frozenset() in sets
    index = set(compress(sets, map(frozenset.isdisjoint, sets, map(map, repeat(neg), sets))))
    index.discard(frozenset())
    return index, empty


def check_capacity(index, pigeons, holes):
    seen = set()
    for p in pigeons:
        vs = {abs(l) for l in p}
        if frozenset(p) not in index or len(vs) != len(p) or vs & seen:
            return False, f'bad pigeon {p[:8]}'
        seen |= vs
    covered, total, canons = set(), 0, {}
    for i, h in enumerate(holes):
        lits, c = h.get('lits'), h.get('c')
        if not isinstance(c, int) or c < 1 or not lits or len({abs(l) for l in lits}) != len(lits):
            return False, f'hole {i}: malformed'
        if h.get('subsets'):
            for s in combinations(lits, c + 1):
                if frozenset(-l for l in s) not in index:
                    return False, f'hole {i}: missing subset clause'
        elif 'proof' in h or 'ref' in h:
            local = h.get('local') or []
            if not index.issuperset(map(frozenset, local)):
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
                if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                        or holes[r].get('c') != c \
                        or holes[r].get('counter', 'sequential') != h.get('counter', 'sequential'):
                    return False, f'hole {i}: bad reference'
                hr = holes[r]
                if (r, signed) not in canons:
                    canons[(r, signed)] = (canon_flat if signed else V1.canon)(hr['lits'], hr.get('local') or [])
                a = canons[(r, signed)]
                b = (canon_flat if signed else V1.canon)(lits, local)
                if signed and (a is None or b is None):
                    a, b = V4.canon_signed(hr['lits'], hr.get('local') or []), V4.canon_signed(lits, local)
                if a != b:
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
    index, empty = read_index(cnf_path)
    if empty:
        return True, None
    return check_capacity(index, cert['pigeons'], cert['holes'])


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
