"""Z20-09: W20-04's repair driver on the COMPLETE z3 logs of Y20-08's 57 sources (Z20-10: the driver had read them before z3
flushed the file; the complete files are on disk in Y20-08's work directory). W20-04's post-z3 code copied unchanged
(iso() mapping, v21 check_drup with the repair hook -- experiments.claude_w20_04_z3_repair.patched_checker --, tail
closure, caps 200 repairs / 2 h CPU per source, a fresh v21 check of the written certificate); only the z3 call is
replaced by reading the existing log. Smallest logs first. Table: additions vs repairs, v21 verdicts.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_09_complete_logs W6DIR WORK LOGDIR
Written by Opus (Claude Opus 5.5) for todo.md task Z20-09.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from experiments.claude_w20_04_z3_repair import patched_checker, CAP_REPAIRS, CAP_CPU

OUT = Path('experiments/results/z20-09-complete-logs')


def main(w6, work, logs):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_u19_21_c7_z3_bve as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    ids = [p.stem for p in sorted(Path(logs).glob('*.drat'), key=lambda p: p.stat().st_size)]
    for sid in ids:
        raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        drat = Path(logs) / f'{sid}.drat'
        out = dict(z3='unsat (Y20-08 run; complete log read from disk)', log_bytes=drat.stat().st_size)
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
        out.update(inputs=len(inputs), dedup_source=len(ded), iso=pi is not None, additions=sum(k == 'a' for k, _ in steps), deletions=sum(k == 'd' for k, _ in steps))
        if pi is None:
            res[sid] = out
            print(json.dumps({sid: out}), flush=True)
            continue
        m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) for l in c]
        if any(abs(l) not in pi for _, c in steps for l in c):
            out['fresh_variables'] = True
            res[sid] = out
            continue
        steps = [(k, m(c)) for k, c in steps]
        env = patched_checker()
        rep = dict(n=0, lines=0, cpu=0.0, capped=0)
        t_all = time.process_time()

        def repair(c, act):
            if rep['n'] >= CAP_REPAIRS or time.process_time() - t_all > CAP_CPU:
                return None
            t = time.process_time()
            try:
                rr = V93.run_slice(lambda: V89.cdcl([list(x) for x in act] + [[-l] for l in c], Counter()), 300.0)
            except V93.Slice:
                rr = None
            rep['cpu'] += time.process_time() - t
            if not rr or rr[0] != 'UNSAT':
                rep['capped'] += 1
                return None
            ls = []
            cs = set(c)
            for p in rr[1]:
                q = list(dict.fromkeys(list(p) + list(c)))
                if any(-l in cs for l in p) or any(-l in set(q) for l in q):
                    continue
                if q:
                    ls.append(q)
            ls.append(list(c))
            rep['n'] += 1
            rep['lines'] += len(ls)
            return ls[:-1] if c else ls
        env['REPAIR'] = repair
        t = time.process_time()
        ok, why, st = env['check_drup'](cnf, steps)
        out.update(drive_ok=bool(ok), drive_reason=why, drive_cpu=round(time.process_time() - t, 1), repairs=rep['n'], repair_lines=rep['lines'],
                   repair_v89_cpu=round(rep['cpu'], 1), repair_capped=rep['capped'])
        print(json.dumps({sid: out}), flush=True)
        if ok:
            lines = env['OUTL']
            name = f'r{sid}'
            (work / f'{name}.cnf').write_bytes(raw)
            (work / f'{name}.drup').write_text(''.join(('d ' if k == 'd' else '') + ' '.join(map(str, list(c) + [0])) + '\n' for k, c in lines))
            (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'{name}.drup')))
            t = time.time()
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(work / f'{name}.cert.json')], capture_output=True, text=True)
            info = json.loads(v.stdout.strip().splitlines()[-1]) if v.stdout.strip() else dict(verified=False, reason=v.stderr[-200:])
            out.update(cert_steps=len(lines), v21=dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1)))
        res[sid] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        print(json.dumps({sid: out}), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:4])
