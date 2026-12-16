"""AC4 evaluation: the frozen mixed-chain rule (experiments/claude_ac4_mixed_chain.py, commit 3ecf7758, sha256 9e5cb129ab0b6d96...)
on interface permutations drawn after the freeze.

Sources (R as X150: UNSAT = S_t plus up to three seeded extra values, SAT = that minus one reachable value):
  development sizes   s = 2, 3 at t = 4 (used while writing the rule)
  untouched sizes     s = 2 / 3 / 4 at t = 8 / 16 / 32, s = 5 at t = 8 / 16
  patterns            alternating 'TATA..', 'ATAT..', blocks 'TT..AA..', all-table, all-adder, and two random patterns
                      (seed 'ac4:pat:<s>:<t>:<i>')
  presentations       canonical numbering, and a signed permutation + clause shuffle (AB3.signed_perm, seed
                      'ac4:perm:<s>:<t>:<pattern>:<tag>') -- the interface permutation
Controls on every untouched (s, t) with the alternating pattern, both presentations:
  rotated     layer t/2 + 1 reads x_(t/2)'s bits rotated by one (each layer still a correct increment of a rotated input)
  missing     one clause of layer t/2 + 1 removed (seed 'ac4:drop:<s>:<t>:<tag>')
Every accepted decision is checked on the presentation's own clauses (model evaluation / check_rup); for the controls the
truth is also computed by V89's CDCL where s * t <= 64. Reported: decisions, declines with reasons, checks, the
reachable sets against the invariant {j .. 2j} mod 2^s, and the recovered signed interface map (per layer, the input
variables of x_j and c_j, compared with the permutation's image of the canonical ones as sets).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac4_mixed_eval
Written by Opus (Claude Opus 5.5) for todo.md task AC4.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_ab3_signed_recovery as AB3
import experiments.claude_ac4_mixed_chain as M

OUT = Path('experiments/results/ac4-mixed-chain')


def end_sets(s, t):
    St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
    rng = random.Random(f'x150:{s}:{t}')
    extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
    Ru = sorted(set(St) | set(extra))
    Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
    return St, Ru, Rs


def perm_map(cnf, seed):
    """AB3.signed_perm's renaming (same RNG sequence), to compare the recovered interface with the planted one."""
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    return {v: perm[v - 1] for v in range(1, n + 1)}


def one(s, t, pattern, tag, R, pres, control=None):
    j0 = t // 2
    kw = {}
    if control == 'rotated':
        kw['rotate_at'] = j0
    elif control == 'missing':
        kw['drop'] = (j0 + 1, f'ac4:drop:{s}:{t}:{tag}')
    cnf, x, c = M.mixed(s, t, pattern, R, **kw)
    seed = f'ac4:perm:{s}:{t}:{pattern}:{tag}:{control}'
    src = cnf if pres == 'canonical' else AB3.signed_perm(cnf, seed)
    t0 = time.process_time()
    rec, why = M.recognize_mixed(src)
    t_rec = time.process_time() - t0
    row = dict(s=s, t=t, pattern=pattern, tag=tag, pres=pres, control=control, clauses=len(src), recognize_cpu=round(t_rec, 4))
    if rec is None:
        row.update(result='declined', why=why)
        return row
    t0 = time.process_time()
    verdict, ev = M.decide(rec)
    t_dec = time.process_time() - t0
    t0 = time.process_time()
    ok = M.check(src, verdict, ev)
    t_chk = time.process_time() - t0
    row.update(result=verdict, checked=ok, decide_cpu=round(t_dec, 4), check_cpu=round(t_chk, 4),
               lines=len(ev) if verdict == 'UNSAT' else None,
               invariant=all((sorted(L['S']) == sorted({j % 2 ** s for j in range(i, 2 * i + 1)})) if pres == 'canonical'
                             else len(L['S']) == len({j % 2 ** s for j in range(i, 2 * i + 1)})
                             for i, L in enumerate(rec['layers'])) if control is None else None)
    pm = perm_map(cnf, seed) if pres != 'canonical' else {v: v for v in range(1, max(abs(l) for cl in cnf for l in cl) + 1)}
    row['interface_map_ok'] = all(set(L['nB']) == {pm[x(i + 1, b)] for b in range(s)} and L['c'] == pm[c(i + 1)]
                                  for i, L in enumerate(rec['layers'])) and rec['t'] == t
    if control is not None and s * t <= 64:
        import experiments.claude_v89_fast_cdcl as V89
        st, _ = V89.cdcl([list(cl) for cl in src], Counter())
        row['cdcl'] = st
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    dev = [(2, 4), (3, 4)]
    untouched = [(2, 8), (2, 16), (2, 32), (3, 8), (3, 16), (3, 32), (4, 8), (4, 16), (4, 32), (5, 8), (5, 16)]
    for s, t in dev + untouched:
        pats = ['TA' * (t // 2), 'AT' * (t // 2), 'T' * (t // 2) + 'A' * (t // 2), 'T' * t, 'A' * t]
        for i in range(2):
            rng = random.Random(f'ac4:pat:{s}:{t}:{i}')
            pats.append(''.join(rng.choice('TA') for _ in range(t)))
        St, Ru, Rs = end_sets(s, t)
        for pat in pats:
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                for pres in ('canonical', 'signed'):
                    r = one(s, t, pat, tag, R, pres)
                    r['set'] = 'dev' if (s, t) in dev else 'untouched'
                    rows.append(r)
                    print(json.dumps(r), flush=True)
        if (s, t) in untouched:
            for control in ('rotated', 'missing'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    for pres in ('canonical', 'signed'):
                        r = one(s, t, 'TA' * (t // 2), tag, R, pres, control)
                        r['set'] = 'control'
                        rows.append(r)
                        print(json.dumps(r), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    K = lambda c: {'/'.join(map(str, k)): v for k, v in c.items()}
    pos = [r for r in rows if r['control'] is None]
    s = dict(
        positives={k: dict(n=sum(1 for r in pos if r['set'] == k),
                           outcomes=K(Counter((r['tag'], r['result']) for r in pos if r['set'] == k)),
                           checked=sum(bool(r.get('checked')) for r in pos if r['set'] == k),
                           invariant_ok=sum(bool(r.get('invariant')) for r in pos if r['set'] == k),
                           interface_map_ok=sum(bool(r.get('interface_map_ok')) for r in pos if r['set'] == k),
                           wrong_verdict=sum(1 for r in pos if r['set'] == k and r['result'] in ('SAT', 'UNSAT') and r['result'].lower() != r['tag']))
                   for k in ('dev', 'untouched')},
        declines=K(Counter((r['s'], r['pattern'][-1], r['why']) for r in pos if r['result'] == 'declined')),
        controls={ctl: dict(outcomes=K(Counter((r['tag'], r['result'], r.get('checked'), r.get('why', '')[:24]) for r in rows if r['control'] == ctl)),
                            cdcl_agree=sum(1 for r in rows if r['control'] == ctl and 'cdcl' in r and r['result'] in ('SAT', 'UNSAT') and r['result'] == r['cdcl']),
                            cdcl_checked=sum(1 for r in rows if r['control'] == ctl and 'cdcl' in r and r['result'] in ('SAT', 'UNSAT')))
                  for ctl in ('rotated', 'missing')},
        unchecked_accepts=[(r['s'], r['t'], r['pattern'], r['tag'], r['pres'], r['control']) for r in rows if r['result'] in ('SAT', 'UNSAT') and not r.get('checked')],
        max_cpu=dict(recognize=max(r['recognize_cpu'] for r in rows), decide=max(r.get('decide_cpu', 0) for r in rows), check=max(r.get('check_cpu', 0) for r in rows)),
        max_lines=max(r.get('lines') or 0 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1, default=str))
    print(json.dumps(s, indent=1, default=str))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['summarize']:
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        main()
