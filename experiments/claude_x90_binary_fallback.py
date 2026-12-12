"""X90: blind binary-value lemmas as W116's adder fallback (measured alternative, after W116 / W92 / X86).

W116's lemma search is monotone first; adder sum bits are not monotone, so it
fails and falls back to 'full' (every output state tested under R_N[v] by a
dry branching run, then greedily shrunk): 6,350 lines and about 25-60 s on
adder_k3 n = 16 (profile: 542 k UP checks, 1,316 dry runs). W92 avoids search
with the generator's binary weights: lemmas (-R_N[v] v S_N != u) for u < v.
Here the weights are not given; they are found by forward simulation:
  values    a leaf's output is its literal (value 1 when true); a node's value
            table maps each child value pair (a, b) and child output patterns
            to the node's output pattern S, set by unit propagation over the
            node's own clauses (a conflict marks the pair unreachable; an
            output left unset or one pattern for two values declines)
  lemmas    for each register v and each pattern P of value u < v: the target
            (-R_N[v] v S_N != P), emitted on the node's gadget (own clauses,
            children's lemmas, the verifier's tree clauses, root unit) by
            W116's UP-guided branching over the children's outputs and inner
            variables; no dry runs, no shrinking; the root closes as in W116
  replay    as W116 (equal gadgets up to renaming are replayed)
Recovery, order, classes and the certificate are W116's (oracle-cert-4,
checked by verifier/verify_certificate_v4.py). Arms on the same bytes:
'binary' (this), W116 as frozen (monotone, then full), v3's route (X85).
Inputs: W94's 24 adder sources and W6's adder sources; cold, RLIMIT_CPU = 10 s.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x90_binary_fallback W94DIR W6DIR
  python3 -m experiments.claude_x90_binary_fallback one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X90.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

import experiments.claude_w116_tree_recognition as W116

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/x90-binary-fallback')


def up(clauses, asg):
    """Unit propagation over a few clauses; returns the extended assignment or None on conflict."""
    asg = dict(asg)
    changed = True
    while changed:
        changed = False
        for c in clauses:
            free, sat = [], False
            for l in c:
                v = asg.get(abs(l))
                if v is None:
                    free.append(l)
                elif v == (l > 0):
                    sat = True
                    break
            if sat:
                continue
            if not free:
                return None
            if len(free) == 1:
                asg[abs(free[0])] = free[0] > 0
                changed = True
    return asg


def proof(lits, local, k):
    nodes, root = W116.recover(lits, local)
    leaves = W116.order(nodes, root)
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
    import experiments.claude_w89_adder_tree_counter as W89
    R = W89.tree_registers(list(leaves), c, top)
    lines, cache, keys, lemmas, table = [], {}, {('sgn', abs(l)): (1 if l > 0 else -1) for l in lits}, {}, {}
    stats = dict(nodes=0, shapes=0, replayed=0, patterns=0)

    def tree_clauses(A, B, r):
        out = []
        for i in range(len(A) + 1):
            for j in range(len(B) + 1):
                n = i + j + 1
                if n <= len(r):
                    cl = [-r[n - 1]] + ([A[i]] if i < len(A) else []) + ([B[j]] if j < len(B) else [])
                    if len(cl) > 1:
                        out.append(cl)
        return out

    def emit(rup, target, bits, out):
        def rec(sigma):
            cl = target + [-l for l in sigma]
            if rup.implied(cl):
                rup.add(cl)
                out.append(cl)
                return
            if len(sigma) == len(bits):
                raise W116.Decline(f'branch not closed by UP: {cl[:8]}')
            rec(sigma + [bits[len(sigma)]])
            rec(sigma + [-bits[len(sigma)]])
            if not rup.implied(cl):
                raise W116.Decline('resolvent not RUP')
            rup.add(cl)
            out.append(cl)
        rec([])

    def values(g):
        d = nodes[g]
        if d['kids'] is None:
            v = abs(d['leaves'][0])
            pos = d['leaves'][0] > 0
            return {0: {((v, not pos),)}, 1: {((v, pos),)}}
        a, b = d['kids']
        S = W116.outputs(nodes, local, g)
        own = [local[i] for i in d['clauses']]
        t, seen = defaultdict(set), {}
        for va, PA in table[a].items():
            for vb, PB in table[b].items():
                for pa in PA:
                    for pb in PB:
                        asg = up(own, dict(pa + pb))
                        if asg is None:
                            continue
                        if any(s not in asg for s in S):
                            raise W116.Decline('outputs not set by UP')
                        P = tuple((s, asg[s]) for s in S)
                        if seen.setdefault(P, va + vb) != va + vb:
                            raise W116.Decline('one pattern, two values')
                        t[va + vb].add(P)
        return dict(t)

    def walk(g, lo, hi):
        d = nodes[g]
        if d['kids'] is None:
            table[g] = values(g)
            return
        a, b = d['kids']
        mid = lo + (hi - lo) // 2
        walk(a, lo, mid)
        walk(b, mid, hi)
        table[g] = values(g)
        stats['nodes'] += 1
        S = W116.outputs(nodes, local, g)
        inner = [v for v in d['vars'] if v not in S]
        kidsout = W116.outputs(nodes, local, a) + W116.outputs(nodes, local, b)
        bits = kidsout + inner
        r = R[(lo, hi)]
        is_root = d['parent'] is None
        own, sgn = W116.shape_key(nodes, local, g, S, inner, kidsout)
        rel = tuple(sgn.get(x, 1) * keys.get(('sgn', x), 1) for x in kidsout)
        key = (own, len(r), keys.get(a, 'L'), keys.get(b, 'L'), rel, is_root)
        keys[g] = key
        for x in S:
            keys[('sgn', x)] = sgn.get(x, 1)
        frame = kidsout + S + inner
        pos = {v: i for i, v in enumerate(frame)}
        rpos = {x: i for i, x in enumerate(r)}
        if key in cache:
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
        found = []
        for v in range(1, len(r) + 1):
            for u in sorted(table[g]):
                if u >= v:
                    break
                for P in sorted(table[g][u]):
                    found.append([-r[v - 1]] + [(-s if val else s) for s, val in P])
        stats['patterns'] += len(found)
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
        raise W116.Decline('no empty clause')
    return leaves, lines, stats


def construct(cnf):
    """W116's construct with this module's proof (no monotone / full search)."""
    saved = W116.proof
    W116.proof = lambda lits, local, k, mode='monotone': proof(lits, local, k)
    try:
        return W116.construct(cnf)
    finally:
        W116.proof = saved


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
    say(step='construct', step_cpu=round(time.process_time() - t0, 3), **{k: v for k, v in info.items() if k != 'stats'},
        patterns=sum(s.get('patterns', 0) for s in info.get('stats', [])))
    if cert is None:
        say(final='declined', stage=info.get('stage'), reason=info.get('reason'))
        return
    name = Path(cnf_path).stem + '__x90'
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
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x90_binary_fallback', 'one', str(cnf_path), str(d)],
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


def main(w94, w6):
    OUT.mkdir(parents=True, exist_ok=True)
    x85 = {(r['panel'], r['id']): r['x85'] for r in map(json.loads, open('experiments/results/x85-policy-v3/run.jsonl'))}
    w116 = {r['id']: r['w116'] for r in map(json.loads, open('experiments/results/w116-tree-recognition/run.jsonl')) if r['panel'] == 'w94'}
    items = []
    for panel, d in (('w94', w94), ('w6', w6)):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            a = (s.get('aliases') or [{}])[0]
            if 'adder' in a.get('name', '') or 'adder' in (a.get('group') or ''):
                items.append((panel, d, s, a))
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for i, (panel, d, s, a) in enumerate(items):
            dd = Path(d) / 'certs_x90'
            dd.mkdir(exist_ok=True)
            cnf = Path(d) / 'src' / f"{s['id']}.cnf"
            arms = ('binary', 'w116') if i % 2 == 0 else ('w116', 'binary')
            res = {}
            for arm in arms:                              # W94's W116 result is re-measured here, paired, on the same machine state
                res[arm] = call(cnf, dd) if arm == 'binary' else W116.call(cnf, dd)
            x = x85.get((panel, s['id']))
            r = dict(panel=panel, id=s['id'], name=a.get('name'), group=a.get('group'), truth=s.get('truth'), sha256=s['sha256'], **res,
                     w116_run=(w116.get(s['id']) or {}).get('result') if panel == 'w94' else None,
                     x85=dict(result=x['result'], route=x['route'], cpu=x['cpu']) if x else None)
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(panel=panel, name=r['name'], binary=(res['binary']['result'], res['binary']['cpu'], res['binary']['lines'], res['binary'].get('stage')),
                                  w116=(res['w116']['result'], res['w116']['cpu'], res['w116']['lines']), x85=(r['x85'] or {}).get('result'))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for panel in ('w94', 'w6'):
        g = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(n=len(g), binary=sum(ok(r, 'binary') for r in g), w116=sum(ok(r, 'w116') for r in g),
                        x85=sum((r['x85'] or {}).get('result') == 'certified' for r in g),
                        binary_only=[r['name'] for r in g if ok(r, 'binary') and not ok(r, 'w116')],
                        w116_only=[r['name'] for r in g if ok(r, 'w116') and not ok(r, 'binary')],
                        binary_not_x85=[r['name'] for r in g if ok(r, 'binary') and (r['x85'] or {}).get('result') != 'certified'],
                        rejected=sum(r[a]['result'] == 'rejected' for r in g for a in ('binary', 'w116')),
                        wrong=sum(ok(r, a) and r['truth'] is True for r in g for a in ('binary', 'w116')),
                        binary_results=dict(Counter(r['binary']['result'] if r['binary']['result'] != 'declined'
                                                    else f"declined:{r['binary']['stage']}" for r in g)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
