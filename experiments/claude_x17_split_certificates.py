"""X17: split certificates in the verifier (verifier/verify_certificate_v3.py).

Part 1 -- tamper suite on X7-style compositions (Tseitin mod 3 v = 6 with
W111 mto PHP(7, 3), s = 2): a valid split certificate is built from the
per-sigma component refutations (cases point at the A clauses or the B
clauses of F, sub-certificates are the components' RUP traces, B's mapped
into F's numbering); then single edits, each checked by v3 on F's bytes:
  drop_case, duplicate_case (replaces another), swap_subs (two cases'
  proofs exchanged), drop_half_clauses (the case's clause list keeps only its first
  half; acceptance would still be sound, since the proof is then checked against the reduced sub-CNF), index_out_of_range, sigma_out_of_order,
  nested_split, sep_not_in_source, corrupt_line (one literal of one proof
  line flipped); harmless: reorder_cases, all_clauses (every case lists
  all of F's clauses).
Part 2 -- X15's streams (seed 15015, 40 queries each; v_A = 8 and 12,
n_B = 4) with a fourth strategy, 'split': X15's compiled cache, and for an
UNSAT query a split certificate referencing the cached per-sigma proofs
(no lifting), checked by v3. Compared in the same process with X15's
'compiled' (lifted whole-source RUP) and 'direct' (CDCL on F). Every
answer checked on F's bytes; verdicts must agree.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x17_split_certificates
Written by Opus (Claude Opus 5.5) for todo.md task X17.
"""
import copy
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v118_fast_local as V118
import experiments.claude_w6_cold_union as W6
import experiments.claude_x7_compose as X7
import experiments.claude_x15_stream_cost as X15

sys.path.insert(0, 'verifier')
import verify_certificate_v3 as V3   # noqa: E402

OUT = Path('experiments/results/x17-split-certificates')


def split_cert(F, nA, shared_F, per, pairs):
    cases = []
    for sigma in product((0, 1), repeat=len(shared_F)):
        ra, rb, fB = per[sigma]
        sig = [v if b else -v for v, b in zip(shared_F, sigma)]
        if not ra['sat']:
            cases.append(dict(sigma=sig, clauses=list(range(nA)), sub=dict(kind='rup', proof_lines=ra['rup'])))
        elif not rb['sat']:
            cases.append(dict(sigma=sig, clauses=list(range(nA, len(F))),
                              sub=dict(kind='rup', proof_lines=[[fB(l) for l in c] for c in rb['rup']])))
        else:
            return None                               # this sigma is satisfiable: F is SAT
    return dict(kind='split', sep=list(shared_F), cases=cases)


def check(d, name, F, cert):
    text = W6.dimacs([list(c) for c in F]).encode()
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-3', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    return V3.verify(p)


def per_sigma(A, B, pairs, cache):
    F, fB = X7.compose(A, B, pairs)
    shared_F, shared_B = [a for a, _, _ in pairs], [b for _, b, _ in pairs]
    per = {}
    for sigma in product((0, 1), repeat=len(pairs)):
        ra = cache.solve('A', A, shared_F, sigma, None)
        sb = tuple(x if sg > 0 else 1 - x for x, (_, _, sg) in zip(sigma, pairs))
        rb = cache.solve('B', B, shared_B, sb, None)
        per[sigma] = (ra, rb, fB)
    return F, fB, shared_F, per


def tamper(d):
    rng = random.Random(17017)
    A = [tuple(c) for c in X7.V117.tseitin_q(rng, 6, 3, 3, False)]
    B, pigB, _ = X7.comp_b(False)
    avars = sorted({abs(l) for c in A for l in c})
    bvars = sorted({v for p in pigB for v in p})
    pairs = [(a, b, rng.choice((1, -1))) for a, b in zip(rng.sample(avars, 2), rng.sample(bvars, 2))]
    cache = X15.Cache(d)
    F, fB, shared_F, per = per_sigma(A, B, pairs, cache)
    base = split_cert(F, len(A), shared_F, per, pairs)
    res = dict(valid=check(d, 'valid', F, base))
    edits = {}
    c = copy.deepcopy(base); c['cases'].pop(); edits['drop_case'] = c
    c = copy.deepcopy(base); c['cases'][1] = copy.deepcopy(c['cases'][0]); edits['duplicate_case'] = c
    c = copy.deepcopy(base); c['cases'][0]['sub'], c['cases'][1]['sub'] = c['cases'][1]['sub'], c['cases'][0]['sub']; edits['swap_subs'] = c
    c = copy.deepcopy(base)
    c['cases'][0]['clauses'] = c['cases'][0]['clauses'][: len(c['cases'][0]['clauses']) // 2]
    edits['drop_half_clauses'] = c        # accepted only if the proof still refutes the reduced sub-CNF (sound either way)
    c = copy.deepcopy(base); c['cases'][0]['clauses'].append(len(F) + 5); edits['index_out_of_range'] = c
    c = copy.deepcopy(base); c['cases'][0]['sigma'] = c['cases'][0]['sigma'][::-1]; edits['sigma_out_of_order'] = c
    c = copy.deepcopy(base); c['cases'][0]['sub'] = dict(kind='split', sep=[], cases=[]); edits['nested_split'] = c
    c = copy.deepcopy(base); c['sep'] = [c['sep'][0], max(abs(l) for x in F for l in x) + 7]; edits['sep_not_in_source'] = c
    c = copy.deepcopy(base)
    k = next(j for j, line in enumerate(c['cases'][0]['sub']['proof_lines']) if line)
    c['cases'][0]['sub']['proof_lines'][k][0] = -c['cases'][0]['sub']['proof_lines'][k][0]
    edits['corrupt_line'] = c
    c = copy.deepcopy(base); c['cases'] = c['cases'][::-1]; edits['reorder_cases (harmless)'] = c
    c = copy.deepcopy(base)
    for case in c['cases']:
        case['clauses'] = list(range(len(F)))
    edits['all_clauses (harmless)'] = c
    for name, cert in edits.items():
        ok, why = check(d, name.split()[0], F, cert)
        res[name] = dict(accepted=ok, reason=why)
    return res


def stream(n_b, v_a, d):
    saved = X7.N_B
    X7.N_B = n_b
    try:
        rng = random.Random(15015)
        As = {sat: [tuple(c) for c in X7.V117.tseitin_q(rng, v_a, 3, 3, sat)] for sat in (False, True)}
        Bs = {sat: X7.comp_b(sat) for sat in (False, True)}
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
            c_split, c_lift = X15.Cache(d), X15.Cache(d)
            acc = dict(split=0.0, compiled=0.0, direct=0.0)
            check_cpu = dict(split=0.0)
            agree = True
            for i, (sa, sb, pairs) in enumerate(qs):
                A, (B, _, _) = As[sa], Bs[sb]
                t0 = time.process_time()
                F, fB, shared_F, per = per_sigma(A, B, pairs, c_split)
                cert = split_cert(F, len(A), shared_F, per, pairs)
                if cert is None:
                    verdict, ok, _, _ = X7.closure(F, shared_F, per, d, f'{sname}_{i}_split_sat')
                else:
                    t1 = time.process_time()
                    ok, why = check(d, f'{sname}_{i}_split', F, cert)
                    check_cpu['split'] += time.process_time() - t1
                    verdict = 'UNSAT'
                acc['split'] += time.process_time() - t0
                t0 = time.process_time()
                F2, fB2, shared2, _ = per_sigma(A, B, pairs, c_lift)
                v2, ok2, _ = X15.answer(F2, shared2, [b for _, b, _ in pairs], A, B, fB2, pairs, c_lift, d, f'{sname}_{i}_lift')
                acc['compiled'] += time.process_time() - t0
                t0 = time.process_time()
                v3, ok3, _ = X15.direct(F, d, f'{sname}_{i}_direct')
                acc['direct'] += time.process_time() - t0
                agree &= verdict == v2 == v3 and ok and ok2 and ok3
            out[sname] = dict(queries=X15.Q, all_checked_and_agree=agree, total_cpu={k: round(v, 3) for k, v in acc.items()},
                              split_check_cpu=round(check_cpu['split'], 3),
                              per_query={k: round(v / X15.Q, 4) for k, v in acc.items()})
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
        res = dict(tamper=tamper(d))
        print(json.dumps(res['tamper'], indent=1), flush=True)
        res['streams'] = {'v8_n4': stream(4, 8, d), 'v12_n4': stream(4, 12, d)}
    finally:
        V105.allowed_tuples = saved
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
