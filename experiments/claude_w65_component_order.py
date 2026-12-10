"""W65: component order inside cap4s.

W59: with decoys, the 4 s blind-step slice is spent eliminating smaller
decoy components before the real one; W60: cap4s cannot reach a refuting
component ranked > 4. Variants of W54's step:
  nodiv   cap 4; components whose top candidate modulus q does NOT divide
          their element count (number of the component's groups that are
          all-positive original clauses, i.e. at-least-one clauses; V101's
          plain groups miss Sinz-encoded elements) first, then by size. A satisfiable exact cover by
          q-blocks needs q | n, so a component with q | n is the less
          likely refutation (an ordering heuristic only; every certificate
          is checked as before).
  share   no cap; components smallest first, each attempt limited to an
          equal share of the time left (left / components left), then the
          rest of the slice for whatever remains.
Inside W8b's route (4 s blind step slice), 10 CPU s, trial(). Inputs:
W59's 240 (frozen manifest) and W60's 40. Comparators: their recorded
cap4s and component (uncapped W53) arms.

Run from the repository root: python3 -m experiments.claude_w65_component_order
Written by Opus (Claude Opus 5.5) for todo.md task W65.
"""
from collections import Counter
import json
from pathlib import Path
import signal

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w53_component_elimination as W53
import experiments.claude_w59_cap4s_heldout as W59
import experiments.claude_w60_cap4s_control as W60
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w65-component-order')
VARIANTS = ('nodiv', 'share')


def attempt_for(cnf, comp, q):
    def attempt():
        if V104.is_prime(q):
            saved = V101.Q
            V101.Q = q
            try:
                combo = V101.solve([V101.group_equation(g) for g in comp])
            finally:
                V101.Q = saved
            if combo is None:
                return None
            cert = dict(q=q, rup_exclusions=True, groups=[[list(comp[j]), c] for j, c in sorted(combo.items())])
            return cert if V109.check(cnf, cert) else None
        cert = V104.find_q(cnf, q)
        return cert if cert is not None and V101.check(cnf, cert) else None
    return attempt


def make_step(variant):
    def step(raw, work):
        cnf = [tuple(c) for c in raw]
        gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                                [c for c in cnf if len(c) == 1]))
        alo = {frozenset(c) for c in cnf if len(c) >= 2 and all(l > 0 for l in c)}
        comps = []
        for comp in W53.components(gs):
            qs = W8b.modq_candidates([g for g in comp if len(g) >= 2])
            if qs:
                comps.append((comp, qs))
        if variant == 'nodiv':
            comps.sort(key=lambda cq: (sum(frozenset(g) in alo for g in cq[0]) % cq[1][0] == 0, len(cq[0])))
            comps = comps[:4]
        for i, (comp, qs) in enumerate(comps):
            for q in qs:
                left = signal.getitimer(signal.ITIMER_PROF)[0] or 4.0
                budget = left / (len(comps) - i) if variant == 'share' and i < len(comps) - 1 else left
                if V93.run_slice(attempt_for(cnf, comp, q), budget) is not None:
                    work[f'w65_rank{i + 1}'] += 1
                    return False, None
        return None, None
    return step


def route_for(variant):
    step = make_step(variant)

    def route(raw, work):
        saved = W8b.modq_blind
        W8b.modq_blind = step
        try:
            return W8b.route(raw, work)
        except V93.Slice:
            return None, None
        finally:
            W8b.modq_blind = saved
    return route


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(W59.MANIFEST.read_text())['inputs']
    prev59 = [json.loads(l) for l in open(W59.OUT / 'run.jsonl')]
    prev60 = [json.loads(l) for l in open(W60.OUT / 'run.jsonl')]
    xs = []
    for it, p, mi in zip(W59.items(), prev59, man):
        f, q, m, sat, k, sz, pres, raw = it
        cnf = [tuple(c) for c in raw]
        assert source_hash(R.physical_normalize(cnf, Counter())) == mi['sha256']
        xs.append(('w59', cnf, sat, p, dict(family=f, q=q, n=m, truth=sat, kind=k, presentation=pres,
                                            real_rank=p['real_rank'])))
    for it, p in zip(W60.items(), prev60):
        name, q, s, large, rank, ncand, pres, raw = it
        assert (name, pres, rank) == (p['name'], p['presentation'], p['real_rank'])
        xs.append(('w60', [tuple(c) for c in raw], False, p, dict(name=name, q=q, truth=False, kind='decoys',
                                                                     presentation=pres, real_rank=rank)))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, cnf, sat, p, meta in xs:
            row = dict(source=src, **meta, cap4s=p['cap4s'], cap4s_cpu=p['cap4s_cpu'], cap4s_step=p['cap4s_step'],
                       component=p['component'], component_cpu=p['component_cpu'], component_step=p['component_step'])
            for v in VARIANTS:
                t = V89.safe_trial(cnf, sat, route_for(v))
                row[v] = t['answer'] is not None
                row[f'{v}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{v}_step'] = next((x[8:] for x in t['work'] if x.startswith('step_w8_')), None)
                row[f'{v}_wrong'] = t['answer'] is not None and t['answer'] != sat
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    arms = ('component', 'cap4s') + VARIANTS
    s = {}
    for src in ('w59', 'w60'):
        for sat in (False, True):
            for k in ('plain', 'decoys'):
                g = [r for r in rows if r['source'] == src and r['truth'] == sat and r['kind'] == k]
                if g:
                    s[f'{src}|{"SAT" if sat else "UNSAT"}|{k}'] = dict(
                        n=len(g), **{a: dict(decided=sum(r[a] for r in g), modq=sum(r[f'{a}_step'] == 'eo_modq_blind' for r in g),
                                             cpu=round(sum(r[f'{a}_cpu'] for r in g), 1), over5=sum(r[f'{a}_cpu'] > 5 for r in g))
                                     for a in arms})
    s['wrong'] = sum(r[f'{v}_wrong'] for r in rows for v in VARIANTS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
