"""X29: structural sub-certificates in split certificates (after X17).

X17: compiled lookups plus split certificates beat direct CDCL at v_A = 8
but not at v_A = 12, because checking the cached per-sigma RUP proofs
dominates. Here the sub-certificates are the components' structural
certificates where available:
  A (Tseitin mod 3) with sigma's units: linear_modq (V110.find at q = 3 on
                    A + units, V107.to_file); RUP from CDCL if V110 finds none
  B (W111 modulo totalizer, the UNSAT sibling PHP(2n + 1, n)): ONE
                    capacity_hall certificate (W111's tree-counter proof),
                    independent of sigma, mapped into F's numbering (hole
                    variables through X7's renaming f_B; counter ids above a
                    hole's top variable shifted by the hole's top-variable
                    offset, as W98 learned)
The split certificate (verifier/verify_certificate_v3.py) lists, per
sigma, the A clauses or the B clauses of F and the sub-certificate. SAT
queries are answered by glued models as in X7. Streams as X15 / X17
(seed 15015, 40 queries, reusable and fresh) at (v_A, n_B) = (12, 4),
(16, 4), (12, 5); strategies in one process, interleaved per query:
  struct   compiled cache with structural subs (this)
  rup      X17's split with RUP subs
  direct   CDCL on F
Every answer checked on F's bytes; verdicts must agree.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x29_structural_split
Written by Opus (Claude Opus 5.5) for todo.md task X29.
"""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v107_emit_linear as V107
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v118_fast_local as V118
import experiments.claude_x7_compose as X7
import experiments.claude_x15_stream_cost as X15
import experiments.claude_x17_split_certificates as X17

sys.path.insert(0, 'verifier')
import verify_certificate_v3 as V3   # noqa: E402

OUT = Path('experiments/results/x29-structural-split')


def map_capacity(cert, fB):
    holes = []
    for h in cert['holes']:
        own = {abs(l) for c in h['local'] for l in c} | {abs(l) for l in h['lits']}
        tb = max(own)
        tf = max(abs(fB(v)) for v in own)
        m = lambda l: fB(l) if abs(l) in own else ((1 if l > 0 else -1) * (abs(l) - tb + tf) if abs(l) > tb else None)
        e = dict(h, lits=[fB(l) for l in h['lits']], local=[[fB(l) for l in c] for c in h['local']])
        if 'proof' in h:
            e['proof'] = [[m(l) for l in c] for c in h['proof']]
            assert all(x is not None for c in e['proof'] for x in c)
        holes.append(e)
    return dict(kind='capacity_hall', pigeons=[[fB(l) for l in p] for p in cert['pigeons']], holes=holes)


class StructCache:
    """Per-component, per-sigma results with structural certificates where available."""
    def __init__(self):
        self.cache, self.stats = {}, Counter()

    def a(self, A, shared, sigma):
        key = ('A', hashlib.sha256(json.dumps(A).encode()).hexdigest(), tuple(shared), sigma)
        if key in self.cache:
            self.stats['hits'] += 1
            return self.cache[key]
        self.stats['misses'] += 1
        cnf = list(A) + [(v if b else -v,) for v, b in zip(shared, sigma)]
        c = V110.find([tuple(x) for x in cnf], 3)
        if c is not None:
            r = dict(sat=False, sub=V107.to_file(c), kind='linear_modq')
        else:
            st, out = X6cdcl(cnf)
            r = dict(sat=True, model=out) if st == 'SAT' else dict(sat=False, sub=dict(kind='rup', proof_lines=[list(x) for x in out]), kind='rup')
        self.cache[key] = r
        return r

    def b(self, B, shared, sigma, cap_cert):
        key = ('B', hashlib.sha256(json.dumps(B).encode()).hexdigest(), tuple(shared), sigma, cap_cert is not None)
        if key in self.cache:
            self.stats['hits'] += 1
            return self.cache[key]
        self.stats['misses'] += 1
        if cap_cert is not None:                       # the UNSAT sibling: one capacity certificate for every sigma
            r = dict(sat=False, cap=True, kind='capacity_hall')
        else:
            cnf = list(B) + [(v if b else -v,) for v, b in zip(shared, sigma)]
            st, out = X6cdcl(cnf)
            r = dict(sat=True, model=out) if st == 'SAT' else dict(sat=False, sub=dict(kind='rup', proof_lines=[list(x) for x in out]), kind='rup')
        self.cache[key] = r
        return r


def X6cdcl(cnf):
    import experiments.claude_v89_fast_cdcl as V89
    return V89.cdcl([tuple(c) for c in cnf], Counter())


def answer_struct(A, B, pairs, cap_cert, cache, d, name):
    F, fB = X7.compose(A, B, pairs)
    shared_F, shared_B = [a for a, _, _ in pairs], [b for _, b, _ in pairs]
    cases, glue = [], None
    mapped = map_capacity(cap_cert, fB) if cap_cert is not None else None
    for sigma in product((0, 1), repeat=len(pairs)):
        ra = cache.a(A, shared_F, sigma)
        sb = tuple(x if sg > 0 else 1 - x for x, (_, _, sg) in zip(sigma, pairs))
        rb = cache.b(B, shared_B, sb, cap_cert)
        sig = [v if b else -v for v, b in zip(shared_F, sigma)]
        if not ra['sat']:
            cases.append(dict(sigma=sig, clauses=list(range(len(A))), sub=ra['sub']))
        elif not rb['sat']:
            sub = mapped if rb.get('cap') else dict(kind='rup', proof_lines=[[fB(l) for l in c] for c in rb['sub']['proof_lines']])
            cases.append(dict(sigma=sig, clauses=list(range(len(A), len(F))), sub=sub))
        else:
            glue = (ra, rb)
            break
    if glue:
        model = dict(glue[0]['model'])
        for v, b in glue[1]['model'].items():
            fv = fB(v)
            model[abs(fv)] = b if fv > 0 else not b
        ok, _ = X7.write(d, name, F, model=model)
        return 'SAT', ok, F
    ok, why = X17.check(d, name, F, dict(kind='split', sep=shared_F, cases=cases))
    return 'UNSAT', ok, F


def stream(n_b, v_a, d):
    saved = X7.N_B
    X7.N_B = n_b
    try:
        rng = random.Random(15015)
        As = {sat: [tuple(c) for c in X7.V117.tseitin_q(rng, v_a, 3, 3, sat)] for sat in (False, True)}
        Bs = {sat: X7.comp_b(sat) for sat in (False, True)}
        cap = {False: X7.b_cert(Bs[False][1], Bs[False][2]), True: None}
        avars = {k: sorted({abs(l) for c in A for l in c}) for k, A in As.items()}
        bvars = {k: sorted({v for p in B[1] for v in p}) for k, B in Bs.items()}
        fixed_a = {k: rng.sample(v, X15.S) for k, v in avars.items()}
        fixed_b = {k: (rng.sample(v, X15.S), [rng.choice((1, -1)) for _ in range(X15.S)]) for k, v in bvars.items()}
        out = {}
        for sname in ('reusable', 'fresh'):
            qs = []
            for _ in range(X15.Q):
                sa, sb = rng.choice((False, True)), rng.choice((False, True))
                if sname == 'reusable':
                    av, (bv, sg) = fixed_a[sa], fixed_b[sb]
                else:
                    av, bv, sg = rng.sample(avars[sa], X15.S), rng.sample(bvars[sb], X15.S), [rng.choice((1, -1)) for _ in range(X15.S)]
                qs.append((sa, sb, [(a, b, s) for a, b, s in zip(av, bv, sg)]))
            sc, rc = StructCache(), X15.Cache(d)
            acc = Counter()
            agree, kinds = True, Counter()
            for i, (sa, sb, pairs) in enumerate(qs):
                A, (B, _, _) = As[sa], Bs[sb]
                t0 = time.process_time()
                v1, ok1, F = answer_struct(A, B, pairs, cap[sb], sc, d, f'{sname}_{i}_struct')
                acc['struct'] += time.process_time() - t0
                t0 = time.process_time()
                F2, fB2, shared2, per = X17.per_sigma(A, B, pairs, rc)
                cert = X17.split_cert(F2, len(A), shared2, per, pairs)
                if cert is None:
                    v2, ok2, _, _ = X7.closure(F2, shared2, per, d, f'{sname}_{i}_rup_sat')
                else:
                    ok2, _ = X17.check(d, f'{sname}_{i}_rup', F2, cert)
                    v2 = 'UNSAT'
                acc['rup'] += time.process_time() - t0
                t0 = time.process_time()
                v3, ok3, _ = X15.direct(F, d, f'{sname}_{i}_direct')
                acc['direct'] += time.process_time() - t0
                agree &= v1 == v2 == v3 and ok1 and ok2 and ok3
            for r in sc.cache.values():
                kinds[r.get('kind', 'sat')] += 1
            out[sname] = dict(queries=X15.Q, all_checked_and_agree=agree, total_cpu={k: round(v, 3) for k, v in acc.items()},
                              struct_cache=dict(sc.stats), struct_kinds=dict(kinds))
            print(json.dumps(dict(n_b=n_b, v_a=v_a, stream=sname, **out[sname])), flush=True)
        return out
    finally:
        X7.N_B = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    try:
        res = {f'v{v}_n{n}': stream(n, v, d) for v, n in ((12, 4), (16, 4), (12, 5))}
    finally:
        V105.allowed_tuples = saved
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
