"""X228: a seventh untouched panel at new sizes for v7k16 (X227; frozen first), with X207's v8 replay.

Candidate v7k16 (experiments/claude_x227_v7k16.py): one parse; ordering route; X204's direct drop_pred model; adder route
with a size-scaled recognition slice; then v7k15's chain. Comparator: v7j. Protocol as X225 (v8 replay).
Panel (generated only after `freeze`; seed prefix 'x228:' never used before; every byte string checked against the
earlier panels in PRIOR): 12 families at sizes no earlier panel used, 208 sources:
  shaped_hall   a = 325, rates 0.5 / 2, 6 UNSAT + 6 SAT each (24)
  planted3      n = 375 (12)
  php_mix       k = 2 / 3, n = 17 / 23, 5 each (20)
  parity        AA9 n = 130, verbatim / rowequiv, 7 each (14)
  mod3_onehot   X144 rowequiv n = 62 / 92, 5 each (10)
  mod5_onehot   X147 q = 5 rowequiv n = 54 / 84, 5 each (10)
  mod3_compact  X155 n = 100, verbatim / rowequiv, 5 each (10)
  mod5_compact  X161 n = 80, verbatim / rowequiv, 5 each (10)
  random3       n = 170 (ratio 4.26, truth unknown) and n = 138 (ratio 4.0), 25 each (50)
  adder_chain   ripple / CLA / carry-select, s = 9 / 10, t = 80, UNSAT / SAT, X154-renamed, 2 each (24)
  ordering      V43 n = 125 / 130 X75-transformed and V88-renamed; n = 80 / 120 one predecessor clause dropped (SAT) (6)
  wphp          six encodings, n = 68 UNSAT + SAT and n = 92 UNSAT, X75-transformed (18)
Survival rule (frozen): candidate-only > 0 with comparator-only = 0, 0 wrong, 0 rejected, 0 replay failures (v8 replay).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x228_heldout7 freeze
  python3 -m experiments.claude_x228_heldout7 run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X228.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x228-heldout7')
PROTOCOL = OUT / 'protocol.json'
ARMS = {'v7k16': 'experiments.claude_x227_v7k16', 'v7j': 'experiments.claude_x125_policy_v7i'}
FILES = ['experiments/claude_x228_heldout7.py', 'experiments/claude_x227_v7k16.py', 'experiments/claude_x225_v7k15.py', 'experiments/claude_x204_drop_pred.py', 'experiments/claude_v93_cdcl_slice.py', 'experiments/claude_x162_other_adders.py', 'experiments/claude_x220_probsat_first.py', 'experiments/claude_x222_ordering_index.py',
         'verifier/verify_certificate_v10.py', 'verifier/verify_certificate_v9.py', 'experiments/claude_x214_v7k14.py', 'experiments/claude_x213_family_pre.py', 'experiments/claude_x208_family_proof.py',
         'experiments/claude_x210_multi_transport.py', 'experiments/claude_x206_hole_transport.py', 'experiments/claude_x212_tight_gate.py', 'experiments/claude_x209_v7k13.py', 'experiments/claude_x204_drop_pred.py',
         'experiments/claude_x207_replay_v8.py', 'experiments/claude_x151_matching_search.py', 'experiments/claude_x201_v7k12.py', 'experiments/claude_x195_heldout2.py', 'experiments/claude_x188_heldout.py', 'experiments/claude_x191_tree_decline.py',
         'experiments/claude_x192_ordering_kind.py', 'experiments/claude_x198_local_probing.py', 'experiments/claude_x190_end_candidates.py', 'experiments/claude_x150_adder_route.py', 'verifier/verify_certificate_v8.py', 'experiments/claude_x185_ordering_route.py', 'experiments/claude_x187_gate_budget.py',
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
         'experiments/results/x193-hall-cdcl/run.jsonl', 'experiments/results/x189-cdcl-first/paired.jsonl',
         'experiments/results/x195-heldout2/run.jsonl', 'experiments/results/x199-wphp-stages/run.jsonl', 'experiments/results/x203-adder-route/run.jsonl',
         'experiments/results/x204-drop-pred/run.jsonl', 'experiments/results/x206-hole-transport/run.jsonl', 'experiments/results/x197-restarts/run.jsonl',
         'experiments/results/x202-heldout3/run.jsonl', 'experiments/results/x209-v7k13/run.jsonl', 'experiments/results/x212-tight-gate/run.jsonl',
         'experiments/results/x200-hall-slot/run.jsonl', 'experiments/results/x196-narrow-cdcl/run.jsonl',
         'experiments/results/x211-heldout4/run.jsonl', 'experiments/results/x213-family-pre/run.jsonl', 'experiments/results/x216-hole-table/run.jsonl',
         'experiments/results/x219-planted-large/run.jsonl', 'experiments/results/x210-multi-transport/run.jsonl', 'experiments/results/x208-family-proof/run.jsonl',
         'experiments/results/x215-heldout5/run.jsonl', 'experiments/results/x220-probsat-first/run.jsonl', 'experiments/results/x223-planted-dense/run.jsonl',
         'experiments/results/x224-bubble-proofs/run.jsonl', 'experiments/results/x217-rate2/run.jsonl',
         'experiments/results/x225-heldout6/run.jsonl', 'experiments/results/x227-v7k16/run.jsonl']
RULE = ('Reported, not tuned: nothing is changed after generation. Survival = candidate-only > 0 with comparator-only = 0, '
        '0 wrong, 0 rejected, 0 replay failures, on the panel taken together.')


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X228', candidate='v7k16 (X227) = one parse -> ordering -> direct drop_pred -> adder (recognition slice clauses/2,500 in [1, 4] s) -> v7k15 chain', replay='X207 v8 replay',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}, seed_prefix='x228:', rule=RULE), indent=1))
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
    rng = random.Random('x228:hall')
    for r in (0.5, 2):
        for i in range(6):
            L, Rr, E = V52.planted(rng, 325, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            put('shaped_hall', f'unsat_325_{r}_{i}', raw + V54.noise(rng, len(var), round(r * 325)), False)
            raw, var, model = V54.sat_instance(rng, 325)
            put('shaped_hall', f'sat_325_{r}_{i}', raw + V54.noise(rng, len(var), round(r * 325), model), True)
    for i in range(12):
        put('planted3', f'375_{i}', X120.planted(375, f'x228:planted:375:{i}'), True)
    encs = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
    for k in (2, 3):
        for n in (17, 23):
            for i in range(5):
                rr = random.Random(f'x228:php:{k}:{n}:{i}')
                put('php_mix', f'{k}_{n}_{i}', X75.transform(X58.php(k, n, [rr.choice(encs) for _ in range(n)]), rr.randrange(10 ** 9)), False)
    for i in range(7):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = AA9.instance(130, f'x228:aa9:130:{i}:{kind}', kind)
            put('parity', f'130_{i}_{kind}', cnf, truth)
    for n in (62, 92):
        for i in range(5):
            cnf, truth = X144.instance(n, f'x228:x144:{n}:{i}', 'rowequiv')
            put('mod3_onehot', f'{n}_{i}', cnf, truth)
    for n in (54, 84):
        for i in range(5):
            cnf, truth = X147.instance(n, 5, f'x228:x147:{n}:{i}', 'rowequiv')
            put('mod5_onehot', f'{n}_{i}', cnf, truth)
    for i in range(5):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = X155.instance(100, f'x228:x155:{i}:{kind}', kind)
            put('mod3_compact', f'100_{i}_{kind}', cnf, truth)
            cnf, truth = X161.instance(80, f'x228:x161:{i}:{kind}', kind)
            put('mod5_compact', f'80_{i}_{kind}', cnf, truth)
    for n, ratio in ((170, 4.26), (138, 4.0)):
        for i in range(25):
            rr = random.Random(f'x228:rand:{n}:{i}')
            put('random3', f'{n}_{i}', [tuple(v if rr.random() < 0.5 else -v for v in rr.sample(range(1, n + 1), 3)) for _ in range(round(ratio * n))], None)
    for s, t in ((9, 80), (10, 80)):
        St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)})
        rr = random.Random(f'x228:adder:{s}')
        for i in range(2):
            Ru = sorted(set(St) | set(rr.sample([v for v in range(2 ** s) if v not in St], 3)))
            Rs = sorted(set(Ru) - {St[rr.randrange(len(St))]})
            for kind in ('ripple', 'cla', 'csel'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    put('adder_chain', f'{kind}_{s}_{tag}_{i}', X154.rename(orig, f'x228:adder:{kind}:{s}:{tag}:{i}'), tag == 'sat')
    for n in (125, 130):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_transformed', X75.transform(raw, f'x228:ord:{n}'), False)
        put('ordering', f'{n}_renamed', V88.rename(raw, f'x228:ord:{n}:r'), False)
    for n in (80, 120):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_drop_pred', X75.transform(raw[:-n] + raw[-n + 1:], f'x228:ord:{n}:d'), True)
    for enc in encs:
        gen = V72.wphp if enc in V72.ENC else V62.wphp
        k = random.Random(f'x228:wphp:{enc}').choice((2, 3, 4))
        for sat in (False, True):
            put('wphp', f"{enc}{'_sat' if sat else ''}_{k}_68", X75.transform(gen(k, 68, sat, enc), f'x228:wphp:{enc}:{sat}:68'), sat)
        put('wphp', f'{enc}_{k}_92', X75.transform(gen(k, 92, False, enc), f'x228:wphp:{enc}:92'), False)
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
    import experiments.claude_x207_replay_v8 as AA18                  # X207: the v8 replay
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
        for a in (('v7k16', 'v7j') if i % 2 == 0 else ('v7j', 'v7k16')):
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
        return dict(n=len(rs), both=sum(ok(r, 'v7k16') and ok(r, 'v7j') for r in rs), candidate_only=sum(ok(r, 'v7k16') and not ok(r, 'v7j') for r in rs),
                    comparator_only=sum(ok(r, 'v7j') and not ok(r, 'v7k16') for r in rs), neither=sum(not ok(r, 'v7k16') and not ok(r, 'v7j') for r in rs))
    s = dict(protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(), total=cell(rows),
             sat=cell([r for r in rows if r['truth'] is True]), unsat=cell([r for r in rows if r['truth'] is False]), unknown=cell([r for r in rows if r['truth'] is None]),
             by_family={f: cell([r for r in rows if r['family'] == f]) for f in sorted({r['family'] for r in rows})},
             wrong={a: sum(wrong(r, a) for r in rows) for a in ARMS},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ARMS},
             replay_failures=[(r['id'], a, r[a]['replay']) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             candidate_only=[r['id'] for r in rows if ok(r, 'v7k16') and not ok(r, 'v7j')],
             comparator_only=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7k16')],
             residual=[dict(id=r['id'], truth=r['truth'], sha256=r['sha256']) for r in rows if not ok(r, 'v7k16') and not ok(r, 'v7j')], rule=RULE)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'residual'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
