"""Y10: cross encodings without a decomposition oracle (December 12 review, after X7 / X13).

Two unlike encodings from X13's holdout families are composed through a small signed separator, X7-style, and three
arms get equal end-to-end clocks (one cold process, RLIMIT_CPU = 10 s, parse to checked answer):
  reuse    exact local reuse: the join is split at its separator by the worker itself (recognised from the clauses:
           a minimum vertex cut of the primal graph between two far-apart variables, accepted if it has <= 3
           variables and leaves exactly two parts; no decomposition oracle), each
           part is solved under every sigma of the separator with a per-process cache keyed by (part bytes, separator,
           sigma), and the answer is X7's glued model or composed RUP certificate, checked on the join's bytes
  v7b      Y2's frozen v7b worker on the join's bytes
  cdcl     V89 on the join; a model or RUP refutation checked on the join's bytes
Protocol, frozen in experiments/results/y10-cross-encodings/protocol.json and committed before any join is generated:
  components  X58 mixed weak PHP from X13's families F1 bubble/totalizer, F2 adder/order/sinz, F3 commander/bubble/order,
              k = 2, n in (4, 5); UNSAT (2n + 1 pigeons) and the tight SAT sibling (one pigeon clause dropped)
  joins       every unordered pair of distinct families, each truth pair (UNSAT/UNSAT, UNSAT/SAT, SAT/SAT), separator
              sizes s = 1, 2, 3; the separator glues s pigeon variables of A to s pigeon variables of B with signs,
              chosen by the seed 'y10:<A>:<B>:<s>:<truths>'
  truth       decided by the reuse arm's criterion and confirmed by V89 without a clock (recorded)
  success     an answer counts only if its model or certificate is verified on the join's bytes inside the arm's clock
Reported: per-arm certified joins by truth, overlaps, the remainder (no arm), failed transfers (a cached part result
reused under a different join that fails to verify), and CPU.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y10_cross_encodings freeze
  python3 -m experiments.claude_y10_cross_encodings run PANELDIR
  python3 -m experiments.claude_y10_cross_encodings one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task Y10.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/y10-cross-encodings')
PROTOCOL = OUT / 'protocol.json'
FAMILIES = {'F1': ('bubble', 'totalizer'), 'F2': ('adder', 'order', 'sinz'), 'F3': ('commander', 'bubble', 'order')}
NS = (4, 5)
SEPS = (1, 2, 3)
TRUTHS = (('unsat', 'unsat'), ('unsat', 'sat'), ('sat', 'sat'))


def component(fam, n, truth):
    import experiments.claude_x58_shape_refusal as X58
    pat = FAMILIES[fam]
    cnf = X58.php(2, n, [pat[j % len(pat)] for j in range(n)])
    m = 2 * n + 1
    pigeons = [list(c) for c in cnf[:m]]
    if truth == 'sat':
        cnf = cnf[:m - 1] + cnf[m:]
        pigeons = pigeons[:-1]
    return [tuple(c) for c in cnf], pigeons


def join(A, pa, B, pb, s, seed):
    """B's variables shifted above A's; s pigeon variables of B replaced by s pigeon variables of A with random signs."""
    rng = random.Random(seed)
    va = [v for p in pa for v in p]
    vb = [v for p in pb for v in p]
    sa, sb = rng.sample(va, s), rng.sample(vb, s)
    sg = [rng.choice((1, -1)) for _ in range(s)]
    top = max(abs(l) for c in A for l in c)
    ren = {b: (a, g) for a, b, g in zip(sa, sb, sg)}

    def f(l):
        v = abs(l)
        if v in ren:
            a, g = ren[v]
            return a * g * (1 if l > 0 else -1)
        return l + top if l > 0 else l - top
    return [tuple(c) for c in A] + [tuple(f(l) for l in c) for c in B], sa


def freeze():
    import experiments.claude_u1_union as U
    import experiments.claude_y2_policy_v7b as Y2
    OUT.mkdir(parents=True, exist_ok=True)
    proto = dict(task='Y10', families={k: list(v) for k, v in FAMILIES.items()}, k=2, n=list(NS), separators=list(SEPS),
                 truth_pairs=[list(t) for t in TRUTHS], seed_rule="'y10:<A>:<B>:<s>:<truths>:<n>' for the separator choice and signs",
                 arms=dict(reuse='split at the recognised separator, per-sigma part solving with a cache, X7 closure',
                           v7b=dict(module='experiments/claude_y2_policy_v7b.py', manifest_sha256=U.file_hash(str(Y2.MANIFEST))),
                           cdcl='V89 on the join'),
                 budget='one cold process per arm per join, RLIMIT_CPU = 10 s, truth withheld',
                 success_rule='an answer counts only if its model or certificate is verified on the join bytes within the clock',
                 module_sha256=U.file_hash('experiments/claude_y10_cross_encodings.py'))
    PROTOCOL.write_text(json.dumps(proto, indent=1))
    print(PROTOCOL.read_text())


def worker(arm, cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x7_compose as X7
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    out = Path(outdir)
    name = Path(cnf_path).stem + f'__{arm}'
    if arm == 'cdcl':
        st, res = V89.cdcl(cnf, Counter())
        if st == 'SAT':
            ok, why = X7.write(out, name, cnf, model=res)
            say(final='certified' if ok else 'rejected', answer=True, reason=why)
        else:
            ok, why = X7.write(out, name, cnf, cert=dict(kind='rup', proof_lines=[list(c) for c in res]))
            say(final='certified' if ok else 'rejected', answer=False, reason=why)
        return
    if arm == 'reuse':
        # decomposition from the clauses alone (no oracle): primal graph; two far-apart variables (double BFS); a
        # minimum vertex cut between them (networkx); accepted as the separator if it has at most 3 variables
        import networkx as nx
        t0 = time.process_time()
        G = nx.Graph()
        for c in cnf:
            ws = sorted({abs(l) for l in c})
            G.add_nodes_from(ws)
            G.add_edges_from((x, y) for i, x in enumerate(ws) for y in ws[i + 1:])
        far = lambda x: max(nx.single_source_shortest_path_length(G, x).items(), key=lambda kv: (kv[1], -kv[0]))[0]
        u = far(min(G.nodes))
        v = far(u)
        cut = nx.minimum_node_cut(G, u, v) if not G.has_edge(u, v) else None
        sep = sorted(cut) if cut is not None and 1 <= len(cut) <= 3 else None
        say(step='split', found=sep is not None, sep=len(cut) if cut is not None else None, step_cpu=round(time.process_time() - t0, 3))
        if sep is None:
            say(final='declined', stage='no separator')
            return
        H = G.copy()
        H.remove_nodes_from(sep)
        ps = [set(x) for x in nx.connected_components(H)]
        if len(ps) != 2:
            say(final='declined', stage=f'{len(ps)} parts')
            return
        A = [c for c in cnf if {abs(l) for l in c} - set(sep) <= ps[0] and {abs(l) for l in c} & ps[0]]
        B = [c for c in cnf if c not in set(A)]
        solver = X7.Solver(out)
        per = {}
        ident = lambda l: l
        for sigma in product((0, 1), repeat=len(sep)):
            ra = solver.solve('A', A, sep, sigma, None)
            rb = solver.solve('B', B, sep, sigma, None)
            per[sigma] = (ra, rb, ident)
        say(step='parts', solved=solver.stats['solved'], reused=solver.stats['reused'])
        verdict, ok, why, lines = X7.closure(cnf, sep, per, out, name)
        say(final='certified' if ok else 'rejected', answer=verdict == 'SAT', reason=why, lines=lines)
        return
    raise SystemExit(f'unknown arm {arm}')


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_y10_cross_encodings', 'one', arm, str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), answer=(fin or {}).get('answer'),
                cpu=fin['cpu'] if fin else 10.0, stage=(fin or {}).get('stage'), stderr=None if fin or pr.returncode in (-24, -9, 152, 137) else pr.stderr[-300:])


def run(panel):
    import experiments.claude_u1_union as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_y2_policy_v7b as Y2
    proto = json.loads(PROTOCOL.read_text())
    assert proto['module_sha256'] == U.file_hash('experiments/claude_y10_cross_encodings.py'), 'module changed after freezing'
    assert proto['arms']['v7b']['manifest_sha256'] == U.file_hash(str(Y2.MANIFEST))
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    (panel / 'out').mkdir(exist_ok=True)
    items = []
    for fa, fb in combinations(sorted(FAMILIES), 2):
        for ta, tb in TRUTHS:
            for n in NS:
                A, pa = component(fa, n, ta)
                B, pb = component(fb, n, tb)
                for s in SEPS:
                    F, sep = join(A, pa, B, pb, s, f'y10:{fa}:{fb}:{s}:{ta}{tb}:{n}')
                    text = W6.dimacs([list(c) for c in F]).encode()
                    sid = f'{fa}{ta[0]}_{fb}{tb[0]}_n{n}_s{s}'
                    (panel / 'src' / f'{sid}.cnf').write_bytes(text)
                    st, _ = V89.cdcl(F, Counter())
                    items.append(dict(id=sid, A=fa, B=fb, truths=f'{ta}/{tb}', n=n, s=s, sha256=hashlib.sha256(text).hexdigest(),
                                      truth=st == 'SAT', truth_by='V89 (no clock)'))
    (panel / 'sources.json').write_text(json.dumps([dict(it, aliases=[dict(name=it['id'], group='y10', truth=it['truth'])]) for it in items], indent=1))
    OUT.mkdir(parents=True, exist_ok=True)

    def one(it):
        p = panel / 'src' / f"{it['id']}.cnf"
        r = dict(it, reuse=call('reuse', p, panel / 'out'), cdcl=call('cdcl', p, panel / 'out'))
        v = Y2.one_y2(panel, dict(id=it['id'], truth='None'))
        r['v7b'] = dict(result=v['result'], route=v.get('route'), cpu=v.get('cpu'))
        return r
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], truth=r['truth'], reuse=(r['reuse']['result'], r['reuse']['cpu']), v7b=(r['v7b']['result'], r['v7b']['route'], r['v7b']['cpu']),
                                  cdcl=(r['cdcl']['result'], r['cdcl']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r[a].get('answer') is not None and bool(r[a]['answer']) != r['truth']
    arms = ('reuse', 'v7b', 'cdcl')
    s = dict(n=len(rows), by_truth={str(t): dict(n=sum(r['truth'] is t for r in rows), **{a: sum(ok(r, a) for r in rows if r['truth'] is t) for a in arms}) for t in (True, False)},
             wrong={a: sum(wrong(r, a) for r in rows) for a in ('reuse', 'cdcl')},
             overlaps={'+'.join(k): v for k, v in Counter(tuple(a for a in arms if ok(r, a)) for r in rows).items()},
             remainder=[r['id'] for r in rows if not any(ok(r, a) for a in arms)],
             reuse_declined=dict(Counter(r['reuse']['stage'] for r in rows if r['reuse']['result'] == 'declined')),
             rejected={a: sum(r[a]['result'] == 'rejected' for r in rows) for a in arms},
             cpu_median={a: sorted(r[a]['cpu'] or 10.0 for r in rows)[len(rows) // 2] for a in arms})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
