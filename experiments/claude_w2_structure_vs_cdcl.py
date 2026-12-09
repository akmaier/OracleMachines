"""W2: separate structural gains from the general solver.

Arms (10 CPU s per arm per input via trial(); in-run proof / certificate
checking and model checking on the original clauses are inside the trial):
  v67    V67's frozen dispatch (counting -> GF(2) -> union Hall -> literal
         counting -> capacity -> V36 CDCL)
  cdcl   V36's CDCL alone (the same core V67 ends with)
Input sets (one presentation per normalized source hash; hashes recomputed):
  formerly_open  the 108 F114 source hashes whose December 8 status was not
                 'decided' (experiments/results/cnf-opus-dec09-review/f114-replay.jsonl.gz)
  v67_misses     the unique normalized sources V67 left undecided (105 by the
                 review's count)
  structural     a matched control set: 105 unique sources that V67 decided
                 by a structural step (counting, GF(2), Hall, literal
                 counting, capacity), sampled per step in proportion (seed 2)
Per source: decided by v67 / cdcl, the deciding step, CPU, status (decided /
declined / budget). Outcomes within 1 s of the deadline (cpu > 9 s, or a
decision after 8 s) are run a second time and both times kept.
Reported by set and truth: v67-only ('direct-only' -- a structural step or
V67's ordering mattered), cdcl-only ('fallback-only'), both, open.

Run from the repository root: python3 -m experiments.claude_w2_structure_vs_cdcl
Written by Opus (Claude Opus 5.5) for todo.md task W2.
"""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import random

import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v89_fast_cdcl as V89
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w2-structure-vs-cdcl')
STRUCTURAL = ('v41_cardinality', 'v47_xor', 'v55_hall', 'v55_shaped', 'v59_hall', 'lit_counting', 'v74_capacity')


def attempt(raw, truth, route):
    t = V89.safe_trial([tuple(c) for c in raw], truth, route)
    return dict(decided=t['answer'] is not None, status=t['status'], cpu=round(t['cpu_seconds'], 3),
                step=next((k[5:] for k in t['work'] if k.startswith('step_')), None))


def near_limit(a):
    return a['cpu'] > 9 or (a['decided'] and a['cpu'] > 8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    replay = [json.loads(l) for l in gzip.open('experiments/results/cnf-opus-dec09-review/f114-replay.jsonl.gz', 'rt')]
    formerly_open = {r['sha256']: r['sat'] for r in replay if r['prior_status'] != 'decided'}
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    xs = V67.items()
    by_hash = {}
    for (g, p, n, raw, truth), r in zip(xs, run):
        h = source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))
        by_hash.setdefault(h, dict(group=g, panel=p, name=n, raw=raw, truth=truth, v67_step=r['step'],
                                   v67_decided=r['decided']))
    sets = {'formerly_open': [h for h in formerly_open if h in by_hash],
            'v67_misses': sorted(h for h, e in by_hash.items() if not e['v67_decided'])}
    struct = defaultdict(list)
    for h, e in by_hash.items():
        if e['v67_decided'] and e['v67_step'] in STRUCTURAL:
            struct[e['v67_step']].append(h)
    total = sum(len(v) for v in struct.values())
    rng = random.Random(2)
    pick = []
    for step, hs in sorted(struct.items()):
        k = max(1, round(105 * len(hs) / total))
        pick += rng.sample(sorted(hs), min(k, len(hs)))
    sets['structural'] = pick[:105]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for set_name, hs in sets.items():
            for h in hs:
                e = by_hash[h]
                row = dict(set=set_name, sha256=h, group=e['group'], panel=e['panel'], name=e['name'], truth=e['truth'])
                for tag, route in (('v67', V67.route), ('cdcl', V36.route)):
                    a = attempt(e['raw'], e['truth'], route)
                    row[tag] = a
                    if near_limit(a):
                        row[f'{tag}_repeat'] = attempt(e['raw'], e['truth'], route)
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    s = {}
    for set_name in sets:
        for truth in (True, False):
            g = [r for r in rows if r['set'] == set_name and r['truth'] == truth]
            v, c = (lambda r: r['v67']['decided']), (lambda r: r['cdcl']['decided'])
            s[f'{set_name}|{"SAT" if truth else "UNSAT"}'] = dict(
                n=len(g), v67_only=sum(v(r) and not c(r) for r in g), cdcl_only=sum(c(r) and not v(r) for r in g),
                both=sum(v(r) and c(r) for r in g), open=sum(not v(r) and not c(r) for r in g),
                v67_steps=dict(Counter(r['v67']['step'] for r in g if v(r))),
                near_limit_repeats=sum(('v67_repeat' in r) + ('cdcl_repeat' in r) for r in g),
                repeat_flips=sum(r[f'{t}_repeat']['decided'] != r[t]['decided'] for r in g for t in ('v67', 'cdcl')
                                 if f'{t}_repeat' in r),
                v67_status=dict(Counter(r['v67']['status'] for r in g)), cdcl_status=dict(Counter(r['cdcl']['status'] for r in g)))
    s['set_sizes'] = {k: len(v) for k, v in sets.items()}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
