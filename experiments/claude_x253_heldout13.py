"""X253: a thirteenth untouched panel at new sizes for v7k23 (frozen first), 3 jobs, v11 replay.

Candidate v7k23 (experiments/claude_x257_cdcl_first.py, its worker v7k22c): v7k22 (X250) + X257's CDCL-first plan on
threshold random 3-CNF (pure 3-CNF, clauses / variables >= 4.1, random gate fired). Comparator: v7j. Protocol as X250.
(The row's three seed streams per family are covered by the generator's per-item seeds, 'x253:<family>:<size>:<i>'.)
Panel (generated only after `freeze`; seed prefix 'x253:' never used before; every byte string checked against the
earlier panels and grids in PRIOR): 12 families at sizes no earlier panel used, 208 sources:
  shaped_hall   (rate, a) = (0.5, 400), (2, 245), (2, 345), 4 UNSAT + 4 SAT each (24)
  planted3      n = 525 (12)
  php_mix       k = 2 / 3, n = 9 / 35, 5 each (20)
  parity        AA9 n = 230, verbatim / rowequiv, 7 each (14)
  mod3_onehot   X144 rowequiv n = 84 / 112, 5 each (10)
  mod5_onehot   X147 q = 5 rowequiv n = 64 / 98, 5 each (10)
  mod3_compact  X155 n = 160, verbatim / rowequiv, 5 each (10)
  mod5_compact  X161 n = 140, verbatim / rowequiv, 5 each (10)
  random3       n = 200 (ratio 4.26, truth unknown) and n = 164 (ratio 4.0), 25 each (50)
  adder_chain   ripple / CLA / carry-select, s = 10 / 14, t = 120, UNSAT / SAT, one plain and one X154-renamed each (24)
  ordering      V43 n = 52 / 160 X75-transformed and V88-renamed; n = 155 / 160 one predecessor clause dropped (SAT) (6)
  wphp          six encodings, n = 20 UNSAT + SAT and n = 116 UNSAT, X75-transformed (18)
Survival rule (frozen): candidate-only > 0 with comparator-only = 0, 0 wrong, 0 rejected, 0 replay failures (v11 replay).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x253_heldout13 freeze
  python3 -m experiments.claude_x253_heldout13 run WORK 3
Written by Opus (Claude Opus 5.5) for todo.md task X253.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x253-heldout13')
PROTOCOL = OUT / 'protocol.json'
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7j': 'experiments.claude_x125_policy_v7i'}
FILES = ['experiments/claude_x253_heldout13.py', 'experiments/claude_x257_cdcl_first.py', 'experiments/claude_x248_gate_slice.py', 'experiments/claude_x247_v7k21.py', 'experiments/claude_x241_csp_wdeg.py', 'experiments/claude_x236_hall_csp_route.py', 'experiments/claude_x230_hall_csp.py', 'experiments/claude_x243_v7k20.py', 'experiments/claude_x233_v67_share.py', 'experiments/claude_x1_one_clock.py', 'experiments/claude_x240_v7k19.py', 'experiments/claude_x238b_v7k18b.py', 'experiments/claude_x198_local_probing.py', 'experiments/claude_x190_end_candidates.py', 'experiments/claude_x234_chain_cert.py', 'verifier/verify_certificate_v11.py', 'experiments/claude_aa5_reachable_table.py', 'experiments/claude_x237_v7k17.py', 'experiments/claude_x236_hall_csp_route.py', 'experiments/claude_x230_hall_csp.py', 'experiments/claude_x226_shared_gates.py', 'experiments/claude_x227_v7k16.py', 'experiments/claude_x225_v7k15.py', 'experiments/claude_x204_drop_pred.py', 'experiments/claude_v93_cdcl_slice.py', 'experiments/claude_x162_other_adders.py', 'experiments/claude_x220_probsat_first.py', 'experiments/claude_x222_ordering_index.py',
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
         'experiments/results/x225-heldout6/run.jsonl', 'experiments/results/x227-v7k16/run.jsonl',
         'experiments/results/x228-heldout7/run.jsonl', 'experiments/results/x236-hall-csp-route/full/run.jsonl', 'experiments/results/x236-hall-csp-route/v7k17h.jsonl',
         'experiments/results/x237-heldout8/run.jsonl', 'experiments/results/x229-adder-bound/run.jsonl', 'experiments/results/x234-chain-cert/run.jsonl', 'experiments/results/x230-hall-csp/run.jsonl',
         'experiments/results/x239-heldout9/run.jsonl', 'experiments/results/x238-v7k18a/run.jsonl', 'experiments/results/x238-v7k18a/b/run.jsonl', 'experiments/results/x235-csel-recognition/run.jsonl', 'experiments/results/x240-v7k19/pair.jsonl',
         'experiments/results/x240-heldout10/run.jsonl', 'experiments/results/x233-v67-share/run.jsonl', 'experiments/results/x232-bubble-pre/panels.jsonl', 'experiments/results/x231-php3-frontier/run.jsonl',
         'experiments/results/x243-heldout11/j3/run.jsonl', 'experiments/results/x241-csp-wdeg/run.jsonl', 'experiments/results/x242-ordering-bound/run.jsonl', 'experiments/results/x246-wphp-stops/run.jsonl',
         'experiments/results/x247-v7k21/run.jsonl', 'experiments/results/x248-gate-slice/panels.jsonl', 'experiments/results/x249-shape-first/panels.jsonl',
         'experiments/results/x250-heldout12/j3/run.jsonl', 'experiments/results/x252-random-truth/run.jsonl', 'experiments/results/x257-cdcl-first/run.jsonl']
RULE = ('Reported, not tuned: nothing is changed after generation. Survival = candidate-only > 0 with comparator-only = 0, '
        '0 wrong, 0 rejected, 0 replay failures, on the panel taken together.')


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X253', candidate='v7k23 = v7k22 (X250) + X257 CDCL first on threshold random 3-CNF (ratio >= 4.1, pure 3-CNF, random gate)', replay_verifier='verifier/verify_certificate_v11.py', replay='X207 v8 replay',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}, seed_prefix='x253:', rule=RULE), indent=1))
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
    rng = random.Random('x253:hall')
    for r, a in ((0.5, 400), (2, 245), (2, 345)):
        for i in range(4):
            L, Rr, E = V52.planted(rng, a, 1)
            raw, var = V52.matching_cnf(L, Rr, E)
            put('shaped_hall', f'unsat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a)), False)
            raw, var, model = V54.sat_instance(rng, a)
            put('shaped_hall', f'sat_{a}_{r}_{i}', raw + V54.noise(rng, len(var), round(r * a), model), True)
    for i in range(12):
        put('planted3', f'525_{i}', X120.planted(525, f'x253:planted:525:{i}'), True)
    encs = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
    for k in (2, 3):
        for n in (9, 35):
            for i in range(5):
                rr = random.Random(f'x253:php:{k}:{n}:{i}')
                put('php_mix', f'{k}_{n}_{i}', X75.transform(X58.php(k, n, [rr.choice(encs) for _ in range(n)]), rr.randrange(10 ** 9)), False)
    for i in range(7):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = AA9.instance(230, f'x253:aa9:230:{i}:{kind}', kind)
            put('parity', f'230_{i}_{kind}', cnf, truth)
    for n in (84, 112):
        for i in range(5):
            cnf, truth = X144.instance(n, f'x253:x144:{n}:{i}', 'rowequiv')
            put('mod3_onehot', f'{n}_{i}', cnf, truth)
    for n in (64, 98):
        for i in range(5):
            cnf, truth = X147.instance(n, 5, f'x253:x147:{n}:{i}', 'rowequiv')
            put('mod5_onehot', f'{n}_{i}', cnf, truth)
    for i in range(5):
        for kind in ('verbatim', 'rowequiv'):
            cnf, truth = X155.instance(160, f'x253:x155:{i}:{kind}', kind)
            put('mod3_compact', f'160_{i}_{kind}', cnf, truth)
            cnf, truth = X161.instance(140, f'x253:x161:{i}:{kind}', kind)
            put('mod5_compact', f'140_{i}_{kind}', cnf, truth)
    for n, ratio in ((200, 4.26), (164, 4.0)):
        for i in range(25):
            rr = random.Random(f'x253:rand:{n}:{i}')
            put('random3', f'{n}_{i}', [tuple(v if rr.random() < 0.5 else -v for v in rr.sample(range(1, n + 1), 3)) for _ in range(round(ratio * n))], None)
    for s, t in ((10, 120), (14, 120)):
        St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)})
        rr = random.Random(f'x253:adder:{s}')
        for i in range(2):
            Ru = sorted(set(St) | set(rr.sample([v for v in range(2 ** s) if v not in St], 3)))
            Rs = sorted(set(Ru) - {St[rr.randrange(len(St))]})
            for kind in ('ripple', 'cla', 'csel'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    put('adder_chain', f"{kind}_{s}_{tag}_{'plain' if i == 0 else 'renamed'}", orig if i == 0 else X154.rename(orig, f'x253:adder:{kind}:{s}:{tag}:{i}'), tag == 'sat')
    for n in (52, 160):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_transformed', X75.transform(raw, f'x253:ord:{n}'), False)
        put('ordering', f'{n}_renamed', V88.rename(raw, f'x253:ord:{n}:r'), False)
    for n in (155, 160):
        raw = [tuple(c) for c in V43.ordering(n)]
        put('ordering', f'{n}_drop_pred', X75.transform(raw[:-n] + raw[-n + 1:], f'x253:ord:{n}:d'), True)
    for enc in encs:
        gen = V72.wphp if enc in V72.ENC else V62.wphp
        k = random.Random(f'x253:wphp:{enc}').choice((2, 3, 4))
        for sat in (False, True):
            put('wphp', f"{enc}{'_sat' if sat else ''}_{k}_20", X75.transform(gen(k, 20, sat, enc), f'x253:wphp:{enc}:{sat}:20'), sat)
        put('wphp', f'{enc}_{k}_116', X75.transform(gen(k, 116, False, enc), f'x253:wphp:{enc}:116'), False)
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


def run(work, jobs=3):
    global OUT
    base_out = OUT
    import experiments.claude_x207_replay_v8 as AA18                  # X207's replay, with verifier v11 (delegates to v10 / v9 / v8)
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
        for a in (('v7k23', 'v7j') if i % 2 == 0 else ('v7j', 'v7k23')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f"{it['id']}__{a}", verifier='verifier/verify_certificate_v11.py')
            res[a] = r
        return dict(it, **res)
    rows = []
    OUT = base_out / f'j{jobs}'
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(jobs) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], truth=row['truth'], **{a: (row[a]['result'], row[a]['route'], row[a]['cpu'], row[a].get('replay')) for a in ARMS})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    wrong = lambda r, a: ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth']

    def cell(rs):
        return dict(n=len(rs), both=sum(ok(r, 'v7k23') and ok(r, 'v7j') for r in rs), candidate_only=sum(ok(r, 'v7k23') and not ok(r, 'v7j') for r in rs),
                    comparator_only=sum(ok(r, 'v7j') and not ok(r, 'v7k23') for r in rs), neither=sum(not ok(r, 'v7k23') and not ok(r, 'v7j') for r in rs))
    s = dict(protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(), total=cell(rows),
             sat=cell([r for r in rows if r['truth'] is True]), unsat=cell([r for r in rows if r['truth'] is False]), unknown=cell([r for r in rows if r['truth'] is None]),
             by_family={f: cell([r for r in rows if r['family'] == f]) for f in sorted({r['family'] for r in rows})},
             wrong={a: sum(wrong(r, a) for r in rows) for a in ARMS},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ARMS},
             replay_failures=[(r['id'], a, r[a]['replay']) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             candidate_only=[r['id'] for r in rows if ok(r, 'v7k23') and not ok(r, 'v7j')],
             comparator_only=[r['id'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7k23')],
             residual=[dict(id=r['id'], truth=r['truth'], sha256=r['sha256']) for r in rows if not ok(r, 'v7k23') and not ok(r, 'v7j')], rule=RULE)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'residual'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)
