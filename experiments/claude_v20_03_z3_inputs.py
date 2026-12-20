"""V20-03: why z3's DRAT log carries fewer input clauses than the source on U19-21's three z3-UNSAT C7 sources, whether
the variable bijection is recovered, and whether the logged lemmas check on the source.
Logs: z3 (python API 5.5, SolverFor('QF_FD'), from_file, sat.drat.file) re-run on w6:03161 and w6:02780 (scratch
script v2003_probe.py, the same calls as U19-21's z3_child), kept in WORK as ID.drat; 03117 from U19-21's counts only
(its 716 MB log was not regenerated).
  classify    source vs logged inputs ('i' lines) as multisets of sorted clauses: duplicates in the source, length
              histograms, identity map test, then U19-21's iso() on the deduplicated source, and on the 4-clauses alone
  check       03161 (inputs = deduplicated source under the identity): the log's additions and deletions ('i' lines
              dropped) as an oracle-cert-21 'drup' certificate, checked by verifier/verify_certificate_v21.py (new:
              RUP additions, deletions honoured); the first rejected lemma: RUP without any deletion? RAT on its first
              literal over all earlier clauses?
  mutations   v21 on a tiny formula: a valid DRUP proof, a deletion that makes a later lemma non-RUP, a RAT-only lemma,
              no empty clause, a bad line -- the valid one accepted, the others rejected
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_03_z3_inputs W6DIR WORK
(the classification and check results of the run are also in the doc; this module reproduces them from the logs).
Written by Opus (Claude Opus 5.5) for todo.md task V20-03.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-03-z3-inputs')


def mutations(work):
    import experiments.claude_ac17_lineages as AC17
    cnf = [(1, 2), (-1, 2), (1, -2), (-1, -2)]
    raw = AC17.dimacs(cnf)
    (work / 'M.cnf').write_bytes(raw)
    out = {}
    cases = {'valid': '2 0\n0\n', 'deletion breaks lemma': 'd -1 2 0\n2 0\n0\n', 'rat only (fresh variable)': '3 0\n2 0\n0\n',
             'no empty clause': '2 0\n', 'bad line': '2 x 0\n0\n'}
    for tag, txt in cases.items():
        (work / 'M.drup').write_text(txt)
        (work / 'M.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof='M.drup')))
        r = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(work / 'M.cert.json')], capture_output=True, text=True)
        out[tag] = (r.returncode, (json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}).get('reason', r.stderr[-120:]))
    return out


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v21 as V21
    import verify_model as VM
    import verify_rup_array as VRA
    import experiments.claude_u19_21_c7_z3_bve as U
    work = Path(work)
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(mutations=mutations(work))
    print(json.dumps(res), flush=True)
    for sid in ('03161', '02780'):
        cnf = [tuple(sorted(c)) for c in VM.read_dimacs((Path(w6) / 'src' / f'{sid}.cnf').read_bytes())]
        inp = [tuple(sorted(int(x) for x in ln.split()[1:-1])) for ln in open(work / f'{sid}.drat') if ln.startswith('i ')]
        cs, ci = Counter(cnf), Counter(inp)
        ded = list(dict.fromkeys(cnf))
        r = dict(source=len(cnf), duplicates=len(cnf) - len(ded), inputs=len(inp), identity_equal_dedup=Counter(ded) == ci,
                 lengths_source=dict(sorted(Counter(map(len, cnf)).items())), lengths_inputs=dict(sorted(Counter(map(len, inp)).items())))
        if not r['identity_equal_dedup']:
            t = time.process_time()
            r['iso_dedup'] = U.iso([list(c) for c in ded], [list(c) for c in inp]) is not None
            A, B = [list(c) for c in cnf if len(c) == 4], [list(c) for c in inp if len(c) == 4]
            pi = U.iso(A, B) if len(A) == len(B) else None
            r.update(iso_4clauses=pi is not None, vars_fixed_by_4clauses=pi and len(pi), vars=len({abs(l) for c in cnf for l in c}),
                     iso_cpu=round(time.process_time() - t, 1))
        res[sid] = r
        print(json.dumps({sid: r}), flush=True)
    sid = '03161'
    raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
    (work / f'z{sid}.cnf').write_bytes(raw)
    with open(work / f'{sid}.drat') as f, open(work / f'z{sid}.drup', 'w') as g:
        for ln in f:
            if not ln.startswith('i '):
                g.write(ln)
    (work / f'z{sid}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'z{sid}.drup')))
    t = time.time()
    r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v21.py', str(work / f'z{sid}.cert.json')], capture_output=True, text=True)
    info = json.loads(r.stdout.strip().splitlines()[-1])
    chk = dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1))
    steps = V21.read_steps(work / f'z{sid}.drup')
    chk.update(steps=len(steps), additions=sum(k == 'a' for k, _ in steps), deletions=sum(k == 'd' for k, _ in steps), ends_with_empty=steps[-1] == ('a', []))
    if not info['verified'] and info['reason'].startswith('lemma not RUP'):
        bad = json.loads(info['reason'].split(':', 1)[1])
        k = next(i for i, (kd, c) in enumerate(steps) if kd == 'a' and list(c)[:len(bad)] == bad)
        lem = steps[k][1]
        db = [tuple(c) for c in VM.read_dimacs(raw)] + [tuple(c) for kd, c in steps[:k] if kd == 'a']
        ok, _, _ = VRA.check_rup(db, [lem])
        res_ = [c for c in db if -lem[0] in c]
        rat = 0
        for c in res_:
            rr = list(dict.fromkeys(list(lem) + [l for l in c if l != -lem[0]]))
            rat += any(-l in rr for l in rr) or bool(VRA.check_rup(db, [rr])[0])
        chk.update(first_rejected_step=k, lemma_len=len(lem), rup_without_deletions=bool(ok), rat_candidates=len(res_), rat_ok_resolvents=rat)
    res['check_03161'] = chk
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
