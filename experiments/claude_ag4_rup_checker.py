"""AG4: the twelve AC1 RUP proofs under verify_certificate.check_rup (reference) and the independently written
verifier/verify_rup_array.check_rup -- same verdicts, faster?

Inputs: the noon audit's saved CNFs and gzip proofs (experiments/results/cnf-opus-dec16-noon/proofs; sha256 of each CNF
checked against proof-checks.json). Per proof, each checker in its own process (CPU = the child's user + system):
I/O (bytes, gzip read + parse CPU), check CPU, verdict and reason; the array checker's counters (propagated
literals, watch visits, clauses added).
Controls, both checkers, same verdict and same rejecting line required:
  early     an early necessary line corrupted: the first lemma (from line 0 on) whose one-literal sign flip makes the
            reference reject; the corrupted proof is checked by both
  final     the final empty clause removed (-> 'no empty clause'), and replaced by the unit (first literal of the first clause)
  sat       the noon audit's SAT control: the proof against the subformula of clauses satisfied by the all-true
            assignment (satisfiable, so no proof may be accepted)
  bare      the empty clause alone against the original CNF
Discovery: the noon audit's bare V89 discovery CPU per proof (proof-audit.jsonl); 'discovery + check' is reported
for both checkers -- a portfolio gain needs the sum under 10 s, not the check alone.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag4_rup_checker
Written by Opus (Claude Opus 5.5) for todo.md task AG4.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ag4-rup-checker')
SRC = Path('experiments/results/cnf-opus-dec16-noon/proofs')


def load(sid, variant='orig'):
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    t = time.process_time()
    raw = (SRC / f'{sid}.cnf').read_bytes()
    cnf = [list(c) for c in VM.read_dimacs(raw)]
    pf = [tuple(int(x) for x in l.split()[:-1]) for l in gzip.open(SRC / f'{sid}.rup.gz', 'rt') if l.strip()]
    io = dict(cnf_bytes=len(raw), proof_gz_bytes=(SRC / f'{sid}.rup.gz').stat().st_size, read_cpu=round(time.process_time() - t, 3))
    if variant.startswith('early:'):
        k, j = map(int, variant.split(':')[1:])
        pf[k] = tuple(-l if q == j else l for q, l in enumerate(pf[k]))
    elif variant == 'final_drop':
        pf = pf[:-1]
    elif variant == 'final_unit':
        pf = pf[:-1] + [(cnf[0][0],)]                 # the final contradiction replaced by a unit
    elif variant == 'sat':
        cnf = [c for c in cnf if any(l > 0 for l in c)]
    elif variant == 'bare':
        pf = [()]
    return VC.normalize(cnf), pf, io


def child_check(which, sid, variant):
    sys.path.insert(0, 'verifier')
    cnf, pf, io = load(sid, variant)
    t = time.process_time()
    if which == 'ref':
        import verify_certificate as VC
        ok, why = VC.check_rup(cnf, pf)
        st = {}
    else:
        import verify_rup_array as RA
        ok, why, st = RA.check_rup(cnf, pf)
    print(json.dumps(dict(ok=ok, why=why, check_cpu=round(time.process_time() - t, 3), lines=len(pf), **io, **st)), flush=True)
    os._exit(0)


def run(which, sid, variant='orig'):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag4_rup_checker', 'check', which, sid, variant],
                        capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    out = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(error=pr.stderr[-200:])
    out['process_cpu'] = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)
    return out


def early_variant(sid):
    """First (line, literal) whose sign flip makes the reference reject (searched in-process with the fast checker,
    then confirmed by both checkers in their own processes)."""
    sys.path.insert(0, 'verifier')
    import verify_rup_array as RA
    cnf, pf, _ = load(sid)
    for k in range(min(len(pf) - 1, 200)):
        for j in range(len(pf[k])):
            q = list(pf)
            q[k] = tuple(-l if i == j else l for i, l in enumerate(pf[k]))
            if not RA.check_rup(cnf, q)[0]:
                return f'early:{k}:{j}'
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks = {r['id']: r for r in json.load(open('experiments/results/cnf-opus-dec16-noon/proof-checks.json'))}
    disc = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/cnf-opus-dec16-noon/proof-audit.jsonl')}
    ids = sorted(checks)
    load0 = os.getloadavg()
    rows = []
    for sid in ids:
        assert hashlib.sha256((SRC / f'{sid}.cnf').read_bytes()).hexdigest() == checks[sid]['sha256'], sid
        row = dict(id=sid, discovery_noon=disc[sid]['discovery_cpu'], check_noon=disc[sid]['check_cpu'])
        row['orig'] = {w: run(w, sid) for w in ('ref', 'arr')}
        ev = early_variant(sid)
        row['early_variant'] = ev
        variants = ([ev] if ev else []) + ['final_drop', 'final_unit', 'sat', 'bare']
        row['controls'] = {}
        for v in variants:
            a, b = run('ref', sid, v), run('arr', sid, v)
            row['controls'][v.split(':')[0]] = dict(variant=v, ref=(a.get('ok'), a.get('why')), arr=(b.get('ok'), b.get('why')),
                                                     same=(a.get('ok'), a.get('why')) == (b.get('ok'), b.get('why')))
        o = row['orig']
        row['same_verdict'] = (o['ref']['ok'], o['ref']['why']) == (o['arr']['ok'], o['arr']['why'])
        row['speedup_check'] = round(o['ref']['check_cpu'] / o['arr']['check_cpu'], 2)
        row['discovery_plus_check'] = dict(ref=round(row['discovery_noon'] + o['ref']['check_cpu'], 2), arr=round(row['discovery_noon'] + o['arr']['check_cpu'], 2))
        rows.append(row)
        print(json.dumps(dict(id=sid, same=row['same_verdict'], ref=o['ref']['check_cpu'], arr=o['arr']['check_cpu'], x=row['speedup_check'],
                              controls={k: v['same'] for k, v in row['controls'].items()}, dpc=row['discovery_plus_check'])), flush=True)
    s = dict(n=len(rows), all_same=all(r['same_verdict'] for r in rows), all_controls_same=all(v['same'] for r in rows for v in r['controls'].values()),
             all_controls_rejected=all(v['ref'][0] is False and v['arr'][0] is False for r in rows for k, v in r['controls'].items() if k != 'final_unit')
             and all(r['controls']['final_unit']['ref'][0] is False for r in rows),
             check_cpu=dict(ref=round(sum(r['orig']['ref']['check_cpu'] for r in rows), 2), arr=round(sum(r['orig']['arr']['check_cpu'] for r in rows), 2)),
             under_10s=dict(ref=[r['id'] for r in rows if r['discovery_plus_check']['ref'] < 10], arr=[r['id'] for r in rows if r['discovery_plus_check']['arr'] < 10]),
             load=[load0, os.getloadavg()])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        child_check(*sys.argv[2:5])
    else:
        main()
