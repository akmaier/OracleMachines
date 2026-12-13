"""X110: robust separator grouping for exact local reuse (measured alternative, after Y10).

Y10's reuse arm accepted its min-vertex-cut separator only when removing it left exactly two parts, so 10 / 54 joins
declined with three parts. Here the parts are grouped: A = the component that contains the first far-apart variable,
B = every other component (clauses within a component go to it, clauses over separator variables only go to A). Any
such grouping is a valid X7 decomposition (vars(A) and vars(B) meet only in the separator), so the composed answer is
correct whenever it checks. Everything else is Y10's worker (min vertex cut between the ends of a double BFS on the
primal graph, accepted if 1..3 variables; per-sigma part solving with X7's cache; X7's closure checked on the bytes).
Inputs: Y10's 54 joins (the same bytes, hashes checked against Y10's ledger) and 12 unjoined controls (the single
components F1 / F2 / F3 x n = 4, 5 x UNSAT / SAT, as in Y10's protocol): on a control a cut, if found, is a
decomposition of a single family (sound, but no reuse to gain); counted.
Arms: grouped reuse (this module), cold, RLIMIT_CPU = 10 s; compared with Y10's reuse, v7b and CDCL rows.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x110_separator_grouping Y10PANEL WORKDIR
  python3 -m experiments.claude_x110_separator_grouping one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X110.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x110-separator-grouping')


def worker(cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import networkx as nx
    import experiments.claude_x7_compose as X7
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    name = Path(cnf_path).stem + '__x110'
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
    if sep is None:
        say(final='declined', stage='no separator', step_cpu=round(time.process_time() - t0, 3))
        return
    H = G.copy()
    H.remove_nodes_from(sep)
    comps = [set(x) for x in nx.connected_components(H)]
    A_vars = next(c for c in comps if u in c)
    say(step='split', sep=len(sep), parts=len(comps), step_cpu=round(time.process_time() - t0, 3))
    A = [c for c in cnf if {abs(l) for l in c} <= A_vars | set(sep)]
    Aset = set(A)
    B = [c for c in cnf if c not in Aset]
    solver = X7.Solver(Path(outdir))
    per = {}
    for sigma in product((0, 1), repeat=len(sep)):
        per[sigma] = (solver.solve('A', A, sep, sigma, None), solver.solve('B', B, sep, sigma, None), lambda l: l)
    verdict, ok, why, lines = X7.closure(cnf, sep, per, Path(outdir), name)
    say(final='certified' if ok else 'rejected', answer=verdict == 'SAT', reason=why, lines=lines, parts=len(comps))


def call(path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x110_separator_grouping', 'one', str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    sp = next((e for e in ev if e.get('step') == 'split'), {})
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), answer=(fin or {}).get('answer'),
                cpu=fin['cpu'] if fin else 10.0, stage=(fin or {}).get('stage'), parts=sp.get('parts'), sep=sp.get('sep'))


def main(panel, work):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_y10_cross_encodings as Y10
    OUT.mkdir(parents=True, exist_ok=True)
    panel, work = Path(panel), Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    y10 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/y10-cross-encodings/run.jsonl')}
    items = []
    for sid, r in y10.items():
        p = panel / 'src' / f'{sid}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], sid
        items.append(dict(id=sid, kind='join', truth=r['truth'], path=str(p), y10={a: r[a]['result'] for a in ('reuse', 'v7b', 'cdcl')}))
    for fam in sorted(Y10.FAMILIES):
        for n in Y10.NS:
            for truth in ('unsat', 'sat'):
                cnf, _ = Y10.component(fam, n, truth)
                text = W6.dimacs([list(c) for c in cnf]).encode()
                p = work / 'src' / f'control_{fam}_{n}_{truth}.cnf'
                p.write_bytes(text)
                st, _ = V89.cdcl(cnf, Counter())
                items.append(dict(id=p.stem, kind='control', truth=st == 'SAT', path=str(p), y10=None))

    def one(it):
        return dict({k: v for k, v in it.items() if k != 'path'}, grouped=call(it['path'], work / 'out'))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(id=r['id'], truth=r['truth'], grouped=(r['grouped']['result'], r['grouped']['parts'], r['grouped']['cpu']), y10=r['y10'])), flush=True)
    ok = lambda x: x['result'] == 'certified'
    joins = [r for r in rows if r['kind'] == 'join']
    ctrl = [r for r in rows if r['kind'] == 'control']
    s = dict(joins=len(joins), grouped_certified=sum(ok(r['grouped']) for r in joins), y10_reuse_certified=sum(r['y10']['reuse'] == 'certified' for r in joins),
             grouped_only_vs_y10_reuse=[r['id'] for r in joins if ok(r['grouped']) and r['y10']['reuse'] != 'certified'],
             lost_vs_y10_reuse=[r['id'] for r in joins if not ok(r['grouped']) and r['y10']['reuse'] == 'certified'],
             grouped_results=dict(Counter(r['grouped']['result'] if r['grouped']['result'] != 'declined' else 'declined:' + str(r['grouped']['stage']) for r in joins)),
             parts=dict(Counter(r['grouped']['parts'] for r in joins)),
             wrong=sum(ok(r['grouped']) and r['grouped']['answer'] is not None and r['grouped']['answer'] != r['truth'] for r in rows),
             rejected=sum(r['grouped']['result'] == 'rejected' for r in rows),
             controls=dict(n=len(ctrl), split=sum(r['grouped']['parts'] is not None for r in ctrl), certified=sum(ok(r['grouped']) for r in ctrl),
                           results=dict(Counter(r['grouped']['result'] for r in ctrl))))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        main(*sys.argv[1:3])
