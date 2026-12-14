"""X188: an untouched held-out panel for the additions proposed for review (frozen before generation).

Candidate v7k11tao (every addition currently proposed for review, in front of v7k6):
  1 X185's ordering-principle route (detection first; O(n^2) RUP proof, verifier v6)
  2 X172's transcript_modq route with X187's CPU-sliced gate (verifier v7)
  3 v7k6 (X153) with X170's adaptive-weight probSAT in the 2 s probSAT slot
Comparator: v7j (X125 v7i). One cold process per source and arm, RLIMIT_CPU = 10 s including verification, no truth
label passed, arm order alternating, 3 jobs.
Panel (generated only after `freeze`; seed prefix 'x188:' never used before; every byte string checked against the
earlier panels in PRIOR): 11 families from the repository's generators, 203 sources:
  shaped_hall   V54 SAT / V52 + V54 UNSAT, a = 200, 400, rates 0.5, 2: 4 each (32)
  planted3      X120 planted 3-CNF, n = 200, 250: 8 each (16)
  php_mix       X58 PHP, mixed encodings, X75-renamed, k = 2, 3, n = 16, 24: 5 each (20)
  parity        AA9 Tseitin parity, verbatim / rowequiv, n = 100, 200: 5 each (20)
  mod3_onehot   X144 rowequiv, n = 40, 70: 5 each (10)
  mod5_onehot   X147 q = 5 rowequiv, n = 20, 40, 60: 5 each (15)
  mod3_compact  X155 verbatim / rowequiv, n = 40: 5 each (10)
  mod5_compact  X161 verbatim / rowequiv, n = 20: 5 each (10)
  random3       uniform 3-CNF, n = 150 (ratio 4.26, truth unknown) and n = 120 (ratio 4.0): 20 each (40)
  adder_chain   AA5 ripple / X162 CLA / carry-select, s = 6, t = 32, UNSAT / SAT R, renamed: 3 each (18)
  ordering      V43 ordering principle, n = 20, 30, 40, 50, 60, X75-transformed and V88-renamed, plus n = 20 / 30 with
                one predecessor clause dropped (SAT) (12)
Replay: every certificate / model re-verified in a separate process by the standalone verifiers (verifier v7, which
delegates other formats to v6; verify_model). The artifact type is the answer, compared with generator truth.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x188_heldout freeze
  python3 -m experiments.claude_x188_heldout run WORK
  python3 -m experiments.claude_x188_heldout one CNF TRUTH OUTDIR NAME   (v7k11tao worker)
Written by Opus (Claude Opus 5.5) for todo.md task X188.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x188-heldout')
PROTOCOL = OUT / 'protocol.json'
ARMS = {'v7k11tao': 'experiments.claude_x188_heldout', 'v7j': 'experiments.claude_x125_policy_v7i'}
FILES = ['experiments/claude_x188_heldout.py', 'experiments/claude_x185_ordering_route.py', 'experiments/claude_x187_gate_budget.py',
         'experiments/claude_x172_policy.py', 'experiments/claude_x172_transcript_kind.py', 'experiments/claude_x170_adaptive_slice.py',
         'experiments/claude_x160_weighted_probsat.py', 'experiments/claude_x175_v7k11.py', 'experiments/claude_x153_v7k6_portfolio.py',
         'experiments/claude_aa17_cost_gate.py', 'experiments/results/aa17-cost-gate/train.json', 'experiments/claude_x145_v7j6.py',
         'experiments/claude_x125_policy_v7i.py', 'experiments/claude_x125_random_gate.py', 'experiments/claude_v95_ordering_proofs.py',
         'verifier/verify_certificate_v7.py', 'verifier/verify_certificate_v6.py', 'verifier/verify_certificate_v4.py',
         'verifier/verify_certificate.py', 'verifier/verify_model.py']
PRIOR = ['experiments/results/aa18-portfolio/run.jsonl', 'experiments/results/aa17-cost-gate/run.jsonl', 'experiments/results/x172-transcript-kind/run.jsonl',
         'experiments/results/x172-transcript-kind/policy.jsonl', 'experiments/results/x185-ordering-route/run.jsonl', 'experiments/results/x187-gate-budget/run.jsonl',
         'experiments/results/x170-adaptive-slice/run.jsonl', 'experiments/results/x183-split-slot/run.jsonl', 'experiments/results/x173-random-residual/run.jsonl',
         'experiments/results/x182-random-trim/run.jsonl', 'experiments/results/x186-hall-sat-rates/run.jsonl']
RULE = ('Reported, not tuned: nothing is changed after generation. Survival = candidate-only > 0 with comparator-only = 0, '
        '0 wrong, 0 rejected, 0 replay failures, on the panel taken together.')


def worker(cnf_path, truth, outdir, name):
    """v7k11tao: X185's ordering route -> X172's transcript route (X187 gate) -> X175 (v7k11) -> X153 (v7k6), with
    X170's adaptive probSAT in the probSAT slot. X185 and X175 both end in X153.worker; its first call goes to X172."""
    import experiments.claude_x109_local_search as X109
    import experiments.claude_x160_weighted_probsat as X160
    X109.probsat = lambda cnf, rng, say=None: X160.wprobsat(cnf, [1] * len(cnf), rng, float('inf'), True)
    import experiments.claude_x187_gate_budget as X187
    import experiments.claude_x172_policy as P
    P.which_gate = X187.which_gate2
    import experiments.claude_x185_ordering_route as X185
    import experiments.claude_x153_v7k6_portfolio as X153
    v7k6 = X153.worker
    calls = []

    def chained(*a):
        calls.append(1)
        (P.worker if len(calls) == 1 else v7k6)(*a)
    X153.worker = chained
    X185.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X188', candidate='v7k11tao (ordering route, transcript route with X187 gate, v7k6 with adaptive probSAT)',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}, seed_prefix='x188:', rule=RULE), indent=1))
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
    rng = random.Random('x188:hall')
    for a in (200, 400):
        for r in (0.5, 2):
            for i in range(4):
                L, Rr, E = V52.planted(rng, a, 1)
                raw, var = V52.matching_cnf(L, Rr, E)
                put('shaped_hall', f'unsat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a)), False)
                raw, var, model = V54.sat_instance(rng, a)
                put('shaped_hall', f'sat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a), model), True)
    for n in (200, 250):
        for i in range(8):
            put('planted3', f'{n}_{i}', X120.planted(n, f'x188:planted:{n}:{i}'), True)
    encs = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
    for k in (2, 3):
        for n in (16, 24):
            for i in range(5):
                rr = random.Random(f'x188:php:{k}:{n}:{i}')
                put('php_mix', f'{k}_{n}_{i}', X75.transform(X58.php(k, n, [rr.choice(encs) for _ in range(n)]), rr.randrange(10 ** 9)), False)
    for n in (100, 200):
        for i in range(5):
            for kind in ('verbatim', 'rowequiv'):
                cnf, truth = AA9.instance(n, f'x188:aa9:{n}:{i}:{kind}', kind)
                put('parity', f'{n}_{i}_{kind}', cnf, truth)
    for n in (40, 70):
        for i in range(5):
            cnf, truth = X144.instance(n, f'x188:x144:{n}:{i}', 'rowequiv')
            put('mod3_onehot', f'{n}_{i}', cnf, truth)
    for n in (20, 40, 60):
        for i in range(5):
            cnf, truth = X147.instance(n, 5, f'x188:x147:{n}:{i}', 'rowequiv')
            put('mod5_onehot', f'{n}_{i}', cnf, truth)
    for i in range(5):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = X155.instance(40, f'x188:x155:{i}:{kind}', kind)
            put('mod3_compact', f'40_{i}_{kind}', cnf, truth)
            cnf, truth = X161.instance(20, f'x188:x161:{i}:{kind}', kind)
            put('mod5_compact', f'20_{i}_{kind}', cnf, truth)
    for n, ratio in ((150, 4.26), (120, 4.0)):
        for i in range(20):
            rr = random.Random(f'x188:rand:{n}:{i}')
            put('random3', f'{n}_{i}', [tuple(v if rr.random() < 0.5 else -v for v in rr.sample(range(1, n + 1), 3)) for _ in range(round(ratio * n))], None)
    for s, t in ((6, 32),):
        St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)})
        rr = random.Random('x188:adder')
        for i in range(3):
            Ru = sorted(set(St) | set(rr.sample([v for v in range(2 ** s) if v not in St], 3)))
            Rs = sorted(set(Ru) - {St[rr.randrange(len(St))]})
            for kind in ('ripple', 'cla', 'csel'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    put('adder_chain', f'{kind}_{tag}_{i}', X154.rename(orig, f'x188:adder:{kind}:{tag}:{i}'), tag == 'sat')
    for n in (20, 30, 40, 50, 60):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_plain', X75.transform(raw, f'x188:ord:{n}'), False)
        put('ordering', f'{n}_renamed', V88.rename(raw, f'x188:ord:{n}:r'), False)
        if n <= 30:
            put('ordering', f'{n}_drop_pred', X75.transform(raw[:-n] + raw[-n + 1:], f'x188:ord:{n}:d'), True)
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
        for a in (('v7k11tao', 'v7j') if i % 2 == 0 else ('v7j', 'v7k11tao')):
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
        return dict(n=len(rs), both=sum(ok(r, 'v7k11tao') and ok(r, 'v7j') for r in rs), candidate_only=sum(ok(r, 'v7k11tao') and not ok(r, 'v7j') for r in rs),
                    comparator_only=sum(ok(r, 'v7j') and not ok(r, 'v7k11tao') for r in rs), neither=sum(not ok(r, 'v7k11tao') and not ok(r, 'v7j') for r in rs))
    s = dict(protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(), total=cell(rows),
             sat=cell([r for r in rows if r['truth'] is True]), unsat=cell([r for r in rows if r['truth'] is False]), unknown=cell([r for r in rows if r['truth'] is None]),
             by_family={f: cell([r for r in rows if r['family'] == f]) for f in sorted({r['family'] for r in rows})},
             wrong={a: sum(wrong(r, a) for r in rows) for a in ARMS},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ARMS},
             replay_failures=[(r['id'], a, r[a]['replay']) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             candidate_only=[r['id'] for r in rows if ok(r, 'v7k11tao') and not ok(r, 'v7j')],
             comparator_only=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7k11tao')],
             residual=[dict(id=r['id'], truth=r['truth'], sha256=r['sha256']) for r in rows if not ok(r, 'v7k11tao') and not ok(r, 'v7j')], rule=RULE)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'residual'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
