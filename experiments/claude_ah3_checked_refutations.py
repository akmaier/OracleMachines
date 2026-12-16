"""AH3: RUP refutations, checked twice, for AG1's offline-only UNSAT sources (z3 said UNSAT, unchecked).

Sources (W6 ids, sha256 checked against AG1's ledger): 02186 random_200_2, 02188 random_250_1, 02189 random_250_2,
02235 rand5_50, 03201 complete_q5_11, 03231 complete_q5_renamed_11. Per source, in its own process with a 600 s CPU
cap: V89 CDCL on the parsed clauses (discovery CPU, proof lines), then the proof checked by
verify_certificate.check_rup (reference) and by verifier/verify_rup_array.check_rup (AG4), each timed; the proof is
saved gzip'd with its CNF. Reported: verdicts of both checkers, lines, discovery and check CPU, and whether discovery +
array check fits a 10 s clock.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah3_checked_refutations W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AH3.
"""
import gzip
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ah3-checked-refutations')
IDS = ('02186', '02188', '02189', '02235', '03201', '03231')


def child(path, sid):
    resource.setrlimit(resource.RLIMIT_CPU, (600, 601))
    sys.path.insert(0, 'verifier')
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import verify_model as VM
    import verify_rup_array as RA
    raw = Path(path).read_bytes()
    cnf = [list(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    st, lines = V89.cdcl([list(c) for c in cnf], Counter())
    disc = time.process_time() - t
    out = dict(id=sid, result=st, discovery=round(disc, 3))
    if st == 'UNSAT':
        norm = VC.normalize(cnf)
        t = time.process_time(); ok1, why1 = VC.check_rup(norm, lines); c1 = time.process_time() - t
        t = time.process_time(); ok2, why2, stt = RA.check_rup(norm, lines); c2 = time.process_time() - t
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{sid}.cnf').write_bytes(raw)
        (OUT / f'{sid}.rup.gz').write_bytes(gzip.compress(''.join(' '.join(map(str, l)) + ' 0\n' for l in lines).encode(), mtime=0))
        out.update(lines=len(lines), ref=(ok1, why1), ref_check=round(c1, 3), arr=(ok2, why2), arr_check=round(c2, 3), arr_stats=stt,
                   disc_plus_arr=round(disc + c2, 3), fits_10s=disc + c2 < 10)
    print(json.dumps(out), flush=True)


def one(item):
    sid, path = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ah3_checked_refutations', 'child', path, sid], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(id=sid, result='timeout (600 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    items = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256'], i
        items.append((i, str(p)))
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, items)
    for r in rows:
        r['name'] = led[r['id']]['name']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
