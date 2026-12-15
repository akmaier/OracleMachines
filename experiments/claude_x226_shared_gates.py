"""X226: the gate stack's cost on all of W6, gate by gate, on one shared parse (the profile for a shared pass / gate budget).

X221: v7k14's gates cost ~1 s per source on large non-matching formulas (1.8-2.2 s on large wphp); content memos of
pigeon_family / p0 / holes_of saved nothing. X227's v7k16 runs ordering / drop_pred / adder first, then v7k15's chain,
whose layers still run (on the same parse) the family gate (X214.detect, 1 s slice), the hall gate (X212.gate),
V95.detect (X201's ordering step, after X222's fast_detect has already declined), sat_shape_v4 (X201) and the transcript
gate (X187.which_gate2).
`profile`: for every W6 source, each of these gate functions alone on one parse (verify_model.read_dimacs, as the workers
do), in this order, each in a 4 s slice (the family gate in its own 1 s slice, as in X214's worker): decision (fired or
not, plus a hash of the returned value for the two ordering detectors) and CPU. Also checks fast_detect == V95.detect on
every source. 3 processes, a fresh process per 25 sources.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x226_shared_gates profile W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X226.
"""
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import statistics
import sys
import time

OUT = Path('experiments/results/x226-shared-gates')
GATES = ('fast_detect', 'v95_detect', 'drop_pred_direct', 'family', 'hall', 'sat_shape', 'transcript')


def _gates():
    sys.path.insert(0, 'verifier')
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x187_gate_budget as X187
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x214_v7k14 as X214
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_y2_policy_v7b as Y2
    import experiments.claude_v93_cdcl_slice as V93

    def family(cnf):
        try:
            return V93.run_slice(lambda: X214.detect(cnf), X214.GATE)
        except (V93.Slice, TimeoutError):
            return 'slice'
    return dict(fast_detect=lambda c: X222.fast_detect([x for x in c if len(x) >= 2]), v95_detect=V95.detect,
                drop_pred_direct=X204.direct, family=family, hall=X212.gate, sat_shape=Y2.sat_shape_v4,
                transcript=X187.which_gate2)


def one(args):
    sid, name, path = args
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x210_multi_transport as X210
    X210.install()
    import verify_model as VM
    G = _gates()
    t = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    row = dict(id=sid, name=name, clauses=len(cnf), parse=round(time.process_time() - t, 3))
    for g in GATES:
        t = time.process_time()
        try:
            v = V93.run_slice(lambda: G[g](cnf), 4.0)
        except (V93.Slice, TimeoutError):
            v = 'slice'
        except Exception as e:
            v = f'error {type(e).__name__}'
        row[g] = dict(cpu=round(time.process_time() - t, 3), fired=v not in (None, False, 'slice') and not str(v).startswith('error'),
                      raw='slice' if v == 'slice' else str(v)[:40] if isinstance(v, str) else None)
        if g in ('fast_detect', 'v95_detect'):
            row[g]['hash'] = hashlib.sha256(repr(v).encode()).hexdigest()[:16]
    return row


def profile(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    items = [(s['id'], s['aliases'][0]['name'], str(Path(w6) / 'src' / f"{s['id']}.cnf")) for s in srcs]
    with Pool(3, maxtasksperchild=25) as pool:
        rows = sorted(pool.imap_unordered(one, items, chunksize=1), key=lambda r: r['id'])
    (OUT / 'profile.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    tot = lambda r: sum(r[g]['cpu'] for g in GATES if g != 'fast_detect')
    s = dict(n=len(rows),
             per_gate={g: dict(fired=sum(r[g]['fired'] for r in rows), slice=sum(r[g]['raw'] == 'slice' for r in rows),
                               errors=sum(str(r[g]['raw']).startswith('error') for r in rows),
                               cpu_total=round(sum(r[g]['cpu'] for r in rows), 1), cpu_median=statistics.median(r[g]['cpu'] for r in rows),
                               cpu_max=max(r[g]['cpu'] for r in rows), over_0_5=sum(r[g]['cpu'] > 0.5 for r in rows)) for g in GATES},
             chain_gate_sum=dict(median=round(statistics.median(tot(r) for r in rows), 3), max=round(max(tot(r) for r in rows), 3),
                                 over_1=sum(tot(r) > 1 for r in rows), over_2=sum(tot(r) > 2 for r in rows)),
             fast_eq_v95=sum(r['fast_detect']['hash'] == r['v95_detect']['hash'] for r in rows),
             fast_ne_v95=[r['id'] for r in rows if r['fast_detect']['hash'] != r['v95_detect']['hash']],
             top=sorted(((round(tot(r), 2), r['name'], r['clauses']) for r in rows), reverse=True)[:25])
    (OUT / 'profile.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'profile':
        profile(sys.argv[2])
