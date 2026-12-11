"""X54: shorter single-hole proofs for X48 (growing-family bound, after X48 / X52).

X48's one proof per instance is a V89 CDCL trace of hole 0's problem (local
clauses plus the verifier's at-least-(k + 1) counter), 5-8x longer than
the explicit constructions. Arms, all generator-free, on X48's instances:
  seq      X48 as is (sequential counter, raw CDCL trace)
  tree     the same with the verifier's tree counter (counter = 'tree')
  trim     the shorter of seq / tree, core-trimmed: a forward pass records,
           for each proof line, the clauses unit propagation used to
           refute its negation (reason tracking on a watched-literal
           engine); a backward pass keeps only lines reachable from the
           empty clause. Lines keep their order; every kept line is RUP
           with respect to the problem plus earlier kept lines, because its
           recorded antecedents are kept.
W92's UP-guided emitter needs the adder tree's registers and W78's generic
proof is longer than CDCL for m > 40 (X52), so neither is generator-free
enough to replace CDCL here; they are not arms.
Every certificate is checked by verifier/verify_certificate_v4.py.
Cases: X48's six families, k = 2, 3, 4, n = 16, 64, plus k = 2, n = 256.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x54_trimmed_hole_proof
Written by Opus (Claude Opus 5.5) for todo.md task X54.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w6_cold_union as W6
import experiments.claude_x48_shape_construct as X48

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x54-trimmed-hole-proof')


class TraceUP:
    """Watched-literal unit propagation that records the reason clause of every assignment."""

    def __init__(self):
        self.val, self.reason, self.trail, self.watch, self.cls = {}, {}, [], {}, []
        self.inconsistent = None                       # id of a falsified clause at level 0

    def lit(self, l):
        x = self.val.get(abs(l))
        return None if x is None else (x == (l > 0))

    def assign(self, l, r):
        self.val[abs(l)] = l > 0
        self.reason[abs(l)] = r
        self.trail.append(l)

    def propagate(self, head):
        while head < len(self.trail):
            f = -self.trail[head]
            head += 1
            ws = self.watch.get(f, [])
            i = 0
            while i < len(ws):
                cid = ws[i]
                c = self.cls[cid]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                if self.lit(c[0]) is True:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    if self.lit(c[k]) is not False:
                        c[1], c[k] = c[k], c[1]
                        self.watch.setdefault(c[1], []).append(cid)
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if self.lit(c[0]) is False:
                        return cid
                    self.assign(c[0], cid)
                    i += 1
        return None

    def add(self, c, cid):
        """Add clause c under id cid (ids are the caller's; self.cls is indexed by them)."""
        c = list(dict.fromkeys(c))
        while len(self.cls) <= cid:
            self.cls.append(None)
        self.cls[cid] = c
        if self.inconsistent is not None or any(-l in c for l in c):
            return
        if any(self.lit(l) is True for l in c):
            if len(c) >= 2:
                self._watch(c, cid)
            return
        free = [l for l in c if self.lit(l) is None]
        if not free:
            self.inconsistent = cid
            return
        if len(c) >= 2:
            self._watch(c, cid)
        if len(free) == 1:
            head = len(self.trail)
            self.assign(free[0], cid)
            k = self.propagate(head)
            if k is not None:
                self.inconsistent = k

    def _watch(self, c, cid):
        c.sort(key=lambda l: self.lit(l) is False)
        self.watch.setdefault(c[0], []).append(cid)
        self.watch.setdefault(c[1], []).append(cid)

    def core_of(self, conflict, extra=()):
        """Clause ids reachable from a conflict clause through reasons (decisions have reason None)."""
        seen, out, stack = set(), {conflict}, [conflict]
        while stack:
            for l in self.cls[stack.pop()]:
                v = abs(l)
                if v in seen:
                    continue
                seen.add(v)
                r = self.reason.get(v)
                if r is not None and r not in out:
                    out.add(r)
                    stack.append(r)
        return out

    def implied_core(self, c):
        if self.inconsistent is not None:
            return self.core_of(self.inconsistent)
        mark = len(self.trail)
        core = None
        for l in c:
            x = self.lit(l)
            if x is True:                              # c is satisfied at level 0: implied by the reason of l
                core = self.core_of_lit(l)
                break
            if x is None:
                self.assign(-l, None)
        if core is None:
            k = self.propagate(mark)
            core = self.core_of(k) if k is not None else None
        while len(self.trail) > mark:
            v = abs(self.trail.pop())
            del self.val[v]
            del self.reason[v]
        return core

    def core_of_lit(self, l):
        r = self.reason.get(abs(l))
        return {r} | self.core_of(r) if r is not None else set()


def trim(prob, proof):
    """Forward pass with reason tracking, backward reachability from the last (empty) line."""
    e = TraceUP()
    n = len(prob)
    for i, c in enumerate(prob):
        e.add(list(c), i)
    ante = []
    for j, c in enumerate(proof):
        core = e.implied_core(list(c))
        if core is None:
            raise AssertionError(f'line {j} not RUP')
        ante.append({a for a in core if a >= n})
        e.add(list(c), n + j)
        if e.inconsistent is not None:
            ante[-1] |= {a for a in e.core_of(e.inconsistent) if a >= n and a != n + j}
            proof = proof[:j + 1]
            if list(c):
                proof = proof + [[]]
                ante.append({n + j})
            break
    need = {len(proof) - 1}
    for j in range(len(proof) - 1, -1, -1):
        if j in need:
            need |= {a - n for a in ante[j]}
    return [proof[j] for j in range(len(proof)) if j in need]


def build(cnf, counter):
    cert, info = X48.construct(cnf)
    if cert is None or counter == 'sequential':
        return cert, info
    h0 = cert['holes'][0]
    k = h0['c']
    top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
    prob = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
    st, proof = V89.cdcl(prob, Counter())
    if st != 'UNSAT':
        return None, dict(stage='hole_sat_tree')
    for h in cert['holes']:
        h['counter'] = 'tree'
    h0['proof'] = [list(c) for c in proof]
    return cert, dict(info, proof_lines=len(proof))


def check(d, text, cert):
    (d / 'r.cnf').write_bytes(text)
    p = d / 'r.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = V4.verify(p)
    return ok, why, round(time.process_time() - t0, 2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    cases = [(f, k, n) for f in X48.GEN for k in (2, 3, 4) for n in (16, 64)] + [(f, 2, 256) for f in X48.GEN]
    rows = []
    for fam, k, n in cases:
        cnf = [tuple(c) for c in X48.GEN[fam](k, n)]
        text = W6.dimacs([list(c) for c in cnf]).encode()
        row = dict(family=fam, k=k, n=n)
        best = None
        for arm in ('sequential', 'tree'):
            t0 = time.process_time()
            cert, info = build(cnf, arm)
            b = round(time.process_time() - t0, 2)
            if cert is None:
                row[arm] = dict(declined=info)
                continue
            ok, why, v = check(d, text, cert)
            lines = len(cert['holes'][0]['proof'])
            row[arm] = dict(lines=lines, build_cpu=b, verify_cpu=v, verified=ok, reason=why)
            if ok and (best is None or lines < best[1]):
                best = (arm, lines, cert)
        if best:
            arm, _, cert = best
            h0 = cert['holes'][0]
            top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
            cnt = V1.tree_at_least if arm == 'tree' else V1.at_least
            prob = [tuple(c) for c in V1.normalize(h0['local'] + cnt(list(h0['lits']), k + 1, top))]
            t0 = time.process_time()
            h0['proof'] = trim(prob, h0['proof'])
            b = round(time.process_time() - t0, 2)
            ok, why, v = check(d, text, cert)
            row['trim'] = dict(base=arm, lines=len(h0['proof']), trim_cpu=b, verify_cpu=v, verified=ok, reason=why)
        rows.append(row)
        print(json.dumps(row), flush=True)
    get = lambda r, a: r.get(a, {}).get('lines')
    s = dict(n=len(rows), verified={a: sum(1 for r in rows if r.get(a, {}).get('verified')) for a in ('sequential', 'tree', 'trim')},
             ratio_trim_vs_seq_median=sorted(get(r, 'trim') / get(r, 'sequential') for r in rows if get(r, 'trim') and get(r, 'sequential'))[len(rows) // 2],
             within_10s_trim=sum(1 for r in rows if r.get('trim', {}).get('verified') and r['trim']['verify_cpu'] <= 10))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
