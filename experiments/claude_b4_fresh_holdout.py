"""B4: the frozen separator rule on a fresh non-selector holdout.

Frozen BEFORE generating inputs (asserted below by file hash):
  rule   = experiments/claude_b2_separator_decide.separator_route
           (articulation point or balanced two-variable separator found from
           the raw CNF, exact per-assignment component messages by complete
           DPLL, reuse only through a checked order-preserving bijection,
           lifted model or Z3-checked refutation table)
  limits = ten CPU seconds per arm per input (trial(..., cutoff=True)),
           separators of size <= 2.
Frozen hashes: claude_b2_separator_decide.py d9c96d32..., claude_b1_separators.py fe934340...

Fresh inputs (seeds never used before in this project; all saved with hashes):
  * positive family: control(seed, n, sep, repeat) for seeds 200-203,
    n in {48, 80}, sep in {1, 2}, repeat in {False, True}, each under a FRESH
    signed shuffle (presentation seed 5_000_000 + index);
  * interface perturbation: the same members plus three random 3-clauses whose
    variables span both sides (destroying every separator of size <= 2 that
    used the planted S), same shuffles;
  * ordinary random 3-CNF: n in {48, 80}, ratios 4.0 and 4.6, seeds 300-305
    (claude-b4 tag), canonical.
Independent truth: Z3. Arms: frozen rule, router portfolio
layer_route(completion=True), block-forest join bridge_portfolio.
Reported per class: recognition, correctness, new direct decisions, overlap,
timed-out arms, and the charged work (CPU) on misses.

Run from the repository root: python3 -m experiments.claude_b4_fresh_holdout
Written by Opus (Claude Opus 5.5) for todo.md task B4.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import time

import experiments.cnf_two_center_router as R
from experiments.claude_b2_separator_decide import control, separator_route
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

FROZEN = {'experiments/claude_b2_separator_decide.py': 'd9c96d32035a2a780dda052ca74d6d9d43fdf6df478431e430dc25bb7049eaf4',
          'experiments/claude_b1_separators.py': 'fe934340548ff113ed2eae6a452c1728316e2dd5ef6bce3a83462d9f03ddaa43'}


def frozen_route(raw, work):
    answer, reason, info = separator_route(raw, work)
    work['reason_' + reason] += 1
    return answer, (info or {}).get('model') if answer else None


def perturb(raw, n, sep, seed):
    rng = random.Random(f'claude-b4-perturb:{seed}:{n}:{sep}')
    side = (n - sep) // 2
    left = range(sep + 1, sep + side + 1)
    right = range(sep + side + 1, sep + 2 * side + 1)
    extra = []
    for _ in range(3):
        a, b = rng.choice(left), rng.choice(right)
        c = rng.choice(list(left) + list(right))
        while c in (a, b):
            c = rng.choice(list(left) + list(right))
        extra.append(tuple(v if rng.random() < 0.5 else -v for v in (a, b, c)))
    return raw + extra


def random_cnf(n, ratio, seed):
    rng = random.Random(f'claude-b4-random:{seed}:{n}:{ratio}')
    clauses = set()
    while len(clauses) < int(ratio * n):
        vs = rng.sample(range(1, n + 1), 3)
        clauses.add(tuple(sorted((v if rng.random() < 0.5 else -v for v in vs), key=abs)))
    return sorted(clauses)


def main():
    for path, h in FROZEN.items():
        assert sha256(Path(path).read_bytes()).hexdigest() == h, f'{path} changed after freezing'
    inputs = []
    k = 0
    for seed in range(200, 204):
        for n in (48, 80):
            for sep in (1, 2):
                for repeat in (False, True):
                    base = control(seed, n, sep, repeat)
                    inputs.append(('positive', dict(seed=seed, n=n, sep=sep, repeat=repeat), base, 5_000_000 + k))
                    inputs.append(('perturbed', dict(seed=seed, n=n, sep=sep, repeat=repeat),
                                   perturb(base, n, sep, seed), 5_000_000 + k))
                    k += 1
    for seed in range(300, 306):
        for n in (48, 80):
            for ratio in (4.0, 4.6):
                inputs.append(('random', dict(seed=seed, n=n, ratio=ratio), random_cnf(n, ratio, seed), None))
    rows = []
    for cls, params, raw, shuffle in inputs:
        source, _ = presentation(raw, shuffle)
        cnf = R.physical_normalize(source, Counter())
        truth = oracle(cnf)
        new = trial(source, truth, frozen_route, cutoff=True)
        router = trial(source, truth, lambda r, w: R.layer_route(r, w, completion=True), cutoff=True)
        forest = trial(source, truth, bridge_portfolio, cutoff=True)
        reason = next((k[7:] for k in new['work'] if k.startswith('reason_')), new['status'])
        rows.append(dict(cls=cls, **params, shuffle=shuffle, sha256=source_hash(cnf), clauses=len(cnf),
                         truth=truth, new=new['answer'], new_status=new['status'], new_reason=reason,
                         new_cpu=new['cpu_seconds'], router=router['answer'], router_status=router['status'],
                         forest=forest['answer'], forest_status=forest['status']))
        r = rows[-1]
        print(json.dumps({x: r[x] for x in ('cls', 'n', 'truth', 'new_status', 'new_reason', 'new_cpu',
                                            'router_status', 'forest_status')}), flush=True)
    summary = {}
    for cls in ('positive', 'perturbed', 'random'):
        g = [r for r in rows if r['cls'] == cls]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            new = r['new'] is not None
            old = r['router'] is not None or r['forest'] is not None
            s[f'{v}|inputs'] += 1
            s[f'{v}|new'] += new
            s[f'{v}|baseline'] += old
            s[f'{v}|overlap'] += new and old
            s[f'{v}|new_only'] += new and not old
            s[f'{v}|unknown'] += not (new or old)
            s['new_recognized'] += r['new_reason'] in ('separator_sat', 'separator_unsat')
            s['new_wrong'] += new and r['new'] != r['truth']
            s['new_timeouts'] += r['new_status'] == 'budget'
            s['router_timeouts'] += r['router_status'] == 'budget'
            s['forest_timeouts'] += r['forest_status'] == 'budget'
        misses = [r['new_cpu'] for r in g if r['new'] is None]
        s['miss_cpu_max'] = round(max(misses), 3) if misses else 0
        s['miss_cpu_total'] = round(sum(misses), 3)
        summary[cls] = dict(sorted(s.items()))
    print(json.dumps(dict(frozen=FROZEN, summary=summary, rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
