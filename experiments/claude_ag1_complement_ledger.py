"""AG1: one 41-row ledger for W6's complement of the frozen portfolio (the noon review's 30 C7 + 11 C6 timeouts), from
original bytes, separating offline, isolated-route and one-clock portfolio outcomes; plus a SAT and an UNSAT control.

Sources: experiments/results/cnf-opus-dec16-noon/audit.json partition.w6_unresolved (41 rows, sha256 checked against
the bytes); controls: the first decided C6 source of each truth, preferring 'wphp*' (C6 has no decided wphp SAT source) in AC16's cells / X251's frozen W6 run.
Columns (each a separate process; CPU = the child's user + system time):
  offline     z3 on the original CNF, 120 s wall budget; SAT models checked by verify_model on the bytes; UNSAT is z3's
              unchecked verdict (labelled so); used only as an offline reference, never as a portfolio decision
  isolated    each route alone under one 10 s CPU clock (RLIMIT before reading): ordering (AE11), drop_pred (AD2),
              matching (AE3, model checked on every clause), totalizer (AF11 trees + AD3 proof, v4-checked), hall (AE5,
              v4-checked; any number of holes), hall_csp_pm (AF3's AC6 kept matching, seeds 0-2, each its own 10 s);
              a route counts only with a checked artifact
  portfolio   the frozen v7k23 (X257), X251's v7k23t (php table) and AF12's v7k25, one 10 s CPU clock each, every
              artifact replayed by verifier v11 -- a gain counts only here
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag1_complement_ledger W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AG1.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ag1-complement-ledger')
PORTFOLIO = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}
ROUTES = ('ordering', 'drop_pred', 'matching', 'totalizer', 'hall', 'hall_csp_pm:0', 'hall_csp_pm:1', 'hall_csp_pm:2')


def route_child(route, cnf_path):
    """Runs one isolated route under a 10 s CPU clock; prints one JSON line (result, checked)."""
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import tempfile
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    out = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    td = Path(tempfile.mkdtemp())

    def check_model(model):
        (td / 'm.cnf').write_bytes(raw)
        (td / 'm.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
        return VM.verify(td / 'm.model.json')[0]
    if route == 'ordering':
        import experiments.claude_ae11_streaming_ordering as AE11
        import verify_certificate_v10 as V10
        cert, _ = AE11.route(raw)
        if not cert:
            return out(result='no structure')
        (td / 'o.cnf').write_bytes(raw)
        (td / 'o.cert.json').write_text(json.dumps(dict(cert, format='oracle-cert-10')))
        ok, why = V10.verify(td / 'o.cert.json')
        return out(result='UNSAT' if ok else f'rejected {why}', checked=ok)
    if route == 'drop_pred':
        import experiments.claude_ad2_dropped_pred_model as AD2
        model, _ = AD2.selective(raw)
        if not model:
            return out(result='no model')
        ok = check_model(model)
        return out(result='SAT' if ok else 'model rejected', checked=ok)
    if route == 'matching':
        import experiments.claude_ae3_matching_models as AE3
        model, st, cnf, why = AE3.route(raw)
        if model is None:
            return out(result=why)
        ok = check_model(model)
        return out(result='SAT' if ok else 'model rejected', checked=ok)
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    if route == 'totalizer':
        import experiments.claude_af12_v7k25 as AF12
        said = []                                    # AF12's structural stage; only a totalizer_tree artifact counts here
        r = AF12.structural(raw, h, td, 't', lambda **kw: said.append(kw))
        fin = next((s for s in said if 'final' in s), None)
        if not fin or fin.get('route') != 'totalizer_tree':
            return out(result='; '.join(f"{s.get('attempt')}:{s.get('result')}" for s in said if 'attempt' in s) or 'none')
        import verify_certificate_v4 as V4
        ok, why = V4.verify(td / 't.cert.json')
        return out(result='UNSAT' if ok else f'rejected {why}', checked=ok)
    if route == 'hall':
        import experiments.claude_ae5_new_routes_audit as AE5
        r = AE5.hall(cnf, raw, td, 'h')
        return out(result='UNSAT' if r['result'] == 'certified' else r['result'], checked=r['result'] == 'certified')
    if route.startswith('hall_csp_pm'):
        import experiments.claude_ac6_partial_matching as AC6
        seed = int(route.split(':')[1])
        r = AC6.one(('w6', cnf_path, '', seed, 'pm', str(td), None))
        res = r.get('result')
        return out(result='SAT' if res == 'model' else (res or ('no structure' if not r.get('recognized') else 'none')), checked=res == 'model')
    return out(result='unknown route')


def offline_child(cnf_path):
    sys.path.insert(0, 'verifier')
    import tempfile
    import z3
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = VM.read_dimacs(raw)
    s = z3.Solver()
    s.set('timeout', 120000)
    X = {}
    lit = lambda l: X.setdefault(abs(l), z3.Bool(f'v{abs(l)}')) if l > 0 else z3.Not(X.setdefault(abs(l), z3.Bool(f'v{abs(l)}')))
    for c in cnf:
        s.add(z3.Or([lit(l) for l in c]) if c else z3.BoolVal(False))
    t0 = time.time()
    res = s.check()
    wall = round(time.time() - t0, 1)
    if res == z3.sat:
        m = s.model()
        true = sorted(v for v, x in X.items() if z3.is_true(m.eval(x, model_completion=True)))
        td = Path(tempfile.mkdtemp())
        (td / 'z.cnf').write_bytes(raw)
        (td / 'z.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=true)))
        ok = VM.verify(td / 'z.model.json')[0]
        print(json.dumps(dict(result='SAT' if ok else 'model rejected', checked=ok, wall=wall)))
    elif res == z3.unsat:
        print(json.dumps(dict(result='UNSAT (z3, unchecked)', checked=False, wall=wall)))
    else:
        print(json.dumps(dict(result='unknown (120 s)', checked=False, wall=wall)))


def child(args):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag1_complement_ledger'] + args, capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 2)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    if ev:
        return dict(ev[-1], child_cpu=cpu)
    return dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}', checked=False, child_cpu=cpu)


def one(it, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    row = dict(it)
    row['offline'] = child(['offline', it['path']])
    row['isolated'] = {r: child(['route', r, it['path']]) for r in ROUTES}
    row['portfolio'] = {}
    certs = Path(work) / 'certs'
    for a, mod in PORTFOLIO.items():
        nm = f"{it['id']}__{a}"
        r = AE6.call(mod, it['path'], certs, nm)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
        row['portfolio'][a] = r
    return row


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    (Path(work) / 'certs').mkdir(parents=True, exist_ok=True)
    audit = json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']
    items = []
    for u in audit:
        p = Path(w6) / 'src' / f"{u['id']}.cnf"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == u['sha256'], u['id']
        items.append(dict(id=u['id'], name=u['name'], cell=u['cell'], truth=u['truth'], sha256=u['sha256'], path=str(p), role='complement'))
    cells = {json.loads(l)['id'][3:]: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl') if json.loads(l)['id'].startswith('w6:')}
    union = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x251-php-table/w6/run.jsonl')}
    for t in (True, False):
        dec = [i for i in sorted(cells) if cells[i]['cell'] == 'C6' and union[i]['truth'] is t and union[i]['v7k17']['result'] == 'certified']
        i = next((i for i in dec if union[i]['name'].startswith('wphp')), dec[0])   # C6 has no decided wphp SAT source
        p = Path(w6) / 'src' / f'{i}.cnf'
        items.append(dict(id=i, name=union[i]['name'], cell='C6', truth=t, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), path=str(p),
                          role='control_sat' if t else 'control_unsat'))
    load0 = os.getloadavg()
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda it: one(it, work), items))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    want = lambda t: 'SAT' if t else 'UNSAT'
    for r in rows:
        r['offline_decided'] = r['offline']['result'].startswith(want(r['truth']))
        r['isolated_routes'] = sorted(k for k, v in r['isolated'].items() if v.get('checked') and v['result'] == want(r['truth']))
        r['portfolio_arms'] = sorted(a for a, v in r['portfolio'].items() if ok(v) and v.get('answer') == r['truth'])
        r['wrong'] = sorted(a for a, v in r['portfolio'].items() if ok(v) and v.get('answer') is not None and v['answer'] != r['truth'])
    comp = [r for r in rows if r['role'] == 'complement']
    s = dict(n=len(comp), by_cell={c: dict(n=sum(1 for r in comp if r['cell'] == c),
                                           offline=sum(r['offline_decided'] for r in comp if r['cell'] == c),
                                           isolated_any=sum(bool(r['isolated_routes']) for r in comp if r['cell'] == c),
                                           portfolio={a: sum(a in r['portfolio_arms'] for r in comp if r['cell'] == c) for a in PORTFOLIO})
                                   for c in ('C6', 'C7')},
             isolated_by_route={k: sum(k in r['isolated_routes'] for r in comp) for k in ROUTES},
             isolated_only=[(r['id'], r['name'], r['isolated_routes']) for r in comp if r['isolated_routes'] and not r['portfolio_arms']],
             portfolio_gains=[(r['id'], r['name'], r['portfolio_arms']) for r in comp if r['portfolio_arms']],
             remainder=[(r['id'], r['name'], r['truth'], r['offline']['result']) for r in comp if not r['portfolio_arms']],
             controls=[(r['role'], r['id'], r['name'], r['portfolio_arms'], r['isolated_routes']) for r in rows if r['role'] != 'complement'],
             wrong=[(r['id'], r['wrong']) for r in rows if r['wrong']], load=[load0, os.getloadavg()])
    (OUT / 'ledger.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'route':
        route_child(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'offline':
        offline_child(sys.argv[2])
    else:
        main(*sys.argv[1:3])
