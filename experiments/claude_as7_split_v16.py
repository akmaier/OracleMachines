"""AS7: verifier v16 (source watch lists and level-0 propagation built once; per case units and lines added and undone)
on AR7's 6-position Golomb m = 10, L = 54 certificate (WORK/golomb10_54_6.cert.json, written by AR7's run; re-tagged
oracle-cert-16) and on AR7's three tampered copies (drop_case, no_empty, sigma_order); verdicts compared with AR7's
recorded v15 / v3 verdicts; prediction: under 120 s for the certificate (v15: 608 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_as7_split_v16 WORK
Written by Opus (Claude Opus 5.5) for todo.md task AS7.
"""
import copy
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v16 as V16   # noqa: E402

OUT = Path('experiments/results/as7-split-v16')


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    src = work / 'golomb10_54_6.cert.json'
    cert = json.loads(src.read_text())
    cert['format'] = 'oracle-cert-16'
    p16 = work / 'golomb10_54_6v16.cert.json'
    p16.write_text(json.dumps(cert))
    (work / 'golomb10_54_6v16.cnf').write_bytes((work / 'golomb10_54_6.cnf').read_bytes())
    import experiments.claude_al4_golomb as AL4
    cnf = [tuple(c) for c in AL4.golomb(10, 54)]
    out = {}
    t = time.process_time()
    ok, why = V16.verify(p16)
    out['file'] = dict(ok=bool(ok), reason=why, cpu=round(time.process_time() - t, 1))
    print(json.dumps(out), flush=True)
    tam = {}
    d = copy.deepcopy(cert); d['cases'].pop(); tam['drop_case'] = d
    d = copy.deepcopy(cert); d['cases'][0]['proof_lines'] = d['cases'][0]['proof_lines'][:-1]; tam['no_empty'] = d
    d = copy.deepcopy(cert); d['cases'][0]['sigma'] = d['cases'][0]['sigma'][::-1]; tam['sigma_order'] = d
    ar7 = json.loads(Path('experiments/results/ar7-split-v15/run.json').read_text()).get('tamper', {})
    out['tamper'] = {}
    for k, d in tam.items():
        t = time.process_time()
        ok, why = V16.check_split(cnf, d)
        out['tamper'][k] = dict(v16=dict(ok=bool(ok), reason=why, cpu=round(time.process_time() - t, 1)),
                                ar7=ar7.get(k))
        print(json.dumps({k: out['tamper'][k]}), flush=True)
    out['load'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
