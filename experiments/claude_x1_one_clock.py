"""X1: one clock per source.

W6's cold ledger charges a separate 10 CPU s deadline to every attempt
(w8 -> v67 -> cdcl, each a fresh process): all 109 of its CDCL rescues
followed a timed-out attempt. Here every (source, policy) is ONE process
under RLIMIT_CPU = 10 s (hard 11) that does everything -- imports, all
routes in order, certificate / model emission and the standalone check
on the original bytes -- so the 10 s covers the whole policy. No child
processes. Policies (frozen in x1-one-clock/manifest.json before the run):
  struct    W31's routes in one process: w8b (slice 1.5 s) -> v85 (slice
            4.5 s; its inner slices nest) -> V89 CDCL (rest of the clock)
  w6order   W6's routes, same slices: w8 -> v67 -> V89 CDCL
  cdcl      V89 CDCL alone (the whole clock)
A route that answers but whose certificate is rejected or not reproduced
passes to the next route (time permitting); first certified wins.
Inputs (W6's prepared directory): W6's 109 late CDCL successes, its 84
open sources, and a seeded sample (crc32 order, 60 each) of its w8 and
v67 successes. Reported per source and policy: attempts with their CPU,
total CPU (= the process's; RLIMIT kills are 'timeout' with the last
stage), original-byte sha256, checked verdict; newly covered / lost /
still open against W6, split by SAT / UNSAT.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x1_one_clock freeze
  python3 -m experiments.claude_x1_one_clock run W6DIR [JOBS]
  python3 -m experiments.claude_x1_one_clock x18x22 W6DIR [JOBS]   (X18 struct2 and X22 interleave, W6's 3,500; v4)
  python3 -m experiments.claude_x1_one_clock full W6DIR [JOBS]   (W6's 3,500; resumes the replay's log; groups
                                                                    keep the replay's names: w8_sample = all w8, ...)
  python3 -m experiments.claude_x1_one_clock one POLICY CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X1.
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
import zlib

OUT = Path('experiments/results/x1-one-clock')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
PLANS = {'struct': [('w8b', 1.5), ('v85', 4.5), ('cdcl', None)],
         'w6order': [('w8', 1.5), ('v67', 4.5), ('cdcl', None)],
         'cdcl': [('cdcl', None)],
         'struct2': [('v85', 6.0), ('w8b', 1.5), ('cdcl', None)],                # X18 (v4 freeze)
         'interleave': [('cdcl', 1.0), ('w8', 1.5), ('v67', 4.5), ('cdcl', None)]}   # X22 (v4 freeze)
BATCHES = {'x1': ('struct', 'w6order', 'cdcl'), 'x18x22': ('struct2', 'interleave')}
SAMPLE = 60
FILES = ['experiments/claude_x1_one_clock.py', 'experiments/claude_w31_v85_cold_union.py',
         'experiments/claude_w6_cold_union.py', 'experiments/claude_v93_cdcl_slice.py',
         'experiments/claude_v89_fast_cdcl.py', 'experiments/claude_v85_freeze.py',
         'experiments/claude_w8b_blind_modular.py', 'experiments/claude_w8_blind_modular.py',
         'experiments/claude_v67_ordered_certified.py', 'verifier/verify_certificate.py', 'verifier/verify_model.py']


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def decide(route, cnf, work):
    if route == 'w8b':
        import experiments.claude_w8b_blind_modular as W8b
        ans, model = W8b.route(cnf, work)
        return ans, model, next((k[8:] for k in work if k.startswith('step_w8_')), None)
    if route == 'w8':
        import experiments.claude_w8_blind_modular as W8
        ans, model = W8.route(cnf, work)
        return ans, model, next((k[8:] for k in work if k.startswith('step_w8_')), None)
    if route == 'v85':
        import experiments.claude_v85_freeze as V85
        ans, model = V85.route(cnf, work)
        outer = next((k[9:] for k in work if k.startswith('step_v85_')), None)
        inner = next((k[5:] for k in work if k.startswith('step_') and not k.startswith(
            ('step_v85_', 'step_w8_', 'step_v89', 'step_v96', 'step_v95', 'step_v99', 'step_v104', 'step_v110', 'step_v98'))), None)
        return ans, model, (outer if outer in ('cdcl_slice', 'cdcl', 'ordering', 'eo_xor', 'ek_xor', 'eo_modq_blind',
                                              'linear_modq', 'eo_xor_rup') else inner)
    if route == 'v67':
        import experiments.claude_v67_ordered_certified as V67
        ans, model = V67.route(cnf, work)
        return ans, model, next((k[5:] for k in work if k.startswith('step_') and not k.startswith('step_v89')), None)
    import experiments.claude_v89_fast_cdcl as V89
    ans, model = V89.route(cnf, work)
    return ans, model, 'cdcl_sat' if ans else 'cdcl_unsat'


def worker(policy, cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    say(stage='import')
    import experiments.claude_v36_cdcl_rup as V36
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w31_v85_cold_union as W31
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    raw_bytes = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw_bytes).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]
    trace = {}
    for mod in (V36, V89):
        orig = mod.cdcl

        def f(clauses, work, orig=orig):
            st, out = orig(clauses, work)
            trace['cdcl'] = (st, out)
            return st, out
        mod.cdcl = f
    out = Path(outdir)
    for route, sl in PLANS[policy]:
        trace.clear()
        work = Counter()
        t0 = time.process_time()
        say(stage=f'route_{route}')
        try:
            res = decide(route, cnf, work) if sl is None else V93.run_slice(lambda: decide(route, cnf, work), sl)
        except (V93.Slice, TimeoutError):
            res = None
        except Exception as e:                      # a route's own failure passes to the next route
            say(attempt=route, result='error', error=repr(e)[:200], route_cpu=round(time.process_time() - t0, 3))
            continue
        if res is None or res[0] is None:
            say(attempt=route, result='slice' if res is None else 'declined', route_cpu=round(time.process_time() - t0, 3))
            continue
        ans, model, step = res
        say(stage=f'emit_{route}')
        if ans is True:
            true = sorted(v for v, b in model.items() if b)
            p = out / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))
            (out / f'{name}.cnf').write_bytes(raw_bytes)
            say(stage=f'verify_{route}')
            ok, why = VM.verify(p)
            kind = 'model'
        else:
            if step == 'v36_cdcl_unsat':
                step = 'cdcl_unsat'
            try:
                if route == 'w8' and step not in ('cdcl_unsat',):    # W6's own emitter for W8's steps (v2: W31's
                    import experiments.claude_w6_cold_union as W6     # raised ValueError on eo_modq)
                    cert = W6.unsat_certificate_w8(step, cnf)
                else:
                    cert = W31.unsat_cert(route, step, cnf, trace)
            except KeyError:                        # a CDCL step without a recorded trace
                cert = None
            if not cert:
                say(attempt=route, result='not_reproduced', step=step, route_cpu=round(time.process_time() - t0, 3))
                continue
            if cert['kind'] == 'rup':
                lines = cert.pop('proof_lines')
                (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                cert['proof'] = f'{name}.rup'
            p = out / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **cert)))
            (out / f'{name}.cnf').write_bytes(raw_bytes)
            say(stage=f'verify_{route}')
            ok, why = VC.verify(p)
            kind = cert['kind']
        wrong = truth in ('True', 'False') and (truth == 'True') != ans
        r = 'certified' if ok and not wrong else 'wrong' if wrong else 'rejected'
        say(attempt=route, result=r, answer=ans, step=step, kind=kind, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=ans, sha256=h)
            return
    say(final='open', sha256=h)


def inputs(w6dir, full=False):
    rows = [json.loads(l) for l in open('experiments/results/w6-cold-union/run.jsonl')]
    if full:                                          # W6's whole panel, grouped by W6's outcome
        g = {'cdcl': 'late_cdcl', None: 'open', 'w8': 'w8_sample', 'v67': 'v67_sample'}
        return [(g[r['certified_by']], r) for r in rows]
    key = lambda r: zlib.crc32(f'x1:{r["id"]}'.encode())
    late = [r for r in rows if r['certified_by'] == 'cdcl']
    opn = [r for r in rows if r['status'] == 'open']
    first = sorted([r for r in rows if r['certified_by'] == 'w8'], key=key)[:SAMPLE]
    second = sorted([r for r in rows if r['certified_by'] == 'v67'], key=key)[:SAMPLE]
    return [(g, r) for g, rs in (('late_cdcl', late), ('open', opn), ('w8_sample', first), ('v67_sample', second)) for r in rs]


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, plans=PLANS, sample=SAMPLE,
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one(w6dir, grp, row, policy):
    d = Path(w6dir) / 'certs_x1'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__{policy}'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x1_one_clock', 'one', policy,
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    stages = [e for e in ev if 'stage' in e]
    out = dict(id=row['id'], group=grp, truth=row['truth'], policy=policy, w6_status=row['status'],
               w6_by=row['certified_by'], wall=round(time.time() - t0, 2), returncode=pr.returncode,
               attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), answer=fin.get('answer'), sha256=fin['sha256'], cpu=fin['cpu'])
    else:
        out.update(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error',
                   stage=stages[-1]['stage'] if stages else 'start', stage_cpu=stages[-1]['cpu'] if stages else None,
                   cpu=float(LIMIT) if pr.returncode in (-24, -9, 152, 137) else None,     # killed at the clock
                   stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:])
    return out


def run(w6dir, jobs, full=False, batch='x1'):
    import experiments.claude_u1_union as U
    man = json.loads(MANIFEST.read_text())
    for f, h in man['files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    pols = BATCHES[batch]
    items = [(g, r, p) for g, r in inputs(w6dir, full) for p in pols]
    log = OUT / ('run.jsonl' if batch == 'x1' else f'run_{batch}.jsonl')
    done = {(json.loads(l)['id'], json.loads(l)['policy']) for l in log.open()} if log.exists() else set()
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(lambda t: one(w6dir, *t), [t for t in items if (t[1]['id'], t[2]) not in done]):
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps({k: row.get(k) for k in ('id', 'group', 'policy', 'result', 'route', 'cpu')}), flush=True)
    rows = [json.loads(l) for l in log.open()]
    s = {}
    for pol in pols:
        g = [r for r in rows if r['policy'] == pol]
        s[pol] = {grp: dict(n=sum(r['group'] == grp for r in g),
                            certified=sum(r['group'] == grp and r['result'] == 'certified' for r in g),
                            sat=sum(r['group'] == grp and r['result'] == 'certified' and r['answer'] is True for r in g),
                            unsat=sum(r['group'] == grp and r['result'] == 'certified' and r['answer'] is False for r in g),
                            timeout=sum(r['group'] == grp and r['result'] == 'timeout' for r in g))
                  for grp in ('late_cdcl', 'open', 'w8_sample', 'v67_sample')}
        s[pol]['newly_covered'] = dict(Counter(str(r['truth']) for r in g if r['w6_status'] == 'open' and r['result'] == 'certified'))
        s[pol]['lost'] = dict(Counter(str(r['truth']) for r in g if r['w6_status'] == 'certified' and r['result'] != 'certified'))
        s[pol]['still_open'] = dict(Counter(str(r['truth']) for r in g if r['w6_status'] == 'open' and r['result'] != 'certified'))
        s[pol]['wrong'] = sum(r['result'] == 'wrong' for r in g)
        s[pol]['cpu_total'] = round(sum(r['cpu'] or 0 for r in g), 1)
    (OUT / ('run.json' if batch == 'x1' else f'run_{batch}.json')).write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:7])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3, full=sys.argv[1] in ('full', 'x18x22'),
            batch='x18x22' if sys.argv[1] == 'x18x22' else 'x1')
