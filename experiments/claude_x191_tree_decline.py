"""X191: a cheaper tree-route decline (v7jf): the 2 s v7j spends before its tree attempt declines on wphp_sinz_5_64.

AB5: on 02582 (wphp_sinz_5_64) v7j's tree stage costs 3.0 s and declines (v7: 1.0 s). Measured here (this module's
`profile`), the stage's CPU on 02582 is: xor_triples 0.29 s, X124's mixed-class check X60.holes_of 0.47 s + inv_key on
all 64 holes 1.59 s (to learn that there is one class), then inside tree() holes_of again 0.47 s, artificial_split
0.15 s and W116.construct 0.59 s (declines: 'no home').
v7jf = v7j (X125's worker) with two exact memoizations installed, nothing else changed:
  inv_key       memoized on an exact relabeling of the hole (variables renumbered by first occurrence in (lits, local),
                signs kept): two holes with the same relabeling are isomorphic by that renaming (pigeon literals onto
                pigeon literals), so inv_key, an isomorphism invariant, is equal; on 64 identical holes it runs once
  holes_of      X60.holes_of memoized per CNF object (v7j calls it on the same list in the X124 check, shape() and tree())
Both return exactly what the original returns, so every route makes the same decisions; certificates must be
byte-identical to v7j's (checked).
Inputs: W6's wphp_* family (all, from sources.json names) and fresh wphp sources (V62.wphp for sinz / totalizer,
V72.wphp for the others; k = 2..5, n = 64 / 96,
encodings sinz / totalizer / commander / order / bubble / adder, UNSAT and SAT, X75-transformed with seeds 'x191:...').
Paired v7jf vs v7j, 10 s CPU, arms alternating, 3 jobs; tree-stage route CPU from the workers' events; certificate
hashes compared; certificates re-verified (AA18.replay).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x191_tree_decline run W6DIR WORK
  python3 -m experiments.claude_x191_tree_decline one CNF TRUTH OUTDIR NAME   (v7jf worker)
Written by Opus (Claude Opus 5.5) for todo.md task X191.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/x191-tree-decline')
ARMS = {'v7jf': 'experiments.claude_x191_tree_decline', 'v7j': 'experiments.claude_x125_policy_v7i'}


def relabel(lits, local):
    m = {}

    def f(l):
        v = abs(l)
        if v not in m:
            m[v] = len(m) + 1
        return m[v] if l > 0 else -m[v]
    return tuple(f(l) for l in lits), tuple(tuple(f(l) for l in c) for c in local)


def install():
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x60_shape_classes as X60
    inv = P.inv_key
    memo = {}

    def inv_key(lits, local, rounds=3):
        k = (relabel(lits, local), rounds)
        if k not in memo:
            memo[k] = inv(lits, local, rounds)
        return memo[k]
    P.inv_key = inv_key
    base = X60.holes_of
    hm = {}

    def holes_of(cnf):
        k = id(cnf)
        if k not in hm or hm[k][0] is not cnf:
            hm[k] = (cnf, base(cnf))
        return hm[k][1]
    X60.holes_of = holes_of


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x125_policy_v7i as P
    P.worker(cnf_path, truth, outdir, name)


def fresh(d):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_w6_cold_union as W6
    (d / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    rng = random.Random('x191:fresh')
    for n in (64, 96):
        for enc in ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder'):
            k = rng.choice((2, 3, 4, 5))
            for sat in (False, True):
                sid = f"fresh_wphp_{enc}{'_sat' if sat else ''}_{k}_{n}"
                gen = V72.wphp if enc in V72.ENC else V62.wphp
                cnf = X75.transform(gen(k, n, sat, enc), f'x191:{sid}')
                p = d / 'src' / f'{sid}.cnf'
                p.write_text(W6.dimacs([list(c) for c in cnf]))
                items.append(dict(id=sid, name=sid, truth=sat, path=str(p)))
    return items


def run(w6, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    items = [dict(id=s['id'], name=s['aliases'][0]['name'], truth=s.get('truth'), path=str(Path(w6) / 'src' / f"{s['id']}.cnf"))
             for s in json.loads((Path(w6) / 'sources.json').read_text()) if s['aliases'][0]['name'].startswith('wphp_')]
    items += fresh(work)
    for it in items:
        it['sha256'] = hashlib.sha256(Path(it['path']).read_bytes()).hexdigest()
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def tree_cpu(att):
        return next((c for a, r, c in att if a.startswith('tree')), None)

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7jf', 'v7j') if i % 2 == 0 else ('v7j', 'v7jf')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            r['tree_cpu'] = tree_cpu(r['attempts'])
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f"{it['id']}__{a}")
                c = certs / f"{it['id']}__{a}.cert.json"
                m = certs / f"{it['id']}__{a}.model.json"
                art = c if c.exists() else m
                body = json.loads(art.read_text())
                if body.get('proof'):
                    body['proof_sha256'] = hashlib.sha256((certs / body['proof']).read_bytes()).hexdigest()
                    body.pop('proof')
                r['artifact_sha256'] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            row[a] = r
        return row
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], name=r['name'], **{a: (r[a]['result'], r[a]['route'], r[a]['cpu'], r[a]['tree_cpu']) for a in ARMS})), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    both_tree = [r for r in rows if r['v7jf']['tree_cpu'] is not None and r['v7j']['tree_cpu'] is not None]
    s = dict(n=len(rows), w6=sum(not r['id'].startswith('fresh') for r in rows), fresh=sum(r['id'].startswith('fresh') for r in rows),
             v7jf=sum(ok(r, 'v7jf') for r in rows), v7j=sum(ok(r, 'v7j') for r in rows),
             v7jf_only=[r['name'] for r in rows if ok(r, 'v7jf') and not ok(r, 'v7j')],
             v7j_only=[r['name'] for r in rows if ok(r, 'v7j') and not ok(r, 'v7jf')],
             wrong={a: sum(ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows) for a in ARMS},
             replay_failures=[(r['name'], a) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             artifact_identical=sum(ok(r, 'v7jf') and ok(r, 'v7j') and r['v7jf']['artifact_sha256'] == r['v7j']['artifact_sha256'] for r in rows),
             artifact_both=sum(ok(r, 'v7jf') and ok(r, 'v7j') for r in rows),
             route_changes=[(r['name'], r['v7j']['route'], r['v7jf']['route']) for r in rows if ok(r, 'v7jf') and ok(r, 'v7j') and r['v7jf']['route'] != r['v7j']['route']],
             tree_stage=dict(n=len(both_tree), v7j_total=round(sum(r['v7j']['tree_cpu'] for r in both_tree), 2), v7jf_total=round(sum(r['v7jf']['tree_cpu'] for r in both_tree), 2),
                             largest=sorted(((r['name'], r['v7j']['tree_cpu'], r['v7jf']['tree_cpu']) for r in both_tree), key=lambda x: -x[1])[:10]),
             total_cpu_both=dict(v7j=round(sum(r['v7j']['cpu'] for r in rows if ok(r, 'v7j') and ok(r, 'v7jf')), 1),
                                 v7jf=round(sum(r['v7jf']['cpu'] for r in rows if ok(r, 'v7j') and ok(r, 'v7jf')), 1)),
             max_cpu=dict(v7j=max(r['v7j']['cpu'] for r in rows if ok(r, 'v7j')), v7jf=max(r['v7jf']['cpu'] for r in rows if ok(r, 'v7jf'))))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
