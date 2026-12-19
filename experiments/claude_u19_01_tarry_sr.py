"""U19-01: T19-14's order-6 Graeco-Latin refutation with its 17 standard-form units justified inside the certificate --
substitution-redundancy (SR) steps whose witnesses are automorphisms of the source (verifier v19, new).
Source: AS4.encode(6, {}) (26,136 clauses, no units; T19-14's formula without its units).
Steps (n = 6; a(r, c, v), b(r, c, v) as AS4):
  A's row 0      for c = 0..n-1, for v = c+1..n-1: SR clause -a(0, c, v), witness = swap values c <-> v in A (all
                 cells); then the RUP unit a(0, c, c) (values < c sit in row 0's earlier cells, values > c are excluded,
                 cell ALO). sigma(-a(0, c, v)) = -a(0, c, c) follows from a(0, c, v) by the cell's AMO; earlier steps
                 touch only values < c or other v' (fixed by sigma).
  B's row 0      the same in B (values swapped in B only).
  A's column 0   for r = 1..n-1, for r' = r+1..n-1: SR clause -a(r', 0, r), witness = swap rows r <-> r' (both squares,
                 all columns); then the RUP unit a(r, 0, r). sigma(-a(r', 0, r)) = -a(r, 0, r) follows from a(r', 0, r)
                 by column 0's AMO for value r; earlier row-0 steps are fixed (row 0 untouched); earlier column clauses
                 -a(x, 0, r0) with x in {r, r'} map to each other (both present).
Then T19-14's V89 proof (56,182 lines, refuting the source plus the 17 units) as the RUP proof over G.
Checked by verifier/verify_certificate_v19.py (separate process, /usr/bin/time -l), and five mutations that must be
rejected: a witness that is no automorphism (one cell's values swapped), an SR clause whose image is not implied (wrong
swap partner), a skipped SR step (the unit is then not RUP), a false unit claimed by RUP, a truncated proof.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_01_tarry_sr T1914_WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-01.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/u19-01-tarry-sr')
N = 6
a = lambda r, c, v: (r * N + c) * N + v + 1
b = lambda r, c, v: N ** 3 + (r * N + c) * N + v + 1


def steps():
    st = []
    for f in (a, b):
        for c in range(N):
            for v in range(c + 1, N):
                st.append(dict(clause=[-f(0, c, v)], witness=[[f(r, cc, x), f(r, cc, {c: v, v: c}.get(x, x))]
                                                             for r in range(N) for cc in range(N) for x in range(N)]))
            st.append(dict(clause=[f(0, c, c)]))
    for r in range(1, N):
        for r2 in range(r + 1, N):
            st.append(dict(clause=[-a(r2, 0, r)], witness=[[f(x, cc, v), f({r: r2, r2: r}.get(x, x), cc, v)]
                                                          for f in (a, b) for x in range(N) for cc in range(N) for v in range(N)]))
        st.append(dict(clause=[a(r, 0, r)]))
    return st


def main(t1914, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_as4_graeco_latin as AS4
    t1914, work = Path(t1914), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = [tuple(c) for c in AS4.encode(N, {})]
    raw = AC17.dimacs(cnf)
    st = steps()
    units = sorted(s['clause'][0] for s in st if 'witness' not in s)
    t14 = [(a(0, c, c),) for c in range(N)] + [(b(0, c, c),) for c in range(N)] + [(a(r, 0, r),) for r in range(1, N)]
    assert units == sorted(u[0] for u in t14)
    # T19-14's proof, for its formula (source + units) -- the source's clauses are the same, in the same order
    assert hashlib.sha256(AC17.dimacs(cnf + t14)).hexdigest() == json.loads((t1914 / 'tarry6.cert.json').read_text())['cnf_sha256']
    proof = [[int(x) for x in ln.split()[:-1]] for ln in (t1914 / 'tarry6.rup').read_text().splitlines() if ln.strip()]
    out = dict(clauses=len(cnf), sr_steps=sum('witness' in s for s in st), rup_units=len(units), proof_lines=len(proof))

    def write(name, steps_, proof_):
        (work / f'{name}.cnf').write_bytes(raw)
        p = work / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-19', kind='sr_symmetry_rup', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                     steps=steps_, proof=proof_)))
        return p

    def check(p):
        t = time.time()
        r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v19.py', str(p)], capture_output=True, text=True)
        info = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else dict(stderr=r.stderr[-300:])
        usr = next((float(x.split()[2].replace(',', '.')) for x in r.stderr.splitlines() if 'user' in x and 'real' in x), None)
        rss = next((int(x.split()[0]) for x in r.stderr.splitlines() if 'maximum resident set size' in x), None)
        return dict(returncode=r.returncode, verified=info.get('verified'), reason=info.get('reason'), user_cpu=usr,
                    wall=round(time.time() - t, 1), max_rss_mb=rss and round(rss / 2 ** 20))
    p = write('tarry6sr', st, proof)
    out['v19'] = check(p)
    print(json.dumps(out), flush=True)
    # mutations (proof truncated to its empty clause where the prefix is what is tested, to keep them cheap)
    muts = {}
    bad = [dict(s) for s in st]
    w = [list(x) for x in bad[0]['witness']]
    w = [[x, x] for x, _ in w]
    w[0], w[1] = [a(0, 0, 0), a(0, 0, 1)], [a(0, 0, 1), a(0, 0, 0)]           # values swapped in one cell only
    bad[0] = dict(clause=bad[0]['clause'], witness=w)
    muts['not_automorphism'] = bad
    bad = [dict(s) for s in st]
    bad[0] = dict(clause=bad[0]['clause'], witness=st[1]['witness'])         # -a(0,0,1) with the swap 0 <-> 2
    muts['image_not_implied'] = bad
    muts['skipped_sr_step'] = st[:4] + st[5:]                               # -a(0,0,5) missing: a(0,0,0) not RUP
    muts['false_unit'] = [dict(clause=[a(0, 0, 1)])] + st
    for name, sts in muts.items():
        out.setdefault('mutations', {})[name] = check(write(f'mut_{name}', sts, [[]]))
        print(name, json.dumps(out['mutations'][name]), flush=True)
    out['mutations']['truncated_proof'] = check(write('mut_truncated_proof', st, proof[:-1]))
    out['mutations_rejected'] = all(not m['verified'] for m in out['mutations'].values())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
