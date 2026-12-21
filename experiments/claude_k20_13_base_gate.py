"""K20-13: the Mycielski gate with a general base graph (v7k59). PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k59 = v7k23 (experiments.claude_x257_cdcl_first) behind an UNSAT front gate (8 s CPU slice):
  1 structure  AK6.colouring_structure: vertex literals x(v, a), adjacency, k colours;
  2 peel       AK6.peel repeatedly (apex z, copies C, shadow map) while it applies and more than 2 vertices remain; the
               remaining vertex set is the base G (|G| <= MAX_BASE), j = number of peeled levels, k0 = k - j >= 1;
               (AK6 itself required the base to be K2 with k = depth - 1; this is the only relaxation);
  3 base proof G's own colouring CNF at k0 colours (local numbering, AH4.colouring's layout), refuted by V89's CDCL and
               the proof checked by check_rup on that CNF; SAT or no proof -> decline;
  4 lift       AI8 / AK6's level construction down to G, where each base proof line is emitted with every local
               literal x(v, a) renamed to the level's literal X[(v, K[a])] and the guard appended (AK7's argument: with
               the guard false, G's colouring clauses over X are present as guarded lemmas, so the renamed lines stay RUP);
  5 check      written as oracle-cert-13 / extended_rup and verified in-process by verify_certificate_v13 before
               'certified' (route 'mycielski_base', answer False); otherwise v7k23 runs unchanged.
Panel (one call per source and arm, arms alternating, 10 s clock via AE6.call, replay by verifier v13 which delegates
other formats): AK7's 12 mu^j(G) at chi(G) - 1 + j colours (G in C7, C9, K4, Petersen; j = 1-3; AH4.colouring, plain)
and the same 12 BLINDED (variables renamed by a permutation seeded 'k20-13:<name>:<j>', clauses and literals shuffled),
v7k59 vs v7k23. Gate-only controls: AK6's 29 sources (SAT members and one-edge controls must decline or be certified
only when UNSAT; every certificate is checked). 0 wrong required.
Smoke before the freeze: mu^1(C7) plain (1 level, base 7 vertices at 2 colours, 2 base lines) and mu^2(K4) blinded (2 levels,
base 4 at 3 colours, 7 base lines) both certified and v13-accepted, gate 0.4-0.5 s.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_13_base_gate run WORK
  python3 -m experiments.claude_k20_13_base_gate one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-13.
"""
from collections import Counter
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/k20-13-base-gate')
ARMS = {'v7k59': 'experiments.claude_k20_13_base_gate', 'v7k23': 'experiments.claude_x257_cdcl_first'}
MAX_BASE = 40


def recognise(b):
    import experiments.claude_ak6_mycielski_route as AK6
    st, why = AK6.colouring_structure(b)
    if st is None:
        return None, why
    lits, adj, k = st
    V = set(range(len(lits)))
    levels = []
    while len(V) > 2:
        p = AK6.peel(V, adj)
        if p is None:
            break
        levels.append(p)
        V = p[1]
    j, k0 = len(levels), k - len(levels)
    if not levels:
        return None, 'no Mycielski level'
    if k0 < 1 or len(V) > MAX_BASE:
        return None, f'base of {len(V)} vertices at {k0} colours outside the gate'
    return dict(lits=lits, adj=adj, k=k, levels=levels, base=sorted(V), k0=k0), 'ok'


def base_proof(rec):
    import experiments.claude_v89_fast_cdcl as V89
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    Vs, k0, adj = rec['base'], rec['k0'], rec['adj']
    pos = {v: i for i, v in enumerate(Vs)}
    E = [(pos[v], pos[w]) for v, w in combinations(Vs, 2) if w in adj[v]]
    x = lambda i, c: i * k0 + c + 1
    cnf = [tuple(x(i, c) for c in range(k0)) for i in range(len(Vs))]
    cnf += [(-x(i, a), -x(i, b)) for i in range(len(Vs)) for a, b in combinations(range(k0), 2)]
    cnf += [(-x(u, c), -x(v, c)) for u, v in E for c in range(k0)]
    st, proof = V89.cdcl([list(c) for c in cnf], Counter())
    if st != 'UNSAT':
        return None
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), proof)
    return [list(p) for p in proof] if ok else None


def certificate(rec, bp, top):
    lits, levels, k, adj, k0, Vs = rec['lits'], rec['levels'], rec['k'], rec['adj'], rec['k0'], rec['base']
    defs, proof = [], []
    nxt = [top]

    def fresh(op, ls):
        nxt[0] += 1
        defs.append([nxt[0], op, ls])
        return nxt[0]

    def level(li, K, X, guard):
        if li == len(levels):                       # base G: its refutation renamed onto X with colours K
            for line in bp:
                out = []
                for l in line:
                    i, a = (abs(l) - 1) // k0, (abs(l) - 1) % k0
                    lit = X[(Vs[i], K[a])]
                    out.append(lit if l > 0 else -lit)
                proof.append(out + guard)
            if not bp or bp[-1]:
                proof.append(list(guard))
            return
        z, C, sh = levels[li]
        Cs = sorted(C)
        edges = [(v, w) for v, w in combinations(Cs, 2) if w in adj[v]]
        for c in K:
            K2 = [a for a in K if a != c]
            g2 = guard + [-X[(z, c)]]
            Y, P = {}, {}
            for v in Cs:
                for a in K2:
                    P[(v, a)] = fresh('and', [X[(v, c)], X[(sh[v], a)]])
                    Y[(v, a)] = fresh('or', [X[(v, a)], P[(v, a)]])
            for v in Cs:
                proof.append([Y[(v, a)] for a in K2] + g2)
                for a, b in combinations(K2, 2):
                    proof.append([-X[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-P[(v, a)], -Y[(v, b)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(v, b)]] + g2)
            for v, w in edges:
                for a in K2:
                    proof.append([-X[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-P[(v, a)], -Y[(w, a)]] + g2)
                    proof.append([-Y[(v, a)], -Y[(w, a)]] + g2)
            level(li + 1, K2, Y, g2)
        proof.append(list(guard))

    X = {(v, a): lits[v][a] for v in range(len(lits)) for a in range(k)}
    level(0, list(range(k)), X, [])
    return defs, proof


def gate(cnf_path, outdir, name):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13 as V13
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    raw = Path(cnf_path).read_bytes()
    b = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    info = {}

    def attempt():
        rec, why = recognise(b)
        info['why'] = why
        if rec is None:
            return None
        info.update(levels=len(rec['levels']), base=len(rec['base']), k0=rec['k0'])
        bp = base_proof(rec)
        if bp is None:
            info['why'] = 'base colourable or no checked base proof'
            return None
        info['base_lines'] = len(bp)
        return certificate(rec, bp, max(abs(l) for c in b for l in c))
    try:
        r = V93.run_slice(attempt, 8.0)
    except (V93.Slice, Exception) as e:
        info['why'] = f'{e.__class__.__name__}'
        r = None
    print(json.dumps(dict(attempt='mycielski_base', result='built' if r else 'declined', route_cpu=round(time.process_time() - t0, 3),
                          cpu=round(time.process_time(), 3), **info)), flush=True)
    if not r:
        return False
    defs, proof = r
    h = hashlib.sha256(raw).hexdigest()
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    p = out / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=h, defs=defs, proof=proof)))
    ok, _ = V13.verify(p)
    if ok:
        print(json.dumps(dict(final='certified', route='mycielski_base', answer=False, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
        return True
    for q in out.glob(f'{name}.*'):
        q.unlink()
    return False


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    if gate(cnf_path, outdir, name):
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def blind(cnf, seed):
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    out = [[(perm[abs(l) - 1]) * (1 if l > 0 else -1) for l in c] for c in cnf]
    for c in out:
        rng.shuffle(c)
    rng.shuffle(out)
    return out


def dimacs(cnf):
    n = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {n} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def run(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak7_general_lift as AK7
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = []
    for gname, ((n0, E0), chi) in AK7.bases().items():
        n, E = n0, E0
        for j in range(1, 4):
            n, E = AK7.mu(n, E)
            cnf = [list(c) for c in AH4.colouring(n, E, chi - 1 + j)]
            for variant, c in (('plain', cnf), ('blinded', blind(cnf, f'k20-13:{gname}:{j}'))):
                tag = f'{gname}_j{j}_{variant}'
                p = work / 'src' / f'{tag}.cnf'
                p.write_bytes(dimacs(c))
                srcs.append(dict(tag=tag, graph=f'mu^{j}({gname})', variant=variant, colours=chi - 1 + j, vertices=n, truth=False,
                                 sha256=hashlib.sha256(p.read_bytes()).hexdigest(), path=p))
    (OUT / 'manifest.json').write_text(json.dumps([{k: v for k, v in s.items() if k != 'path'} for s in srcs], indent=1))
    rows = []
    for i, s in enumerate(srcs):
        row = {k: v for k, v in s.items() if k != 'path'}
        for a in (('v7k59', 'v7k23') if i % 2 == 0 else ('v7k23', 'v7k59')):
            t = f"{s['tag']}__{a}"
            r = AE6.call(ARMS[a], s['path'], certs, t)
            r.pop('pre_cpu', None)
            r['load'] = round(os.getloadavg()[0], 2)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, t, verifier='verifier/verify_certificate_v13.py')
            row[a] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    # gate-only controls on AK6's sources
    sys.path.insert(0, 'verifier')
    ctl = []
    for ci, src in enumerate(AK6.sources()):
        name = f"{src['kind']}_{src['graph']}_{src['colours']}_{ci}"
        meta = dict(truth=src['truth'])
        p = work / 'src' / f'ak6_{name}.cnf'
        p.write_bytes(dimacs([list(c) for c in src['cnf']]))
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok = gate(p, certs, f'ak6_{name}')
        ev = [json.loads(l) for l in buf.getvalue().splitlines() if l.startswith('{')]
        ctl.append(dict(name=name, truth=meta.get('truth'), certified=ok, info=ev[0] if ev else None))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r.get('answer') is False
    summ = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
                by_variant={v: {a: sum(ok(r[a]) for r in rows if r['variant'] == v) for a in ARMS} for v in ('plain', 'blinded')},
                wrong=[r['tag'] for r in rows for a in ARMS if r[a].get('answer') is True],
                controls=dict(n=len(ctl), certified=sum(c['certified'] for c in ctl),
                              certified_sat=[c['name'] for c in ctl if c['certified'] and c['truth'] is True]))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows, controls=ctl), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
