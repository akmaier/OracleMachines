"""R19 batch 1: seven artifact-replay checks from the December 19 refill.
  R19-09  AS9's n = 11, k = 1 UNSAT member: V89's refutation of the blinded source written as oracle-cert-1 beside the
          original bytes; v11 verdict and CPU; the same certificate with its last non-empty line removed rejected.
  R19-12  AR10's archived 1-line certificates for b742c872 / c1396024 (run 0, v7k25f): v11 replay; each certificate
          rebound to the solvable sibling's bytes (00ee162b / de45a0cc, with cnf_sha256 changed to match) rejected.
  R19-17  level-0 unit propagation by verify_rup_array (check_rup with the single proof line [], which is accepted iff
          the clauses conflict at level 0) on magic6 and AM4's 117,698-clause source.
  R19-18  AT3's n = 13 prefix: the 1-line proof checked by v1's check_rup and by v11 from a file; an empty proof rejected.
  R19-20  AT8's n = 12, k = 1 Futoshiki: five runs of the Latin route; nodes, CPU, model checks.
  R19-21  Mycielski M7 / 6 (AK6's blinded source): the route's v13 certificate written as a file and checked by
          verifier/verify_certificate_v13.py; CPU and size.
  R19-23  AS11's 12-mark ruler mapped through a fresh blinding (seed 'r19:golomb12') of golomb(12, 85), written as
          oracle-model-1 and replayed by verify_model.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_batch1 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks R19-09, 12, 17, 18, 20, 21, 23.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/r19-batch1')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run(cmd, capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(returncode=pr.returncode, output=pr.stdout.strip()[:120], cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 2))


def v11(p):
    return run([sys.executable, 'verifier/verify_certificate_v11.py', str(p)])


def vm(p):
    return run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(p)])


def cert(d, nm, raw, lines):
    (d / f'{nm}.cnf').write_bytes(raw)
    (d / f'{nm}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
    (d / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=sha(raw), kind='rup', proof=f'{nm}.rup')))
    return d / f'{nm}.cert.json'


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_rup_array as VRA
    import verify_certificate as V1
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_ac17_lineages as AC17
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    # R19-09
    p = scratch / 'as9' / 'src' / '01a1c56c61c8b698.cnf'
    raw = p.read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    st, pr = V89.cdcl([list(c) for c in cnf], Counter())
    res['R19-09'] = dict(source='01a1c56c61c8b698', sha256=sha(raw), v89=st, lines=len(pr), v89_cpu=round(time.process_time() - t, 2),
                         valid=v11(cert(work, 'as9_11_1', raw, pr)))
    k = max(i for i, c in enumerate(pr) if c)
    res['R19-09']['mutant'] = dict(removed_line=k, **v11(cert(work, 'as9_11_1_mut', raw, pr[:k] + pr[k + 1:])))
    # R19-12
    c = scratch / 'ar10' / 'certs'
    out = []
    for bad, good in (('b742c87240b045cb', '00ee162b0ea2544e'), ('c13960240d932420', 'de45a0ccd71f4f2b')):
        nm = f'{bad}_r0__v7k25f'
        valid = v11(c / f'{nm}.cert.json')
        sib = (scratch / 'ar6' / 'src' / f'{good}.cnf').read_bytes()
        rup = (c / f'{nm}.rup').read_bytes()
        (work / f'rebound_{bad}.cnf').write_bytes(sib)
        (work / f'rebound_{bad}.rup').write_bytes(rup)
        (work / f'rebound_{bad}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=sha(sib), kind='rup', proof=f'rebound_{bad}.rup')))
        out.append(dict(source=bad, valid=valid, rebound_to=good, rebound=v11(work / f'rebound_{bad}.cert.json')))
    res['R19-12'] = out
    # R19-17
    out = []
    import experiments.claude_an11_magic as AN11
    m6 = AN11.magic(6)
    ch = sha(AC17.dimacs(m6))
    for nm, cl in (('magic6', [list(x) for x in AC17.blind(m6, f'aq8:blind:{ch}')]),
                   ('4c54341ddae88adb', [list(x) for x in VM.read_dimacs((scratch / 'ar6' / 'src' / '4c54341ddae88adb.cnf').read_bytes())])):
        t = time.process_time()
        ok, why, _ = VRA.check_rup(cl, [[]])
        out.append(dict(source=nm, clauses=len(cl), level0_conflict=bool(ok), cpu=round(time.process_time() - t, 2)))
    res['R19-17'] = out
    # R19-18
    import experiments.claude_ao11_costas as AO11
    cnf13 = next(c for m, c in AO11.instances() if m['kind'] == 'prefix' and m['n'] == 13)
    raw = AC17.dimacs(cnf13)
    st, pr = V89.cdcl([list(c) for c in cnf13], Counter())
    res['R19-18'] = dict(lines=len(pr), proof=pr, v1=list(V1.check_rup(V1.normalize([list(c) for c in cnf13]), [tuple(c) for c in pr])),
                         v11_file=v11(cert(work, 'costas13', raw, pr)), empty_proof=v11(cert(work, 'costas13_empty', raw, [])))
    # R19-20
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    import experiments.claude_as2_latin_route as AS2
    rng = random.Random('ar4:12:1')
    g = AQ4.latin(12, rng)
    b = AC17.blind(AR4.encode(12, AR4.clues_of(12, g, rng)), 'as2:12:1')
    out = []
    for i in range(5):
        t = time.process_time()
        r = AS2.route(b)
        out.append(dict(run=i, result=r[0], nodes=r[1].get('nodes') if isinstance(r[1], dict) else None, cpu=round(time.process_time() - t, 2)))
    res['R19-20'] = out
    # R19-21
    import experiments.claude_ak6_mycielski_route as AK6
    s7 = next(s for s in AK6.sources() if s['kind'] == 'm7')
    cnf = [tuple(x) for x in s7['cnf']]
    raw = AC17.dimacs(cnf)
    st7, _ = AK6.colouring_structure(cnf)
    rec, why = AK6.recognize(cnf)
    AK6.ADJ = st7[1]
    t = time.process_time()
    defs, proof = AK6.certificate(rec, max(abs(l) for c in cnf for l in c))
    bcpu = round(time.process_time() - t, 2)
    (work / 'm7.cnf').write_bytes(raw)
    (work / 'm7.cert.json').write_text(json.dumps(dict(format='oracle-cert-13', kind='extended_rup', cnf_sha256=sha(raw), defs=defs, proof=proof)))
    res['R19-21'] = dict(sha256=sha(raw), defs=len(defs), lines=len(proof), build_cpu=bcpu,
                         v13=run([sys.executable, 'verifier/verify_certificate_v13.py', str(work / 'm7.cert.json')]))
    # R19-23
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_am3_golomb_sat as AM3
    ruler = [0, 2, 6, 24, 29, 40, 43, 55, 68, 75, 76, 85]
    g = AL4.golomb(12, 85)
    val = AM3.model(12, 85, set(ruler))
    seed = 'r19:golomb12'
    bl = AC17.blind(g, seed)
    nv = max(abs(l) for c in g for l in c)
    rr = random.Random(seed)
    perm = list(range(1, nv + 1))
    rr.shuffle(perm)
    sg = {v: rr.choice((1, -1)) for v in range(1, nv + 1)}
    bv = {perm[v - 1]: (val[v] if sg[v] == 1 else not val[v]) for v in range(1, nv + 1)}
    raw = AC17.dimacs(bl)
    (work / 'golomb12.cnf').write_bytes(raw)
    (work / 'golomb12.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=sha(raw), true=sorted(v for v, x in bv.items() if x))))
    res['R19-23'] = dict(ruler=ruler, sha256=sha(raw), clauses=len(bl), verify_model=vm(work / 'golomb12.model.json'))
    res['R19-18'].pop('proof')
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
