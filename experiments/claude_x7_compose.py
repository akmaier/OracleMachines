"""X7: compose two recognized families through a small separator.

Components (small, so every claim is also checked exhaustively):
  A  Tseitin mod 3 (V117; v = 6, d = 3: 9 edges, 27 indicators), SAT or UNSAT
  B  W111's modulo totalizer: weak PHP(2n + 1, n) (UNSAT) or the tight sibling
     PHP(2n, n) (SAT), n = 3, p = 2
F = A and B with s in {1, 2, 3} variables shared: s chosen variables of B
(pigeon variables) are identified with s chosen variables of A (edge
indicators), each with a random sign; the rest of B is shifted above A.
Composition criterion (proved in the doc): with Sep = the shared variables,
  F is SAT  iff  some sigma in {0,1}^Sep has A|sigma SAT and B|sigma SAT;
  F is UNSAT iff  every sigma has A|sigma UNSAT or B|sigma UNSAT.
Per sigma the two conditioned components are solved and certified on their own
conditioned bytes: models by V89, checked by verify_model; refutations by the
structural certificate where the frozen routes give one (linear_modq for A via
V110 at q = 3; capacity_hall for B via W111's tree-counter proof) and by V89's
RUP trace otherwise -- each checked by the standalone verifier.
Whole-source closure:
  SAT    the two models glued (they agree on Sep) and checked on F's bytes
  UNSAT  a single RUP certificate for F: every sigma's RUP refutation lifted
         (each line C becomes C v not-sigma), then 2^s - 1 resolution lines
         over prefixes of Sep down to the empty clause; checked by the
         standalone verifier on F's bytes
Cache: per component, keyed by (sha256 of the component's bytes, the shared
variables in the component's own numbering, sigma); results are reused
across compositions that share a component and a separator.
Exhaustive checks: V89 on F agrees with the criterion's verdict, and the
SAT sets S_A, S_B of separator assignments are recomputed by brute force.
A constructed case with both components SAT but S_A and S_B disjoint
(incompatible boundary assignments: an exactly-one edge group of A glued,
negated, to one pigeon's hole variables of the tight sibling) is included.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x7_compose
Written by Opus (Claude Opus 5.5) for todo.md task X7.
"""
from collections import Counter
import hashlib
import json
from itertools import product
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v107_emit_linear as V107
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v117_tseitin_modq as V117
import experiments.claude_v118_fast_local as V118
import experiments.claude_w6_cold_union as W6
import experiments.claude_w111_modulo_totalizer as W111

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x7-compose')
N_B = 3


def comp_a(rng, sat):
    return [tuple(c) for c in V117.tseitin_q(rng, 6, 3, 3, sat)]


def comp_b(sat):
    k, n = 2, N_B
    m = k * n + (0 if sat else 1)
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, regs = W111.mto(vs, k, 2, fresh)
        raw += [tuple(c) for c in local]
        holes.append((vs, [list(c) for c in local], regs))
    return raw, [[x(i, j) for j in range(n)] for i in range(m)], holes


def b_cert(pigeons, holes):
    vs0, local0, regs0 = holes[0]
    hs = [dict(lits=vs0, c=2, local=local0, counter='tree', proof=W111.proof(vs0, local0, regs0, 2, 2))]
    hs += [dict(lits=vs, c=2, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def write(d, name, cnf, cert=None, model=None):
    text = W6.dimacs([list(c) for c in cnf]).encode()
    (d / f'{name}.cnf').write_bytes(text)
    h = hashlib.sha256(text).hexdigest()
    if model is not None:
        p = d / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
        return VM.verify(p)
    if cert.get('kind') == 'rup':
        lines = cert.pop('proof_lines')
        (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
        cert['proof'] = f'{name}.rup'
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **cert)))
    return VC.verify(p)


class Solver:
    """Per-component, per-sigma solving with a cache keyed by (component bytes, shared vars, sigma)."""
    def __init__(self, d):
        self.d, self.cache, self.stats = d, {}, Counter()

    def solve(self, tag, comp, shared, sigma, struct):
        key = (hashlib.sha256(json.dumps(comp).encode()).hexdigest(), tuple(shared), sigma)
        self.stats['lookups'] += 1
        if key in self.cache:
            self.stats['reused'] += 1
            return self.cache[key]
        self.stats['solved'] += 1
        units = [(v if b else -v,) for v, b in zip(shared, sigma)]
        cnf = list(comp) + units
        t0 = time.process_time()
        st, out = V89.cdcl(cnf, Counter())
        name = f'{tag}_{key[0][:8]}_{"".join(map(str, sigma))}_{"_".join(map(str, shared))}'
        res = dict(sat=st == 'SAT', solve_cpu=round(time.process_time() - t0, 3))
        if st == 'SAT':
            res['model'] = out
            res['checked'], _ = write(self.d, name, cnf, model=out)
        else:
            res['rup'] = [list(c) for c in out]
            res['struct_kind'], res['struct_checked'] = None, None
            if struct is not None:
                c = struct(cnf)
                if c is not None:
                    res['struct_kind'] = c['kind']
                    res['struct_checked'], _ = write(self.d, name + '_s', cnf, cert=c)
            res['checked'], _ = write(self.d, name + '_r', cnf, cert=dict(kind='rup', proof_lines=[list(x) for x in out]))
        res['cpu'] = round(time.process_time() - t0, 3)
        self.cache[key] = res
        return res


def a_struct(cnf):
    c = V110.find([tuple(x) for x in cnf], 3)
    return V107.to_file(c) if c else None


def compose(A, B, pairs):
    """B's variables shifted above A; B's variable pairs[i][1] replaced by A's pairs[i][0] (signed)."""
    top = max(abs(l) for c in A for l in c)
    ren = {b: (a, s) for a, b, s in pairs}

    def f(l):
        v = abs(l)
        if v in ren:
            a, s = ren[v]
            return (a * s) if l > 0 else -(a * s)
        return l + top if l > 0 else l - top
    return [tuple(c) for c in A] + [tuple(f(l) for l in c) for c in B], f


def closure(Fcnf, shared_F, per_sigma, d, name):
    """Whole-source certificate / model for F from per-sigma results (component-local numbering mapped)."""
    s = len(shared_F)
    for sigma, (ra, rb, fB) in per_sigma.items():
        if ra['sat'] and rb['sat']:
            model = dict(ra['model'])
            for v, b in rb['model'].items():
                fv = fB(v)
                model[abs(fv)] = b if fv > 0 else not b
            ok, why = write(d, name, Fcnf, model=model)
            return 'SAT', ok, why, 0
    lines = []
    for sigma in product((0, 1), repeat=s):
        ra, rb, fB = per_sigma[sigma]
        neg = [(-v if b else v) for v, b in zip(shared_F, sigma)]
        if not ra['sat']:
            src = ra['rup']
        else:
            src = [[fB(l) for l in c] for c in rb['rup']]
        for c in src:
            lines.append(sorted(set(c) | set(neg), key=abs))
    for k in range(s - 1, -1, -1):                 # prefixes of Sep: all clauses over the first k shared variables
        for sigma in product((0, 1), repeat=k):
            lines.append([(-v if b else v) for v, b in zip(shared_F[:k], sigma)])
    ok, why = write(d, name, Fcnf, cert=dict(kind='rup', proof_lines=lines))
    return 'UNSAT', ok, why, len(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    rng = random.Random(7007)
    comps_a = {sat: comp_a(rng, sat) for sat in (False, True)}
    comps_b = {sat: comp_b(sat) for sat in (False, True)}
    solver = Solver(d)
    rows = []
    t_all = time.process_time()
    jobs = []
    for sa in (False, True):
        for sb in (False, True):
            for s in (1, 2, 3):
                for seed in range(3):
                    jobs.append((sa, sb, s, seed, None))
    try:
        # incompatible boundary assignments, both components SAT: A's first edge group (exactly one of three
        # indicators true) glued, negated, to pigeon 0's three hole variables of the tight sibling B. A allows
        # only sigma with one indicator true, i.e. pigeon 0 in two holes -- impossible in B (no spare slot);
        # B allows only pigeon 0 in exactly one hole, i.e. two indicators true -- impossible in A.
        A, (B, pigB, holesB) = comps_a[True], comps_b[True]
        g = next(c for c in A if len(c) == 3 and all(l > 0 for l in c))
        jobs.append((True, True, 3, 'incompatible', [(a, b, -1) for a, b in zip(g, pigB[0])]))
        for sa, sb, s, seed, pairs in jobs:
            A = comps_a[sa]
            B, pigB, holesB = comps_b[sb]
            if pairs is None:
                ra_ = random.Random(f'x7a:{sa}:{s}:{seed}')      # each side's separator depends on that side only,
                rb_ = random.Random(f'x7b:{sb}:{s}:{seed}')      # so a component recurs with the same separator
                avars = sorted({abs(l) for c in A for l in c})   # across different partners (cache reuse)
                bvars = sorted({v for p in pigB for v in p})
                pairs = [(a, b, rb_.choice((1, -1))) for a, b in zip(ra_.sample(avars, s), rb_.sample(bvars, s))]
            F, fB = compose(A, B, pairs)
            shared_F = [a for a, _, _ in pairs]
            shared_B = [b for _, b, _ in pairs]
            t0 = time.process_time()
            per = {}
            for sigma in product((0, 1), repeat=s):
                ra = solver.solve('A', A, shared_F, sigma, a_struct)
                sigma_b = tuple(x if sg > 0 else 1 - x for x, (_, _, sg) in zip(sigma, pairs))
                rb = solver.solve('B', B, shared_B, sigma_b,
                                  (lambda cnf, pigB=pigB, holesB=holesB: b_cert(pigB, holesB)) if not sb else None)
                per[sigma] = (ra, rb, fB)
            verdict, ok, why, nlines = closure(F, shared_F, per, d, f'F_{sa}_{sb}_{s}_{seed}')
            truth = V89.cdcl(F, Counter())[0]
            SA = [sg for sg in per if per[sg][0]['sat']]
            SB = [sg for sg in per if per[sg][1]['sat']]
            row = dict(A_sat=sa, B_sat=sb, s=s, join=str(seed), clauses=len(F), verdict=verdict, closure_checked=ok,
                       reason=why, closure_lines=nlines, cdcl_truth=truth, agrees=(truth == 'SAT') == (verdict == 'SAT'),
                       S_A=len(SA), S_B=len(SB), S_A_and_S_B=len(set(SA) & set(SB)),
                       struct_certs=sum(1 for sg in per for r in per[sg][:2] if r.get('struct_checked')),
                       cpu=round(time.process_time() - t0, 3))
            rows.append(row)
            print(json.dumps(row), flush=True)
    finally:
        V105.allowed_tuples = saved
    s = dict(compositions=len(rows), closed=sum(r['closure_checked'] for r in rows), agrees=sum(r['agrees'] for r in rows),
             verdicts=dict(Counter(r['verdict'] for r in rows)),
             incompatible=[r for r in rows if r['join'].startswith('incompatible')],
             cache=dict(solver.stats), distinct_states=len(solver.cache),
             component_checks_ok=sum(bool(r['checked']) for r in solver.cache.values()),
             struct_certificates=dict(Counter(f"{r.get('struct_kind')}:{r.get('struct_checked')}" for r in solver.cache.values() if not r['sat'])),
             total_cpu=round(time.process_time() - t_all, 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'incompatible'}, indent=1))


if __name__ == '__main__':
    main()
