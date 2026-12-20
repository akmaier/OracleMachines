"""V20-18: does one more split of the heaviest depth-10 cases of the Golomb m = 11, L = 71 tree (U19-04: heavy tail,
largest 72,573 lines) reduce the certificate's lines and hinted CPU?
Input: U19-05's cases.jsonl (1,717 cases; the certificate V20-02 checked with v20) and its source golomb11.cnf.
  rank      one streamed pass: per case its depth, proof lines and hint entries; the 10 depth-10 cases with the most
            proof lines are selected
  resplit   each selected case sigma (10 literals) split on the next three sep variables (sep[10:13], positions 11-13):
            8 sub-cases sigma + tau; per sub-case V89 on source + units (600 s cap) and AN6.hint_fast; the hinted check
            (v13_hints.check_hinted) timed for the original case and for each sub-case, in this process
  rebuild   a new cases file: the original cases with each selected case replaced by its 8 sub-cases (prefix-free and
            Kraft sum preserved: the 8 children partition the parent), header as V20-02; checked by verifier v20 in a
            separate process under /usr/bin/time -l
Reported: per selected case lines / hint entries / hinted CPU before and after; totals of the whole certificate before
(V20-02: 2,011,546 lines, v20 497 s user) and after.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_18_resplit U1905_DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-18.
"""
from collections import Counter
from itertools import product
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-18-resplit')
SEP = list(range(2, 24))
TOP = 10


def main(u1905, work):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import verify_model as VM
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    u1905, work = Path(u1905), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    raw = (u1905 / 'golomb11.cnf').read_bytes()
    src = [tuple(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    info = []
    with open(u1905 / 'cases.jsonl') as f:
        for i, ln in enumerate(f):
            c = json.loads(ln)
            info.append((i, len(c['sigma']), len(c['proof']), sum(len(h) for _, h in c['proof'])))
    sel = sorted((x for x in info if x[1] == 10), key=lambda x: -x[2])[:TOP]
    out = dict(cases=len(info), lines_before=sum(x[2] for x in info), hints_before=sum(x[3] for x in info), rank_cpu=round(time.process_time() - t, 1),
               selected=[dict(index=i, lines=n, hints=h) for i, _, n, h in sel])
    print(json.dumps(out), flush=True)
    want = {x[0] for x in sel}
    repl, rows = {}, []
    with open(u1905 / 'cases.jsonl') as f:
        for i, ln in enumerate(f):
            if i not in want:
                continue
            c = json.loads(ln)
            sg = c['sigma']
            t = time.process_time()
            ok, _ = V13H.check_hinted(src + [(l,) for l in sg], dict(defs=[], proof=c['proof']))
            before = dict(index=i, lines=len(c['proof']), hints=sum(len(h) for _, h in c['proof']), hinted=ok, hinted_cpu=round(time.process_time() - t, 2))
            subs, after = [], []
            for bits in product((0, 1), repeat=3):
                tau = [v if b else -v for v, b in zip(SEP[10:13], bits)]
                cl = src + [(l,) for l in sg + tau]
                t = time.process_time()
                try:
                    r = V93.run_slice(lambda: V89.cdcl([list(x) for x in cl], Counter()), 600.0)
                except V93.Slice:
                    r = None
                v89 = round(time.process_time() - t, 2)
                if not r or r[0] != 'UNSAT':
                    after.append(dict(tau=tau, result=r[0] if r else 'capped', v89_cpu=v89))
                    continue
                t = time.process_time()
                hp = AN6.hint_fast(cl, [], r[1])
                hcpu = round(time.process_time() - t, 2)
                t = time.process_time()
                ok2, _ = V13H.check_hinted(cl, dict(defs=[], proof=hp))
                after.append(dict(tau=tau, result='UNSAT', v89_cpu=v89, hint_cpu=hcpu, lines=len(hp), hints=sum(len(h) for _, h in hp),
                                  hinted=ok2, hinted_cpu=round(time.process_time() - t, 2)))
                subs.append(dict(sigma=sg + tau, proof=hp))
            row = dict(before=before, after=after, lines_after=sum(a.get('lines', 0) for a in after),
                       hinted_cpu_after=round(sum(a.get('hinted_cpu', 0) for a in after), 2), all_refuted=len(subs) == 8)
            rows.append(row)
            print(json.dumps(dict(index=i, lines_before=before['lines'], lines_after=row['lines_after'], hinted_before=before['hinted_cpu'],
                                  hinted_after=row['hinted_cpu_after'], all_refuted=row['all_refuted'])), flush=True)
            if row['all_refuted']:
                repl[i] = subs
    out['rows'] = rows
    with open(u1905 / 'cases.jsonl') as f, open(work / 'golomb11r.cases.jsonl', 'w') as g:
        for i, ln in enumerate(f):
            if i in repl:
                for s in repl[i]:
                    g.write(json.dumps(s) + '\n')
            else:
                g.write(ln)
    hdr = json.loads((u1905 / 'golomb11.cert.json').open().read(4096).split(', "cases":')[0] + '}')
    (work / 'golomb11r.cnf').write_bytes(raw)
    (work / 'golomb11r.cert.json').write_text(json.dumps(dict(format='oracle-cert-20', kind='split_tree_hinted_stream', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                              sep=hdr['sep'], cases_file='golomb11r.cases.jsonl')))
    dl = sum(r['lines_after'] - r['before']['lines'] for r in rows if r['all_refuted'])
    out.update(replaced=len(repl), cases_after=len(info) - len(repl) + 8 * len(repl), lines_after=out['lines_before'] + dl,
               selected_lines_before=sum(r['before']['lines'] for r in rows), selected_lines_after=sum(r['lines_after'] for r in rows),
               selected_hinted_before=round(sum(r['before']['hinted_cpu'] for r in rows), 2), selected_hinted_after=round(sum(r['hinted_cpu_after'] for r in rows), 2))
    t = time.time()
    r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v20.py', str(work / 'golomb11r.cert.json')], capture_output=True, text=True)
    info_ = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    tl = next((x for x in r.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in r.stderr.splitlines() if 'maximum resident set size' in x), None)
    out['v20'] = dict(verified=info_.get('verified'), reason=info_.get('reason'), user=tl and float(tl[2]), real=tl and float(tl[0]),
                      max_rss_mb=rss and round(rss / 2 ** 20), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
