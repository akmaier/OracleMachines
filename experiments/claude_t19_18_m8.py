"""T19-18: the Mycielski M8 certificate (AK6's route on M8 at 7 colours = chi - 1): AH4.mycielski(8), AH4.colouring(...,
7), blinded with seed 't19-18:blind:' + canonical hash; AK6.recognize / AK6.certificate on the blinded clauses; the v13
extended-RUP certificate written as a file and checked by verifier/verify_certificate_v13.py (3,600 s cap via the
process), then AN6's hints and v13_hints.check_hinted. Compared with M7 (R19-21: 26,340 defs, 126,289 lines, v13 63.6 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_18_m8 WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-18.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/t19-18-m8')


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_an6_fast_hints as AN6
    from experiments.claude_r19_batch1 import run
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    n, E = AH4.mycielski(8)
    cnf = AH4.colouring(n, E, 7)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    b = [tuple(c) for c in AC17.blind(cnf, f't19-18:blind:{ch}')]
    raw = AC17.dimacs(b)
    t = time.process_time()
    st, _ = AK6.colouring_structure(b)
    rec, why = AK6.recognize(b)
    AK6.ADJ = st[1]
    defs, proof = AK6.certificate(rec, max(abs(l) for c in b for l in c))
    build = round(time.process_time() - t, 1)
    (work / 'm8.cnf').write_bytes(raw)
    (work / 'm8.cert.json').write_text(json.dumps(dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=hashlib.sha256(raw).hexdigest(), defs=defs, proof=proof)))
    out = dict(vertices=n, edges=len(E), clauses=len(b), recognize=why, defs=len(defs), lines=len(proof), build_cpu=build)
    print(json.dumps(out), flush=True)
    try:
        out['v13'] = run(['timeout', '3600', sys.executable, 'verifier/verify_certificate_v13.py', str(work / 'm8.cert.json')]) if False else \
            run([sys.executable, 'verifier/verify_certificate_v13.py', str(work / 'm8.cert.json')])
    except Exception as e:
        out['v13'] = dict(error=repr(e))
    print(json.dumps(out['v13']), flush=True)
    t = time.process_time()
    hp = AN6.hint_fast(b, defs, proof)
    t1 = time.process_time()
    hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
    out.update(hint_gen_cpu=round(t1 - t, 1), hinted=hk, hinted_cpu=round(time.process_time() - t1, 2))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
