"""V20-04: what closes z3's refutation on w6:03085 (U19-21 smoke test: all 37,967 mapped lemmas RUP, the empty clause
not)?
Steps: z3 (as U19-21's z3_child: python API, SolverFor('QF_FD'), from_file, sat.drat.file) on 03085; the log's 'i'
lines matched to the deduplicated source by U19-21's iso() (verified exact); additions and deletions mapped through it
(lemma variables outside the map would be moved out of range -- counted); checked by verifier v21 (DRUP) on the source.
Diagnosis at the end of the log: the level-0 state after all additions (number of units implied by unit propagation over
source + lemmas, with and without deletions), whether the empty clause is RUP over source + all additions.
Repair: V89 run on source + all mapped additions (300 s cap); the certificate = the mapped log (deletions kept) followed
by V89's proof lines, checked by v21 as oracle-cert-21 on the source. Compared with V89 alone on the source (T19-13:
35,829 lines) -- lines and CPU of the repair tail.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_04_z3_close W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-04.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-04-z3-close')


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_rup_array as VRA
    import z3
    import experiments.claude_u19_21_c7_z3_bve as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    src = Path(w6) / 'src' / '03085.cnf'
    raw = src.read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    drat = work / '03085.drat'
    z3.set_param('sat.drat.file', str(drat))
    s = z3.SolverFor('QF_FD')
    s.from_file(str(src))
    t = time.process_time()
    r = s.check()
    res = dict(z3=str(r), z3_cpu=round(time.process_time() - t, 1), source=len(cnf))
    steps, inputs = [], []
    for ln in open(drat):
        p = ln.split()
        if not p:
            continue
        if p[0] == 'i':
            inputs.append([int(x) for x in p[1:-1]])
        elif p[0] == 'd':
            steps.append(('d', [int(x) for x in p[1:-1]]))
        else:
            steps.append(('a', [int(x) for x in p[:-1]]))
    ded = [list(c) for c in dict.fromkeys(tuple(sorted(c)) for c in cnf)]
    pi = U.iso(ded, inputs)
    res.update(inputs=len(inputs), duplicates=len(cnf) - len(ded), iso=pi is not None, identity=bool(pi) and all(k == v for k, v in pi.items()),
               additions=sum(k == 'a' for k, _ in steps), deletions=sum(k == 'd' for k, _ in steps),
               ends_with_empty=bool(steps) and steps[-1] == ('a', []))
    if pi is None:
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    off = 1 << 40
    m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) if abs(l) in pi else l + off * (1 if l > 0 else -1) for l in c]
    ms = [(k, m(c)) for k, c in steps]
    res['fresh_literals'] = sum(abs(l) >= off for _, c in ms for l in c)
    adds = [c for k, c in ms if k == 'a' and c]
    # level-0 state at the end (no deletions): units implied by UP over source + additions
    t = time.process_time()
    ok_empty, _, _ = VRA.check_rup([tuple(c) for c in cnf] + [tuple(c) for c in adds], [[]])
    units = sum(len(c) == 1 for c in adds)
    res.update(empty_rup_without_deletions=bool(ok_empty), unit_lemmas=units, diag_cpu=round(time.process_time() - t, 1))

    def v21(name, lines):
        (work / f'{name}.cnf').write_bytes(raw)
        (work / f'{name}.drup').write_text(''.join(('d ' if k == 'd' else '') + ' '.join(map(str, c + [0])) + '\n' for k, c in lines))
        (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'{name}.drup')))
        t = time.time()
        r = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(work / f'{name}.cert.json')], capture_output=True, text=True)
        info = json.loads(r.stdout.strip().splitlines()[-1])
        return dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1))
    res['v21_log'] = v21('z03085', ms)
    print(json.dumps(res), flush=True)
    # repair: V89 on source + all additions
    t = time.process_time()
    try:
        rr = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + [list(c) for c in adds], Counter()), 300.0)
    except V93.Slice:
        rr = None
    res['repair_v89'] = dict(result=rr[0] if rr else 'timeout', cpu=round(time.process_time() - t, 1), lines=rr and rr[0] == 'UNSAT' and len(rr[1]))
    if rr and rr[0] == 'UNSAT':
        tail = [list(c) for c in rr[1]]
        if not tail or tail[-1]:
            tail.append([])
        body = [(k, c) for k, c in ms if not (k == 'a' and not c)]           # z3's own empty line dropped (not RUP)
        res['v21_repaired'] = v21('r03085', body + [('a', c) for c in tail])
        res['v21_repaired_no_deletions'] = v21('n03085', [(k, c) for k, c in body if k == 'a'] + [('a', c) for c in tail])
    t = time.process_time()
    try:
        r0 = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300.0)
    except V93.Slice:
        r0 = None
    res['v89_alone'] = dict(result=r0[0] if r0 else 'timeout', cpu=round(time.process_time() - t, 1), lines=r0 and r0[0] == 'UNSAT' and len(r0[1]))
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
