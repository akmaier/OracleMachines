"""X95: does a searched capacity fix X88's failed completions? (SAT witness, after X88)

X88's doc attributed its 39 SAT `complete failed` / `timeout` sources (W21 q*
binary / product noise0, W23 adder / order) to an over-estimating UP capacity
probe. This check, per failed source: X60's holes_of structure (pigeon clauses,
holes, share of clauses in the hole), X88's UP capacity, the capacity by V89
CDCL on the hole's local clauses (largest c <= 4 with the first c literals
true and the rest false satisfiable; -1 when none is), and V89 on the whole
formula. Run without a clock in one process (the whole-formula CDCL can be slow).

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x95_capacity_check SCRATCH
(SCRATCH holds the prepared W24 panel as SCRATCH/w24)
Written by Opus (Claude Opus 5.5) for todo.md task X95.
"""
import sys, json, time
from collections import Counter
from pathlib import Path
sys.path.insert(0, 'verifier')
import verify_model as VM, verify_certificate as VC
import experiments.claude_x60_shape_classes as X60
import experiments.claude_x88_counter_model as X88
import experiments.claude_v89_fast_cdcl as V89
S = sys.argv[1]
rows = [json.loads(l) for l in open('experiments/results/x88-counter-model/run.jsonl')]
fails = [r for r in rows if r['truth'] is True and r['x88']['result'] in ('complete failed', 'timeout')]
out = Counter()
for r in fails:
    cnf = [tuple(c) for c in VM.read_dimacs(Path(S + '/w24/src/' + r['id'] + '.cnf').read_bytes())]
    t0 = time.process_time()
    fam, holes = X60.holes_of(cnf)
    h = holes[0]
    up = X88.capacity(h['lits'], h['local'], VC)
    def sat(c):
        units = [(l,) for l in h['lits'][:c]] + [(-l,) for l in h['lits'][c:]]
        return V89.cdcl([tuple(x) for x in h['local']] + units, Counter())[0] == 'SAT'
    cd = max([c for c in range(0, min(len(h['lits']), 4) + 1) if sat(c)] or [-1])
    pre = V89.cdcl([tuple(x) for x in cnf], Counter())[0]
    out[(len(fam), len(holes), up, cd)] += 1
    print(r['name'], 'pigeons', len(fam), 'holes', len(holes), 'cover', round(len(h['local']) / len(cnf), 3), 'cap_up', up, 'cap_cdcl', cd, 'whole', pre, round(time.process_time() - t0, 2), flush=True)
print(dict(out))
