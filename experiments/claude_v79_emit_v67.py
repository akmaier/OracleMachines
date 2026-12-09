"""V79: emit and verify every UNSAT certificate of V67's run.

Each UNSAT decision of V67's frozen run is re-derived with the step that made
it and written in verifier/verify_certificate.py's `oracle-cert-1` format;
the in-run checker is applied to the same certificate, then the standalone
verifier checks every file.
Step -> kind:
  v41_cardinality, v47_xor, lit_counting, v36_cdcl_unsat -> as V51
    (counting at V67's 64 seeds)
  v55_hall     -> hall      V55.find on V53's structural sub-formula
  v55_shaped   -> hall      V55.find on V54's shaped sub-formula
  v59_hall     -> hall      V59.find on V53's structural sub-formula (20 rounds)
  v74_capacity -> capacity_hall  V74.find (V68 proofs, sequential / tree counters)
Hall and capacity certificates are re-checked in-run by V46.check / V68.check.
Certificate files are git-ignored (regenerate with this script).

Run from the repository root:
  python3 -m experiments.claude_v79_emit_v67 [OUTDIR]
  python3 verifier/verify_certificate.py OUTDIR
Written by Opus (Claude Opus 5.5) for todo.md task V79.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

import experiments.claude_v41_cardinality as V41
import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v51_emit_certificates as V51
import experiments.claude_v53_robust_hall as V53
import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v55_fast_hall as V55
import experiments.claude_v59_overlap_hall as V59
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v64_emit_capacity as V64
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v71_emit_tree as V71
import experiments.claude_v74_single_clause_holes as V74
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v79-v67-certificates')
DEFAULT = OUT / 'certs'


def certificate(step, raw):
    cnf = [tuple(c) for c in raw]
    if step in ('v55_hall', 'v55_shaped', 'v59_hall'):
        if step == 'v55_hall':
            c = V55.find(V53.structural(cnf))
        elif step == 'v55_shaped':
            c = V55.find(V54.shaped(cnf))
        else:
            saved = V59.ROUNDS
            V59.ROUNDS = 20
            try:
                c = V59.find(V53.structural(cnf))
            finally:
                V59.ROUNDS = saved
        return c and ('hall', c, V46.check(cnf, c))
    if step == 'v74_capacity':
        c = V74.find(cnf, Counter())
        return c and ('capacity_hall', c, V68.check(cnf, c))
    if step == 'v41_cardinality':
        V41.SEEDS = 64
        norm = [tuple(x) for x in R.physical_normalize(raw, Counter())]
        c = V41.find(norm)
        return c and ('counting', c, V41.check(norm, c))
    return V51.certificate(step, raw)


class Timeout(Exception):
    pass


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    d.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    V62.PER_HOLE = 30.0
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    xs = V67.items()
    assert [(g, n) for g, _, n, _, _ in xs] == [(r['group'], r['name']) for r in run]

    def expired(*_):
        raise Timeout
    signal.signal(signal.SIGPROF, expired)
    rows, used = [], Counter()
    with open(OUT / 'emit.jsonl', 'w') as log:
        for (g, p, n, raw, truth), r in zip(xs, run):
            if not r['decided'] or r['truth'] is not False:
                continue
            name = V51.safe(f'{g}__{n}')
            used[name] += 1
            if used[name] > 1:
                name = f'{name}__{used[name]}'
            t0 = time.process_time()
            signal.setitimer(signal.ITIMER_PROF, 60.0)
            try:
                res = certificate(r['step'], raw)
                status = 'emitted' if res else 'not_reproduced'
            except Timeout:
                res, status = None, 'timeout'
            finally:
                signal.setitimer(signal.ITIMER_PROF, 0)
            row = dict(group=g, name=n, file=name, step=r['step'], status=status,
                       emit_cpu=round(time.process_time() - t0, 3))
            if res:
                kind, payload, ok = res
                if kind == 'capacity_hall':
                    V64.write(d, name, raw, V71.holes_out(payload), payload['pigeons'])
                else:
                    src = V51.dimacs([list(c) for c in raw]).encode()
                    (d / f'{name}.cnf').write_bytes(src)
                    cert = dict(format='oracle-cert-1', kind=kind, cnf_sha256=hashlib.sha256(src).hexdigest())
                    if kind == 'rup':
                        (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in payload['proof']))
                        cert['proof'] = f'{name}.rup'
                    else:
                        cert.update(payload)
                    (d / f'{name}.cert.json').write_text(json.dumps(cert))
                row.update(kind=kind, in_run_check=bool(ok))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(d)], capture_output=True, text=True)
    ver = {json.loads(l)['certificate'][:-len('.cert.json')]: json.loads(l)
           for l in out.stdout.splitlines() if l.startswith('{"certificate"')}
    for r in rows:
        v = ver.get(r['file'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    emitted = [r for r in rows if r['status'] == 'emitted']
    s = dict(unsat_decided=len(rows), by_status=dict(Counter(r['status'] for r in rows)),
             by_kind={k: dict(emitted=sum(r.get('kind') == k for r in emitted),
                              verified=sum(r.get('kind') == k and r['verified'] for r in emitted),
                              verify_cpu=round(sum(r['verify_cpu'] or 0 for r in emitted if r.get('kind') == k), 1))
                      for k in sorted({r.get('kind') for r in emitted})},
             disagreements=[r['file'] for r in emitted if r['in_run_check'] != r['verified']],
             not_reproduced=[(r['group'], r['name'], r['step'], r['status']) for r in rows if r['status'] != 'emitted'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
