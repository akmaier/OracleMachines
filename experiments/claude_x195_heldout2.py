"""X195: a second untouched panel at shifted sizes for v7k11taf = v7k11tao + X191's memoizations (frozen first).

Candidate v7k11taf: X191's two exact memoizations (inv_key on an exact relabeling of the hole, X60.holes_of per CNF),
then X188's v7k11tao (X185 ordering route -> X172 transcript route with X187's gate -> v7k11 -> v7k6 with X170's
adaptive probSAT). Comparator: v7j (X125 v7i). Protocol as X188 (one cold process per source and arm, RLIMIT_CPU = 10 s
including verification, no truth passed, arms alternating, 3 jobs; every artifact replayed by the standalone verifiers).
Panel (generated only after `freeze`; seed prefix 'x195:' never used before; every byte string checked against the
earlier panels in PRIOR): 12 families at sizes no earlier panel used, 208 sources:
  shaped_hall   a = 300, rates 0.5 / 2, 6 UNSAT + 6 SAT each (24)
  planted3      X120 planted 3-CNF n = 225 (12)
  php_mix       X58 PHP, mixed encodings, X75-transformed, k = 2 / 3, n = 20 / 28, 5 each (20)
  parity        AA9 n = 150, verbatim / rowequiv, 7 each (14)
  mod3_onehot   X144 rowequiv n = 56 / 86, 5 each (10; n even: 3-regular graphs)
  mod5_onehot   X147 q = 5 rowequiv n = 50 / 80, 5 each (10)
  mod3_compact  X155 n = 50, verbatim / rowequiv, 5 each (10)
  mod5_compact  X161 n = 30, verbatim / rowequiv, 5 each (10)
  random3       uniform 3-CNF n = 135 (ratio 4.26, truth unknown) and n = 110 (ratio 4.0), 25 each (50)
  adder_chain   ripple / CLA / carry-select, s = 5 / 7, t = 24, UNSAT / SAT, X154-renamed, 2 each (24)
  ordering      V43 n = 45 / 55 X75-transformed and V88-renamed; n = 25 / 35 one predecessor clause dropped (SAT) (6)
  wphp          V62 / V72 wphp, six encodings, n = 48 UNSAT + SAT and n = 80 UNSAT, X75-transformed (18)
Survival rule (frozen): candidate-only > 0 with comparator-only = 0, 0 wrong, 0 rejected, 0 replay failures.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x195_heldout2 freeze
  python3 -m experiments.claude_x195_heldout2 run WORK
  python3 -m experiments.claude_x195_heldout2 one CNF TRUTH OUTDIR NAME   (v7k11taf worker)
Written by Opus (Claude Opus 5.5) for todo.md task X195.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x195-heldout2')
PROTOCOL = OUT / 'protocol.json'
ARMS = {'v7k11taf': 'experiments.claude_x195_heldout2', 'v7j': 'experiments.claude_x125_policy_v7i'}
FILES = ['experiments/claude_x195_heldout2.py', 'experiments/claude_x188_heldout.py', 'experiments/claude_x191_tree_decline.py', 'experiments/claude_x185_ordering_route.py', 'experiments/claude_x187_gate_budget.py',
         'experiments/claude_x172_policy.py', 'experiments/claude_x172_transcript_kind.py', 'experiments/claude_x170_adaptive_slice.py',
         'experiments/claude_x160_weighted_probsat.py', 'experiments/claude_x175_v7k11.py', 'experiments/claude_x153_v7k6_portfolio.py',
         'experiments/claude_aa17_cost_gate.py', 'experiments/results/aa17-cost-gate/train.json', 'experiments/claude_x145_v7j6.py',
         'experiments/claude_x125_policy_v7i.py', 'experiments/claude_x125_random_gate.py', 'experiments/claude_v95_ordering_proofs.py',
         'verifier/verify_certificate_v7.py', 'verifier/verify_certificate_v6.py', 'verifier/verify_certificate_v4.py',
         'verifier/verify_certificate.py', 'verifier/verify_model.py']
PRIOR = ['experiments/results/aa18-portfolio/run.jsonl', 'experiments/results/aa17-cost-gate/run.jsonl', 'experiments/results/x172-transcript-kind/run.jsonl',
         'experiments/results/x172-transcript-kind/policy.jsonl', 'experiments/results/x185-ordering-route/run.jsonl', 'experiments/results/x187-gate-budget/run.jsonl',
         'experiments/results/x170-adaptive-slice/run.jsonl', 'experiments/results/x183-split-slot/run.jsonl', 'experiments/results/x173-random-residual/run.jsonl',
         'experiments/results/x182-random-trim/run.jsonl', 'experiments/results/x186-hall-sat-rates/run.jsonl',
         'experiments/results/x188-heldout/run.jsonl', 'experiments/results/x191-tree-decline/run.jsonl', 'experiments/results/x192-ordering-kind/clock.jsonl',
         'experiments/results/x193-hall-cdcl/run.jsonl', 'experiments/results/x189-cdcl-first/paired.jsonl']
RULE = ('Reported, not tuned: nothing is changed after generation. Survival = candidate-only > 0 with comparator-only = 0, '
        '0 wrong, 0 rejected, 0 replay failures, on the panel taken together.')


def worker(cnf_path, truth, outdir, name):
    """v7k11taf: X191's exact memoizations (inv_key on an exact relabeling, holes_of per CNF), then X188's v7k11tao."""
    import experiments.claude_x188_heldout as X188
    import experiments.claude_x191_tree_decline as X191
    X191.install()
    X188.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X195', candidate='v7k11taf = v7k11tao (X188) + X191 exact memoizations',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}, seed_prefix='x195:', rule=RULE), indent=1))
    print(PROTOCOL.read_text())


def dimacs(cnf):
    nv = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def generate(d):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v52_hall_panel as V52
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_x120_planted_nearmiss as X120
    import experiments.claude_x144_mod3_transcript as X144
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x155_compact_mod3 as X155
    import experiments.claude_x161_compact_mod5 as X161
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    items = []

    def put(fam, sid, cnf, truth):
        items.append(dict(family=fam, id=f'{fam}__{sid}', cnf=[tuple(c) for c in cnf], truth=truth))
    rng = random.Random('x195:hall')
    for r in (0.5, 2):
        for i in range(6):
            L, Rr, E = V52.planted(rng, 300, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            put('shaped_hall', f'unsat_300_{r}_{i}', raw + V54.noise(rng, len(var), round(r * 300)), False)
            raw, var, model = V54.sat_instance(rng, 300)
            put('shaped_hall', f'sat_300_{r}_{i}', raw + V54.noise(rng, len(var), round(r * 300), model), True)
    for i in range(12):
        put('planted3', f'225_{i}', X120.planted(225, f'x195:planted:225:{i}'), True)
    encs = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
    for k in (2, 3):
        for n in (20, 28):
            for i in range(5):
                rr = random.Random(f'x195:php:{k}:{n}:{i}')
                put('php_mix', f'{k}_{n}_{i}', X75.transform(X58.php(k, n, [rr.choice(encs) for _ in range(n)]), rr.randrange(10 ** 9)), False)
    for i in range(7):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = AA9.instance(150, f'x195:aa9:150:{i}:{kind}', kind)
            put('parity', f'150_{i}_{kind}', cnf, truth)
    for n in (56, 86):
        for i in range(5):
            cnf, truth = X144.instance(n, f'x195:x144:{n}:{i}', 'rowequiv')
            put('mod3_onehot', f'{n}_{i}', cnf, truth)
    for n in (50, 80):
        for i in range(5):
            cnf, truth = X147.instance(n, 5, f'x195:x147:{n}:{i}', 'rowequiv')
            put('mod5_onehot', f'{n}_{i}', cnf, truth)
    for i in range(5):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = X155.instance(50, f'x195:x155:{i}:{kind}', kind)
            put('mod3_compact', f'50_{i}_{kind}', cnf, truth)
            cnf, truth = X161.instance(30, f'x195:x161:{i}:{kind}', kind)
            put('mod5_compact', f'30_{i}_{kind}', cnf, truth)
    for n, ratio in ((135, 4.26), (110, 4.0)):
        for i in range(25):
            rr = random.Random(f'x195:rand:{n}:{i}')
            put('random3', f'{n}_{i}', [tuple(v if rr.random() < 0.5 else -v for v in rr.sample(range(1, n + 1), 3)) for _ in range(round(ratio * n))], None)
    for s, t in ((5, 24), (7, 24)):
        St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)})
        rr = random.Random(f'x195:adder:{s}')
        for i in range(2):
            Ru = sorted(set(St) | set(rr.sample([v for v in range(2 ** s) if v not in St], 3)))
            Rs = sorted(set(Ru) - {St[rr.randrange(len(St))]})
            for kind in ('ripple', 'cla', 'csel'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    put('adder_chain', f'{kind}_{s}_{tag}_{i}', X154.rename(orig, f'x195:adder:{kind}:{s}:{tag}:{i}'), tag == 'sat')
    for n in (45, 55):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_transformed', X75.transform(raw, f'x195:ord:{n}'), False)
        put('ordering', f'{n}_renamed', V88.rename(raw, f'x195:ord:{n}:r'), False)
    for n in (25, 35):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_drop_pred', X75.transform(raw[:-n] + raw[-n + 1:], f'x195:ord:{n}:d'), True)
    for enc in encs:
        gen = V72.wphp if enc in V72.ENC else V62.wphp
        k = random.Random(f'x195:wphp:{enc}').choice((2, 3, 4))
        for sat in (False, True):
            put('wphp', f"{enc}{'_sat' if sat else ''}_{k}_48", X75.transform(gen(k, 48, sat, enc), f'x195:wphp:{enc}:{sat}:48'), sat)
        put('wphp', f'{enc}_{k}_80', X75.transform(gen(k, 80, False, enc), f'x195:wphp:{enc}:80'), False)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    prior = set()
    for p in PRIOR:
        if Path(p).exists():
            for l in open(p):
                prior.add(json.loads(l).get('sha256'))
    for it in items:
        raw = dimacs(it.pop('cnf'))
        it['sha256'] = hashlib.sha256(raw).hexdigest()
        assert it['sha256'] not in prior, it['id']
        it['path'] = str(d / 'src' / f"{it['id']}.cnf")
        Path(it['path']).write_bytes(raw)
    (d / 'sources.json').write_text(json.dumps(items, indent=1))
    return items


def run(work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_u1_union as U
    import experiments.claude_x125_policy_v7i as V7J
    proto = json.loads(PROTOCOL.read_text())
    for f, h in proto['files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    work = Path(work)
    items = generate(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def pair(t_):
        i, it = t_
        res = {}
        for a in (('v7k11taf', 'v7j') if i % 2 == 0 else ('v7j', 'v7k11taf')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f"{it['id']}__{a}")
            res[a] = r
        return dict(it, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], truth=row['truth'], **{a: (row[a]['result'], row[a]['route'], row[a]['cpu'], row[a].get('replay')) for a in ARMS})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth']

    def cell(rs):
        return dict(n=len(rs), both=sum(ok(r, 'v7k11taf') and ok(r, 'v7j') for r in rs), candidate_only=sum(ok(r, 'v7k11taf') and not ok(r, 'v7j') for r in rs),
                    comparator_only=sum(ok(r, 'v7j') and not ok(r, 'v7k11taf') for r in rs), neither=sum(not ok(r, 'v7k11taf') and not ok(r, 'v7j') for r in rs))
    s = dict(protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(), total=cell(rows),
             sat=cell([r for r in rows if r['truth'] is True]), unsat=cell([r for r in rows if r['truth'] is False]), unknown=cell([r for r in rows if r['truth'] is None]),
             by_family={f: cell([r for r in rows if r['family'] == f]) for f in sorted({r['family'] for r in rows})},
             wrong={a: sum(wrong(r, a) for r in rows) for a in ARMS},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ARMS},
             replay_failures=[(r['id'], a, r[a]['replay']) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             candidate_only=[r['id'] for r in rows if ok(r, 'v7k11taf') and not ok(r, 'v7j')],
             comparator_only=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7k11taf')],
             residual=[dict(id=r['id'], truth=r['truth'], sha256=r['sha256']) for r in rows if not ok(r, 'v7k11taf') and not ok(r, 'v7j')], rule=RULE)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'residual'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
