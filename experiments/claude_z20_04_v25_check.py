"""Z20-04: verifier v25 (v24 with the cases file read in 4M-character chunks; no case line held whole) on U19-05's Golomb
m = 11, L = 71 tree (1,717 cases, 3.0 GB; largest line 214 MB): RSS / CPU vs v24 (Y20-24: 1,009 MB, 537 s user).
Target: under 500 MB. FROZEN HERE BEFORE THE RUN.
Mutations: Y20-24's ten (V20-02's nine + 'proof before sigma') in v25's format, plus 'text after the case object' and
'newline inside a case' (v25's two clarifications) -- valid accepted, every other rejected. Chunk boundaries: the valid
tiny certificate and every mutation also checked in-process with CHUNK = 7 characters; verdicts must equal CHUNK = 4M's.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_04_v25_check U1905_DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-04 (from Y20-24's module).
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/z20-04-v25-check')


def main(u1905, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v20_02_stream_check as V02
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path('experiments/claude_v20_02_stream_check.py').read_text()
    a, b = src.index('def mutations(work):'), src.index('def main(')
    body = src[a:b].replace("format='oracle-cert-20'", "format='oracle-cert-25'").replace('verify_certificate_v20.py', 'verify_certificate_v25.py')
    body = body.replace("    run(cases, 'cases_file outside', cases_file='../T.cases.jsonl')\n",
                        "    run(cases, 'cases_file outside', cases_file='../T.cases.jsonl')\n"
                        "    run(None, 'proof before sigma', raw_lines=''.join(json.dumps({'proof': c['proof'], 'sigma': c['sigma']}) + '\\n' for c in cases))\n"
                        "    run(None, 'text after the case object', raw_lines=''.join(json.dumps(c) + ' x\\n' for c in cases))\n"
                        "    run(None, 'newline inside a case', raw_lines=''.join(json.dumps(c).replace(', ', ',\\n', 1) + '\\n' for c in cases))\n")
    body = body.replace("        print(tag, out[tag], flush=True)\n",
                        "        print(tag, out[tag], flush=True)\n"
                        "        V25.CHUNK = 7\n"
                        "        CH7[tag] = [out[tag][0] == 0, bool(V25.verify(work / 'T.cert.json')[0])]\n"
                        "        V25.CHUNK = 1 << 22\n")
    assert 'CH7[tag]' in body
    import verify_certificate_v25 as V25
    CH7 = {}
    g = dict(V02.__dict__)
    g.update(V25=V25, CH7=CH7)
    exec(compile(body, 'v24_mutations', 'exec'), g)
    res = dict(mutations=g['mutations'](work))
    res['mutations_ok'] = res['mutations']['valid'][0] == 0 and all(v[0] != 0 for k, v in res['mutations'].items() if k != 'valid')
    res['chunk7_same'] = all(v[0] == v[1] for v in CH7.values())
    res['chunk7'] = CH7
    print(json.dumps(res), flush=True)
    u1905 = Path(u1905)
    head = (u1905 / 'golomb11.cert.json').open().read(4096)
    hdr = json.loads(head[:head.index(', "cases":')] + '}')
    raw = (u1905 / 'golomb11.cnf').read_bytes()
    (work / 'golomb11.cnf').write_bytes(raw)
    if not (work / 'golomb11.cases.jsonl').exists():
        os.link(u1905 / 'cases.jsonl', work / 'golomb11.cases.jsonl')
    (work / 'golomb11.cert.json').write_text(json.dumps(dict(format='oracle-cert-25', kind='split_tree_hinted_stream', cnf_sha256=hdr['cnf_sha256'],
                                                             sep=hdr['sep'], cases_file='golomb11.cases.jsonl')))
    t = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v25.py', str(work / 'golomb11.cert.json')], capture_output=True, text=True)
    info = json.loads(t.stdout.strip().splitlines()[-1]) if t.stdout.strip() else {}
    tl = next((x for x in t.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in t.stderr.splitlines() if 'maximum resident set size' in x), None)
    res['v25'] = dict(verified=info.get('verified'), reason=info.get('reason'), real=tl and float(tl[0]), user=tl and float(tl[2]),
                      sys=tl and float(tl[4]), max_rss_mb=rss and round(rss / 2 ** 20), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
