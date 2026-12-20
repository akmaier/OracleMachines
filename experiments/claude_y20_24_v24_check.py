"""Y20-24: verifier v24 (v20's streamed split-tree format; per-line decoding of each case's proof; v23's compact clause
store) on U19-05's Golomb m = 11, L = 71 tree (1,717 cases, 3.0 GB): RSS / CPU vs v20 (V20-02: 1,879 MB, 497 s user).
Mutations: V20-02's tiny formula and its nine cases in v24's format (valid, missing case, overlap, repeat, out of order,
truncated proof, sep not in source, line not JSON, cases_file outside) plus 'proof before sigma' (rejected by v24's
format restriction) -- valid accepted, every other rejected.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_24_v24_check U1905_DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-24.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/y20-24-v24-check')


def main(u1905, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v20_02_stream_check as V02
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path('experiments/claude_v20_02_stream_check.py').read_text()
    a, b = src.index('def mutations(work):'), src.index('def main(')
    body = src[a:b].replace("format='oracle-cert-20'", "format='oracle-cert-24'").replace('verify_certificate_v20.py', 'verify_certificate_v24.py')
    body = body.replace("    run(cases, 'cases_file outside', cases_file='../T.cases.jsonl')\n",
                        "    run(cases, 'cases_file outside', cases_file='../T.cases.jsonl')\n"
                        "    run(None, 'proof before sigma', raw_lines=''.join(json.dumps({'proof': c['proof'], 'sigma': c['sigma']}) + '\\n' for c in cases))\n")
    g = dict(V02.__dict__)
    exec(compile(body, 'v24_mutations', 'exec'), g)
    res = dict(mutations=g['mutations'](work))
    res['mutations_ok'] = res['mutations']['valid'][0] == 0 and all(v[0] != 0 for k, v in res['mutations'].items() if k != 'valid')
    print(json.dumps(res), flush=True)
    u1905 = Path(u1905)
    head = (u1905 / 'golomb11.cert.json').open().read(4096)
    hdr = json.loads(head[:head.index(', "cases":')] + '}')
    raw = (u1905 / 'golomb11.cnf').read_bytes()
    (work / 'golomb11.cnf').write_bytes(raw)
    if not (work / 'golomb11.cases.jsonl').exists():
        os.link(u1905 / 'cases.jsonl', work / 'golomb11.cases.jsonl')
    (work / 'golomb11.cert.json').write_text(json.dumps(dict(format='oracle-cert-24', kind='split_tree_hinted_stream', cnf_sha256=hdr['cnf_sha256'],
                                                             sep=hdr['sep'], cases_file='golomb11.cases.jsonl')))
    t = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v24.py', str(work / 'golomb11.cert.json')], capture_output=True, text=True)
    info = json.loads(t.stdout.strip().splitlines()[-1]) if t.stdout.strip() else {}
    tl = next((x for x in t.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in t.stderr.splitlines() if 'maximum resident set size' in x), None)
    res['v24'] = dict(verified=info.get('verified'), reason=info.get('reason'), real=tl and float(tl[0]), user=tl and float(tl[2]),
                      sys=tl and float(tl[4]), max_rss_mb=rss and round(rss / 2 ** 20), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
