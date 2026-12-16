"""AI6: AH7's hole-class route, faster -- capacity started at k = floor((P - 1) / n) (one CDCL call per class instead of
c = 1, 2, ..., k) and the certificate checked in-clock by v4 with AG4's array RUP checker in place of the reference.

Per source (own process, 10 s CPU clock set before reading): AF6.structure; holes ordered as AH7; classes by v4's
canon_signed; per class one proof: CDCL (V89) on local + v4's sequential at_least(lits, k + 1), trimmed (X54); other holes
signed references (the proof is NOT trimmed: a first run with X54.trim fitted only commander_3 in the clock, and
trimming measured 3.4-8.4 s per proof, as much as the search, for an 8-20 % shorter proof); certificate written; then v4.verify in the same process with verify_certificate.check_rup served by
verifier/verify_rup_array (same acceptance, AG4). Outside the clock, the artifact is replayed by the unmodified v4
(reference checker). Reported: certified within the clock, search / in-clock check CPU, replay verdict.
Sources: AH7's eight n = 64 W6 sources.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai6_fast_hole_classes W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AI6.
"""
from collections import Counter, OrderedDict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ai6-fast-hole-classes')
IDS = ('02582', '02798', '02806', '02830', '02838', '02870', '02894', '02902')


def child(path, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_af6_hall_fixes as AF6
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    import verify_model as VM
    import verify_rup_array as RA
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    fam, holes, rule = AF6.structure(cnf)
    k = (len(fam) - 1) // len(holes)
    pos = {l: i for i, p in enumerate(fam) for l in p}
    out, classes = [], OrderedDict()
    for h in holes:
        lits = sorted(h['lits'], key=lambda l: pos.get(l, 10 ** 9))
        local = [list(c) for c in h['local']]
        key = V4.canon_signed(lits, [tuple(c) for c in local])
        if key not in classes:
            top = max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
            prob = [tuple(x) for x in V1.normalize(local + V1.at_least(lits, k + 1, top))]
            st, pf = V89.cdcl([list(x) for x in prob], Counter())
            if st != 'UNSAT':
                say(result=f'hole class not UNSAT at c = {k}')
                return
            pf = [list(x) for x in pf]               # untrimmed: X54.trim cost as much as the search (measured)
            classes[key] = len(out)
            out.append(dict(lits=lits, c=k, local=local, counter='sequential', proof=pf))
        else:
            out.append(dict(lits=lits, c=k, local=local, counter='sequential', ref=classes[key], signed=True))
    if k * len(holes) >= len(fam):
        say(result='capacity not below #pigeons')
        return
    d = Path(work)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=[list(x) for x in fam], holes=out)))
    search = round(time.process_time(), 3)
    say(stage='built', classes=len(classes), proof_lines=[len(h['proof']) for h in out if 'proof' in h])
    V1.check_rup = lambda cnf_, proof: RA.check_rup(cnf_, proof)[:2]
    V4.V1.check_rup = V1.check_rup
    ok, why = V4.verify(p)
    say(result='certified' if ok else f'rejected {why}', search_cpu=search, check_cpu=round(time.process_time() - search, 3), k=k)


def one(item):
    sid, path, work = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ai6_fast_hole_classes', 'child', path, work, sid], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'result' in e), None)
    built = next((e for e in ev if e.get('stage') == 'built'), {})
    r = dict(id=sid, **(fin or dict(result='timeout (10 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')),
             classes=built.get('classes'), proof_lines=built.get('proof_lines'), built_at=built.get('cpu'))
    if r['result'] == 'certified':
        sys.path.insert(0, 'verifier')
        import verify_certificate_v4 as V4
        t = time.process_time()
        ok, why = V4.verify(Path(work) / f'{sid}.cert.json')
        r['replay_v4_reference'] = 'ok' if ok else f'rejected {why}'
        r['replay_cpu'] = round(time.process_time() - t, 3)
    return r


def main(w6, work):
    import os
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    U = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x251-php-table/w6/run.jsonl')}
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, [(i, str(Path(w6) / 'src' / f'{i}.cnf'), work) for i in IDS])
    for r in rows:
        r['name'] = U[r['id']]['name']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], certified_in_clock=sum(r['result'] == 'certified' for r in rows), rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
