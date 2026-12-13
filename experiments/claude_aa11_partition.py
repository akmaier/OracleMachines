"""AA11: do the existing family recognizers define a partition?

Recognizers are taken from the frozen v7j policy (X125 v7i) in its own route order, each with the cheap predicate that
decides whether the route is attempted (recognition), not the certificate it then builds:
  R1 sat_shape   Y2.sat_shape_v4: the pair-first SAT route (X53 / X57)
  R2 pigeon      W84.pigeon_family nonempty and X56.p0: the weak-PHP routes (tree / tree_binary / construct / shape)
  R3 xor         Y2.xor_triples on R2's inputs: tree_binary (X90) instead of tree (W116)
  R4 split       Y2.artificial_split on R2's holes: canonical order (+canon)
  R5 random      X125.random_cnf: the gated probSAT slice inside X1's plan
  R0 fallback    X1's plan w8 -> v67 -> CDCL: accepts every input (it decides by search, possibly beyond the clock)
Measured on all 3,500 W6 sources: each predicate's value and CPU, the overlap of every pair, one example per overlapping
pair, and the cross-tabulation against the route that certified the source in AA1 (v7j). The deterministic tie rule is
the policy's order (the first route that accepts and certifies wins; a route that accepts but declines passes on); its
recognition cost is the sum of the predicates evaluated before the winning route. The residual cell is the set of
sources no recognizer R1-R5 accepts (only R0); examples are exhibited by name.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa11_partition W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AA11.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/aa11-partition')
NAMES = ('sat_shape', 'pigeon', 'xor', 'split', 'random')


def predicates(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x125_random_gate as X125
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate_v4 as V4
    out, cpu = {}, {}
    t = time.process_time()
    out['sat_shape'] = bool(Y2.sat_shape_v4(cnf))
    cpu['sat_shape'] = time.process_time() - t
    t = time.process_time()
    try:
        fam = W84.pigeon_family(cnf)
        ok, _ = X56.p0(cnf) if fam else (False, None)
    except Exception:
        fam, ok = [], False
    out['pigeon'] = bool(fam) and bool(ok)
    cpu['pigeon'] = time.process_time() - t
    t = time.process_time()
    out['xor'] = out['pigeon'] and bool(Y2.xor_triples(cnf))
    cpu['xor'] = time.process_time() - t
    t = time.process_time()
    sp = False
    if out['pigeon']:
        try:
            _, holes = X60.holes_of(cnf)
            sp = bool(holes) and bool(Y2.artificial_split(holes, V4))
        except Exception:
            sp = False
    out['split'] = sp
    cpu['split'] = time.process_time() - t
    t = time.process_time()
    out['random'] = bool(X125.random_cnf(cnf))
    cpu['random'] = time.process_time() - t
    return out, cpu


def main(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    aa1 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/aa1-w6-transfer/run.jsonl')}
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for s in srcs:
            cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
            p, c = predicates(cnf)
            r = aa1[s['id']]
            row = dict(id=s['id'], name=(s.get('aliases') or [{}])[0].get('name'), truth=s.get('truth'), **p,
                       cpu={k: round(v, 4) for k, v in c.items()}, v7j=r['v7j']['result'], route=r['v7j']['route'])
            rows.append(row)
            f.write(json.dumps(row) + '\n')
    pairs = {}
    for a, b in combinations(NAMES, 2):
        both = [r for r in rows if r[a] and r[b]]
        pairs[f'{a}&{b}'] = dict(n=len(both), example=both[0]['name'] if both else None)
    residual = [r for r in rows if not any(r[k] for k in NAMES)]
    route_of = lambda r: r['route'] if r['v7j'] == 'certified' else 'uncertified'
    s = dict(sources=len(rows), accepted={k: sum(r[k] for r in rows) for k in NAMES}, pairs=pairs,
             exactly_one=sum(sum(r[k] for k in NAMES) == 1 for r in rows), multiple=sum(sum(r[k] for k in NAMES) > 1 for r in rows),
             residual=dict(n=len(residual), certified_by=dict(Counter(route_of(r) for r in residual)),
                           uncertified_examples=sorted({r['name'] for r in residual if r['v7j'] != 'certified'})[:20]),
             route_by_first_recognizer={k: dict(Counter(route_of(r) for r in rows if next((x for x in NAMES if r[x]), None) == k)) for k in NAMES},
             recognition_cpu={k: dict(total=round(sum(r['cpu'][k] for r in rows), 2), max=max(r['cpu'][k] for r in rows)) for k in NAMES})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
