"""X231: where php_mix k = 3 leaves the 10 s clock, step by step (growing-family bound).

The panels' php_mix k = 3 sources are certified only by v7j's shape_first+canon route (X124 / X125): every panel
certifies n <= 22 and fails n >= 25 / 27 (X211's n = 26: 1 / 5, X228's n = 23: 3 / 5 at 9.1-9.9 s); run alone on an
idle machine, v7k19 certifies X225's 3_25_0 at 7.7 s and X228's 3_23_1 at 6.9 s (both timed out on their panels, where
3 paired jobs ran at once), so part of the frontier is load.
Here the route's steps are timed one by one, in a fresh process per input, on php_mix k = 3 built as the panels build it
(X58.php with a random encoding per hole from the six, X75.transform), n = 15-33 odd, 3 seeds each:
  holes    X60.holes_of (pigeon family and holes)
  canon    X87.order_hole per hole + X122.walk per class (the '+canon' stage of shape())
  classes  per hole class: X73.construct's tree-counter CDCL (V89) and X54.trim (count, CPU, proof lines)
  verify   verify_certificate_v4 on the assembled oracle-cert-4 certificate
plus the parse and v7j's earlier stages (p0, prefilter) as the worker runs them, and the sum. Every certificate is
checked (v4). The stored-proof estimate: the sum without the class CDCL / trim (what a table of class proofs, as X216 /
X224 built for wphp, would leave).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x231_php3_frontier run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X231.
"""
from collections import Counter, defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x231-php3-frontier')
NS = (15, 17, 19, 21, 23, 25, 27, 29, 31, 33)
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')


def build(n, i):
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    rr = random.Random(f'x231:php:3:{n}:{i}')
    return X75.transform(X58.php(3, n, [rr.choice(ENCS) for _ in range(n)]), rr.randrange(10 ** 9))


def one(cfg):
    n, i, work = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x210_multi_transport as X210
    X210.install()
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x122_canon_renumber as X122
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x47_prefiltered_construct as X47
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    import verify_model as VM
    cnf0 = build(n, i)
    nv = max(abs(l) for c in cnf0 for l in c)
    raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
    h = hashlib.sha256(raw).hexdigest()
    row = dict(n=n, seed=i, clauses=len(cnf0), sha256=h)
    T = time.process_time
    t = T()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    row['parse'] = round(T() - t, 3)
    t = T()
    X56.p0(cnf)
    try:
        X47.prefilter(cnf)
    except Exception:
        pass
    row['p0_prefilter'] = round(T() - t, 3)
    t = T()
    fam, holes = X60.holes_of(cnf)
    row['holes'] = round(T() - t, 3)
    row['holes_n'] = len(holes)
    m = len(fam)
    if len(holes) < 2 or (m - 1) % len(holes):
        row['result'] = 'structure'
        return row
    k = (m - 1) // len(holes)
    t = T()
    split = P.artificial_split(holes, V4)
    canon = bool(split and max(len(x['local']) for x in holes) <= P.SHAPE_CANON_MAX_LOCAL)
    if canon:
        st_, kn_ = Counter(), set()
        holes = [dict(zip(('lits', 'local'), X87.order_hole(x['lits'], x['local'], st_, kn_))) for x in holes]
        cls_ = {}
        for j, x in enumerate(holes):
            cls_.setdefault(V4.canon_signed(x['lits'], x['local']), []).append(j)
        for members in cls_.values():
            perm = X122.walk(holes[members[0]])
            for j in members:
                holes[j] = dict(lits=[holes[j]['lits'][q] for q in perm], local=holes[j]['local'])
    row['canon'] = round(T() - t, 3)
    row['canon_applied'] = canon
    cls = defaultdict(list)
    for j, x in enumerate(holes):
        cls[V4.canon_signed(x['lits'], x['local'])].append(j)
    out, per = [None] * len(holes), []
    for members in cls.values():
        h0 = holes[members[0]]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        prob = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        t = T()
        r = V89.cdcl(prob, Counter())
        cd = T() - t
        if r[0] != 'UNSAT':
            row['result'] = 'class_sat'
            return row
        t = T()
        proof = X54.trim(prob, [list(c) for c in r[1]])
        tr = T() - t
        per.append(dict(members=len(members), local=len(h0['local']), cdcl=round(cd, 3), trim=round(tr, 3), lines=len(proof)))
        out[members[0]] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
        for j in members[1:]:
            out[j] = dict(lits=holes[j]['lits'], c=k, local=holes[j]['local'], counter='tree', ref=members[0], signed=True)
    row['classes'] = per
    row['class_cpu'] = round(sum(x['cdcl'] + x['trim'] for x in per), 3)
    cert = dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out)
    d = Path(work)
    nm = f'php3_{n}_{i}'
    (d / f'{nm}.cnf').write_bytes(raw)
    p = d / f'{nm}.cert.json'
    t = T()
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
    row['write'] = round(T() - t, 3)
    t = T()
    ok, why = V4.verify(p)
    row['verify'] = round(T() - t, 3)
    row['result'] = 'verified' if ok else f'rejected {why}'
    for q in d.glob(f'{nm}.*'):
        q.unlink()
    row['sum'] = round(row['parse'] + row['p0_prefilter'] + row['holes'] + row['canon'] + row['class_cpu'] + row['write'] + row['verify'], 3)
    row['sum_stored'] = round(row['sum'] - row['class_cpu'], 3)
    return row


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    cfgs = [(n, i, work) for n in NS for i in range(3)]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps({k: v for k, v in r.items() if k != 'classes'}), flush=True)
    rows.sort(key=lambda r: (r['n'], r['seed']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    by_n = {}
    for n in NS:
        g = [r for r in rows if r['n'] == n and r.get('result') == 'verified']
        by_n[n] = dict(verified=len(g), **{k: med([r[k] for r in g]) for k in ('clauses', 'holes', 'canon', 'class_cpu', 'verify', 'sum', 'sum_stored')},
                       classes=med([len(r['classes']) for r in g]), lines=med([sum(x['lines'] for x in r['classes']) for r in g]))
    s = dict(configs=len(rows), verified=sum(r.get('result') == 'verified' for r in rows),
             not_verified=[(r['n'], r['seed'], r.get('result')) for r in rows if r.get('result') != 'verified'],
             by_n=by_n, first_n_sum_over_9=next((n for n in NS if by_n[n]['sum'] and by_n[n]['sum'] > 9), None),
             first_n_stored_over_9=next((n for n in NS if by_n[n]['sum_stored'] and by_n[n]['sum_stored'] > 9), None))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        print(json.dumps(one((int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]))))
