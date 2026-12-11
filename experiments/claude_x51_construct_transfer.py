"""X51: the construct step alone on all of W24 (held-out test, after X41 / X44).

X44's construct step (X46 recovery with X41's six families, oracle-cert-4
with signed refs, checked by verifier/verify_certificate_v4.py) is run with
no slice on every one of W24's 380 sources, SAT and UNSAT, each in a fresh
process with RLIMIT_CPU = 60 s (to see the full cost distribution).
Recorded per source: recognized family or decline, certificate verified,
CPU. Requirements: every SAT source declined; 0 false recognitions (a
recognized source whose certificate fails or whose truth is SAT).

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x51_construct_transfer run W24DIR
  python3 -m experiments.claude_x51_construct_transfer one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X51.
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

OUT = Path('experiments/results/x51-construct-transfer')
LIMIT = 60


def worker(cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    import experiments.claude_x41_renamed_heldout as X41
    import experiments.claude_x43_signed_sharing as X43
    import experiments.claude_x46_shuffle_recovery as X46
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    X41.extend()
    t0 = time.process_time()
    res, info = X46.recover(cnf, want_g=True)
    out = dict(recover_cpu=round(time.process_time() - t0, 3), **{('matched' if k == 'family' else k): v for k, v in info.items()})
    if res is None:
        out['result'] = 'declined'
    else:
        body, G = res
        cert = X43.signed_cert(body, G)
        name = Path(cnf_path).stem
        (Path(outdir) / f'{name}.cnf').write_bytes(raw)
        p = Path(outdir) / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t1 = time.process_time()
        ok, why = V4.verify(p)
        out.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t1, 3))
    print(json.dumps(out), flush=True)


def one(w24dir, s, d):
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x51_construct_transfer', 'one',
                         str(Path(w24dir) / 'src' / f'{s["id"]}.cnf'), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    a = s['aliases'][0]
    row = dict(id=s['id'], group=a['group'], name=a['name'], truth=s['truth'], wall=round(time.time() - t0, 2))
    row.update(ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-300:]))
    return row


def run(w24dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(w24dir) / 'certs_x51'
    d.mkdir(exist_ok=True)
    srcs = json.loads((Path(w24dir) / 'sources.json').read_text())
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda s: one(w24dir, s, d), srcs))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    rec = [r for r in rows if r['result'] in ('verified', 'rejected')]
    dec = sorted(r['recover_cpu'] for r in rows if r['result'] == 'declined')
    s = dict(n=len(rows), by_truth={str(t): dict(Counter(r['result'] for r in rows if r['truth'] is t)) for t in (True, False)},
             verified=sum(r['result'] == 'verified' for r in rows),
             false_recognitions=sum(r['result'] == 'rejected' or (r['result'] == 'verified' and r['truth'] is True) for r in rec),
             sat_declined=all(r['result'] in ('declined', 'timeout') for r in rows if r['truth'] is True),
             by_group={g: dict(Counter(r['result'] for r in rows if r['group'] == g)) for g in sorted({r['group'] for r in rows})},
             matched=dict(Counter(r.get('matched') for r in rows if r['result'] == 'verified')),
             decline_cpu=dict(median=dec[len(dec) // 2], p90=dec[int(0.9 * len(dec))], max=dec[-1]) if dec else None,
             construct_cpu_max=max((r['recover_cpu'] + r['verify_cpu'] for r in rows if r['result'] == 'verified'), default=None),
             timeouts=[r['name'] for r in rows if r['result'] == 'timeout'], errors=[r['name'] for r in rows if r['result'] == 'error'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        run(sys.argv[2])
