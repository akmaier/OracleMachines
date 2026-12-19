"""V20-02: the Golomb m = 11, L = 71 split-tree certificate (U19-05, 1,717 cases, 3.0 GB) checked by the streaming
verifier v20 (new; v18's acceptance with one case in memory at a time).
  mutations  U19-05's tiny UNSAT formula and its six v18 mutations, in v20's format, plus two format-specific ones (a
             line that is not JSON; cases_file pointing outside the directory) -- all must be rejected, the valid one
             accepted.
  full       U19-05's certificate: header NAME.cert.json written fresh (same cnf_sha256 and sep as the v18 file), the
             cases file = U19-05's build output cases.jsonl (hard-linked, not copied); v20 run in a separate process
             under /usr/bin/time -l (user / sys CPU, wall, max RSS), load recorded.
Prediction: ACCEPT with RSS under 2 GB; user CPU near v18's 1,492 s; wall close to user CPU (v18: 9,069 s wall, 4,556 s
sys under memory pressure at 14.9 GB RSS).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_02_stream_check U1905_DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-02.
"""
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-02-stream-check')


def timed(cert):
    t = time.time()
    r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v20.py', str(cert)], capture_output=True, text=True)
    info = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else dict(stderr=r.stderr[-300:])
    tl = next((x for x in r.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in r.stderr.splitlines() if 'maximum resident set size' in x), None)
    return dict(returncode=r.returncode, verified=info.get('verified'), reason=info.get('reason'), wall=round(time.time() - t, 1),
                real=tl and float(tl[0]), user=tl and float(tl[2]), sys=tl and float(tl[4]), max_rss_mb=rss and round(rss / 2 ** 20))


def mutations(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_v89_fast_cdcl as V89
    cnf = [(1, 2, 3), (-1, 2), (1, -2), (-1, -2, 3), (-3, 4), (-3, -4), (2, 3, 4), (-2, -4)]

    def proof_for(sigma):
        cl = [tuple(c) for c in cnf] + [(l,) for l in sigma]
        st, pr = V89.cdcl([list(c) for c in cl], Counter())
        assert st == 'UNSAT', (sigma, st)
        return AN6.hint_fast(cl, [], pr)
    raw = AC17.dimacs(cnf)
    (work / 'T.cnf').write_bytes(raw)
    good = [[1], [-1, 2], [-1, -2, 3], [-1, -2, -3]]
    cases = [dict(sigma=s, proof=proof_for(s)) for s in good]
    out = {}

    def run(cs, tag, sep=(1, 2, 3), cases_file='T.cases.jsonl', raw_lines=None):
        (work / 'T.cases.jsonl').write_text(raw_lines if raw_lines is not None else ''.join(json.dumps(c) + '\n' for c in cs))
        (work / 'T.cert.json').write_text(json.dumps(dict(format='oracle-cert-20', kind='split_tree_hinted_stream', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                          sep=list(sep), cases_file=cases_file)))
        r = subprocess.run([sys.executable, 'verifier/verify_certificate_v20.py', str(work / 'T.cert.json')], capture_output=True, text=True)
        out[tag] = (r.returncode, json.loads(r.stdout.strip().splitlines()[-1])['reason'] if r.stdout.strip() else r.stderr[-200:])
        print(tag, out[tag], flush=True)
    run(cases, 'valid')
    c = copy.deepcopy(cases); del c[3]; run(c, 'missing case')
    c = copy.deepcopy(cases); c.append(dict(sigma=[1, 2], proof=proof_for([1, 2]))); run(c, 'overlap')
    c = copy.deepcopy(cases); c.append(copy.deepcopy(c[0])); run(c, 'repeat')
    c = copy.deepcopy(cases); c[1]['sigma'] = [2, -1]; run(c, 'out of order')
    c = copy.deepcopy(cases); c[2]['proof'] = c[2]['proof'][:-1]; run(c, 'truncated proof')
    run(cases, 'sep not in source', sep=(1, 2, 9))
    run(None, 'line not JSON', raw_lines=''.join(json.dumps(c) + '\n' for c in cases) + '{"sigma": [1\n')
    run(cases, 'cases_file outside', cases_file='../T.cases.jsonl')
    return out


def main(u1905, work):
    sys.path.insert(0, 'verifier')
    u1905, work = Path(u1905), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(mutations=mutations(work))
    res['mutations_ok'] = res['mutations']['valid'][0] == 0 and all(v[0] != 0 for k, v in res['mutations'].items() if k != 'valid')
    print(json.dumps(res), flush=True)
    with open(u1905 / 'golomb11.cert.json') as f:
        head = f.read(4096)
    hdr = json.loads(head[:head.index(', "cases":')] + '}')
    raw = (u1905 / 'golomb11.cnf').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == hdr['cnf_sha256']
    (work / 'golomb11.cnf').write_bytes(raw)
    if not (work / 'golomb11.cases.jsonl').exists():
        os.link(u1905 / 'cases.jsonl', work / 'golomb11.cases.jsonl')
    (work / 'golomb11.cert.json').write_text(json.dumps(dict(format='oracle-cert-20', kind='split_tree_hinted_stream', cnf_sha256=hdr['cnf_sha256'],
                                                             sep=hdr['sep'], cases_file='golomb11.cases.jsonl')))
    res.update(cases_bytes=(work / 'golomb11.cases.jsonl').stat().st_size, load_start=os.getloadavg())
    res['v20'] = timed(work / 'golomb11.cert.json')
    res['load_end'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
