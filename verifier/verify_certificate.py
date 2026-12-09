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
                    parity; b must be 0 or 1 and the v_i positive and
                    distinct (W1: with b = 2 no clause was required); the
                    equations must sum to 0 = 1.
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
    "capacity_hall"
                    "pigeons": [[lits], ...], "holes": [{"lits": [...], "c": c,
                    and one of: "subsets": true | "local": [[clause], ...] +
                    "proof": [[lemma], ...] | "local": [...] + "ref": i}, ...],
                    a hole may be marked "carrier": true. Pigeons as for
                    "hall". A hole holds at most c true literals, justified
                    by: (subsets) every (c+1)-subset of its literals has its
                    negation clause in the source; (proof) every "local"
                    clause is in the source and "proof" is a RUP refutation
                    of local + an at-least-(c+1) counter over the hole's
                    literals that THIS verifier builds on fresh variables
                    (t[i][j] = at least j+1 of the first i+1 literals true;
                    any assignment with c+1 true literals extends to it;
                    "counter": "tree" selects a verifier-built at-least
                    totalizer over the literals instead, balanced split in
                    the given order, with the same property); or
                    (ref) hole i carries a proof and both holes have the same
                    canonical form (hole literals numbered in order, other
                    variables by first occurrence in "local"), so their
                    refutation problems are isomorphic. Every pigeon literal
                    lies in a non-carrier hole and the non-carrier
                    capacities sum to less than #pigeons. Carriers only hold
                    proofs for "ref".
    "eo_xor"        "groups": [[lits], ...]. Every group must be present as
                    an at-least-one clause plus all pairwise exclusions
                    (-a -b), so it implies XOR(group) = 1; a negated literal
                    -v contributes v and flips the right-hand side. The groups'
                    equations must sum to 0 = 1 (every variable an even number
                    of times, right-hand sides odd). Sound: a model satisfies
                    each group's equation, hence their sum.
                    With "rup_exclusions": true, an exclusion may instead be
                    RUP with respect to the source (encoded at-most-one).
    "eo_modq"       "q": an integer q >= 2, "groups": [[[lits], c], ...]. Every group is
                    a unit clause or an at-least-one clause with all pairwise
                    exclusions, so every model satisfies the integer equation
                    sum(+x for x, -x for -x) = 1 - #negated literals. With
                    coefficients c, all variable coefficients must vanish mod q
                    while the constant does not (sound for any q: the equations
                    hold over the integers). "rup_exclusions": true allows
                    exclusions that are RUP with respect to the source.
    "linear_modq"   "q", "groups": [[lits], ...] (exactly-one groups, present
                    with all pairwise exclusions, with PAIRWISE DISJOINT
                    variables -- W1: with a shared variable, one literal per
                    group is not a Boolean assignment), "vertices": [[[group
                    indices], [[clause], ...]], ...] (listed clauses must be
                    source clauses), "terms": [{"kind": "edge"|"vertex",
                    "index", "coef": {lit: a}, "c", "mult"}, ...]. An edge term
                    is a group's literals summing to 1. A vertex term's
                    equation sum a*[lit] = c (mod q) must hold on every
                    allowed local tuple: one literal per group true, the
                    others false, no listed clause falsified (brute force,
                    at most 6561 tuples). The terms times their multipliers
                    must sum (over variables, [-x] = 1 - x) to 0 = nonzero.
    "ek_xor"        "groups": [[[lits], k], ...]. Every group must be present
                    as all (d-k+1)-subsets of its literals (at least k true)
                    and all (k+1)-subsets of their negations (at most k
                    true), so it implies XOR(lits) = k mod 2; negated
                    literals move into the right-hand side; the equations
                    must sum to 0 = 1.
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
        if b not in (0, 1) or isinstance(b, bool):
            return False, f'right-hand side {b!r} is not a bit'
        if any(not isinstance(v, int) or isinstance(v, bool) or v <= 0 for v in vs):
            return False, 'equation variables must be positive integers'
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


def at_least(lits, c, top):
    """Verifier-built at-least-c over lits on fresh variables above top."""
    n = len(lits)
    t = [[top + i * c + j + 1 for j in range(c)] for i in range(n)]
    out = [[t[n - 1][c - 1]], [-t[0][0], lits[0]]] + [[-t[0][j]] for j in range(1, c)]
    for i in range(1, n):
        out.append([-t[i][0], t[i - 1][0], lits[i]])
        for j in range(1, c):
            out += [[-t[i][j], t[i - 1][j], lits[i]], [-t[i][j], t[i - 1][j], t[i - 1][j - 1]]]
    return out


def tree_at_least(lits, c, top):
    """Verifier-built at-least-c totalizer over lits (balanced split, in order) on fresh variables above top:
    node register r_j means at least j of the node's leaves; clauses (-r_{i+j+1} a_{i+1} b_{j+1})."""
    nxt = [top]
    out = []

    def build(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, b = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        r = []
        for _ in range(min(len(a) + len(b), c)):
            nxt[0] += 1
            r.append(nxt[0])
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                n = i + j + 1
                if n > len(r):
                    continue
                cl = [-r[n - 1]] + ([a[i]] if i < len(a) else []) + ([b[j]] if j < len(b) else [])
                if len(cl) > 1:
                    out.append(cl)
        return r
    root = build(list(lits))
    if len(root) < c:
        return [[]]
    out.append([root[c - 1]])
    return out


def canon(lits, local):
    idx = {abs(l): i + 1 for i, l in enumerate(lits)}
    sign = {abs(l): (1 if l > 0 else -1) for l in lits}
    out = []
    for c in local:
        row = []
        for l in c:
            v = abs(l)
            if v not in idx:
                idx[v], sign[v] = len(idx) + 1, 1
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
                    prob = normalize(local + tree_at_least(list(lits), c + 1, top))
                elif counter == 'sequential':
                    prob = normalize(local + at_least(list(lits), c + 1, top))
                else:
                    return False, f'hole {i}: unknown counter'
                ok, why = check_rup(prob, h['proof'])
                if not ok:
                    return False, f'hole {i}: {why}'
            else:
                r = h['ref']
                if not isinstance(r, int) or not 0 <= r < len(holes) or 'proof' not in holes[r] \
                        or holes[r].get('c') != c \
                        or holes[r].get('counter', 'sequential') != h.get('counter', 'sequential') \
                        or canon(holes[r]['lits'], holes[r].get('local') or []) != canon(lits, local):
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



def check_eo_xor(cnf, cset, groups, rup_exclusions=False):
    acc, rhs = Counter(), 0
    engine = None
    for g in groups:
        if len({abs(l) for l in g}) != len(g) or len(g) < 2:
            return False, 'malformed group'
        if tuple(sorted(set(g))) not in cset:
            return False, f'missing at-least-one clause {g[:8]}'
        for a, b in combinations(g, 2):
            if tuple(sorted((-a, -b))) not in cset:
                if not rup_exclusions:
                    return False, f'missing exclusion ({-a} {-b})'
                engine = engine or RUP(cnf)
                if not engine.implied((-a, -b)):
                    return False, f'exclusion ({-a} {-b}) not RUP'
        for l in g:
            acc[abs(l)] ^= 1
        rhs ^= 1 ^ (sum(l < 0 for l in g) & 1)
    if any(acc.values()) or rhs != 1:
        return False, 'equations do not sum to 0 = 1'
    return True, None


def check_ek_xor(cset, groups):
    acc, rhs = Counter(), 0
    for lits, k in groups:
        d = len(lits)
        if len({abs(l) for l in lits}) != d or not isinstance(k, int) or not 0 <= k <= d:
            return False, 'malformed group'
        for S in combinations(lits, d - k + 1):
            if tuple(sorted(set(S))) not in cset:
                return False, f'missing at-least clause {list(S)[:8]}'
        if k + 1 <= d:
            for S in combinations(lits, k + 1):
                if tuple(sorted(-x for x in S)) not in cset:
                    return False, f'missing at-most clause {[-x for x in S][:8]}'
        for l in lits:
            acc[abs(l)] ^= 1
        rhs ^= (k + sum(l < 0 for l in lits)) & 1
    if any(acc.values()) or rhs != 1:
        return False, 'equations do not sum to 0 = 1'
    return True, None


def check_eo_modq(cnf, cset, q, groups, rup_exclusions=False):
    if not isinstance(q, int) or q < 2:
        return False, 'q must be an integer >= 2'
    acc, const = Counter(), 0
    engine = None
    for g, c in groups:
        if not g or len({abs(l) for l in g}) != len(g) or not isinstance(c, int):
            return False, 'malformed group'
        if tuple(sorted(set(g))) not in cset:
            return False, f'missing group clause {g[:8]}'
        for a, b in combinations(g, 2):
            if tuple(sorted((-a, -b))) not in cset:
                if not rup_exclusions:
                    return False, f'missing exclusion ({-a} {-b})'
                engine = engine or RUP(cnf)
                if not engine.implied((-a, -b)):
                    return False, f'exclusion ({-a} {-b}) not RUP'
        for l in g:
            acc[abs(l)] = (acc[abs(l)] + c * (1 if l > 0 else -1)) % q
        const = (const + c * (1 - sum(l < 0 for l in g))) % q
    if any(acc.values()) or const == 0:
        return False, 'combination does not vanish to a nonzero constant'
    return True, None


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
            for choice in product(*gs):
                true = set(choice)
                def holds(l):
                    if l in lits:
                        return l in true
                    if -l in lits:
                        return -l not in true
                    return None
                if any(all(holds(l) is False for l in x) for x in local):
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
    if kind == 'eo_xor':
        return check_eo_xor(cnf, cset, cert['groups'], bool(cert.get('rup_exclusions')))
    if kind == 'eo_modq':
        return check_eo_modq(cnf, cset, cert.get('q'), cert['groups'], bool(cert.get('rup_exclusions')))
    if kind == 'linear_modq':
        return check_linear_modq(cset, cert)
    if kind == 'ek_xor':
        return check_ek_xor(cset, cert['groups'])
    if kind == 'capacity_hall':
        return check_capacity(cnf, cset, cert['pigeons'], cert['holes'])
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
