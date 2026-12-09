"""W31: cold certified union with V85 (and W8b) in place of V67 (and W8).

W6's protocol, unchanged except for the routes: every attempt is a fresh
process under RLIMIT_CPU = 10 s (import, route, certificate / model
emission, standalone check), in the order w8b -> v85 -> cdcl, stopping at
the first certified attempt. Certificates are re-derived on the attempted
presentation by the step that decided:
  v85 inner steps  v41_cardinality, v55_hall, v55_shaped, v59_hall,
                   lit_counting, v74_capacity -> V79's emitters;
                   v76_xor -> V47.detect_wide at width 16 + V40;
                   v89 CDCL (slice or final) -> the CDCL run's RUP trace;
                   ordering / eo_xor / ek_xor / linear_modq / eo_xor_rup ->
                   W6's W8 emitters; eo_modq_blind -> W33's re-derivation
  w8b              as V85's new steps
Sources: W6's 3,500 (W6's prepared directory) and W24's 380 (W24's).
Output rows have W6's format; the summary compares with W6 / W24.

Run from the repository root:
  python3 -m experiments.claude_w31_v85_cold_union run W6DIR W24DIR [JOBS]
  python3 -m experiments.claude_w31_v85_cold_union one ROUTE CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task W31.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

import experiments.claude_w6_cold_union as W6

OUT = Path('experiments/results/w31-v85-cold-union')
ORDER = ('w8b', 'v85', 'cdcl')


def stage(s):
    print(json.dumps(dict(stage=s, cpu=round(time.process_time(), 3))), flush=True)


def unsat_cert(route_name, step, cnf, trace):
    if step in ('v89_cdcl_unsat', 'cdcl_slice', 'cdcl', 'cdcl_unsat'):
        st, proof = trace['cdcl']
        return dict(kind='rup', proof_lines=proof)
    if step == 'eo_modq_blind':
        import experiments.claude_w33_verify_blind_modq as W33
        c = W33.certificate(cnf)
        return c and dict(kind='eo_modq', **c)
    if step in ('ordering', 'eo_xor', 'ek_xor', 'linear_modq', 'eo_xor_rup'):
        return W6.unsat_certificate_w8(step, cnf)
    if step == 'v76_xor':
        import experiments.claude_v40_xor_reasoning as V40
        import experiments.claude_v47_wide_xor as V47
        eqs = V47.detect_wide(cnf, 16)
        sel = V40.solve(eqs)
        return sel is not None and dict(kind='xor', equations=[[list(eqs[i][0]), eqs[i][1]] for i in sel])
    import experiments.claude_v71_emit_tree as V71
    import experiments.claude_v79_emit_v67 as V79
    res = V79.certificate(step, cnf)
    if not res:
        return None
    kind, payload, _ = res
    if kind == 'capacity_hall':
        return dict(kind=kind, pigeons=payload['pigeons'], holes=V71.holes_out(payload))
    if kind == 'rup':
        return dict(kind='rup', proof_lines=payload['proof'])
    return dict(kind=kind, **payload)


def worker(route_name, cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (W6.LIMIT, W6.LIMIT + 1))
    stage('import')
    import experiments.claude_v36_cdcl_rup as V36
    import experiments.claude_v89_fast_cdcl as V89
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    raw_bytes = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]
    trace = {}
    for mod in (V36, V89):
        orig = mod.cdcl

        def f(clauses, work, orig=orig):
            st, out = orig(clauses, work)
            trace['cdcl'] = (st, out)
            return st, out
        mod.cdcl = f
    work = Counter()
    stage('route')
    if route_name == 'w8b':
        import experiments.claude_w8b_blind_modular as W8b
        ans, model = W8b.route(cnf, work)
        step = next((k[len('step_w8_'):] for k in work if k.startswith('step_w8_')), None)
    elif route_name == 'v85':
        import experiments.claude_v85_freeze as V85
        ans, model = V85.route(cnf, work)
        outer = next((k[len('step_v85_'):] for k in work if k.startswith('step_v85_')), None)
        inner = next((k[5:] for k in work if k.startswith('step_') and not k.startswith(('step_v85_', 'step_w8_', 'step_v89',
                                                                                          'step_v96', 'step_v95', 'step_v99',
                                                                                          'step_v104', 'step_v110', 'step_v98'))), None)
        step = outer if outer in ('cdcl_slice', 'cdcl', 'ordering', 'eo_xor', 'ek_xor', 'eo_modq_blind',
                                  'linear_modq', 'eo_xor_rup') else inner
    else:
        ans, model = V89.route(cnf, work)
        step = 'cdcl_sat' if ans else 'cdcl_unsat'
    if ans is None:
        print(json.dumps(dict(result='declined')), flush=True)
        return
    stage('emit')
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw_bytes)
    h = hashlib.sha256(raw_bytes).hexdigest()
    if ans is True:
        true = sorted(v for v, b in model.items() if b)
        (out / f'{name}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))
        stage('verify')
        ok, why = VM.verify(out / f'{name}.model.json')
        cert = None
    else:
        cert = unsat_cert(route_name, step, cnf, trace)
        if not cert:
            print(json.dumps(dict(result='not_reproduced', step=step)), flush=True)
            return
        if cert['kind'] == 'rup':
            lines = cert.pop('proof_lines')
            (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
            cert['proof'] = f'{name}.rup'
        (out / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **cert)))
        stage('verify')
        ok, why = VC.verify(out / f'{name}.cert.json')
    wrong = truth in ('True', 'False') and (truth == 'True') != ans
    print(json.dumps(dict(result='certified' if ok and not wrong else 'wrong' if wrong else 'rejected',
                          answer=ans, step=step, kind=None if ans else cert['kind'], reason=why,
                          cpu=round(time.process_time(), 3))), flush=True)


def attempt(work_dir, src, route):
    d = Path(work_dir) / 'certs_w31'
    d.mkdir(exist_ok=True)
    name = f'{src["id"]}__{route}'
    t0 = time.time()
    p = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w31_v85_cold_union', 'one', route,
                        str(Path(work_dir) / 'src' / f'{src["id"]}.cnf'), str(src['truth']), str(d), name],
                       capture_output=True, text=True)
    lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')]
    stages = [l['stage'] for l in lines if 'stage' in l]
    res = next((l for l in lines if 'result' in l), None)
    row = dict(route=route, wall=round(time.time() - t0, 2), returncode=p.returncode)
    if res is None:
        row.update(result='timeout' if p.returncode in (-24, -9, 152, 137) else 'error', stage=stages[-1] if stages else 'start',
                   stderr=p.stderr[-300:] if p.returncode not in (-24, -9) else None)
    else:
        row.update(res)
    return row


def run(dirs, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['panel'], json.loads(l)['id']) for l in log.open()} if log.exists() else set()
    todo = []
    for panel, wd in dirs:
        for s in json.loads((Path(wd) / 'sources.json').read_text()):
            if (panel, s['id']) not in done:
                todo.append((panel, wd, s))

    def one(job):
        panel, wd, src = job
        atts = []
        for route in ORDER:
            a = attempt(wd, src, route)
            atts.append(a)
            if a['result'] in ('certified', 'wrong'):
                break
        st = next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open')
        return dict(panel=panel, id=src['id'], sha256=src['sha256'], truth=src['truth'], aliases=src['aliases'],
                    attempts=atts, status=st, certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None))
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(one, todo):
            f.write(json.dumps(row) + '\n')
            f.flush()
    summarize()


def summarize():
    rows = [json.loads(l) for l in (OUT / 'run.jsonl').open()]
    prev = {('w6', json.loads(l)['id']): json.loads(l)['status'] for l in open('experiments/results/w6-cold-union/run.jsonl')}
    prev |= {('w24', json.loads(l)['id']): json.loads(l)['status'] for l in open('experiments/results/w24-heldout-union/run.jsonl')}
    s = {}
    for panel in ('w6', 'w24'):
        x = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(sources=len(x), status=dict(Counter(r['status'] for r in x)),
                        certified_by=dict(Counter(r['certified_by'] for r in x if r['certified_by'])),
                        previous_certified=sum(prev.get((panel, r['id'])) == 'certified' for r in x),
                        gained=sum(r['status'] == 'certified' and prev.get((panel, r['id'])) != 'certified' for r in x),
                        lost=sum(r['status'] != 'certified' and prev.get((panel, r['id'])) == 'certified' for r in x),
                        wrong=[r['id'] for r in x if r['status'] == 'wrong'],
                        rejected=sum(a['result'] == 'rejected' for r in x for a in r['attempts']),
                        not_reproduced=dict(Counter(f"{a['route']}|{a.get('step')}" for r in x for a in r['attempts']
                                                    if a['result'] == 'not_reproduced')),
                        timeouts=dict(Counter(f"{a['route']}|{a.get('stage')}" for r in x for a in r['attempts']
                                              if a['result'] == 'timeout')))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:7])
    elif sys.argv[1] == 'run':
        run([('w6', sys.argv[2]), ('w24', sys.argv[3])], int(sys.argv[4]) if len(sys.argv) > 4 else 6)
    elif sys.argv[1] == 'summarize':
        summarize()
