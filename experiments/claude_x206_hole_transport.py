"""X206: renaming-invariant pigeon routes for wphp: order one hole canonically and transport the order to the others.

X199: under X75's signed renaming and clause shuffle, X46's construct route declines every wphp source (it compares
clause keys with the regenerated original's variable numbers), so the canonical tree / shape routes take over; at n = 96
their canonical ordering of every hole (X87 / X103 order_hole) runs out of the slice. Measured here (`profile`):
sinz_2_96 transformed, 96 holes of 958 local clauses: ordering 4.72 s, class proof (X73.construct 'tree') 4.68 s;
commander_2_96: ordering 9.28 s, class proof 1.85 s; all 96 holes form one class.
fast_order(holes, fam): X87.order_hole on the first hole only; for every other hole an isomorphism to it is built
  pigeon literals   the first hole's ordered pigeon literals give a pigeon sequence (pigeon = the pigeon clause holding
                    the literal); the other hole's literal of the same pigeon takes the same position (pigeon identity
                    survives any renaming)
  auxiliaries       first hole's clauses with exactly one unmapped literal are matched to the other hole's clauses of the
                    same length that contain all the mapped literals and one unmapped variable; a unique candidate maps
                    it; repeated until nothing changes
  check             the mapped clause list must be exactly the other hole's clause multiset (else that hole falls back to
                    X87.order_hole)
  The transported hole has the same canon_signed form as the first one by construction, so v4's class references apply
  (the certificate is still checked by verifier v4).
v7jt = v7jf (v7j + X191's memoizations) with X87.order_hole calls on a hole list replaced by fast_order (the tree and
shape routes' canonical-ordering loops).
Measured: ordering CPU and fallbacks per source (X199's transformed sources), and v7jt vs v7jf on X199's 72 wphp sources
and X191's 24 fresh ones, 10 s CPU, certificates replayed.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x206_hole_transport run X199WORK X191WORK WORK
  python3 -m experiments.claude_x206_hole_transport one CNF TRUTH OUTDIR NAME   (v7jt worker)
Written by Opus (Claude Opus 5.5) for todo.md task X206.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x206-hole-transport')
STATS = Counter()


def transport(lits0, local0, hole, pig_of):
    lit_of_pig = {}
    for l in hole['lits']:
        p = pig_of.get(l)
        if p is None or p in lit_of_pig:
            return None
        lit_of_pig[p] = l
    f = {}
    for l0 in lits0:
        l = lit_of_pig.get(pig_of.get(l0))
        if l is None:
            return None
        f[l0], f[-l0] = l, -l
    tgt = [tuple(c) for c in hole['local']]
    occ = defaultdict(list)
    for i, c in enumerate(tgt):
        for l in c:
            occ[l].append(i)
    mapped_t = {abs(l) for l in f.values()}
    todo = [tuple(c) for c in local0]
    by_var = defaultdict(list)                        # worklist: a clause is examined when one of its variables maps
    for i, c in enumerate(todo):
        for l in c:
            by_var[abs(l)].append(i)
    queue = list(range(len(todo)))
    pending, progress = [], False
    while queue or (pending and progress):
        if not queue:                                 # ambiguous clauses are retried only after a round with progress
            queue, pending, progress = pending, [], False
        i = queue.pop()
        c = todo[i]
        un = [l for l in c if l not in f]
        if len(un) != 1:
            continue
        known = [f[l] for l in c if l in f]
        if not known:
            continue
        cands = set()
        for j in occ[known[0]]:
            cl = tgt[j]
            if len(cl) == len(c) and all(k in cl for k in known):
                rest = [l for l in cl if l not in known]
                if len(rest) == 1 and abs(rest[0]) not in mapped_t:
                    cands.add(rest[0])
        if len(cands) == 1:
            u, t = un[0], cands.pop()
            f[u], f[-u] = t, -t
            mapped_t.add(abs(t))
            queue.extend(by_var[abs(u)])
            progress = True
        elif len(cands) > 1:
            pending.append(i)
    if any(l not in f for c in todo for l in c):
        return None
    loc = [tuple(f[l] for l in c) for c in todo]
    if Counter(tuple(sorted(c)) for c in loc) != Counter(tuple(sorted(c)) for c in tgt):
        return None
    return [f[l] for l in lits0], [list(c) for c in loc]


def fast_order(holes, fam, order_hole, st, kn):
    pig_of = {l: i for i, c in enumerate(fam) for l in c}
    if not holes:
        return []
    lits0, local0 = order_hole(holes[0]['lits'], holes[0]['local'], st, kn)
    out = [dict(lits=list(lits0), local=[list(c) for c in local0])]
    for h in holes[1:]:
        r = transport(lits0, local0, h, pig_of)
        if r is None:
            STATS['fallback'] += 1
            a, b = order_hole(h['lits'], h['local'], st, kn)
            out.append(dict(lits=list(a), local=[list(c) for c in b]))
        else:
            STATS['transported'] += 1
            out.append(dict(lits=r[0], local=r[1]))
    return out


def install():
    """v7jt: X191's memoizations, then X87.order_hole calls on the holes of the current CNF are served from fast_order
    (computed once per hole list: the canonical order of the first hole, transported to the others)."""
    import experiments.claude_x191_tree_decline as X191
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x103_target_cells as X87
    X191.install()
    memo_holes = X60.holes_of
    last = {}

    def holes_of(cnf):
        fam, holes = memo_holes(cnf)
        last['fam'], last['holes'] = fam, holes
        return fam, holes
    X60.holes_of = holes_of
    base = X87.order_hole
    served = {}

    def order_hole(lits, local, stats, known=None):
        holes = last.get('holes')
        if holes:
            idx = next((i for i, h in enumerate(holes) if h['local'] is local), None)
            if idx is not None:
                key = id(holes)
                if key not in served:
                    served.clear()
                    served[key] = fast_order(holes, last['fam'], base, stats, known)
                h = served[key][idx]
                return h['lits'], h['local']
        return base(lits, local, stats, known)
    X87.order_hole = order_hole


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x125_policy_v7i as P
    P.worker(cnf_path, truth, outdir, name)


def run(x199work, x191work, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    from concurrent.futures import ThreadPoolExecutor
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for r in map(json.loads, open('experiments/results/x199-wphp-stages/run.jsonl')):
        items.append(dict(id=f"x199_{r['id']}", form=r['form'], n=r['n'], sat=r['sat'], path=str(Path(x199work) / 'src' / f"{r['id']}.cnf"), sha256=r['sha256']))
    for r in map(json.loads, open('experiments/results/x191-tree-decline/run.jsonl')):
        if r['id'].startswith('fresh'):
            items.append(dict(id=f"x191_{r['id']}", form='transformed', n=int(r['id'].rsplit('_', 1)[1]), sat='_sat_' in r['id'], path=str(Path(x191work) / 'src' / f"{r['id']}.cnf"), sha256=r['sha256']))
    import hashlib
    for it in items:
        assert hashlib.sha256(Path(it['path']).read_bytes()).hexdigest() == it['sha256'], it['id']
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    arms = {'v7jt': 'experiments.claude_x206_hole_transport', 'v7jf': 'experiments.claude_x191_tree_decline'}

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7jt', 'v7jf') if i % 2 == 0 else ('v7jf', 'v7jt')):
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f"{it['id']}__{a}")
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    ok = lambda r, a: r[a]['result'] == 'certified'
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    s = dict(n=len(rows), v7jt=sum(ok(r, 'v7jt') for r in rows), v7jf=sum(ok(r, 'v7jf') for r in rows),
             v7jt_only=[r['id'] for r in rows if ok(r, 'v7jt') and not ok(r, 'v7jf')], v7jf_only=[r['id'] for r in rows if ok(r, 'v7jf') and not ok(r, 'v7jt')],
             wrong=sum(ok(r, a) and ans(r, a) is not None and ans(r, a) != r['sat'] for r in rows for a in arms),
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             by_cell={f'{form}/{n}/{"sat" if sat else "unsat"}': {a: sum(ok(r, a) for r in rows if (r['form'], r['n'], r['sat']) == (form, n, sat)) for a in arms}
                      | dict(n=sum(1 for r in rows if (r['form'], r['n'], r['sat']) == (form, n, sat)))
                      for form, n, sat in sorted({(r['form'], r['n'], r['sat']) for r in rows})})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        worker(*sys.argv[2:6])
