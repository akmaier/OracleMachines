"""AT7: where v16's time goes on AP2's 64-case Golomb certificate, and a hinted split format (verifier v17) for it.
  profile: per case, v16-style setup (watch lists over the normalized source) vs per-line propagation, measured by
           timing State construction once and each case's add / implied loop (v16's State class).
  hints:   AN6.hint_fast per case on (source in file order + sigma units, the case's proof lines) -> [[clause, hints]].
  check:   verify_certificate_v17 on the hinted certificate (file), and on four tampered copies: drop_case,
           no_empty (case 0's last line removed), sigma_order (case 0 reversed), bad_hint (the first hint of the
           largest case's last line replaced by another clause id); verdicts compared with v3's on AR7's copies.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at7_hinted_split AR7WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AT7.
"""
import copy
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/at7-hinted-split')


def main(ar7, work):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v16 as V16
    import verify_certificate_v17 as V17
    import experiments.claude_an6_fast_hints as AN6
    ar7, work = Path(ar7), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    cert = json.loads((ar7 / 'golomb10_54_6.cert.json').read_text())
    raw = (ar7 / 'golomb10_54_6.cnf').read_bytes()
    src = [tuple(c) for c in V1.read_dimacs(ar7 / 'golomb10_54_6.cnf')]
    # profile
    base = V1.normalize(src)
    t = time.process_time()
    st = V16.State(max(abs(l) for c in src for l in c))
    for c in base:
        st.add(c)
    m = st.mark()
    setup = time.process_time() - t
    per = []
    for case in cert['cases']:
        t = time.process_time()
        for l in case['sigma']:
            st.add([l])
        for c in case['proof_lines']:
            if not st.implied(c) or not c:
                break
            st.add(c)
        st.undo(m)
        per.append(round(time.process_time() - t, 3))
    prof = dict(setup_cpu=round(setup, 2), case_cpu_total=round(sum(per), 1), case_cpu_max=max(per),
                lines_total=sum(len(c['proof_lines']) for c in cert['cases']))
    print(json.dumps(prof), flush=True)
    # hints
    t = time.process_time()
    hcases = []
    for case in cert['cases']:
        cl = src + [(l,) for l in case['sigma']]
        hcases.append(dict(sigma=case['sigma'], proof=AN6.hint_fast(cl, [], case['proof_lines'])))
    gen = time.process_time() - t
    hc = dict(format='oracle-cert-17', kind='split_hinted', cnf_sha256=hashlib.sha256(raw).hexdigest(), sep=cert['sep'], cases=hcases)
    (work / 'g17.cnf').write_bytes(raw)
    (work / 'g17.cert.json').write_text(json.dumps(hc))
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v17.py', str(work / 'g17.cert.json')], capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    full = dict(returncode=pr.returncode, output=pr.stdout.strip()[:200], cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 1))
    print(json.dumps(dict(hint_gen_cpu=round(gen, 1), v17_file=full)), flush=True)
    tam = {}
    d = copy.deepcopy(hc); d['cases'].pop(); tam['drop_case'] = d
    d = copy.deepcopy(hc); d['cases'][0]['proof'] = d['cases'][0]['proof'][:-1]; tam['no_empty'] = d
    d = copy.deepcopy(hc); d['cases'][0]['sigma'] = d['cases'][0]['sigma'][::-1]; tam['sigma_order'] = d
    d = copy.deepcopy(hc)
    big = max(range(len(d['cases'])), key=lambda i: len(d['cases'][i]['proof']))
    line = d['cases'][big]['proof'][-1]
    line[1] = [line[1][0] % len(src) + 1 if line[1][0] != 1 else 2] + line[1][1:]
    tam['bad_hint'] = d
    ar7res = json.loads(Path('experiments/results/ar7-split-v15/run.json').read_text()).get('tamper', {})
    T = {}
    for k, d in tam.items():
        t = time.process_time()
        ok, why = V17.check_split(src, d)
        T[k] = dict(v17=dict(ok=bool(ok), reason=why, cpu=round(time.process_time() - t, 1)), v3=ar7res.get(k, {}).get('v3'))
        print(json.dumps({k: T[k]}), flush=True)
    res = dict(profile=prof, hint_gen_cpu=round(gen, 1), hinted_lines=sum(len(c['proof']) for c in hcases), v17_file=full, tamper=T)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
