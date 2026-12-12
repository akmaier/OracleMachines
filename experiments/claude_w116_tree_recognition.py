"""W116: recover a hole's encoding tree from its clauses and emit tree-counter node lemmas (after W114 / X84).

X84: with the generator's registers supplied, W111's explicit tree-counter
proof certifies all 30 W114 modulo-totalizer sources within 10 s; the
missing part is recognition. Here, blind (no generator labels, no signs):
  1. Tree. Leaves are the hole's literals. Bottom-up: an unassigned
     auxiliary variable that occurs in a clause together with variables of
     exactly two parentless nodes A, B (and no other assigned variable)
     belongs to the new node N = A + B; then N's set is closed under
     clauses whose assigned variables lie in N, A or B. Declined if a
     variable is claimed by two pairs, if anything stays unassigned, or if
     more than one root remains.
  2. Order. Every node must split its leaves into sizes {floor, ceil}; the
     smaller child is put left, so the in-order leaves give the verifier's
     balanced split (tree_at_least). Otherwise declined ('unbalanced').
  3. Lemmas. N's outputs S = its variables that occur in its parent's
     clauses (root: all). For each verifier register R_N[v] and each full
     assignment s of S, the lemma (-R_N[v] v -s) is kept if W92's UP-guided
     branching over the children's outputs and N's other variables closes
     it (dry run first, nothing emitted on failure); kept cubes are then
     shortened greedily (drop a literal while the dry run still closes).
     Results are cached per node shape (canonical signed form of the node's
     clauses), so a shape is searched once.
  4. Final: the empty clause by branching on the root's outputs.
Certificate: one carrier per shape class (X60 / X73 classes, v4
canon_signed), the carrier's literals reordered as recovered, class
members reordered by the same positions and given as signed refs
(oracle-cert-4, verifier/verify_certificate_v4.py).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_w116_tree_recognition W114DIR W94DIR W24DIR
  python3 -m experiments.claude_w116_tree_recognition one CNF OUTDIR   (worker, cold 10 s)
Written by Opus (Claude Opus 5.5) for todo.md task W116.
"""
from collections import defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import sys

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w116-tree-recognition')


class Decline(Exception):
    pass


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
        placed = 0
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
                g = homes.pop()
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


def order(nodes, root):
    """Puts the smaller child left; returns the in-order leaves, or declines if a split is not {floor, ceil}."""
    out = []

    def walk(g):
        d = nodes[g]
        if d['kids'] is None:
            out.append(d['leaves'][0])
            return
        a, b = d['kids']
        la, lb = len(nodes[a]['leaves']), len(nodes[b]['leaves'])
        if abs(la - lb) > 1:
            raise Decline('unbalanced')
        if la > lb:
            a, b = b, a
        d['kids'] = (a, b)
        walk(a)
        walk(b)
    walk(root)
    return out


def outputs(nodes, local, g):
    d = nodes[g]
    if d['kids'] is None:
        return list(d['vars'])
    if d['parent'] is None:
        return list(d['vars'])
    pc = {abs(l) for i in nodes[d['parent']]['clauses'] for l in local[i]}
    return [v for v in d['vars'] if v in pc]


def shape_key(nodes, local, g, S, inner, kidsout):
    """Canonical signed form of node g's clauses over (kids' outputs, S, inner) positions; each variable's sign is
    normalized to its first occurrence in g's clauses. Returns (key, sign)."""
    pos = {v: i for i, v in enumerate(kidsout + S + inner)}
    sgn = {}
    for i in nodes[g]['clauses']:
        for l in local[i]:
            sgn.setdefault(abs(l), 1 if l > 0 else -1)
    rows = sorted(tuple(sorted((pos[abs(l)] + 1) * (1 if l > 0 else -1) * sgn[abs(l)] for l in local[i])) for i in nodes[g]['clauses'])
    return (len(kidsout), len(S), len(inner), tuple(rows)), sgn


def proof(lits, local, k, mode='monotone'):
    """Node lemmas found and emitted on each node's gadget: its own clauses, its children's lemmas and the
    verifier's tree clauses linking R_N to R_A, R_B (plus the root unit). Every gadget clause is in the
    verifier's hole problem or an earlier line, so each line is RUP there too."""
    nodes, root = recover(lits, local)
    leaves = order(nodes, root)
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
    import experiments.claude_w89_adder_tree_counter as W89
    R = W89.tree_registers(list(leaves), c, top)
    lines, cache, keys, lemmas = [], {}, {('sgn', abs(l)): (1 if l > 0 else -1) for l in lits}, {}
    stats = dict(nodes=0, shapes=0, dry=0, replayed=0)

    def tree_clauses(A, B, r):                            # as verifier tree_at_least for one node
        out = []
        for i in range(len(A) + 1):
            for j in range(len(B) + 1):
                n = i + j + 1
                if n <= len(r):
                    cl = [-r[n - 1]] + ([A[i]] if i < len(A) else []) + ([B[j]] if j < len(B) else [])
                    if len(cl) > 1:
                        out.append(cl)
        return out

    def closes(rup, target, bits):
        stats['dry'] += 1

        def rec(sigma):
            cl = target + [-l for l in sigma]
            if rup.implied(cl):
                return True
            if len(sigma) == len(bits):
                return False
            return rec(sigma + [bits[len(sigma)]]) and rec(sigma + [-bits[len(sigma)]])
        return rec([])

    def emit(rup, target, bits, out):
        def rec(sigma):
            cl = target + [-l for l in sigma]
            if rup.implied(cl):
                rup.add(cl)
                out.append(cl)
                return
            assert len(sigma) < len(bits), f'branch not closed by UP: {cl[:10]}'
            rec(sigma + [bits[len(sigma)]])
            rec(sigma + [-bits[len(sigma)]])
            assert rup.implied(cl), cl[:10]
            rup.add(cl)
            out.append(cl)
        rec([])

    def walk(g, lo, hi):
        d = nodes[g]
        if d['kids'] is None:
            return
        a, b = d['kids']
        mid = lo + (hi - lo) // 2
        walk(a, lo, mid)
        walk(b, mid, hi)
        stats['nodes'] += 1
        S = outputs(nodes, local, g)
        inner = [v for v in d['vars'] if v not in S]
        kidsout = outputs(nodes, local, a) + outputs(nodes, local, b)
        bits = kidsout + inner
        r = R[(lo, hi)]
        is_root = d['parent'] is None
        own, sgn = shape_key(nodes, local, g, S, inner, kidsout)
        rel = tuple(sgn.get(x, 1) * keys.get(('sgn', x), 1) for x in kidsout)   # child frame vs this frame
        key = (own, len(r), keys.get(a, 'L'), keys.get(b, 'L'), rel, is_root)
        keys[g] = key
        for x in S:
            keys[('sgn', x)] = sgn.get(x, 1)
        frame = kidsout + S + inner
        pos = {v: i for i, v in enumerate(frame)}
        rpos = {x: i for i, x in enumerate(r)}
        if key in cache:                                  # same gadget up to renaming: replay (the verifier checks)
            stats['replayed'] += 1
            targets, body = cache[key]
            back = lambda kind, i, s: (r[i] if kind == 'R' else frame[i] * sgn.get(frame[i], 1)) * s
            lemmas[g] = [[back(*x) for x in row] for row in targets]
            lines.extend([back(*x) for x in row] for row in body)
            return
        stats['shapes'] += 1
        Rk = lambda x, lo_, hi_: R[(lo_, hi_)] if nodes[x]['kids'] else [nodes[x]['leaves'][0]]
        gad = [local[i] for i in d['clauses']] + lemmas.get(a, []) + lemmas.get(b, []) + \
            tree_clauses(Rk(a, lo, mid), Rk(b, mid, hi), r) + ([[r[c - 1]]] if is_root and len(r) >= c else [])
        rup = VC.RUP(VC.normalize(gad))
        lit = lambda i, s: S[i] * s * sgn.get(S[i], 1)
        tgt = lambda v, cb: [-r[v - 1]] + [-lit(i, s) for i, s in cb]
        found = []
        for v in range(1, len(r) + 1):
            if mode == 'monotone':                        # (-R_N[v] v some heads of S), minimal sets
                cubes = []
                for size in range(len(S) + 1):
                    for T in combinations(range(len(S)), size):
                        if any(set(cb) <= set(T) for cb in cubes):
                            continue
                        if closes(rup, tgt(v, [(i, -1) for i in T]), bits):
                            cubes.append(T)
                found += [tgt(v, [(i, -1) for i in T]) for T in cubes]
                continue
            cubes = []                                    # full: every output state excluded under R_N[v], shrunk
            for signs in product((1, -1), repeat=len(S)):
                full = list(enumerate(signs))
                if any(all(x in full for x in cb) for cb in cubes) or not closes(rup, tgt(v, full), bits):
                    continue
                cb = list(full)
                for x in list(cb):
                    rest = [y for y in cb if y != x]
                    if closes(rup, tgt(v, rest), bits):
                        cb = rest
                cubes.append(cb)
            found += [tgt(v, cb) for cb in cubes]
        body = []
        for t_ in found:
            emit(rup, t_, bits, body)
        if is_root:
            emit(rup, [], S, body)
        lemmas[g] = found
        lines.extend(body)

        def canon(l):
            x = abs(l)
            if x in rpos:
                return ('R', rpos[x], 1 if l > 0 else -1)
            return ('P', pos[x], (1 if l > 0 else -1) * sgn.get(x, 1))
        cache[key] = ([[canon(l) for l in row] for row in found], [[canon(l) for l in row] for row in body])
    walk(root, 0, len(leaves))
    if not lines or lines[-1] != []:
        raise AssertionError('no empty clause')
    return leaves, lines, stats


def construct(cnf):
    """X60 / X73 classes; one recovered-tree proof per class carrier, members as signed refs (oracle-cert-4)."""
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate_v4 as V4
    fam, holes = X60.holes_of(cnf)
    m, n = len(fam), len(holes)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure')
    k = (m - 1) // n
    cls = defaultdict(list)
    for i, h in enumerate(holes):
        cls[V4.canon_signed(h['lits'], h['local'])].append(i)
    out, lines, info = [None] * n, 0, dict(classes=len(cls), stats=[])
    for members in cls.values():
        h0 = holes[members[0]]
        try:
            try:
                leaves, pr, st = proof(h0['lits'], h0['local'], k)
            except AssertionError:
                leaves, pr, st = proof(h0['lits'], h0['local'], k, mode='full')   # e.g. XOR sum bits: not monotone
                st['mode'] = 'full'
        except Decline as e:
            return None, dict(info, stage='recognition', reason=str(e))
        except AssertionError as e:
            return None, dict(info, stage='lemma', reason=str(e)[:80])
        perm = [h0['lits'].index(l) for l in leaves]                  # the same positions in every class member
        lines += len(pr)
        info['stats'].append(st)
        out[members[0]] = dict(lits=leaves, c=k, local=h0['local'], counter='tree', proof=pr)
        for i in members[1:]:
            out[i] = dict(lits=[holes[i]['lits'][j] for j in perm], c=k, local=holes[i]['local'], counter='tree', ref=members[0], signed=True)
    return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), dict(info, stage='built', proof_lines=lines)


def worker(cnf_path, outdir):
    import hashlib
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    cert, info = construct(cnf)
    say(step='construct', step_cpu=round(time.process_time() - t0, 3), **{k: v for k, v in info.items() if k != 'stats'})
    if cert is None:
        say(final='declined', stage=info.get('stage'))
        return
    name = Path(cnf_path).stem + '__w116'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
    t0 = time.process_time()
    ok, why = V4.verify(p)
    say(step='verify', verified=ok, reason=why, step_cpu=round(time.process_time() - t0, 3))
    say(final='certified' if ok else 'rejected', proof_lines=info.get('proof_lines'))
    p.unlink()
    (Path(outdir) / f'{name}.cnf').unlink()


def call(cnf_path, d):
    import subprocess
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w116_tree_recognition', 'one', str(cnf_path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    con = next((e for e in ev if e.get('step') == 'construct'), {})
    ver = next((e for e in ev if e.get('step') == 'verify'), {})
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, stage=con.get('stage'), reason=con.get('reason') or ver.get('reason'),
               classes=con.get('classes'), lines=con.get('proof_lines'), construct_cpu=con.get('step_cpu'), verify_cpu=ver.get('step_cpu'))
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(w114, w94, w24):
    from collections import Counter
    from concurrent.futures import ThreadPoolExecutor
    OUT.mkdir(parents=True, exist_ok=True)
    x85 = {(r['panel'], r['id']): r['x85'] for r in map(json.loads, open('experiments/results/x85-policy-v3/run.jsonl'))}
    w114u = {r['id']: r['status'] for r in json.load(open('experiments/results/w114-mto-routes/cold.json'))['rows']}
    items = []
    for panel, d, keep in (('w114', w114, lambda a: True), ('w94', w94, lambda a: True),
                           ('w24', w24, lambda a: 'totalizer' in a.get('name', ''))):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            a = (s.get('aliases') or [{}])[0]
            if keep(a):
                items.append((panel, d, s['id'], a.get('group'), a.get('name'), s.get('truth'), s['sha256']))

    def one(t):
        panel, d, sid, grp, name, truth, h = t
        od = Path(d) / 'certs_w116'
        od.mkdir(exist_ok=True)
        r = call(Path(d) / 'src' / f'{sid}.cnf', od)
        x = x85.get((panel, sid))
        return dict(panel=panel, id=sid, group=grp, name=name, truth=truth, sha256=h, w116=r,
                    x85=dict(result=x['result'], route=x['route']) if x else None, w114_union=w114u.get(sid))
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        rows = []
        for row in ex.map(one, items):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    ok = lambda r: r['w116']['result'] == 'certified'
    s = {}
    for panel in ('w114', 'w94', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(n=len(g), certified=sum(ok(r) for r in g),
                        wrong=sum(ok(r) and r['truth'] is True for r in g),
                        rejected=sum(r['w116']['result'] == 'rejected' for r in g),
                        by_group={grp: dict(Counter(r['w116']['result'] if ok(r) or r['w116']['result'] != 'declined'
                                                    else f"declined:{r['w116']['stage']}" for r in g if r['group'] == grp))
                                  for grp in sorted({r['group'] for r in g})},
                        w114_union=sum(r['w114_union'] == 'certified' for r in g) if panel == 'w114' else None,
                        not_x85=[r['name'] for r in g if ok(r) and (r['x85'] or {}).get('result') != 'certified'],
                        x85_only=[r['name'] for r in g if not ok(r) and (r['x85'] or {}).get('result') == 'certified'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:4])
