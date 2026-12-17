"""Capacity certificates with line-referenced clauses (format oracle-cert-4L, kind capacity_hall); v1 - v14 unchanged.

An oracle-cert-4L certificate is an oracle-cert-4 capacity_hall certificate in which the pigeons and every hole's local
clauses are given by source line numbers instead of literal lists:
  pigeon_lines   [i, ...]          replaces 'pigeons'
  local_lines    [i, ...] per hole replaces 'local'
(line numbers count the body lines after the 'p cnf' line, from 0). Every other field is oracle-cert-4's.
Optional (AP9): 'index_mode': 'clauses' -- the numbers name clauses as verify_certificate.read_dimacs reads the source
(comment / header lines skipped, clauses ended by 0 across lines, a trailing clause without 0 kept) instead of body
lines; no layout condition then.
Optional (AM8): 'pigeon_override' and, per hole, 'local_override' -- {"k": [literals], ...} giving the k-th pigeon /
local clause's literals in the certificate's own order; each override must have exactly the literal set of its named
line (repeats allowed), so it names the same source clause; the expansion then uses the override's list.
Meaning: the certificate stands for the oracle-cert-4 certificate obtained by replacing each line number with the
clause on that line; it is accepted iff that expansion is accepted by verify_certificate_v4.py, under one layout
condition on the source (else REJECT 'layout'): header lines start with c / p, the body has only the bytes 0-9, '-',
' ', newline, every non-empty body line is a single clause ending in ' 0' (or is '0', the empty clause) with no other
'0' token -- so v4's reader reads exactly one clause per non-empty body line and the line's clause is a source clause.
Hence for a named line v4's membership test 'frozenset(clause) in the source set' holds iff the clause is not a
tautology (v4's source set drops tautologies); an empty or out-of-range named line rejects. The tautology test is made
on pigeons and on carrier (proof) holes' local clauses; a referencing hole is accepted only if its canonical form
equals a carrier's, i.e. its local clauses are a signed renaming of the carrier's (clause by clause, in order), and a
signed renaming maps a clause with a complementary pair to one with a complementary pair -- so a referencing hole with
a tautological clause is rejected either at its reference (forms differ) or because its carrier is rejected; the
verdict is v4's (the rejection reason may differ). Holes with 'subsets' need the source set itself; it is then built (verify_certificate_v4_fast.read_index).
All other checks are v4's (pigeon variables distinct and disjoint, hole shape, carriers' RUP proofs with v4's counters,
signed / unsigned references by v4's canonical forms -- compared through verify_certificate_v4_fast.canon_flat with v4's
canon_signed as fallback, covered literals, capacities below #pigeons).
Usage: python3 verifier/verify_capacity_lines.py CERT.cert.json   (the .cnf next to it)
Written by Opus (Claude Opus 5.5) for todo.md task AK8.
"""
from itertools import combinations, compress, count
import hashlib
import json
from operator import not_, sub
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_certificate as V1           # noqa: E402
import verify_certificate_v4 as V4        # noqa: E402
import verify_certificate_v4_fast as V4F  # noqa: E402

ALLOWED = b'0123456789- \n'


def body_lines(raw):
    p = raw.find(b'p cnf')
    if p < 0 or (p > 0 and raw[p - 1:p] != b'\n'):
        return None
    e = raw.find(b'\n', p)
    if e < 0:
        return []
    head, body = raw[:e], raw[e + 1:]
    if any(ln[:1] not in (b'c', b'p') for ln in head.split(b'\n')):
        return None
    if body.translate(None, ALLOWED):
        return None
    if b' 0 ' in body or body.startswith(b'0 ') or b'\n0 ' in body:
        return None
    lines = body.split(b'\n')
    if body.count(b' 0\n') + body.endswith(b' 0') + lines.count(b'') + lines.count(b'0') != len(lines):
        return None
    return lines


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


class Body:
    """The body parsed once: all tokens as ints (C-level map), clause k = the k-th non-empty line."""
    def __init__(self, raw, lines):
        self.n = len(lines)
        ints = list(map(int, raw[raw.find(b'\n', raw.find(b'p cnf')) + 1:].split()))
        ends = list(compress(count(), map(not_, ints)))       # the '0' closing each clause
        starts = [0] + [e + 1 for e in ends[:-1]]
        self.ints, self.starts, self.ends = ints, starts, ends
        empties = lines.count(b'')
        if empties == 0 or (empties == 1 and lines[-1] == b''):
            self.clause_of = None                            # line i holds clause i (no empty line before the end)
            self.n = len(ends)
        else:
            self.clause_of = [-1] * self.n
            for k, i in enumerate(compress(count(), lines)):
                self.clause_of[i] = k

    def ks(self, idx):
        """Clause numbers of the named lines, or None if a name is malformed / out of range / an empty line."""
        if not isinstance(idx, list):
            return None
        if not idx:
            return []
        if set(map(type, idx)) != {int} or min(idx) < 0 or max(idx) >= self.n:
            return None
        if self.clause_of is None:
            return list(idx)
        ks = list(map(self.clause_of.__getitem__, idx))
        return None if -1 in ks else ks

    def lists(self, ks):
        return list(map(self.ints.__getitem__, map(slice, map(self.starts.__getitem__, ks), map(self.ends.__getitem__, ks))))

    def canon_signed(self, lits, ks):
        """verify_certificate_v4_fast.canon_flat(lits, self.lists(ks)) for consecutive clause numbers, read off one
        token slice (its zeros are the clause ends; the layout excludes other zeros); None when ks is not consecutive
        or canon_flat would return None."""
        if not ks or ks != list(range(ks[0], ks[0] + len(ks))):
            return None
        k0, k1 = ks[0], ks[-1]
        flat = list(filter(None, self.ints[self.starts[k0]:self.ends[k1]]))
        if 0 in lits or len({abs(l) for l in lits}) != len(lits):
            return None
        lm = {}
        for i, l in enumerate(lits):
            lm[l], lm[-l] = i + 1, -(i + 1)
        first = dict(zip(map(abs, reversed(flat)), reversed(flat)))
        idx = len(lits)
        for v in dict.fromkeys(map(abs, flat)):
            l = first[v]
            if l not in lm:
                idx += 1
                lm[l], lm[-l] = idx, -idx
        lengths = tuple(map(sub, self.ends[k0:k1 + 1], self.starts[k0:k1 + 1]))
        return len(lits), lengths, tuple(map(lm.__getitem__, flat))


class ClauseBody(Body):
    """AP9's clause-index mode: the source tokenised as verify_certificate.read_dimacs reads it (lines starting with c / p /
    % after stripping are skipped; a 0 token ends a clause; a trailing clause without 0 is kept); 'line' numbers are clause
    numbers. No layout condition."""
    def __init__(self, raw):
        toks = []
        for ln in raw.split(b'\n'):
            st = ln.strip()
            if not st or st[:1] in (b'c', b'p', b'%'):
                continue
            toks.extend(st.split())
        ints = list(map(int, toks))
        ends = list(compress(count(), map(not_, ints)))
        if ints and ints[-1] != 0:
            ends.append(len(ints))                        # trailing clause without 0
        starts = [0] + [e + 1 for e in ends[:-1]]
        self.ints, self.starts, self.ends = ints, starts, ends
        self.clause_of = None
        self.n = len(ends)
        self.empty = any(e == s0 for s0, e in zip(starts, ends))


def tautology(c):
    s = set(c)
    return any(-l in s for l in s)


def check(raw, cert):
    if cert.get('index_mode') == 'clauses':                  # AP9: clause numbers, any layout
        body = ClauseBody(raw)
        if body.empty:
            return True, None                                # empty clause in the source (v4 accepts)
    else:
        lines = body_lines(raw)
        if lines is None:
            return False, 'layout'
        if b'0' in lines:
            return True, None                                # empty clause in the source (v4 accepts)
        body = Body(raw, lines)
    pk = body.ks(cert.get('pigeon_lines'))
    if pk is None:
        return False, 'bad pigeon line'
    holes = cert.get('holes')
    if not isinstance(holes, list):
        return False, 'holes'
    pigeons = body.lists(pk)
    po = cert.get('pigeon_override') or {}
    if not isinstance(po, dict):
        return False, 'pigeon_override'
    for key, lst in po.items():
        if not (key.isdigit() and int(key) < len(pigeons) and isinstance(lst, list) and lst and set(lst) == set(pigeons[int(key)])):
            return False, 'bad pigeon override'
        pigeons[int(key)] = list(lst)
    index = None
    seen = set()
    for p in pigeons:
        vs = {abs(l) for l in p}
        if tautology(p) or len(vs) != len(p) or vs & seen:
            return False, f'bad pigeon {p[:8]}'
        seen |= vs
    ks_, cache = [], {}
    for i, h in enumerate(holes):
        if not isinstance(h, dict):
            return False, f'hole {i}: malformed'
        k = body.ks(h.get('local_lines', []))
        if k is None:
            return False, f'hole {i}: bad local line'
        ks_.append(k)

    for i, h in enumerate(holes):
        ov = h.get('local_override') or {}
        if not isinstance(ov, dict):
            return False, f'hole {i}: local_override'
        if ov:
            loc = body.lists(ks_[i])
            for key, lst in ov.items():
                if not (key.isdigit() and int(key) < len(loc) and isinstance(lst, list) and lst and set(lst) == set(loc[int(key)])):
                    return False, f'hole {i}: bad local override'
                loc[int(key)] = list(lst)
            cache[i] = loc

    def local_of(i):
        if i not in cache:
            cache[i] = body.lists(ks_[i])
        return cache[i]

    def canon(i, signed):
        if signed:
            if not holes[i].get('local_override'):
                f = body.canon_signed(holes[i]['lits'], ks_[i])
                if f is not None:
                    return f
            return V4F.canon_flat(holes[i]['lits'], local_of(i))
        return V1.canon(holes[i]['lits'], local_of(i))
    covered, total, canons = set(), 0, {}
    for i, h in enumerate(holes):
        lits, c = h.get('lits'), h.get('c')
        if not isinstance(c, int) or c < 1 or not lits or len({abs(l) for l in lits}) != len(lits):
            return False, f'hole {i}: malformed'
        if h.get('subsets'):
            if index is None:
                index, _ = V4F.read_index_bytes(raw) if hasattr(V4F, 'read_index_bytes') else _index(raw)
            for s in combinations(lits, c + 1):
                if frozenset(-l for l in s) not in index:
                    return False, f'hole {i}: missing subset clause'
        elif 'proof' in h or 'ref' in h:
            if 'proof' in h:
                local = local_of(i)
                if any(map(tautology, local)):
                    return False, f'hole {i}: local clause not in source'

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
                if (r, signed) not in canons:
                    canons[(r, signed)] = canon(r, signed)
                a = canons[(r, signed)]
                b = canon(i, signed)
                if signed and (a is None or b is None):
                    a, b = V4.canon_signed(holes[r]['lits'], local_of(r)), V4.canon_signed(lits, local_of(i))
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


def _index(raw):
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.cnf', delete=False) as f:
        f.write(raw)
    try:
        return V4F.read_index(f.name)
    finally:
        os.unlink(f.name)


def verify(cert_path):
    cert_path = Path(cert_path)
    cert = json.loads(cert_path.read_text())
    if cert.get('format') != 'oracle-cert-4L' or cert.get('kind') != 'capacity_hall':
        return False, 'not oracle-cert-4L capacity_hall'
    raw = cert_path.with_name(cert_path.name[:-len('.cert.json')] + '.cnf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != cert.get('cnf_sha256'):
        return False, 'cnf hash mismatch'
    return check(raw, cert)


if __name__ == '__main__':
    ok, why = verify(sys.argv[1])
    print('ACCEPT' if ok else f'REJECT: {why}', flush=True)
    os._exit(0 if ok else 1)
