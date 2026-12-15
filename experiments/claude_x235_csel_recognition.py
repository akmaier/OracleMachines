"""X235: carry-select recognition at s >= 12 is a probe-seed coincidence, not a structural limit; recover_x235 retries.

X229: X198's recognition declines plain carry-select chains at s >= 12 (8 configs) and two renamed SAT ones; X239: it
declines X239's renamed csel_13_sat_0 (v7j certifies it with CDCL) and csel_10_unsat_0. Diagnosis (csel, s = 12,
t = 72, SAT, plain): one end candidate (the R clauses), and X198.recover_local with its fixed probe seed 'x184:probe'
fails in 0.6 s, while the seeds 'a' / 'b' / 'c' (and 192 / 96 probes with the fixed seed) recover (12, 72) in 1.6-2.2 s.
The probes are random partial assignments of a layer's inputs; with an unlucky draw two input bits fit the same output
pattern (match_bits needs a unique input per bit), so the layer has no option and the search backs out.
recover_x235(cnf): recover_x198; if it declines and an end candidate exists, recover_local on the first candidates with
the probe seeds 'x235:1', 'x235:2' (X198 / X190 / X184 unchanged). A wrong recognition cannot certify anything: the
route's certificates (v11 adder_chain, X150 RUP) and models are checked.
Measured:
  grid   X229's 168 configurations and X239's 24 adder sources: recognized and correct (s, t, R) per recognizer, CPU
  sat    for SAT configurations newly recognized: the model from AA5.direct / X150 extended by X162's propagation,
         checked by verify_model (the SAT witness)
  w6     the W6 sources with unit clauses and an end candidate: recognition CPU before / after (the retries' cost)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x235_csel_recognition run W6DIR X239WORK
Written by Opus (Claude Opus 5.5) for todo.md task X235.
"""
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x235-csel-recognition')
SEEDS = ('x235:1', 'x235:2')
TRIES = 2


def recover_x235(cnf):
    import experiments.claude_x190_end_candidates as X190
    import experiments.claude_x198_local_probing as X198
    r = X198.recover_x198(cnf)
    if r is not None:
        return r
    s = sum(1 for c in cnf if len(c) == 1)
    if s == 0:
        return None
    cs = X190.candidates(cnf, s)
    for seed in SEEDS:
        for E in cs[:TRIES]:
            r = X198.recover_local(cnf, E, seed=seed)
            if r is not None:
                return r
    return None


def _cnf(item):
    import experiments.claude_x229_adder_bound as X229
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    if item['src'] == 'grid':
        k, s, t, tag, form = item['cfg']
        cnf0 = X229.build(k, s, t, tag, form)
        nv = max(abs(l) for c in cnf0 for l in c)
        raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
    else:
        raw = Path(item['path']).read_bytes()
    return raw, [tuple(c) for c in VM.read_dimacs(raw)]


def one(item):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x238b_v7k18b as X238
    import verify_model as VM
    raw, cnf = _cnf(item)
    row = dict(item, sha256=hashlib.sha256(raw).hexdigest(), clauses=len(cnf))
    row.pop('path', None)
    for name, fn in (('x198', X198.recover_x198), ('x235', recover_x235)):
        t0 = time.process_time()
        try:
            r = V93.run_slice(lambda: fn(cnf), 60)
        except (V93.Slice, TimeoutError):
            r = 'slice'
        row[name] = dict(cpu=round(time.process_time() - t0, 3), recognized=r not in (None, 'slice'), status='slice' if r == 'slice' else 'ok')
        if r not in (None, 'slice'):
            row[name]['st'] = [r[0], r[1]]
            if 'expect' in item:
                row[name]['correct'] = [r[0], r[1], sorted(r[2])] == item['expect']
            if name == 'x235':
                rec = r
    if row['x235']['recognized'] and not row['x198']['recognized']:
        s_, t_, R, lit = rec
        _, xf, cf, S, links, _, _ = AA5.direct('adder', s_, t_, R)
        row['verdict'] = 'UNSAT' if S[-1] <= set(R) else 'SAT'
        if row['verdict'] == 'SAT':
            key = {xf(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cf(j): ('c', j) for j in range(1, t_ + 1)}
            A = {}
            for v, b in X238.sat_model(s_, t_, R, S, links, cf, xf).items():
                if v in key and key[v] in lit:
                    L = lit[key[v]]
                    A[abs(L)] = b == (L > 0)
            val = X162.Prop(cnf).run(A) or {}
            d = Path(item['work'])
            nm = f"w_{row['sha256'][:16]}"
            (d / f'{nm}.cnf').write_bytes(raw)
            p = d / f'{nm}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=row['sha256'], true=sorted(v for v, b in val.items() if b))))
            ok, why = VM.verify(p)
            row['model'] = 'verified' if ok else f'REJECTED {why}'
            p.unlink()
            (d / f'{nm}.cnf').unlink()
    return row


def w6_scan(args):
    sid, path = args
    import experiments.claude_x190_end_candidates as X190
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x198_local_probing as X198
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    s = sum(1 for c in cnf if len(c) == 1)
    if s == 0 or not X190.candidates(cnf, s):
        return None
    row = dict(id=sid, clauses=len(cnf))
    for name, fn in (('x198', X198.recover_x198), ('x235', recover_x235)):
        t0 = time.process_time()
        try:
            r = V93.run_slice(lambda: fn(cnf), 30)
        except (V93.Slice, TimeoutError):
            r = 'slice'
        row[name] = dict(cpu=round(time.process_time() - t0, 3), recognized=r not in (None, 'slice'), slice=r == 'slice')
    return row


def run(w6, x239work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(x239work) / 'x235'
    work.mkdir(parents=True, exist_ok=True)
    items = []
    for r in map(json.loads, open('experiments/results/x229-adder-bound/run.jsonl')):
        items.append(dict(src='grid', id=f"{r['kind']}_{r['s']}_{r['t']}_{r['tag']}_{r['form']}", cfg=[r['kind'], r['s'], r['t'], r['tag'], r['form']], work=str(work)))
    for r in map(json.loads, open('experiments/results/x239-heldout9/run.jsonl')):
        if r['family'] == 'adder_chain':
            p = Path(x239work) / 'src' / f"{r['id']}.cnf"
            assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']
            items.append(dict(src='x239', id=r['id'], path=str(p), work=str(work)))
    with Pool(3, maxtasksperchild=1) as pool:
        rows = []
        for r in pool.imap_unordered(one, items):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['src'], r['id']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    with Pool(3, maxtasksperchild=25) as pool:
        w = [r for r in pool.imap_unordered(w6_scan, [(s['id'], str(Path(w6) / 'src' / f"{s['id']}.cnf")) for s in srcs]) if r]
    w.sort(key=lambda r: r['id'])
    (OUT / 'w6.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in w))
    grid = [r for r in rows if r['src'] == 'grid']
    s = dict(grid=dict(n=len(grid), x198=sum(r['x198']['recognized'] for r in grid), x235=sum(r['x235']['recognized'] for r in grid),
                       new=[r['id'] for r in grid if r['x235']['recognized'] and not r['x198']['recognized']],
                       lost=[r['id'] for r in grid if r['x198']['recognized'] and not r['x235']['recognized']],
                       still_declined=[(r['id'], r['x235']['cpu']) for r in grid if not r['x235']['recognized']],
                       wrong_params=[r['id'] for r in grid for k in ('x198', 'x235') if r[k].get('st') and r[k]['st'] != [r['cfg'][1], r['cfg'][2]]]),
             x239={r['id']: dict(x198=r['x198'], x235=r['x235'], verdict=r.get('verdict'), model=r.get('model')) for r in rows if r['src'] == 'x239' and not r['x198']['recognized']},
             sat_witnesses=dict(verified=sum(r.get('model') == 'verified' for r in rows), rejected=[r['id'] for r in rows if str(r.get('model', '')).startswith('REJECTED')]),
             new_cpu=sorted(r['x235']['cpu'] for r in rows if r['x235']['recognized'] and not r['x198']['recognized']),
             w6=dict(sources_with_candidate=len(w), recognized_x198=sum(r['x198']['recognized'] for r in w), recognized_x235=sum(r['x235']['recognized'] for r in w),
                     extra_cpu_max=round(max((r['x235']['cpu'] - r['x198']['cpu'] for r in w), default=0), 3),
                     extra_cpu_total=round(sum(r['x235']['cpu'] - r['x198']['cpu'] for r in w), 2),
                     top_extra=sorted(((round(r['x235']['cpu'] - r['x198']['cpu'], 2), r['id']) for r in w), reverse=True)[:10]))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
