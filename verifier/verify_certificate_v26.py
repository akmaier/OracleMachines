"""Certificate verifier v26: v1's 'linear_modq' kind with each vertex's local clauses turned into the set of tuples they
forbid (one pass per clause over the tuples it falsifies) instead of testing every clause against every tuple (v1-v25
unchanged; new file).

Format 'oracle-cert-26', kind 'linear_modq': v1's linear_modq fields and acceptance unchanged -- groups (exactly-one,
pairwise disjoint variables, present with all pairwise exclusions), vertices (group indices + listed source clauses), terms
(edge / vertex, coef, c, mult) summing to 0 = nonzero mod q; a vertex term's equation must hold on every allowed local
tuple (one literal per group true; allowed = no listed clause falsified, a literal of a variable outside the vertex never
being false, exactly as v1's holds()). Only the enumeration differs: for every listed clause the choices per group that
make its literals false are intersected and their product is added to the forbidden set.
Usage: python3 verifier/verify_certificate_v26.py NAME.cert.json  (NAME.cnf beside it); other formats go to v25.
Written by Opus (Claude Opus 5.5) for todo.md task K20-17.
"""
from collections import Counter
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1                # noqa: E402
import verify_certificate_v25 as V25           # noqa: E402


def check_linear_modq(cset, cert):
    from itertools import product
    q = cert.get('q')
    if not isinstance(q, int) or q < 2:
        return False, 'q must be an integer >= 2'
    groups = [tuple(g) for g in cert['groups']]
    seen_vars = set()
    for g in groups:
        if any(not isinstance(l, int) or isinstance(l, bool) or l == 0 for l in g):
            return False, 'malformed literal'
        vs = {abs(l) for l in g}
        if len(vs) != len(g):
            return False, 'repeated variable inside a group'
        if vs & seen_vars:
            return False, 'groups must have pairwise disjoint variables'
        seen_vars |= vs
        if tuple(sorted(set(g))) not in cset:
            return False, f'missing group clause {list(g)[:8]}'
        for a, b in combinations(g, 2):
            if tuple(sorted((-a, -b))) not in cset:
                return False, f'missing exclusion ({-a} {-b})'
    acc, const = Counter(), 0
    for t in cert['terms']:
        coef = {int(l): a for l, a in t['coef'].items()}
        c, mult = t['c'], t['mult']
        if t['kind'] == 'edge':
            if coef != {l: 1 for l in groups[t['index']]} or c != 1:
                return False, 'bad edge term'
        elif t['kind'] == 'vertex':
            gidx, local = cert['vertices'][t['index']]
            if len(set(gidx)) != len(gidx):
                return False, 'repeated group in a vertex'
            gs = [groups[i] for i in gidx]
            if 3 ** len(gs) > 6561 and max(len(g) for g in gs) ** len(gs) > 6561:
                return False, 'vertex too large'
            local = [tuple(x) for x in local]
            if any(tuple(sorted(set(x))) not in cset for x in local):
                return False, 'local clause not in source'
            lits = {l for g in gs for l in g}
            if any(l not in lits for l in coef):
                return False, 'coefficient outside the vertex'
            gi = {l: gk for gk, g in enumerate(gs) for l in g}           # literal -> group position in this vertex
            forbidden = set()
            for x in local:
                opts = [set(g) for g in gs]                             # per group: choices under which x's literals there are false
                ok_x = True
                for l in x:
                    if l in lits:                                       # false iff another literal of its group is chosen
                        opts[gi[l]].discard(l)
                    elif -l in lits:                                    # false iff -l is chosen
                        opts[gi[-l]] &= {-l}
                    else:                                               # outside the vertex: never false here (v1: holds is None)
                        ok_x = False
                        break
                if ok_x and all(opts):
                    forbidden.update(product(*[sorted(o) for o in opts]))
            for choice in product(*gs):
                if choice in forbidden:
                    continue                          # tuple not allowed
                if sum(coef.get(l, 0) for l in choice) % q != c % q:
                    return False, 'vertex equation fails on an allowed tuple'
        else:
            return False, 'unknown term kind'
        for l, a in coef.items():
            if l > 0:
                acc[l] = (acc[l] + mult * a) % q
            else:
                acc[-l] = (acc[-l] - mult * a) % q
                const = (const - mult * a) % q
        const = (const + mult * c) % q
    if any(acc.values()) or const == 0:
        return False, 'terms do not sum to 0 = nonzero'
    return True, None


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-26':
        return V25.verify(cert_path)
    base = cert_path.name[:-len('.cert.json')]
    cnf_path = cert_path.with_name(base + '.cnf')
    raw = cnf_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    if cert.get('kind') != 'linear_modq':
        return False, 'kind is not linear_modq'
    cset = set(V1.normalize(V1.read_dimacs(cnf_path)))
    if () in cset:
        return True, None
    try:
        return check_linear_modq(cset, cert)
    except Exception as ex:                       # malformed input is a failure, not a crash
        return False, f'error: {ex!r}'


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print(json.dumps(dict(certificate=sys.argv[1], verified=bool(ok), reason=why)))
    sys.exit(0 if ok else 1)
