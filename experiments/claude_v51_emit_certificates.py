"""V51: emit every UNSAT certificate of a dispatch run for the standalone verifier.

For each input that a dispatch run (default: V48's) decided UNSAT, the
certificate is recomputed with the step that decided it and written as
NAME.cnf (DIMACS) + NAME.cert.json (+ NAME.rup for CDCL proofs) in the format
of verifier/verify_certificate.py. The in-run checker is applied to the same
emitted certificate, so in-run and standalone verdicts can be compared.
Step -> certificate kind:
  v41_cardinality -> counting (V41.find, the run's seed count)
  v47_xor, v40_xor -> xor (detected equations, Gaussian combination)
  v46_hall, v55_shaped, v58_hubs, v53_hall -> hall
  lit_counting -> lit_counting (V45.lit_find with pre-pass)
  v36_cdcl_unsat -> rup (V36.cdcl proof, 30 CPU s cap on the re-run)
The certificate files are large (CNF sources up to ~60k clauses) and are not
committed; run.json records counts, CPU and agreement.

Run from the repository root:
  python3 -m experiments.claude_v51_emit_certificates [OUTDIR]
  python3 verifier/verify_certificate.py OUTDIR
Written by Opus (Claude Opus 5.5) for todo.md task V51.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import signal
import sys
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v41_cardinality as V41
import experiments.claude_v45_encoding_robustness as V45
import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v47_wide_xor as V47
import experiments.claude_v48_ordered_certified as V48
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v51-certificates')
DEFAULT_CERTS = OUT / 'certs'


def safe(name):
    return ''.join(ch if ch.isalnum() or ch in '-_.' else '_' for ch in name)


def dimacs(clauses):
    nv = max((abs(l) for c in clauses for l in c), default=0)
    return f'p cnf {nv} {len(clauses)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses)


class Timeout(Exception):
    pass


def certificate(step, raw):
    """Return (kind, payload, in_run_ok) or None."""
    cnf = [tuple(c) for c in raw]
    norm = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    if step == 'v41_cardinality':
        V41.SEEDS = 512
        c = V41.find(norm)
        return c and ('counting', c, V41.check(norm, c))
    if step in ('v47_xor', 'v40_xor'):
        eqs = V47.detect_wide(cnf) if step == 'v47_xor' else V40.detect(norm)
        sel = V40.solve(eqs)
        if sel is None:
            return None
        ok = V40.check(cnf if step == 'v47_xor' else norm, eqs, sel)
        return 'xor', dict(equations=[[list(eqs[i][0]), eqs[i][1]] for i in sel]), ok
    if step in ('v46_hall',):
        c = V46.find(cnf)
        return c and ('hall', c, V46.check(cnf, c))
    if step == 'lit_counting':
        c, _ = V45.lit_find(cnf, True)
        return c and ('lit_counting', c, V45.lit_check(cnf, c))
    if step == 'v36_cdcl_unsat':
        status, proof = V36.cdcl(norm, Counter())
        if status != 'UNSAT':
            return None
        return 'rup', dict(proof=[list(c) for c in proof]), V18.check(norm, proof)[0]
    raise ValueError(step)


def tamper(certs):
    """Mutate every certificate in one kind-specific way; the verifier must reject each copy."""
    import random
    import subprocess
    rng = random.Random(51)
    bad = certs.parent / (certs.name + '-tampered')
    bad.mkdir(exist_ok=True)
    made = Counter()
    for cp in sorted(certs.glob('*.cert.json')):
        cert = json.loads(cp.read_text())
        base = cp.name[:-len('.cert.json')]
        cnf = (certs / f'{base}.cnf').read_text()
        k = cert['kind']
        mode = None
        if k == 'rup':
            lines = (certs / cert['proof']).read_text().splitlines()
            if len(lines) < 2:
                continue
            mode = 'drop_last_lemmas'                       # keep only the first half, without the empty clause
            (bad / f'{base}.rup').write_text('\n'.join(lines[:len(lines) // 2]) + '\n')
        elif k == 'xor':
            mode = 'drop_equation'
            cert['equations'] = cert['equations'][1:]
        elif len(cert['holes']) + 1 < len(cert['pigeons']) or k == 'counting':
            mode = 'duplicate_pigeon_literal'               # make two pigeons share a variable
            p0, p1 = cert['pigeons'][0], cert['pigeons'][1]
            p1[0] = p0[0]
        else:
            mode = 'add_hole'                                # pigeons no longer exceed holes
            cert['holes'].append(cert['holes'][0])
        if rng.random() < 0.25:                             # some copies: tamper the source instead
            mode = 'source_edited'
            cert = json.loads(cp.read_text())
            lines = cnf.splitlines()
            cnf = '\n'.join(lines[:-1]) + '\n'
            if k == 'rup':
                (bad / f'{base}.rup').write_text((certs / cert['proof']).read_text())
        (bad / f'{base}.cnf').write_text(cnf)
        (bad / f'{base}.cert.json').write_text(json.dumps(cert))
        made[(k, mode)] += 1
    out = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(bad)], capture_output=True, text=True)
    rows = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{"certificate"')]
    return dict(tampered={f'{k}/{m}': n for (k, m), n in sorted(made.items())},
                accepted=[r['certificate'] for r in rows if r['verified']], rejected=sum(not r['verified'] for r in rows))


def main():
    if '--tamper' in sys.argv:
        certs = Path(sys.argv[-1]) if len(sys.argv) > 2 else DEFAULT_CERTS
        res = tamper(certs)
        (OUT / 'tamper.json').write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
        return
    certs = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CERTS
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    run = {(r['group'], r['name']): r for r in json.loads((V48.OUT / 'run.json').read_text())['rows']}

    def expired(signum, frame):
        raise Timeout
    signal.signal(signal.SIGPROF, expired)
    rows, used = [], Counter()
    with open(OUT / 'emit.jsonl', 'w') as log:
        for g, p, n, raw, truth in V48.items():
            r = run[(g, n)]
            if not r['decided'] or r['truth'] is not False:
                continue
            name = safe(f'{g}__{n}')
            used[name] += 1
            if used[name] > 1:
                name = f'{name}__{used[name]}'
            t0 = time.process_time()
            signal.setitimer(signal.ITIMER_PROF, 30.0)
            try:
                res = certificate(r['step'], raw)
                status = 'emitted' if res else 'not_reproduced'
            except Timeout:
                res, status = None, 'timeout'
            finally:
                signal.setitimer(signal.ITIMER_PROF, 0)
            row = dict(group=g, panel=p, name=n, file=name, step=r['step'], status=status,
                       emit_cpu=round(time.process_time() - t0, 3))
            if res:
                kind, payload, ok = res
                src = dimacs([list(c) for c in raw]).encode()
                (certs / f'{name}.cnf').write_bytes(src)
                cert = dict(format='oracle-cert-1', kind=kind, cnf_sha256=hashlib.sha256(src).hexdigest())
                if kind == 'rup':
                    (certs / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n'
                                                              for c in payload['proof']))
                    cert['proof'] = f'{name}.rup'
                    row['proof_lines'] = len(payload['proof'])
                else:
                    cert.update(payload)
                (certs / f'{name}.cert.json').write_text(json.dumps(cert))
                row.update(kind=kind, in_run_check=bool(ok))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(unsat_decided=len(rows), by_status=dict(Counter(r['status'] for r in rows)),
             by_kind=dict(Counter(r.get('kind') for r in rows if r['status'] == 'emitted')),
             in_run_check_failed=sum(r['status'] == 'emitted' and not r['in_run_check'] for r in rows),
             emit_cpu=round(sum(r['emit_cpu'] for r in rows), 1))
    (OUT / 'emit.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
