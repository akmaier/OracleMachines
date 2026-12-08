"""V30: twentieth union freeze -- proof-carrying dispatch.

Dispatch: V24's route without V11's invariant separator choice (V24's only
held-out effect of V11 was a loss). Every UNSAT verdict must be accompanied,
inside the SAME 10 CPU-second trial() budget, by an original-clause RUP proof
accepted by V18's watched-literal checker; otherwise it is downgraded to a
decline:
  * orientation-step verdicts: the orientation proof (V25 pruned tree);
  * f7_states verdicts: V28's weak-lane proof (lemmas + lane-variable DPLL);
  * recursion verdicts: rprove(), V16's recursion emitting RUP lines;
  * every other UNSAT verdict: a DPLL RUP proof of the whole source
    (dpll_prove: negated decision paths, leaves by V18's UP engine).
SAT verdicts carry a model checked on the original clauses by trial().
Inputs: V24's 1,773 (hashes asserted against V24's manifest).
Comparator: V24's rows and F114 / V13 / V16 rows (prev, as V24).

Run from the repository root:
  python3 -m experiments.claude_v30_union --freeze   (once; commit)
  python3 -m experiments.claude_v30_union
Written by Opus (Claude Opus 5.5) for todo.md task V30.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

import experiments.claude_f114_union as F114
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_u1_union as U
import experiments.claude_v16_recursive_separators as V16
import experiments.claude_v18_fast_rup as V18
import experiments.claude_v19_union as V19
import experiments.claude_v24_union as V24
import experiments.claude_v25_pruned_orientation as V25
import experiments.claude_v28_weak_lane_proofs as V28
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v30-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_v30_union.py', 'experiments/claude_v16_recursive_separators.py',
               'experiments/claude_v18_fast_rup.py', 'experiments/claude_v25_pruned_orientation.py',
               'experiments/claude_v28_weak_lane_proofs.py', 'experiments/claude_v15_pr_export.py']


def dpll_prove(cls, limit=2_000_000):
    """RUP proof (negated decision paths, post-order, ending with ()) by DPLL on V18's engine; None if SAT."""
    e = V18.Engine(cls)
    occ = Counter(abs(l) for c in cls for l in c)
    order = [v for v, _ in occ.most_common()]
    lines, nodes = [], [0]

    def rec(path):
        nodes[0] += 1
        if nodes[0] > limit:
            raise RuntimeError('node limit')
        if e.assumptions_conflict(path):
            lines.append(tuple(-l for l in path))
            return True
        used = {abs(l) for l in path}
        v = next((v for v in order if v not in used), None)
        if v is None:
            return False
        for l in (v, -v):
            if not rec(path + [l]):
                return False
        lines.append(tuple(-l for l in path))
        return True
    try:
        return lines if rec([]) else None
    except RuntimeError:
        return None


def rprove(clauses, memo, meter):
    """Core RUP lines refuting `clauses` (relative to them), last line (); None if SAT / no cut.

    Mirrors V16's rsolve: UP (derived units need no widening), components (a
    refuted component's lines are RUP over the whole), small parts by F45's
    prover, cuts by V16's balanced_cut: each boundary value's sub-proof is
    widened by the negated value, then binary merges over the cut variables.
    """
    from itertools import product
    import networkx as nx
    from experiments.claude_b1_separators import primal
    key = frozenset(frozenset(c) for c in clauses)
    if key in memo:
        return memo[key]
    meter['calls'] += 1
    r = V16.propagate(clauses, {})
    if r is None:
        memo[key] = [()]
        return [()]
    cls, _ = r
    if not cls:
        memo[key] = None
        return None
    g = primal(cls)
    comps = list(nx.connected_components(g))
    if len(comps) > 1:
        for comp in comps:
            sub = [c for c in cls if abs(c[0]) in comp]
            pf = rprove(sub, memo, meter)
            if pf is not None:
                memo[key] = pf
                return pf
        memo[key] = None
        return None
    sep = V16.balanced_cut(g) if g.number_of_nodes() > V16.SMALL else None
    if sep is None:
        memo[key] = dpll_prove(cls)
        return memo[key]
    lines = []
    for bits in product((False, True), repeat=len(sep)):
        lits = [v if b else -v for v, b in zip(sep, bits)]
        sub = rprove(cls + [(l,) for l in lits], memo, meter)
        if sub is None:
            memo[key] = None
            return None
        neg = [-l for l in lits]
        lines.extend(tuple(sorted(set(c) | set(neg), key=abs)) for c in sub)
    for j in range(len(sep) - 1, -1, -1):
        for bits in product((False, True), repeat=j):
            neg = [-(v if b else -v) for v, b in zip(sep[:j], bits)]
            lines.append(tuple(sorted(set(neg), key=abs)))
    memo[key] = lines
    return lines


def decide(raw, work):
    """V24's dispatch without V11; returns (answer, model, proof or None)."""
    cnf = R.physical_normalize(raw, Counter())
    src = [tuple(c) for c in cnf]
    plus = minus = covs = None
    try:
        plus, minus, covs = V25.lists(cnf)
    except Exception:
        plus = None
    if plus and any(plus):
        proof, _ = V25.pruned_proof(cnf, plus, minus, covs)
        if proof is not None:
            work['step_v30_orientation'] += 1
            return False, None, proof
    else:
        saved = V16.MAX_CUT
        V16.MAX_CUT = 2
        try:
            a, m = V16.recursive_route(raw, work)
        finally:
            V16.MAX_CUT = saved
        if a is not None:
            if a is False:
                work.pop('step_v16_recursive', None)
                work['step_v30_recursive'] += 1
                return False, None, None
            return a, m, None
        work.pop('step_v16_recursive', None)
    a, m = F114.route(raw, work)
    return a, m, None


def route(raw, work):
    a, m, proof = decide(raw, work)
    if a is not False:
        return a, m
    cnf = R.physical_normalize(raw, Counter())
    src = [tuple(c) for c in cnf]
    t0 = time.process_time()
    kind = 'orientation' if proof is not None else None
    if proof is None and work.get('step_v30_recursive'):
        saved = V16.MAX_CUT
        V16.MAX_CUT = 2
        try:
            meter = Counter()
            proof = rprove(src, {}, meter)
        finally:
            V16.MAX_CUT = saved
        kind = 'recursive' if proof is not None else None
    if proof is None and work.get('step_f7_states'):
        _, ports, weak = V28.weak_lane(raw)
        if weak is not None:
            proof, _ = V28.lane_proof(src, weak)
            kind = 'weak_lane' if proof is not None else None
    if proof is None:
        proof = dpll_prove(src)
        kind = 'dpll' if proof is not None else None
    ok = proof is not None and V18.check(src, [tuple(c) for c in proof])[0]
    work['v30_proof_cpu'] += time.process_time() - t0
    if not ok:
        work['v30_downgraded'] += 1
        for k in [k for k in work if k.startswith('step_')]:
            work.pop(k)
        return None, None
    work[f'v30_proof_{kind}'] += 1
    work['v30_lines'] += len(proof)
    return False, None


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = V19.inputs()
    v24 = json.loads(V24.MANIFEST.read_text())['inputs']
    assert [(x['name'], x['sha256']) for x in xs] == [(r['name'], r['sha256']) for r in v24]
    files = dict(json.loads(F114.MANIFEST.read_text())['route_files'])
    files.update({p: U.file_hash(p) for p in ROUTE_FILES})
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
        dispatch='V24 without V11; every UNSAT verdict needs a V18-checked RUP proof in the same budget',
        route_files=files,
        inputs=[dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in xs]),
        indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = V19.inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    v24 = {r['name']: r for r in map(json.loads, (V24.OUT / 'run.jsonl').read_text().splitlines())}
    load_start = os.getloadavg()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            p = v24[x['name']]
            t = trial([tuple(c) for c in x['raw']], p['truth'], route, cutoff=True)
            row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], new=t['answer'] is not None,
                       status=t['status'], step=step_of(t), cpu=round(t['cpu_seconds'], 3),
                       proof_cpu=round(t['work']['v30_proof_cpu'], 3), lines=t['work']['v30_lines'],
                       proof={k[10:]: v for k, v in t['work'].items() if k.startswith('v30_proof_') and k != 'v30_proof_cpu'},
                       downgraded=t['work']['v30_downgraded'], v24=p['new'], prev=p['prev'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        grp = 'v13' if r['panel'].startswith('v13_') else ('chains' if r['panel'].startswith('chain') else 'f114')
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{grp}|{v}|decided'] += r['new']
        s[f'{grp}|gained_vs_prev'] += r['new'] and not r['prev']
        s[f'{grp}|lost_vs_prev'] += r['prev'] and not r['new']
        s[f'{grp}|lost_vs_v24'] += r['v24'] and not r['new']
        s[f'{grp}|gained_vs_v24'] += r['new'] and not r['v24']
        s['downgraded'] += r['downgraded']
        s['unsat_with_proof'] += r['new'] and not r['truth']
        for k, v in r['proof'].items():
            s[f'proof|{k}'] += v
        s['budget'] += r['status'] == 'budget'
    s['max_cpu_decided'] = max(r['cpu'] for r in rows if r['new'])
    out = dict(summary=dict(sorted(s.items())), load_average=dict(start=load_start, end=os.getloadavg()))
    (OUT / 'run.json').write_text(json.dumps(dict(out, changed=[r for r in rows if r['new'] != r['v24']]), indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
