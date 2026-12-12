"""X98: a numbering-independent W116 recovery (measured alternative, after X92).

X92: 4 / 90 transformed totalizer_4_24 sources decline with `no home` in one
hole each, under every clause shuffle of that hole, so the failure follows
the variable numbering. Cause: W116's place_own places leftover variables one
at a time in index order, and each placement changes fits() for the next.
Here place_own decides every leftover variable's home on the same state and
applies the whole batch (repeated while it places any), as place_rest
already does; everything else is W116's recover verbatim. The rest of W116
(order, lemmas, classes, certificate) is unchanged and patched in at run time.
Inputs: X92's 240 transformed sources and 48 originals, cold 10 s, 2 jobs.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x98_batch_recovery W114DIR W24DIR WORKDIR
  python3 -m experiments.claude_x98_batch_recovery one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X98.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

import experiments.claude_w116_tree_recognition as W116
from experiments.claude_w116_tree_recognition import Decline

OUT = Path('experiments/results/x98-batch-recovery')


def recover(lits, local):
    """Returns nodes: id -> dict(kids=(a, b) | None, vars=[...], clauses=[...], leaves=[lit...]); and the root id."""
    node_of = {abs(l): ('L', abs(l)) for l in lits}
    nodes = {('L', abs(l)): dict(kids=None, vars=[abs(l)], clauses=[], leaves=[l], parent=None) for l in lits}
    cvars = [sorted({abs(l) for l in c}) for c in local]
    occ = defaultdict(list)
    for i, vs in enumerate(cvars):
        for v in vs:
            occ[v].append(i)
    unassigned = {v for vs in cvars for v in vs if v not in node_of}
    def dep(g):
        d = 0
        while nodes[g]['parent'] is not None:
            g, d = nodes[g]['parent'], d + 1
        return d

    def kids(X):
        return set(nodes[X]['kids'] or ())

    def near(X):
        par = nodes[X]['parent']
        if par is None:                                   # parent not formed yet: any parentless node may be the sibling
            return {g for g, d in nodes.items() if d['parent'] is None}
        return {X} | {par} | kids(par)

    def groups_of(v):
        gs = [{node_of[u] for u in cvars[i] if u != v and u in node_of} for i in occ[v]]
        return [g for g in gs if g]

    def fits(v, X):
        """Every clause of v has its other placed variables in X and X's children (X's own clause) or in X's
        parent, X's sibling and X (the parent's clause)."""
        return all(gs <= {X} | kids(X) or gs <= near(X) for gs in groups_of(v))

    def place_own():
        """A variable no claim took goes to node g when one of its clauses has every other variable assigned, in g or
        g's children, with at least one in a child (g's own clause, e.g. (-leaf, c_N, r_N[1])); all such
        clauses must agree on g. Clauses with children only (e.g. the totalizer's (-a_1, r_N[1])) count when
        together they mention both of g's children."""
        placed, batch = 0, []
        for v in sorted(unassigned):
            homes, cover = set(), defaultdict(set)
            for i in occ[v]:
                others = [u for u in cvars[i] if u != v]
                if not others or any(u not in node_of for u in others):
                    continue
                gs = {node_of[u] for u in others}
                for g in {nodes[x]['parent'] for x in gs} - {None}:
                    if g in gs and all(x == g or nodes[x]['parent'] == g for x in gs):
                        homes.add(g)
                    elif all(nodes[x]['parent'] == g for x in gs):
                        cover[g] |= gs
            homes |= {g for g, ks in cover.items() if ks == kids(g)}
            homes = {g for g in homes if fits(v, g)}
            if len(homes) == 1:
                batch.append((v, homes.pop()))
        for v, g in batch:                                # X98: all homes decided on the same state, then applied
            node_of[v] = g
            nodes[g]['vars'].append(v)
            unassigned.discard(v)
            placed += 1
        return placed

    def place_rest():
        """After every node exists. Candidates X: v fits X (above) and has at least one clause that is X's own
        (other variables in X and X's children). If the candidates lie on one root path, the deepest wins (a
        register defined from its own node's carry); otherwise their lowest common ancestor must be a candidate
        and wins (a register defined from both children). Repeated until all are placed."""
        def path(X):
            out = []
            while X is not None:
                out.append(X)
                X = nodes[X]['parent']
            return out
        while unassigned:
            best = []
            for v in sorted(unassigned):
                groups = groups_of(v)
                if not groups:
                    continue
                cand = [X for X in nodes if X[0] == 'N' and fits(v, X) and any(gs <= {X} | kids(X) for gs in groups)]
                if not cand:
                    raise Decline('no home')
                deep = max(cand, key=dep)
                if all(X in path(deep) for X in cand):
                    best.append((v, deep))
                    continue
                common = set(path(cand[0]))
                for X in cand[1:]:
                    common &= set(path(X))
                lca = max(common, key=dep) if common else None
                if lca in cand:
                    best.append((v, lca))
            if not best:
                raise Decline(f'{len(unassigned)} variables without a unique home')
            for v, g in best:
                node_of[v] = g
                nodes[g]['vars'].append(v)
                unassigned.discard(v)

    nid = 0
    while True:
        claims = defaultdict(set)
        for vs in cvars:
            groups = {node_of[v] for v in vs if v in node_of}
            U = [v for v in vs if v not in node_of]
            if len(groups) == 2 and U and all(nodes[g]['parent'] is None for g in groups):
                claims[frozenset(groups)].update(U)
        if not claims:
            if unassigned and place_own():
                continue
            break
        seen = {}
        for pair, U in claims.items():
            for v in U:
                if v in seen and seen[v] != pair:
                    raise Decline('ambiguous')
                seen[v] = pair
        for pair, U in claims.items():
            a, b = sorted(pair, key=lambda g: min(abs(l) for l in nodes[g]['leaves']))
            if nodes[a]['parent'] is not None or nodes[b]['parent'] is not None:
                raise Decline('ambiguous')
            nid += 1
            N = ('N', nid)
            nodes[N] = dict(kids=(a, b), vars=[], clauses=[], leaves=nodes[a]['leaves'] + nodes[b]['leaves'], parent=None)
            nodes[a]['parent'] = nodes[b]['parent'] = N
            for v in sorted(U):
                node_of[v] = N
                nodes[N]['vars'].append(v)
                unassigned.discard(v)
    place_rest()
    roots = [g for g, d in nodes.items() if d['parent'] is None]
    if len(roots) != 1:
        raise Decline(f'{len(roots)} roots')
    for i, vs in enumerate(cvars):                        # each clause belongs to the highest node it mentions
        gs = {node_of[v] for v in vs}
        top = [g for g in gs if nodes[g]['parent'] not in gs]
        if len(top) != 1:
            raise Decline('clause spans unrelated nodes')
        g = top[0]
        if any(node_of[v] != g and nodes[node_of[v]]['parent'] != g for v in vs):
            raise Decline('clause spans non-adjacent levels')
        if g[0] == 'L':
            raise Decline('clause on a leaf only')
        nodes[g]['clauses'].append(i)
    return nodes, roots[0]


def worker(cnf_path, outdir):
    W116.recover = recover
    W116.worker(cnf_path, outdir)


def call(cnf_path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x98_batch_recovery', 'one', str(cnf_path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    con = next((e for e in ev if e.get('step') == 'construct'), {})
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, stage=con.get('stage'), reason=con.get('reason'), classes=con.get('classes'),
               lines=con.get('proof_lines'), construct_cpu=con.get('step_cpu'))
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(w114, w24, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs98').mkdir(exist_ok=True)
    x92 = [json.loads(l) for l in open('experiments/results/x92-w116-renamed/run.jsonl')]
    dirs = dict(w114=w114, w24=w24)

    def one(r):
        p = (Path(dirs[r['panel']]) / 'src' / f"{r['id']}.cnf") if r['seed'] is None else work / 'src' / f"{r['panel']}_{r['id']}_{r['seed']}.cnf"
        return dict({k: r[k] for k in ('panel', 'id', 'name', 'truth', 'seed', 'sha256')}, x98=call(p, work / 'certs98'),
                    x92=dict(result=r['w116']['result'], stage=r['w116'].get('stage'), reason=r['w116'].get('reason')))
    rows = []
    with ThreadPoolExecutor(2) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, x92):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    ok = lambda r: r['x98']['result'] == 'certified'
    lab = lambda x: x['result'] if x['result'] != 'declined' else f"declined:{x.get('stage')}:{x.get('reason')}"
    s = dict(n=len(rows), certified=sum(ok(r) for r in rows), x92_certified=sum(r['x92']['result'] == 'certified' for r in rows),
             rejected=sum(r['x98']['result'] == 'rejected' for r in rows), wrong=sum(ok(r) and r['truth'] is True for r in rows),
             results=dict(Counter(lab(r['x98']) for r in rows)), x92_results=dict(Counter(lab(r['x92']) for r in rows)),
             x92_no_home=[(r['name'], r['seed'], lab(r['x98'])) for r in rows if (r['x92'].get('reason') or '') == 'no home'],
             gained=[(r['name'], r['seed']) for r in rows if ok(r) and r['x92']['result'] != 'certified'],
             lost=[(r['name'], r['seed'], lab(r['x98'])) for r in rows if not ok(r) and r['x92']['result'] == 'certified'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:4])
