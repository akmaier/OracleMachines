"""W8b: refreeze of the blind modular route.

W8's frozen route missed 22 / 48 of V109's encoded mod-q UNSAT inputs (V109's
encoded-group recovery was not a step) and 7 of V104's Count_q inputs (1 s
for four fixed moduli). Changes, nothing else:
  4'. eo_modq_blind  groups = V101's plain exactly-one groups (any length), V100's RUP pre-pass groups (exactly-one up to
                     unit-propagation-derived exclusions; covers plain and
                     encoded at-most-one) plus unit clauses; candidate moduli
                     = the number of groups a variable occurs in, most common
                     first (Count_q: every block variable lies in q element
                     groups), values 2..11, at most 4; prime q by elimination
                     (V109.find), composite q by V104's all-ones combination;
                     certificate `eo_modq` with "rup_exclusions": true,
                     checked in-run by V109.check / V101.check. One 4 s
                     slice (complete_q5_11 needs 3.4 s in the pre-freeze
                     pilot on W8's known inputs), shared among candidates.
Steps: ordering -> eo_xor -> ek_xor (1 s) -> eo_modq_blind (4 s) ->
linear_modq (W4 blind, 2 s) -> eo_xor_rup (1 s), one 10 CPU s trial().
Inputs: W8's 830 frozen inputs, plus fresh held-out encoded mod-q
(V109's generator, seed 20261209: q = 3, 5, 7; Sinz / ladder / commander;
noise 0 / 1; UNSAT and SAT siblings; renamed copies) and fresh Count_4
(V104's generator, seed 20261210). Comparator: W8's frozen route (its
run.json; re-run on the fresh inputs).

Run from the repository root:
  python3 -m experiments.claude_w8b_blind_modular --freeze   (once; commit)
  python3 -m experiments.claude_w8b_blind_modular
Written by Opus (Claude Opus 5.5) for todo.md task W8b.
"""
from collections import Counter
import json
from pathlib import Path
import random
import signal
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w8_blind_modular as W8
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w8b-blind-modular')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = W8.ROUTE_FILES + ['experiments/claude_w8b_blind_modular.py', 'experiments/claude_v109_modq_heldout.py',
                                'experiments/claude_v100_emit_parity.py']


def modq_candidates(gs):
    occ = Counter(abs(l) for g in gs for l in g)
    counts = Counter(occ.values())
    return [q for q, _ in counts.most_common() if 2 <= q <= 11][:4]


def modq_blind(raw, work):
    import experiments.claude_v100_emit_parity as V100
    import experiments.claude_v101_count3 as V101
    import experiments.claude_v104_countq as V104
    import experiments.claude_v109_modq_heldout as V109
    cnf = [tuple(c) for c in raw]
    gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + V100.prepass_groups(cnf) +
                            [c for c in cnf if len(c) == 1]))       # plain groups have no length cap (complete Count_q)
    qs = modq_candidates([g for g in gs if len(g) >= 2])
    work['w8b_candidates'] += len(qs)
    for i, q in enumerate(qs):
        left = signal.getitimer(signal.ITIMER_PROF)[0] or 2.0

        def attempt():
            if V104.is_prime(q):
                saved = V101.Q
                V101.Q = q
                try:
                    combo = V101.solve([V101.group_equation(g) for g in gs])
                finally:
                    V101.Q = saved
                if combo is None:
                    return None
                cert = dict(q=q, rup_exclusions=True, groups=[[list(gs[j]), c] for j, c in sorted(combo.items())])
                return cert if V109.check(cnf, cert) else None
            cert = V104.find_q(cnf, q)
            return cert if cert is not None and V101.check(cnf, cert) else None
        cert = V93.run_slice(attempt, left / (len(qs) - i))
        if cert is not None:
            work[f'w8b_q{q}'] += 1
            return False, None
    return None, None


def steps():
    s = W8.steps()
    out = []
    for name, r, b in s:
        if name == 'eo_modq':
            out.append(('eo_modq_blind', modq_blind, 4.0))
        else:
            out.append((name, r, b))
    return out


def route(raw, work):
    import experiments.claude_v105_tseitin_mod3 as V105
    import experiments.claude_v118_fast_local as V118
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    try:
        for name, r, budget in steps():
            if budget is None:
                a, m = r(raw, work)
            else:
                res = V93.run_slice(lambda: r(raw, work), budget)
                a, m = res if res is not None else (None, None)
            if a is not None:
                work[f'step_w8_{name}'] += 1
                return a, m
        return None, None
    finally:
        V105.allowed_tuples = saved


def fresh():
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_v104_countq as V104
    import experiments.claude_v109_modq_heldout as V109
    rng = random.Random(20261209)
    out = []
    for q, n in ((3, 41), (5, 61), (7, 71)):
        for amo in ('sinz', 'ladder', 'commander'):
            for noise in (0, 1):
                out.append(('fresh', f'q{q}_{amo}_noise{noise}', f'q{q}_{amo}_noise{noise}_{n}',
                            V109.instance(rng, n, q, amo, noise, False), False))
                m = n - n % q
                out.append(('fresh', f'q{q}_{amo}_noise{noise}_sat', f'q{q}_{amo}_noise{noise}_sat_{m}',
                            V109.instance(rng, m, q, amo, noise, True), True))
    rng = random.Random(20261210)
    for n in (62, 122):
        out.append(('fresh', 'count4', f'count4_{n}', V104.random_family(rng, n, 4, False), False))
        out.append(('fresh', 'count4_sat', f'count4_sat_{n - n % 4}', V104.random_family(rng, n - n % 4, 4, True), True))
    base = list(out)
    for g, p, n, raw, t in base:
        out.append((g, p + '_renamed', n + '_r', V88.rename([tuple(c) for c in raw], f'w8b:{n}'), t))
    return out


def items():
    return W8.items() + fresh()


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        steps=[n for n, _, _ in steps()], route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, panel=p, name=n, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for g, p, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(g, n) for g, _, n, _, _ in xs] == [(r['group'], r['name']) for r in man['inputs']]
    w8 = {(r['group'], r['name']): r for r in json.loads((W8.OUT / 'run.json').read_text())['rows']}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (g, p, n, raw, truth), m in zip(xs, man['inputs']):
            cnf = [tuple(c) for c in raw]
            row = dict(group=g, panel=p, name=n, truth=truth, sha256=m['sha256'])
            arms = [('w8b', route)] + ([('w8', W8.route)] if g == 'fresh' else [])
            for tag, r in arms:
                t = V89.safe_trial(cnf, truth if truth is not None else False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((k[8:] for k in t['work'] if k.startswith('step_w8_')), None)
            if g != 'fresh':
                row['w8'] = w8[(g, n)]['decided']
                row['w8_cpu'] = w8[(g, n)]['cpu']
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in dict.fromkeys(r['group'] for r in rows):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), unsat=sum(r['truth'] is False for r in x), w8=sum(r['w8'] for r in x),
                    w8b=sum(r['w8b'] for r in x), gained=sum(r['w8b'] and not r['w8'] for r in x),
                    lost=sum(r['w8'] and not r['w8b'] for r in x),
                    sat_certified=sum((r['w8b'] or r['w8']) and r['truth'] is True for r in x),
                    cpu=dict(w8=round(sum(r['w8_cpu'] for r in x), 1), w8b=round(sum(r['w8b_cpu'] for r in x), 1)),
                    steps=dict(Counter(r['w8b_step'] for r in x if r['w8b'])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
