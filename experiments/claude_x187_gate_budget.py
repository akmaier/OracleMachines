"""X187: the transcript gate bounded by CPU and early exits instead of a flat clause count (v7k11t2).

AA18: two mod-5 one-hot n = 40 sources (40,260 / 43,860 clauses) miss v7k11t's transcript route only because X172 capped
the gate at 40,000 clauses (to keep its cost off W6's large pigeon formulas, where the uncapped gate took up to 2.2 s).
Profile of the uncapped gate on wphp_adder_4_64 (340k clauses): AA9.parity_of_group on 32,704 XOR-like groups (adders'
sum bits) although they can never reach the 90 % coverage the parity gate needs; the one-hot scan over every clause of
length q; X161's triple grouping.
which_gate2 (same five gates and thresholds as X172's which_gate, ignoring X172's clause-count bound):
  parity    groups of <= 6 variables whose size is 2^(w-1) are counted first; parity_of_group runs only if those
            candidates could cover >= 90 % of the clauses
  onehot q  the scan stops as soon as 10 one-hot sets are found
  pairs     unchanged (linear)
  triples   unchanged, but only reached if nothing earlier fired
  budget    the whole gate runs in a 0.25 s CPU slice (V93); if it does not finish, no gate fires
v7k11t2 = X172's worker with which_gate2 installed.
Measured: gate CPU and hits on all of W6 (vs X172's bounded gate: 271 hits); AA18's two missed mod-5 sources and fresh
X147 mod-5 one-hot rowequiv n = 40 / 60 (3 seeds each, 'x187:<n>:<s>'), paired v7k11t2 vs v7k11t, artifacts checked.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x187_gate_budget run W6DIR AA18WORK WORK
  python3 -m experiments.claude_x187_gate_budget one CNF TRUTH OUTDIR NAME   (v7k11t2 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X187.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x187-gate-budget')
BUDGET = 0.25


def _gate(cnf):
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_x161_compact_mod5 as X161
    m = len(cnf)
    by = defaultdict(list)
    for c in cnf:
        if 2 <= len(c) <= 6:
            by[frozenset(abs(l) for l in c)].append(c)
    cand = [g for vs, g in by.items() if len(vs) >= 2 and len(g) == 2 ** (len(vs) - 1)]
    if len(cand) >= 10 and sum(len(g) for g in cand) >= 0.9 * m:
        par = [g for g in cand if AA9.parity_of_group(g)]
        if len(par) >= 10 and sum(len(g) for g in par) >= 0.9 * m:
            return 'parity'
    bset = {frozenset(c) for c in cnf if len(c) == 2}
    for q in (3, 5):
        found = 0
        for c in cnf:
            if len(c) == q and len({abs(l) for l in c}) == q and all(frozenset((-a, -b)) in bset for a, b in combinations(c, 2)):
                found += 1
                if found >= 10:
                    return f'onehot{q}'
    bins = [c for c in cnf if len(c) == 2]
    bv = [abs(l) for c in bins for l in c]
    if len(bins) >= 10 and len(set(bv)) == len(bv):
        bvs = set(bv)
        rest = [c for c in cnf if len(c) != 2]
        if rest and sum(all(abs(l) in bvs for l in c) for c in rest) >= 0.9 * len(rest):
            return 'pairs'
    if len(X161.triples(cnf)) >= 10:
        return 'triples'
    return None


def which_gate2(cnf):
    import experiments.claude_v93_cdcl_slice as V93
    try:
        return V93.run_slice(lambda: _gate(cnf), BUDGET)
    except (V93.Slice, TimeoutError):
        return None


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x172_policy as P
    P.which_gate = which_gate2
    P.worker(cnf_path, truth, outdir, name)


def recheck(d, name):
    c, m = Path(d) / f'{name}.cert.json', Path(d) / f'{name}.model.json'
    if c.exists():
        return ('UNSAT', subprocess.run([sys.executable, 'verifier/verify_certificate_v7.py', str(c)], capture_output=True).returncode == 0)
    if m.exists():
        return ('SAT', subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, w = VM.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(m)]).returncode == 0)
    return None


def run(w6, aa18, work):
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x172_policy as P
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x125_policy_v7i as V7J
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    gc, gmax, hits, old = 0.0, 0.0, Counter(), Counter()
    old_hits = {h['id'] for h in json.loads(Path('experiments/results/x172-transcript-kind/w6_gates.json').read_text())['hits']}
    new_hits = set()
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        t = time.process_time()
        g = which_gate2(cnf)
        dt = time.process_time() - t
        gc += dt
        gmax = max(gmax, dt)
        if g:
            hits[g] += 1
            new_hits.add(s['id'])
    w6s = dict(gate_cpu_total=round(gc, 1), gate_cpu_max=round(gmax, 3), hits=len(new_hits), by_gate=dict(hits),
               new_vs_x172=sorted(new_hits - old_hits), lost_vs_x172=sorted(old_hits - new_hits))
    print(json.dumps(w6s), flush=True)
    items = [dict(id=f'aa18_{n}', path=str(Path(aa18) / 'src' / f'{n}.cnf'), truth=False) for n in ('mod5_onehot__40_1', 'mod5_onehot__40_2', 'mod5_onehot__40_0')]
    for n in (40, 60):
        for s_ in range(3):
            cnf, truth = X147.instance(n, 5, f'x187:{n}:{s_}', 'rowequiv')
            p = work / 'src' / f'mod5_{n}_{s_}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
            items.append(dict(id=p.stem, path=str(p), truth=truth))
    for it in items:
        b = Path(it['path']).read_bytes()
        it['sha256'] = hashlib.sha256(b).hexdigest()
        it['clauses'] = sum(1 for l in b.decode().splitlines() if l and l[0] not in 'cp')
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)

    def pair(t_):
        i, it = t_
        res = {}
        for a in (('v7k11t2', 'v7k11t') if i % 2 == 0 else ('v7k11t', 'v7k11t2')):
            mod = 'experiments.claude_x187_gate_budget' if a == 'v7k11t2' else 'experiments.claude_x172_policy'
            r = V7J.call_full(mod, Path(it['path']), str(it['truth']), certs, f"{it['id']}__{a}")
            r['artifact'] = recheck(certs, f"{it['id']}__{a}") if r['result'] == 'certified' else None
            res[a] = r
        return dict(it, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            print(json.dumps(dict(id=r['id'], clauses=r['clauses'], truth=r['truth'], new=(r['v7k11t2']['result'], r['v7k11t2']['route'], r['v7k11t2']['cpu'], r['v7k11t2']['artifact']),
                                  old=(r['v7k11t']['result'], r['v7k11t']['route'], r['v7k11t']['cpu']))), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(w6=w6s, n=len(rows), v7k11t2=sum(ok(r, 'v7k11t2') for r in rows), v7k11t=sum(ok(r, 'v7k11t') for r in rows),
             v7k11t2_only=[r['id'] for r in rows if ok(r, 'v7k11t2') and not ok(r, 'v7k11t')],
             v7k11t_only=[r['id'] for r in rows if ok(r, 'v7k11t') and not ok(r, 'v7k11t2')],
             artifact_failures=[(r['id'], a) for r in rows for a in ('v7k11t2', 'v7k11t') if ok(r, a) and r[a].get('artifact') and not r[a]['artifact'][1]],
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('v7k11t2', 'v7k11t')))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        worker(*sys.argv[2:6])
