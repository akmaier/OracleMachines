"""X180: how much can the two X179 levers save on a fully cached query?

X179: on a full class cache, canonical ordering (44-60 %) and v4's RUP check (19-36 %) dominate. Two bounds are measured
on X179's n = 48 / 56 inputs (renaming t3 of each X168 group) with X174's final cache:
  (a) ordering: per input, X103 ordering (first-largest) of every hole with the cached pre-walk forms as the known set
      (as the cached query does), its refinement count, leaves and known-form hits; and the cost of the same calls cut
      right after the graph build and initial refinement (LEAVES = 0), i.e. the part that any refinement-based
      invariant hash or matching would still pay
  (b) proofs: a second X54 trim pass over every stored class proof (lines before / after, CPU)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x180_cached_levers X168PANEL
Written by Opus (Claude Opus 5.5) for todo.md task X180.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x180-cached-levers')


def main(panel):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x103_target_cells as X103
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as V1
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    panel = Path(panel)
    cache = panel / 'cache_x174'
    X103.RULE[0] = 'first_largest'
    leaves0 = X103.LEAVES
    pre = set(json.loads((cache / 'pre_forms.json').read_text()))
    order = []
    for g in ('S1_k3_n48', 'S2_k3_n48', 'S1_k3_n56', 'S2_k3_n56'):
        f = panel / 'src' / f'{g}_t3.cnf'
        raw = f.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        fam, holes = X60.holes_of(cnf)
        st, kn = Counter(), set(pre)
        t = time.process_time()
        for h in holes:
            X103.order_hole(h['lits'], h['local'], st, kn)
        full = time.process_time() - t
        X103.LEAVES = 0
        t = time.process_time()
        for h in holes:
            try:
                X103.order_hole(h['lits'], h['local'], Counter(), None)
            except TypeError:                          # no leaf reached: cut after build + initial refinement
                pass
        init = time.process_time() - t
        X103.LEAVES = leaves0
        r = dict(input=f.name, sha256=hashlib.sha256(raw).hexdigest(), holes=len(holes), order_cpu=round(full, 3),
                 build_and_initial_refine_cpu=round(init, 3), descent_cpu=round(full - init, 3), initial_share=round(init / full, 3),
                 refines=st['refines'], refines_per_hole=round(st['refines'] / len(holes), 1), known_hits=st['known_hits'], leaves_max=st['leaves_max'])
        order.append(r)
        print(json.dumps(r), flush=True)
    trims = []
    for p in sorted(cache.glob('class_*.json')):
        e = json.loads(p.read_text())['entry']
        prob = [tuple(c) for c in V1.normalize([tuple(c) for c in e['local']] + V1.tree_at_least(list(e['lits']), 4, e['top']))]
        t = time.process_time()
        pr2 = X54.trim(prob, [list(c) for c in e['proof']])
        r = dict(cls=p.name[6:22], local=len(e['local']), lines=len(e['proof']), retrim_lines=len(pr2), cpu=round(time.process_time() - t, 2))
        trims.append(r)
        print(json.dumps(r), flush=True)
    a, b = sum(r['lines'] for r in trims), sum(r['retrim_lines'] for r in trims)
    s = dict(order=order, retrim=trims, retrim_total=dict(lines=a, retrim_lines=b, saved_share=round(1 - b / a, 4)))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s['retrim_total']))


if __name__ == '__main__':
    main(sys.argv[1])
