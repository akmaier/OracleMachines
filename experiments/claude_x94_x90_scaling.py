"""X94: how far X90's blind binary-value adder proofs scale (growing-family bound, after X90 / X93).

X90: lines grow linearly (about 45 / 83 / 115 per hole literal at k = 2 / 3 /
4, n = 64) and wphp_adder_4_64 needs 9.8 s cold (verify 4.6 s). Here V72's
adder PHP (the W6 / W94 generator) at k = 2, 3, 4 and n = 64, 96, 128, 192,
256, original and signed-renamed (V88.rename, key 'x94:k:n'), is run
  measure  in process without a clock: parse, X90 construct, write, v4 verify
           CPU and lines (one run each)
  cold     X90's worker, cold, RLIMIT_CPU = 10 s (the one-clock verdict)
The largest certified n per k under the clock is reported. Every certificate
is checked by verifier/verify_certificate_v4.py.

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x94_x90_scaling WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X94.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_w6_cold_union as W6
import experiments.claude_x90_binary_fallback as X90

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x94-x90-scaling')
KS = (2, 3, 4)
NS = (64, 96, 128, 192, 256)


def measure(p, d):
    raw = p.read_bytes()
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    parse = time.process_time() - t0
    t0 = time.process_time()
    cert, info = X90.construct(cnf)
    build = time.process_time() - t0
    if cert is None:
        return dict(result='declined', stage=info.get('stage'), reason=info.get('reason'), parse_cpu=round(parse, 2), build_cpu=round(build, 2))
    t0 = time.process_time()
    (d / 'm.cnf').write_bytes(raw)
    c = d / 'm.cert.json'
    c.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
    write = time.process_time() - t0
    t0 = time.process_time()
    ok, why = V4.verify(c)
    verify = time.process_time() - t0
    return dict(result='verified' if ok else 'rejected', reason=why, lines=info.get('proof_lines'), classes=info.get('classes'),
                parse_cpu=round(parse, 2), build_cpu=round(build, 2), write_cpu=round(write, 2), verify_cpu=round(verify, 2),
                bytes=c.stat().st_size)


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for k in KS:
            for n in NS:
                raw = [tuple(c) for c in V72.wphp(k, n, False, 'adder')]
                for pres in ('original', 'renamed'):
                    cnf = V88.rename(raw, f'x94:{k}:{n}') if pres == 'renamed' else raw
                    text = W6.dimacs([list(c) for c in cnf]).encode()
                    p = work / 'src' / f'adder_{k}_{n}_{pres}.cnf'
                    p.write_bytes(text)
                    r = dict(k=k, n=n, presentation=pres, sha256=hashlib.sha256(text).hexdigest(), clauses=len(cnf),
                             hole_literals=k * n + 1, cold=X90.call(p, work / 'certs'), measure=measure(p, work / 'certs'))
                    rows.append(r)
                    f.write(json.dumps(r) + '\n')
                    f.flush()
                    m = r['measure']
                    print(json.dumps(dict(k=k, n=n, pres=pres, cold=(r['cold']['result'], r['cold']['cpu']), lines=m.get('lines'),
                                          build=m.get('build_cpu'), verify=m.get('verify_cpu'), result=m['result'])), flush=True)
    s = dict(rejected=sum(r['measure']['result'] == 'rejected' or r['cold']['result'] == 'rejected' for r in rows),
             largest_cold_certified={k: max([r['n'] for r in rows if r['k'] == k and r['cold']['result'] == 'certified'] or [None])
                                     for k in KS},
             lines_per_hole_literal={f'{r["k"]}/{r["n"]}/{r["presentation"]}': round(r['measure']['lines'] / r['hole_literals'], 1)
                                     for r in rows if r['measure'].get('lines')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
