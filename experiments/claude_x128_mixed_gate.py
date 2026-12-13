"""X128: a planted mixed-width gate for probSAT (SAT witness, after X125).

X125's uniform-width gate excludes W6's planted sat_* family (binary + ternary clauses), which held 6 of X116's 9 probSAT
gains. Provenance: X125's doc lists those six instances' width counts, so this gate is not blind to them; it is fixed
and committed here before it is measured on the rest of W6 and on X116's losses:
  mixed_cnf(cnf) = the set of clause widths is exactly {2, 3}, no three variables carry a full parity gadget
                   (Y2's xor_triples), and fewer than half of the binary clauses have two negative literals
                   (at-most-one / pigeon encodings are mostly all-negative binary clauses)
Step 1 (`gate`): the gate on all 3,500 W6 sources by truth, on X116's 9 gains / 29 losses and on X116's 302 late sources.
Step 2 (`run`): v7k = v7i with the slice behind (random_cnf or mixed_cnf), paired cold with v7i on the late sources the
new gate passes and 20 it does not (identity check), if the gate passes no X116 loss.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x128_mixed_gate gate W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X128.
"""
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x128-mixed-gate')


def mixed_cnf(cnf):
    import experiments.claude_y2_policy_v7b as Y2
    if {len(c) for c in cnf} != {2, 3}:
        return False
    bins = [c for c in cnf if len(c) == 2]
    if sum(all(l < 0 for l in c) for c in bins) * 2 >= len(bins):
        return False
    return not Y2.xor_triples(cnf)


def gate(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    rows = []
    for s in srcs:
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        rows.append(dict(id=s['id'], name=(s.get('aliases') or [{}])[0].get('name'), truth=s.get('truth'), gate=mixed_cnf(cnf)))
    x116 = [json.loads(l) for l in open('experiments/results/x116-policy-v7h/run.jsonl')]
    ok = lambda r, a: r[a]['result'] == 'certified'
    g = {r['id']: r['gate'] for r in rows}
    late = [r for r in x116 if r['set'] == 'late']
    s = dict(sources=len(rows), passed=sum(r['gate'] for r in rows),
             passed_by_truth={str(t): sum(r['gate'] for r in rows if r['truth'] == t) for t in (True, False)},
             x116_gains_passed=[r['name'] for r in x116 if ok(r, 'v7h') and not ok(r, 'v7g') and g[r['id']]],
             x116_losses_passed=[r['name'] for r in x116 if ok(r, 'v7g') and not ok(r, 'v7h') and g[r['id']]],
             late_passed=sum(g[r['id']] for r in late), late_passed_by_truth={t: sum(g[r['id']] and r['truth'] == t for r in late) for t in ('True', 'False')},
             late_passed_names=sorted(r['name'] for r in late if g[r['id']]),
             passed_families=sorted({(r['name'] or '?').rsplit('_', 1)[0] for r in rows if r['gate']}))
    with (OUT / 'gate.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    (OUT / 'gate.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'gate':
        gate(sys.argv[2])
