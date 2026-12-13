"""X125: a random-CNF gate for the probSAT slice (SAT witness, after X116).

X116: an ungated 2 s probSAT slice before X1's CDCL gains 9 random / planted SAT sources but loses 28 UNSAT CDCL
certifications near the clock. Gate, fixed before any measurement:
  random_cnf(cnf) = every clause has the same width w >= 3, and no three variables carry a full parity gadget
                    (Y2's xor_triples), and the clause / variable ratio m / n lies within [0.75, 1.25] x the random
                    w-SAT threshold (4.27, 9.93, 21.12, 43.37, 87.79 for w = 3 .. 7; n = number of variables that
                    occur); widths above 7 never pass
Step 1 (`gate`): the gate on all 3,500 W6 sources, by truth, and on X116's 9 gains / 28 losses.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x125_random_gate gate W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X125.
"""
from collections import Counter
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/x125-random-gate')
THRESH = {3: 4.27, 4: 9.93, 5: 21.12, 6: 43.37, 7: 87.79}


def random_cnf(cnf):
    import experiments.claude_y2_policy_v7b as Y2
    widths = {len(c) for c in cnf}
    if len(widths) != 1:
        return False
    w = widths.pop()
    if w not in THRESH:
        return False
    n = len({abs(l) for c in cnf for l in c})
    r = len(cnf) / max(n, 1)
    if not 0.75 * THRESH[w] <= r <= 1.25 * THRESH[w]:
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
        rows.append(dict(id=s['id'], name=(s.get('aliases') or [{}])[0].get('name'), truth=s.get('truth'), gate=random_cnf(cnf)))
    x116 = [json.loads(l) for l in open('experiments/results/x116-policy-v7h/run.jsonl')]
    ok = lambda r, a: r[a]['result'] == 'certified'
    g = {r['id']: r['gate'] for r in rows}
    gains = [r['id'] for r in x116 if ok(r, 'v7h') and not ok(r, 'v7g')]
    losses = [r['id'] for r in x116 if ok(r, 'v7g') and not ok(r, 'v7h')]
    s = dict(sources=len(rows), passed=sum(r['gate'] for r in rows),
             passed_by_truth={str(t): sum(r['gate'] for r in rows if r['truth'] == t) for t in (True, False, None)},
             total_by_truth={str(t): sum(r['truth'] == t for r in rows) for t in (True, False, None)},
             x116_gains_passed=sum(g[i] for i in gains), x116_gains=len(gains),
             x116_losses_passed=sum(g[i] for i in losses), x116_losses=len(losses),
             passed_families=dict(Counter((r['name'] or '?').rsplit('_', 1)[0] for r in rows if r['gate']).most_common()))
    with (OUT / 'gate.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    (OUT / 'gate.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'gate':
        gate(sys.argv[2])
