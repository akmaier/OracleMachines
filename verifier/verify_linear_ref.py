#!/usr/bin/env python3
"""Standalone checker for `linear_modq` certificates with reused vertex terms (todo.md W7).

Standard library only; imports nothing from the router or the experiments
(it reuses the DIMACS reader and normalization of verify_certificate.py in
this directory, which is standard library only as well).

Format: as verify_certificate.py's "linear_modq" (kind "linear_modq",
"q", "groups", "vertices": [[group indices], [local clauses]], "terms"), and
a vertex term may carry "ref": j, the position in "terms" of an EARLIER
vertex term without "ref". Such a term is accepted without enumerating its
vertex iff
  * its vertex and the referenced vertex have the same positional form:
    every local literal is a literal (or the negation of a literal) of the
    vertex's groups, written as (group position in the vertex's list,
    position inside the group, sign); the forms are the group-size lists and
    the sorted lists of sorted local clauses -- both must be equal;
  * its coefficients, written positionally, equal the referenced term's;
  * c is equal mod q.
Every other requirement is unchanged (groups present and pairwise disjoint,
local clauses in the source, edge terms, the final sum 0 = nonzero), and
every term without "ref" is enumerated as before.
Sound: equal positional forms mean the two vertices' allowed-tuple sets
correspond under the positional bijection of their literals, so an equation
valid on one (checked by enumeration) is valid on the other.

Usage: python3 verifier/verify_linear_ref.py FILE.cert.json | DIR
Written by Opus (Claude Opus 5.5) for todo.md task W7.
"""
from collections import Counter
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_certificate import normalize, read_dimacs   # noqa: E402


def positional(gs, local):
    pos = {}
    for gi, g in enumerate(gs):
        for li, l in enumerate(g):
            pos[l] = (gi, li, 1)
            pos[-l] = (gi, li, -1)
    if any(l not in pos for x in local for l in x):
        return None, None
    form = (tuple(len(g) for g in gs), tuple(sorted(tuple(sorted(pos[l] for l in x)) for x in local)))
    return form, pos


def check(cset, cert, stats):
    q = cert.get('q')
    if not isinstance(q, int) or isinstance(q, bool) or q < 2:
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
    enumerated = {}                                  # term position -> (form, positional coef, c mod q)
    for ti, t in enumerate(cert['terms']):
        coef = {int(l): a for l, a in t['coef'].items()}
        c, mult = t['c'], t['mult']
        if t['kind'] == 'edge':
            if 'ref' in t or coef != {l: 1 for l in groups[t['index']]} or c != 1:
                return False, 'bad edge term'
        elif t['kind'] == 'vertex':
            gidx, local = cert['vertices'][t['index']]
            if len(set(gidx)) != len(gidx):
                return False, 'repeated group in a vertex'
            gs = [groups[i] for i in gidx]
            local = [tuple(x) for x in local]
            if any(tuple(sorted(set(x))) not in cset for x in local):
                return False, 'local clause not in source'
            lits = {l for g in gs for l in g}
            if any(l not in lits for l in coef):
                return False, 'coefficient outside the vertex'
            form, pos = positional(gs, local)
            pcoef = None if pos is None else tuple(sorted((pos[l][:2], a % q) for l, a in coef.items() if a % q))
            if 'ref' in t:
                j = t['ref']
                if not isinstance(j, int) or isinstance(j, bool) or j not in enumerated:
                    return False, 'ref must name an earlier enumerated vertex term'
                if form is None or (form, pcoef, c % q) != enumerated[j]:
                    return False, 'ref: positional form, coefficients or constant differ'
                stats['by_ref'] += 1
            else:
                if 3 ** len(gs) > 6561 and max(len(g) for g in gs) ** len(gs) > 6561:
                    return False, 'vertex too large'
                for choice in product(*gs):
                    true = set(choice)

                    def holds(l):
                        if l in lits:
                            return l in true
                        if -l in lits:
                            return -l not in true
                        return None
                    if any(all(holds(l) is False for l in x) for x in local):
                        continue
                    if sum(coef.get(l, 0) for l in choice) % q != c % q:
                        return False, 'vertex equation fails on an allowed tuple'
                stats['enumerated'] += 1
                if form is not None:
                    enumerated[ti] = (form, pcoef, c % q)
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


def verify(cert_path, stats=None):
    stats = Counter() if stats is None else stats
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    raw = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf').read_bytes()
    if cert.get('format') != 'oracle-cert-1' or cert.get('kind') != 'linear_modq':
        return False, 'not an oracle-cert-1 linear_modq certificate'
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    cnf = normalize(read_dimacs(cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf')))
    return check(set(cnf), cert, stats)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    p = Path(argv[1])
    paths = sorted(p.glob('*.cert.json')) if p.is_dir() else [p]
    failed = 0
    for c in paths:
        stats = Counter()
        t = time.process_time()
        try:
            ok, why = verify(c, stats)
        except Exception as ex:
            ok, why = False, f'error: {ex!r}'
        failed += not ok
        print(json.dumps(dict(certificate=c.name, verified=ok, reason=why, cpu=round(time.process_time() - t, 3),
                              **stats)), flush=True)
    print(json.dumps(dict(total=len(paths), failed=failed)))
    return 0 if failed == 0 and paths else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
