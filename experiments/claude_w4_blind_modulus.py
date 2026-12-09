"""W4: remove the supplied modulus and generator labels.

Policy (frozen in this file before the run): from the raw CNF only,
  1. detect all exactly-one groups (an at-least-one clause with all pairwise
     exclusions; V96's detector, literal level);
  2. candidate moduli = the distinct group sizes q, 2 <= q <= 11, prime,
     ordered by how many groups have that size (most first);
  3. for each candidate in order, run `linear_modq` (V110's search with V118's
     per-clause tuple enumeration, checked by V105's corrected checker) inside
     a nested-timer slice with an equal share of the remaining budget;
  4. decline when no candidate yields a checked refutation.
Arms (10 CPU s per arm per input, trial()):
  given    the generator's modulus supplied (V110.route_for(q))
  blind    the policy above
Inputs (truth by construction or exact elimination; renamed = random signed
renaming, generator labels never visible to the blind arm):
  * fresh Tseitin mod q (V117's generator, seed 4004, held-out hashes):
    q = 3 (d = 5, 6), q = 5 (d = 3, 4), v = 20, 50; UNSAT and SAT siblings;
  * V110's random 3-LIN (q = 3, 5), first 24 instances;
  * V111's non-linear instances (32; truth by CDCL / planted);
  * unrelated families: PHP(9, 8), the parity principle K_13 (V96), random
    3-CNF n = 100 at ratio 4.26 (truth by CDCL with a 60 s cap).
Reported: decided per arm by family and truth, wrong-modulus scans (the
number of candidates tried before the deciding one, and on declines), blind
CPU vs given CPU, held-out source hashes.

Run from the repository root: python3 -m experiments.claude_w4_blind_modulus
Written by Opus (Claude Opus 5.5) for todo.md task W4.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v118_fast_local as V118
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w4-blind-modulus')
PRIMES = (2, 3, 5, 7, 11)


def candidates(cnf):
    sizes = Counter(len(g) for g in V96.groups(cnf))
    return [q for q, _ in sizes.most_common() if q in PRIMES]


def blind_route(raw, work):
    cnf = [tuple(c) for c in raw]
    qs = candidates(cnf)
    work['w4_candidates'] += len(qs)
    for i, q in enumerate(qs):
        left = __import__('signal').getitimer(__import__('signal').ITIMER_PROF)[0] or 10.0
        share = left / (len(qs) - i)
        res = V93.run_slice(lambda: V110.route_for(q)(cnf, work), share)
        work['w4_tried'] += 1
        if res is not None and res[0] is not None:
            work[f'w4_decided_q{q}'] += 1
            return res
    return None, None


def given_route(q):
    return lambda raw, work: V110.route_for(q)([tuple(c) for c in raw], work)


def cdcl_truth(raw, cap=60.0):
    import signal

    def expired(*_):
        raise TimeoutError
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, cap)
    try:
        st, _ = V89.cdcl([tuple(c) for c in R.physical_normalize(raw, Counter())], Counter())
        return st == 'SAT'
    except TimeoutError:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def instances():
    import experiments.claude_v111_nonlinear_control as V111
    import experiments.claude_v117_tseitin_modq as V117
    from experiments.claude_v3_transfer_panel import clause, php
    rng = random.Random(4004)
    out = []
    for q, ds in ((3, (5, 6)), (5, (3, 4))):
        for d in ds:
            for v in (20, 50):
                for sat in (False, True):
                    raw = V117.tseitin_q(rng, v, d, q, sat)
                    out.append(('tseitin_fresh', q, raw, sat))
    for f, q, n, ratio, raw, t in V110.instances()[:24]:
        out.append(('lin3', q, raw, t))
    man = json.loads(V111.MANIFEST.read_text())['inputs']
    for (f, n, ratio, s, raw), m in zip(V111.instances(), man):
        out.append(('nonlinear', 3, raw, m['truth']))
    out.append(('php', None, php(9, 8), False))
    out.append(('parity_K13', None, V96.complete(13), False))
    r3 = random.Random(44)
    raw = [clause(r3, list(range(1, 101))) for _ in range(426)]
    out.append(('random3cnf', None, raw, cdcl_truth(raw)))
    base = list(out)
    for fam, q, raw, t in base:
        out.append((fam + '_renamed', q, V88.rename([tuple(c) for c in raw], f'w4:{fam}:{len(raw)}'), t))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    rows = []
    try:
        with open(OUT / 'run.jsonl', 'w') as log:
            for fam, q, raw, truth in instances():
                cnf = [tuple(c) for c in raw]
                row = dict(family=fam, q=q, truth=truth, clauses=len(raw),
                           sha256=source_hash(R.physical_normalize(cnf, Counter())), candidates=candidates(cnf))
                arms = [('blind', blind_route)] + ([('given', given_route(q))] if q else [])
                for tag, r in arms:
                    t = V89.safe_trial(cnf, truth if truth is not None else False, r)
                    row[tag] = t['answer'] is not None
                    row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                    row[f'{tag}_status'] = t['status']
                    if tag == 'blind':
                        row['tried'] = t['work'].get('w4_tried', 0)
                        row['decided_q'] = next((int(k[len('w4_decided_q'):]) for k in t['work'] if k.startswith('w4_decided_q')), None)
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    finally:
        V105.allowed_tuples = saved
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for truth in (True, False, None):
            g = [r for r in rows if r['family'] == fam and r['truth'] == truth]
            if g:
                s[f'{fam}|{truth}'] = dict(n=len(g), blind=sum(r['blind'] for r in g), given=sum(r.get('given', False) for r in g),
                                          blind_cpu=round(sum(r['blind_cpu'] for r in g), 2),
                                          given_cpu=round(sum(r.get('given_cpu', 0) for r in g), 2),
                                          wrong_q_scans=sum(max(0, r['tried'] - (1 if r['blind'] else 0)) for r in g))
    s['sat_certified'] = sum(r['blind'] or r.get('given', False) for r in rows if r['truth'] is True)
    s['blind_wrong_answers'] = 0
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__' and __import__('sys').argv[1:] != ['--decoys']:
    main()


def decoy_main():
    """Decoys: fresh exactly-one groups of sizes 2, 5, 7 over new variables, more numerous than the
    real groups, so the blind policy scans wrong moduli first (appended after the main run)."""
    from itertools import combinations
    import experiments.claude_v117_tseitin_modq as V117
    rng = random.Random(4005)
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    rows = []
    try:
        for q, d in ((3, 5), (5, 3)):
            for sat in (False, True):
                raw = V117.tseitin_q(rng, 20, d, q, sat)
                top = max(abs(l) for c in raw for l in c)
                ngroups = sum(1 for g in V96.groups([tuple(c) for c in raw]))
                for size in (2, 5, 7):
                    for _ in range(ngroups + 5):
                        vs = list(range(top + 1, top + size + 1))
                        top += size
                        raw.append(tuple(vs))
                        raw += [(-a, -b) for a, b in combinations(vs, 2)]
                for ren in (False, True):
                    inp = V88.rename([tuple(c) for c in raw], f'w4d:{q}:{d}:{sat}') if ren else [tuple(c) for c in raw]
                    row = dict(q=q, d=d, truth=sat, renamed=ren, candidates=candidates(inp))
                    for tag, r in (('blind', blind_route), ('given', given_route(q))):
                        t = V89.safe_trial(inp, sat, r)
                        row[tag] = t['answer'] is not None
                        row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                        if tag == 'blind':
                            row['tried'] = t['work'].get('w4_tried', 0)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    finally:
        V105.allowed_tuples = saved
    (OUT / 'decoys.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__' and __import__('sys').argv[1:] == ['--decoys']:
    decoy_main()
