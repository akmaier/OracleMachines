"""V40: XOR detection + Gaussian elimination with a checked GF(2) certificate.

detect(cnf): group clauses by their variable set; a set of k <= 6 variables
carrying exactly 2^(k-1) distinct width-k clauses whose numbers of negative
literals all have the same parity p encodes x_1 + ... + x_k = 1 - p (mod 2)
(each clause excludes one assignment of the wrong parity).
solve(eqs): Gaussian elimination over GF(2) with each row tracking the set
of input equations it combines; a row 0 = 1 yields the certificate (a set of
equation ids).
check(cnf, eqs, cert): independent: every certified equation's 2^(k-1)
clauses are present in the source, the XOR of the equations' variable sets is
empty, and the right-hand sides sum to 1. Sound: the source implies every
equation, and their sum is the contradiction 0 = 1.
Route: UNSAT if an inconsistent subset is found and checked; otherwise
decline (the XOR part alone is consistent).
Inputs: V38's 2,178 inputs (every frozen panel, including V8's Tseitin).

Run from the repository root: python3 -m experiments.claude_v40_xor_reasoning
Written by Opus (Claude Opus 5.5) for todo.md task V40.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import time

import experiments.claude_v38_cdcl_vs_union as V38
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v40-xor-reasoning')


def detect(cnf):
    by = defaultdict(set)
    for c in cnf:
        vs = tuple(sorted({abs(l) for l in c}))
        if 2 <= len(vs) <= 6 and len(vs) == len(c):
            by[vs].add(frozenset(c))
    eqs = []
    for vs, cls in by.items():
        k = len(vs)
        if len(cls) != 1 << (k - 1):
            continue
        par = {sum(l < 0 for l in c) % 2 for c in cls}
        if len(par) == 1:
            eqs.append((vs, 1 - par.pop()))
    return eqs


def solve(eqs):
    idx = {}
    rows = []                               # (mask, rhs, combo)
    pivots = {}
    for i, (vs, b) in enumerate(eqs):
        m = 0
        for v in vs:
            m |= 1 << idx.setdefault(v, len(idx))
        combo = 1 << i
        for bit, (pm, pb, pc) in sorted(pivots.items(), reverse=True):
            if m >> bit & 1:
                m ^= pm
                b ^= pb
                combo ^= pc
        if m == 0:
            if b == 1:
                return [j for j in range(len(eqs)) if combo >> j & 1]
            continue
        bit = m.bit_length() - 1
        for pbit in list(pivots):
            pm, pb, pc = pivots[pbit]
            if pm >> bit & 1:
                pivots[pbit] = (pm ^ m, pb ^ b, pc ^ combo)
        pivots[bit] = (m, b, combo)
    return None


def check(cnf, eqs, cert):
    clauses = {frozenset(c) for c in cnf}
    acc, rhs = set(), 0
    for i in cert:
        vs, b = eqs[i]
        k = len(vs)
        want_neg_parity = 1 - b
        for mask in range(1 << k):
            negs = bin(mask).count('1')
            if negs % 2 != want_neg_parity:
                continue
            c = frozenset(-v if mask >> j & 1 else v for j, v in enumerate(vs))
            if c not in clauses:
                return False
        acc ^= set(vs)
        rhs ^= b
    return not acc and rhs == 1


def route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    eqs = detect(cnf)
    work['v40_equations'] += len(eqs)
    if not eqs:
        return None, None
    cert = solve(eqs)
    if cert is None:
        return None, None
    if not check(cnf, eqs, cert):
        work['v40_check_failed'] += 1
        return None, None
    work['v40_cert_size'] += len(cert)
    work['step_v40_xor'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v38 = {(r['group'], r['name']): r for r in json.loads((V38.OUT / 'run.json').read_text())['rows']}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, panel, name, raw, truth, union, ucpu in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            ref = v38[(grp, name)]
            row = dict(group=grp, panel=panel, name=name, truth=truth, xor=t['answer'] is not None,
                       cpu=round(t['cpu_seconds'], 3), equations=t['work']['v40_equations'],
                       cert=t['work']['v40_cert_size'], cdcl=ref['cdcl'], union=ref['union'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            if row['xor'] or row['equations']:
                print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        s['inputs'] += 1
        s['with_equations'] += r['equations'] > 0
        s['xor_decided'] += r['xor']
        s['xor_decided_cdcl_missed'] += r['xor'] and not r['cdcl']
        s['cdcl_or_xor'] += r['cdcl'] or r['xor']
        s['union_only_after_xor'] += r['union'] and not (r['cdcl'] or r['xor'])
        s['neither_after_xor'] += not (r['union'] or r['cdcl'] or r['xor'])
    s['max_cpu_xor'] = max((r['cpu'] for r in rows if r['xor']), default=None)
    by_panel = Counter((r['group'], r['panel']) for r in rows if r['xor'])
    out = dict(summary=dict(s), xor_by_panel={f'{g}/{p}': n for (g, p), n in by_panel.items()},
               remaining=[{k: r[k] for k in ('group', 'panel', 'name', 'truth')} for r in rows
                          if not (r['cdcl'] or r['xor'])])
    (OUT / 'run.json').write_text(json.dumps(dict(out, rows=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
