"""W39: candidate-moduli budget in the blind eo_modq step.

W35 / W39 diagnosis: on fresh encoded Count_q at n = 201 the true q is among
the occurrence-count candidates (usually first), and the elimination with
it succeeds (q7_sinz_101_0: 0.9 s, in-run check passes), but the step's
budget is split EQUALLY among up to 4 candidates, so the first candidate's
share expires (22 / 28 misses ran 2.2-4.1 s). Policies for the step's
4 s slice (closure pre-pass, W19 / W35):
  equal       W8b's: candidate i gets remaining / (candidates left)
  sequential  each candidate gets all of the remaining time
  first75     the first candidate gets 75 %, the rest share the remainder
Arms: W8b's frozen route with closure (W19) and the step's policy replaced.
Inputs: W35's 120 fresh inputs, W8b's frozen V104 / V109 / fresh sets and
its 300 V38 controls (cost). 10 CPU s per arm, trial().

Run from the repository root: python3 -m experiments.claude_w39_candidate_budget
Written by Opus (Claude Opus 5.5) for todo.md task W39.
"""
import json
from pathlib import Path
import signal

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16

OUT = Path('experiments/results/w39-candidate-budget')
POLICIES = ('equal', 'sequential', 'first75')


def make_step(policy):
    def step(raw, work):
        cnf = [tuple(c) for c in raw]
        gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                                [c for c in cnf if len(c) == 1]))
        qs = W8b.modq_candidates([g for g in gs if len(g) >= 2])
        for i, q in enumerate(qs):
            left = signal.getitimer(signal.ITIMER_PROF)[0] or 4.0
            if policy == 'equal':
                share = left / (len(qs) - i)
            elif policy == 'sequential':
                share = left
            else:
                share = left * 0.75 if i == 0 else left / (len(qs) - i)

            def attempt(q=q):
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
            cert = V93.run_slice(attempt, share)
            if cert is not None:
                work[f'w39_q{q}'] += 1
                return False, None
        return None, None
    return step


def route_for(policy):
    def route(raw, work):
        saved = W8b.modq_blind
        W8b.modq_blind = make_step(policy)
        try:
            return W8b.route(raw, work)
        except V93.Slice:                         # timer race: an inner slice expired inside an outer slice's
            work['w39_slice_race'] += 1           # cleanup (the 'sequential' policy makes them coincide)
            return None, None
        finally:
            W8b.modq_blind = saved
    return route


def main():
    import experiments.claude_w35_closure_heldout as W35
    OUT.mkdir(parents=True, exist_ok=True)
    xs = [('w35_fresh', n, raw, t) for g, f, n, raw, t in W35.items() if g == 'fresh']
    xs += [(g, n, raw, t) for g, p, n, raw, t in W8b.items() if g in ('v104', 'v109', 'fresh', 'control')]
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')] if (OUT / 'run.jsonl').exists() else []
    done = {(r['group'], r['name']) for r in rows}
    with open(OUT / 'run.jsonl', 'a') as log:
        for g, n, raw, t in xs:
            if (g, n) in done:
                continue
            cnf = [tuple(c) for c in raw]
            row = dict(group=g, name=n, truth=t)
            for pol in POLICIES:
                tr = V89.safe_trial(cnf, t if t is not None else False, route_for(pol))
                row[pol] = tr['answer'] is not None
                row[f'{pol}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in ('w35_fresh', 'v104', 'v109', 'fresh', 'control'):
        x = [r for r in rows if r['group'] == g]
        s[g] = dict(n=len(x), unsat=sum(r['truth'] is False for r in x),
                    **{p: dict(decided=sum(r[p] for r in x), cpu=round(sum(r[f'{p}_cpu'] for r in x), 1),
                               over5=sum(r[f'{p}_cpu'] > 5 for r in x)) for p in POLICIES},
                    sat_certified=sum(any(r[p] for p in POLICIES) and r['truth'] is True for r in x))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
