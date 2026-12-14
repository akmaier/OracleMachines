"""AB5: why W6 source 02582 (wphp_sinz_5_64, UNSAT) is certified by v7j in AA1 but not in X149.

Recorded: AA1's v7j certified it by the 'construct' route at 10.03 CPU seconds (v7: 7.94 s); X149's v7j and v7k timed out
at 10.0 s; X175 / X172 (other days, other load) timed out as well. Hypothesis to test: a clock-edge source whose
deterministic work is the same in every run and whose CPU need sits at about 10 s, so the verdict follows CPU speed.
Runs (same machine and interpreter for all; environment recorded per run: platform, Python build, CPU model, load
average before / after, PYTHONHASHSEED):
  paired    three cold repeats at the policy clock (10 s): v7j and v7 alternating order, as AA1 / X149 ran them
  uncapped  v7j and v7 with the clock raised to 60 s (the same worker code, LIMIT patched in a wrapper): the CPU each
            stage really needs, and the certificate it ends with
  hashseed  v7j uncapped under PYTHONHASHSEED = 0, 1, 2: whether stage work or certificate bytes depend on hash order
Sources: 02582 and controls from the same generator families: wphp_sinz_5_16 / 5_32 (02578, 02580), wphp_sinz_sat_5_64
(02583), wphp_totalizer_5_32 / 5_64 (02628, 02630).
Per run: every worker event (attempted routes, stage CPU), final result, certificate SHA-256 and line count; every
certificate is re-verified by verify_certificate_v4 in a separate process.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ab5_source_02582 run W6DIR WORK
  python3 -m experiments.claude_ab5_source_02582 uncapped MODULE CNF TRUTH OUTDIR NAME   (wrapper worker)
Written by Opus (Claude Opus 5.5) for todo.md task AB5.
"""
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

OUT = Path('experiments/results/ab5-source-02582')
ARMS = {'v7j': 'experiments.claude_x125_policy_v7i', 'v7': 'experiments.claude_x105_policy_v7'}
SOURCES = ['02582', '02578', '02580', '02583', '02628', '02630']


def env():
    try:
        cpu = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True).stdout.strip()
    except Exception:
        cpu = None
    return dict(platform=platform.platform(), python=sys.version.split()[0], implementation=platform.python_implementation(),
                build=platform.python_build()[1], compiler=platform.python_compiler(), cpu=cpu)


def uncapped(module, cnf, truth, outdir, name):
    m = importlib.import_module(module)
    m.LIMIT = 60
    m.worker(cnf, truth, outdir, name)


def call(mod, cnf, truth, d, name, uncapped_=False, hashseed=None):
    for p in Path(d).glob(f'{name}.*'):
        p.unlink()
    e = dict(os.environ)
    if hashseed is not None:
        e['PYTHONHASHSEED'] = str(hashseed)
    cmd = ([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ab5_source_02582', 'uncapped', mod] if uncapped_ else
           [sys.executable, '-W', 'ignore', '-m', mod, 'one'])
    load0 = os.getloadavg()
    t0 = time.time()
    pr = subprocess.run(cmd + [str(cnf), str(truth), str(d), name], capture_output=True, text=True, env=e)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((x for x in ev if 'final' in x), None)
    r = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), route=fin.get('route') if fin else None,
             cpu=fin['cpu'] if fin else None, wall=round(time.time() - t0, 2), returncode=pr.returncode, load_before=[round(x, 2) for x in load0],
             load_after=[round(x, 2) for x in os.getloadavg()], hashseed=hashseed,
             events=[{k: v for k, v in x.items() if k in ('attempt', 'stage', 'result', 'route_cpu', 'cpu', 'final', 'route', 'error')} for x in ev])
    c = Path(d) / f'{name}.cert.json'
    if c.exists():
        r['cert_sha256'] = hashlib.sha256(c.read_bytes()).hexdigest()
        cert = json.loads(c.read_text())
        if cert.get('kind') == 'rup':
            r['cert_lines'] = sum(1 for _ in open(Path(d) / cert['proof']))
        else:
            r['cert_holes'] = len(cert.get('holes', []))
        vp = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_certificate_v4 as V4; ok, why = V4.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(c)],
                            capture_output=True, text=True)
        r['recheck'] = 'ok' if vp.returncode == 0 else 'FAIL ' + vp.stdout.strip()[:80]
    return r


def run(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = {s['id']: s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    rows = []
    E = env()
    print(json.dumps(E), flush=True)
    for sid in SOURCES:
        s = srcs[sid]
        cnf = Path(w6) / 'src' / f'{sid}.cnf'
        base = dict(id=sid, name=s['aliases'][0]['name'], truth=s.get('truth'), sha256=s['sha256'])
        for k in range(3):
            for a in (('v7j', 'v7') if k % 2 == 0 else ('v7', 'v7j')):
                r = call(ARMS[a], cnf, 'None', certs, f'{sid}__{a}__paired{k}')
                rows.append(dict(base, mode='paired', rep=k, arm=a, **r))
                print(json.dumps({x: y for x, y in rows[-1].items() if x != 'events'}), flush=True)
        for a in ('v7j', 'v7'):
            r = call(ARMS[a], cnf, 'None', certs, f'{sid}__{a}__uncapped', uncapped_=True)
            rows.append(dict(base, mode='uncapped', rep=0, arm=a, **r))
            print(json.dumps({x: y for x, y in rows[-1].items() if x != 'events'}), flush=True)
        if sid == '02582':
            for hs in (0, 1, 2):
                r = call(ARMS['v7j'], cnf, 'None', certs, f'{sid}__v7j__hash{hs}', uncapped_=True, hashseed=hs)
                rows.append(dict(base, mode='hashseed', rep=hs, arm='v7j', **r))
                print(json.dumps({x: y for x, y in rows[-1].items() if x != 'events'}), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    rec = lambda sid, a: next(json.loads(l) for l in open('experiments/results/aa1-w6-transfer/run.jsonl') if json.loads(l)['id'] == sid)[a]
    x149 = lambda sid, a: next(json.loads(l) for l in open('experiments/results/x149-v7k-w6/run.jsonl') if json.loads(l)['id'] == sid).get(a)
    summ = {}
    for sid in SOURCES:
        rs = [r for r in rows if r['id'] == sid]
        summ[sid] = dict(name=rs[0]['name'],
                         aa1={a: (rec(sid, a)['result'], rec(sid, a)['cpu']) for a in ARMS},
                         x149_v7j=(x149(sid, 'v7j') or {}).get('result'), x149_v7j_cpu=(x149(sid, 'v7j') or {}).get('cpu'),
                         paired={a: [(r['result'], r['cpu']) for r in rs if r['mode'] == 'paired' and r['arm'] == a] for a in ARMS},
                         uncapped={a: next(((r['result'], r['route'], r['cpu'], r.get('cert_sha256', '')[:12], r.get('recheck')) for r in rs if r['mode'] == 'uncapped' and r['arm'] == a), None) for a in ARMS},
                         hashseed=[(r['result'], r['cpu'], r.get('cert_sha256', '')[:12]) for r in rs if r['mode'] == 'hashseed'],
                         rechecks=sorted({r.get('recheck') for r in rs if r.get('recheck')}))
    (OUT / 'run.json').write_text(json.dumps(dict(env=E, sources=summ), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        uncapped(*sys.argv[2:7])
