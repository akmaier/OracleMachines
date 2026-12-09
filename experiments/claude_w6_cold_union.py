"""W6: cold certified union after the soundness fixes.

Routes (each attempt is its own cold process under RLIMIT_CPU = 10 s,
imports, routing, certificate / model emission and checking all included):
  w8     W8's frozen blind modular route (W1-corrected checkers, W4's blind
         modulus); manifest `experiments/results/w8-blind-modular/manifest.json`
  v67    V67's frozen dispatch (W1-corrected verifier; V67's route files
         unchanged since its freeze)
  cdcl   V89's CDCL alone (W2: the general solver; same algorithm as V36)
Attempts for a source stop at the first end-to-end certified one, in the
order w8 -> v67 -> cdcl (cheap recognizers first); every attempt made is
recorded with its stage on failure (import / route / emit / verify) and CPU.
Certification is end to end: the deciding route's answer is turned into an
`oracle-cert-1` certificate (UNSAT; the proof / groups / holes are
re-derived from the ORIGINAL presentation by the step that decided, or the
CDCL run's own RUP trace) or an `oracle-model-1` witness (SAT), written next
to the original presentation's DIMACS bytes, and checked by
verifier/verify_certificate.py or verifier/verify_model.py (standard library
only) reading those files. An answer that disagrees with the recorded truth
is 'wrong'.
Sources: V67's 3,023 and W8's 830 presentations, grouped by normalized
source hash (physical_normalize); the first presentation of each source is
attempted; the others are listed as aliases with their frozen-run results.
F114 overlap: experiments/results/cnf-opus-dec09-review/f114-replay.jsonl.gz.

Run from the repository root:
  python3 -m experiments.claude_w6_cold_union prepare [WORKDIR]
  python3 -m experiments.claude_w6_cold_union run [WORKDIR] [JOBS]
  python3 -m experiments.claude_w6_cold_union one ROUTE CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task W6.
"""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/w6-cold-union')
LIMIT = 10
ORDER = ('w8', 'v67', 'cdcl')


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


def stage(s):
    print(json.dumps(dict(stage=s, cpu=round(time.process_time(), 3))), flush=True)


# ---------------------------------------------------------------- worker

def unsat_certificate_w8(step, cnf):
    from collections import Counter as Ctr
    import experiments.claude_v40_xor_reasoning as V40
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_v96_parity_principle as V96
    import experiments.claude_v99_even_colouring as V99
    import experiments.claude_v100_emit_parity as V100
    import experiments.claude_v104_countq as V104
    import experiments.claude_v105_tseitin_mod3 as V105
    import experiments.claude_v107_emit_linear as V107
    import experiments.claude_v110_random_3lin as V110
    import experiments.claude_v118_fast_local as V118
    import experiments.claude_w4_blind_modulus as W4
    import experiments.cnf_two_center_router as R
    if step == 'ordering':
        d = V95.detect([tuple(c) for c in R.physical_normalize(cnf, Ctr())])
        return d and dict(kind='rup', proof_lines=V95.proof(*d))
    if step == 'eo_xor':
        c = V96.find(cnf)
        return c and dict(kind='eo_xor', groups=c['groups'])
    if step == 'eo_xor_rup':
        gs = V100.prepass_groups(cnf)
        sel = V40.solve([V96.equation(g) for g in gs]) if gs else None
        return sel is not None and dict(kind='eo_xor', rup_exclusions=True, groups=[list(gs[i]) for i in sel])
    if step == 'ek_xor':
        c = V99.find(cnf)
        return c and dict(kind='ek_xor', groups=c['groups'])
    if step == 'eo_modq':
        for q in (3, 5, 7, 4):
            c = V104.find_q(cnf, q)
            if c is not None:
                return dict(kind='eo_modq', **c)
        return None
    if step == 'linear_modq':
        saved = V105.allowed_tuples
        V105.allowed_tuples = V118.fast_allowed
        try:
            for q in W4.candidates(cnf):
                c = V110.find(cnf, q)
                if c is not None:
                    return V107.to_file(c)
        finally:
            V105.allowed_tuples = saved
        return None
    raise ValueError(step)


def worker(route_name, cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    stage('import')
    from collections import Counter as Ctr
    import experiments.claude_v36_cdcl_rup as V36
    import experiments.claude_v89_fast_cdcl as V89
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    raw_bytes = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]
    trace = {}

    def recording(mod):
        orig = mod.cdcl

        def f(clauses, work):
            st, out = orig(clauses, work)
            trace['cdcl'] = (st, out)
            return st, out
        mod.cdcl = f
    recording(V36)
    recording(V89)
    work = Ctr()
    stage('route')
    if route_name == 'w8':
        import experiments.claude_w8_blind_modular as W8
        ans, model = W8.route(cnf, work)
        step = next((k[len('step_w8_'):] for k in work if k.startswith('step_w8_')), None)
    elif route_name == 'v67':
        import experiments.claude_v67_ordered_certified as V67
        ans, model = V67.route(cnf, work)
        step = next((k[5:] for k in work if k.startswith('step_') and not k.startswith('step_v89')), None)
    else:
        ans, model = V89.route(cnf, work)
        step = 'cdcl_sat' if ans else 'cdcl_unsat'
    if ans is None:
        print(json.dumps(dict(result='declined')), flush=True)
        return
    stage('emit')
    out = Path(outdir)
    src = raw_bytes
    (out / f'{name}.cnf').write_bytes(src)
    h = hashlib.sha256(src).hexdigest()
    if ans is True:
        true = sorted(v for v, b in model.items() if b)
        (out / f'{name}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))
        stage('verify')
        ok, why = VM.verify(out / f'{name}.model.json')
    else:
        if step in ('cdcl_unsat', 'v36_cdcl_unsat'):
            st, proof = trace['cdcl']
            cert = dict(kind='rup', proof_lines=proof)
        elif route_name == 'w8':
            cert = unsat_certificate_w8(step, cnf)
        else:
            import experiments.claude_v79_emit_v67 as V79
            import experiments.claude_v71_emit_tree as V71
            res = V79.certificate(step, cnf)
            if res:
                kind, payload, _ = res
                if kind == 'capacity_hall':
                    cert = dict(kind=kind, pigeons=payload['pigeons'], holes=V71.holes_out(payload))
                elif kind == 'rup':
                    cert = dict(kind='rup', proof_lines=payload['proof'])
                else:
                    cert = dict(kind=kind, **payload)
            else:
                cert = None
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


# ---------------------------------------------------------------- driver

def prepare(work_dir):
    from collections import Counter as Ctr
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_w8_blind_modular as W8
    import experiments.cnf_two_center_router as R
    from experiments.measure_cnf_one_bit_bounds import source_hash
    src = Path(work_dir) / 'src'
    src.mkdir(parents=True, exist_ok=True)
    v67 = json.loads((V67.OUT / 'run.json').read_text())['rows']
    w8 = json.loads((W8.OUT / 'run.json').read_text())['rows']
    pres = [('v67', g, p, n, raw, t, r['decided']) for (g, p, n, raw, t), r in zip(V67.items(), v67)]
    pres += [('w8', g, p, n, raw, t, r['decided']) for (g, p, n, raw, t), r in zip(W8.items(), w8)]
    by = defaultdict(list)
    for i, (run, g, p, n, raw, t, dec) in enumerate(pres):
        h = source_hash(R.physical_normalize([tuple(c) for c in raw], Ctr()))
        if not by[h]:
            (src / f'{len(by) - 1:05d}.cnf').write_text(dimacs([list(c) for c in raw]))
        by[h].append(dict(run=run, group=g, panel=p, name=n, truth=t, frozen_decided=dec))
    sources = []
    for i, (h, al) in enumerate(by.items()):
        truths = {a['truth'] for a in al if a['truth'] is not None}
        sources.append(dict(id=f'{i:05d}', sha256=h, truth=truths.pop() if len(truths) == 1 else None,
                            truth_conflict=len(truths) > 0, aliases=al))
    (Path(work_dir) / 'sources.json').write_text(json.dumps(sources))
    print(f'{len(pres)} presentations, {len(sources)} sources')


def attempt(work_dir, src, route):
    d = Path(work_dir) / 'certs'
    d.mkdir(exist_ok=True)
    name = f'{src["id"]}__{route}'
    t0 = time.time()
    p = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w6_cold_union', 'one', route,
                        str(Path(work_dir) / 'src' / f'{src["id"]}.cnf'), str(src['truth']), str(d), name],
                       capture_output=True, text=True)
    lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')]
    stages = [l['stage'] for l in lines if 'stage' in l]
    res = next((l for l in lines if 'result' in l), None)
    ru = p.returncode
    row = dict(route=route, wall=round(time.time() - t0, 2), returncode=ru)
    if res is None:
        row.update(result='timeout' if ru in (-24, -9, 152, 137) else 'error', stage=stages[-1] if stages else 'start',
                   stderr=p.stderr[-300:] if ru not in (-24, -9) else None)
    else:
        row.update(res)
    return row


def run(work_dir, jobs):
    from concurrent.futures import ThreadPoolExecutor
    sources = json.loads((Path(work_dir) / 'sources.json').read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()

    def one(src):
        atts = []
        for route in ORDER:
            a = attempt(work_dir, src, route)
            atts.append(a)
            if a['result'] in ('certified', 'wrong'):
                break
        st = next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open')
        return dict(id=src['id'], sha256=src['sha256'], truth=src['truth'], truth_conflict=src['truth_conflict'],
                    aliases=src['aliases'], attempts=atts, status=st, limit_cpu_seconds=LIMIT,
                    certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None))
    todo = [s for s in sources if s['id'] not in done]
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(one, todo):
            f.write(json.dumps(row) + '\n')
            f.flush()


def summarize():
    rows = [json.loads(l) for l in (OUT / 'run.jsonl').open()]
    f114 = {}
    for l in gzip.open('experiments/results/cnf-opus-dec09-review/f114-replay.jsonl.gz', 'rt'):
        r = json.loads(l)
        f114[r['sha256']] = r
    s = dict(sources=len(rows), presentations=sum(len(r['aliases']) for r in rows),
             status=dict(Counter(r['status'] for r in rows)),
             certified_by=dict(Counter(r['certified_by'] for r in rows if r['certified_by'])),
             by_truth={str(t): dict(Counter(r['status'] for r in rows if r['truth'] == t)) for t in (True, False, None)},
             wrong=[r['id'] for r in rows if r['status'] == 'wrong'],
             rejected_attempts=sum(a['result'] == 'rejected' for r in rows for a in r['attempts']),
             timeouts_by_stage=dict(Counter(f"{a['route']}|{a.get('stage')}" for r in rows for a in r['attempts']
                                            if a['result'] == 'timeout')),
             not_reproduced=dict(Counter(f"{a['route']}|{a.get('step')}" for r in rows for a in r['attempts']
                                         if a['result'] == 'not_reproduced')))
    inf = [r for r in rows if r['sha256'] in f114]
    s['f114_overlap'] = dict(
        sources=len(inf), certified=sum(r['status'] == 'certified' for r in inf),
        prior_decided=sum(f114[r['sha256']]['prior_status'] == 'decided' for r in inf),
        newly_certified=sum(r['status'] == 'certified' and f114[r['sha256']]['prior_status'] != 'decided' for r in inf),
        prior_decided_now_open=sum(r['status'] != 'certified' and f114[r['sha256']]['prior_status'] == 'decided'
                                   for r in inf))
    new = [r for r in rows if r['sha256'] not in f114]
    fam = Counter()
    for r in new:
        fam[(r['aliases'][0]['group'], r['status'])] += 1
    s['outside_f114'] = dict(sources=len(new), certified=sum(r['status'] == 'certified' for r in new),
                             by_group={f'{g}|{st}': n for (g, st), n in sorted(fam.items())})
    s['cpu'] = dict(total=round(sum(a.get('cpu', 0) or 0 for r in rows for a in r['attempts']), 1))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'one':
        worker(*sys.argv[2:7])
    elif cmd == 'prepare':
        prepare(sys.argv[2])
    elif cmd == 'run':
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 6)
    elif cmd == 'summarize':
        summarize()
