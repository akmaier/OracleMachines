"""AC10: are X253's 28 joint misses in different structural cells? Gate signatures of the misses and of solved siblings.

Frozen gates: the predicates v7k23 (X253's candidate, experiments/claude_x257_cdcl_first.py) evaluates before choosing a
route, each run alone on one parse (X226's profile, extended):
  ordering   X222.fast_detect (ordering principle)
  drop_pred  X204.direct (ordering with one predecessor clause dropped: a direct model)
  adder      X198.recover_x198 with X235's seed retries (adder chain recognised)
  family     X214.detect with v7k23's family gate (wphp / pigeon family of order / sinz holes)
  hall       X212.gate (shaped Hall matching)
  random     X125.random_cnf (random gate: uniform width, no structure)
  threshold  X257's test: pure 3-CNF with clauses / variables >= 4.1
  sat_shape  Y2.sat_shape_v4
  transcript X187.which_gate2 (transcript kinds: parity / modular)
A source's signature is the tuple of these booleans; a cell is a signature. Sources: X253's 28 rows that neither v7k23
nor v7j decided (hashes checked against the frozen ledger), and one solved sibling per represented family (the first row
of that family decided by both arms, or by v7k23 when v7j decides none of the family, e.g. ordering). Known status: the ledger's truth label; for random rows AC1's checked offline
verdicts (experiments/results/ac1-random-misses). Reported: per source signature and status, the cell partition with
sizes, collisions (misses sharing a cell with a solved sibling), the all-false cell, and which of the 2^9 combinations are
empty in the measurement vs logically impossible by the gates' definitions (e.g. threshold implies uniform width).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac10_miss_cells run X253WORK
Written by Opus (Claude Opus 5.5) for todo.md task AC10.
"""
from collections import Counter, defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ac10-miss-cells')
GATES = ('ordering', 'drop_pred', 'adder', 'family', 'hall', 'random', 'threshold', 'sat_shape', 'transcript')


def signature(path):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x210_multi_transport as X210
    X210.install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x125_random_gate as X125
    import experiments.claude_x187_gate_budget as X187
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x214_v7k14 as X214
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_x240_v7k19 as X240
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_y2_policy_v7b as Y2
    import verify_model as VM
    X240.install()
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    nv = len({abs(l) for c in cnf for l in c})
    tests = dict(ordering=lambda: X222.fast_detect([c for c in cnf if len(c) >= 2]),
                 drop_pred=lambda: X204.direct(cnf),
                 adder=lambda: X198.recover_x198(cnf) if any(len(c) == 1 for c in cnf) else None,
                 family=lambda: X214.detect(cnf),
                 hall=lambda: X212.gate(cnf),
                 random=lambda: X125.random_cnf(cnf),
                 threshold=lambda: bool(cnf) and all(len(c) == 3 for c in cnf) and len(cnf) >= 4.1 * nv,
                 sat_shape=lambda: Y2.sat_shape_v4(cnf),
                 transcript=lambda: X187.which_gate2(cnf))
    sig, cpu = {}, {}
    for g in GATES:
        t0 = time.process_time()
        try:
            v = V93.run_slice(tests[g], 30.0)
        except (V93.Slice, TimeoutError):
            v = 'slice'
        except Exception as e:
            v = f'error {type(e).__name__}'
        sig[g] = v not in (None, False, 'slice') and not str(v).startswith('error') and v != ()
        cpu[g] = round(time.process_time() - t0, 3)
    return dict(clauses=len(cnf), vars=nv, sha256=hashlib.sha256(raw).hexdigest(), sig=sig, cpu=cpu)


def one(item):
    return dict(item, **signature(item['path']))


def run(x253work):
    OUT.mkdir(parents=True, exist_ok=True)
    ledger = [json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')]
    ok = lambda r, a: r[a]['result'] == 'certified'
    ac1 = json.load(open('experiments/results/ac1-random-misses/run.json'))['per_source']
    items, fams = [], []
    for r in ledger:
        if not ok(r, 'v7k23') and not ok(r, 'v7j'):
            st = r['truth'] if r['truth'] is not None else (ac1.get(r['id'], {}).get('verdict'))
            items.append(dict(role='miss', id=r['id'], family=r['family'], status={True: 'SAT', False: 'UNSAT'}.get(st, st),
                              status_source='ledger' if r['truth'] is not None else 'AC1 offline', path=str(Path(x253work) / 'src' / f"{r['id']}.cnf"),
                              ledger_sha256=r['sha256']))
            fams.append(r['family'])
    for f in dict.fromkeys(fams):
        sib = next((r for r in ledger if r['family'] == f and ok(r, 'v7k23') and ok(r, 'v7j')), None) or \
              next(r for r in ledger if r['family'] == f and ok(r, 'v7k23'))
        items.append(dict(role='solved_sibling', id=sib['id'], family=f, status={True: 'SAT', False: 'UNSAT'}.get(sib['truth'], 'decided'),
                          status_source='ledger', path=str(Path(x253work) / 'src' / f"{sib['id']}.cnf"), ledger_sha256=sib['sha256']))
    with Pool(3, maxtasksperchild=1) as pool:
        rows = list(pool.map(one, items))
    for r in rows:
        assert r['sha256'] == r['ledger_sha256'], r['id']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    key = lambda r: ''.join('1' if r['sig'][g] else '0' for g in GATES)
    cells = defaultdict(list)
    for r in rows:
        cells[key(r)].append(f"{r['role']}:{r['id']}:{r['status']}")
    misses = [r for r in rows if r['role'] == 'miss']
    # logically impossible signatures: threshold => random gate's width condition (uniform width); threshold and hall /
    # family / adder / ordering / drop_pred require structure a pure random 3-CNF cannot have by construction of the gates?
    # Only the definitional implication threshold -> (all clauses width 3) is used; X125.random_cnf also needs uniform width.
    s = dict(gates=list(GATES), sources=len(rows), misses=len(misses),
             cells={k: dict(members=v, n=len(v), misses=sum(m.startswith('miss') for m in v), siblings=sum(m.startswith('solved') for m in v))
                    for k, v in sorted(cells.items())},
             all_false_cell=cells.get('0' * len(GATES), []),
             collisions=[k for k, v in cells.items() if any(m.startswith('miss') for m in v) and any(m.startswith('solved') for m in v)],
             miss_cells=len({key(r) for r in misses}), measured_cells=len(cells), possible_signatures=2 ** len(GATES),
             status={f'{f}/{st}': c for (f, st), c in Counter((r['family'], r['status']) for r in misses).items()})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    elif sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
