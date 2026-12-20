"""V20-17: U19-02's extra unit B[1][0] = 2 as v19 SR steps -- a fully checked order-6 Graeco-Latin refutation with 18
units (U19-01 checked T19-14's 17 units the same way, v19 ACCEPT in 199 s).
Steps: U19-01's 40 SR steps and 17 RUP units (claude_u19_01_tarry_sr.steps()), then for v = 3, 4, 5 the SR clause
-b(1, 0, v) with witness the simultaneous conjugation by the transposition t = (2 v) of rows, columns and symbols in
both squares (a(r, c, s) -> a(t r, t c, t s), the same for b), then the RUP unit b(1, 0, 2).
Why the witnesses pass v19's conditions: t fixes 0 and 1, so the conjugation maps AS4's encoding onto itself (it permutes
rows, columns and symbols of both squares alike); the earlier units a(0, c, c), b(0, c, c), a(r, 0, r) map to units of
the same form; the earlier SR clauses -a(0, c, s), -b(0, c, s) (c != s) and -a(r', 0, r) map to clauses of the same form,
implied by those units through the cells' / column's at-most-one clauses; sigma(-b(1, 0, v)) = -b(1, 0, 2) follows from
b(1, 0, v) by cell (1, 0)'s at-most-one clause in B; the earlier -b(1, 0, v') (v' != v) are fixed. The unit b(1, 0, 2):
values 0 and 1 are excluded by unit propagation (B's column 0 holds 0 at row 0; the pair (1, 1) occurs at row 0, column 1)
-- if not, v19 rejects it and that is reported.
Proof: U19-02's V89 proof (17,592 lines, refuting AS4.encode(6, {}) plus the 18 units; formula hash checked), as the RUP
proof over G. Checked by verifier/verify_certificate_v19.py in a separate process (/usr/bin/time -l); mutations: a
witness conjugating symbols only (not an automorphism), the unit b(1, 0, 2) without its SR steps, a truncated proof.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_17_tarry18_sr U1902_WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-17.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-17-tarry18-sr')


def main(u1902, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_as4_graeco_latin as AS4
    import experiments.claude_u19_01_tarry_sr as U1
    a, b, N = U1.a, U1.b, U1.N
    u1902, work = Path(u1902), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = [tuple(c) for c in AS4.encode(N, {})]
    raw = AC17.dimacs(cnf)
    units18 = [(a(0, c, c),) for c in range(N)] + [(b(0, c, c),) for c in range(N)] + [(a(r, 0, r),) for r in range(1, N)] + [(b(1, 0, 2),)]
    assert hashlib.sha256(AC17.dimacs(cnf + units18)).hexdigest() == hashlib.sha256((u1902 / 'tarry6u18.cnf').read_bytes()).hexdigest()
    proof = [[int(x) for x in ln.split()[:-1]] for ln in (u1902 / 'tarry6u18.rup').read_text().splitlines() if ln.strip()]

    def conj(v, symbols_only=False):
        t = {2: v, v: 2}
        g = (lambda x: x) if symbols_only else (lambda x: t.get(x, x))
        return [[f(r, c, s), f(g(r), g(c), t.get(s, s))] for f in (a, b) for r in range(N) for c in range(N) for s in range(N)]
    st = U1.steps() + [dict(clause=[-b(1, 0, v)], witness=conj(v)) for v in (3, 4, 5)] + [dict(clause=[b(1, 0, 2)])]
    out = dict(clauses=len(cnf), sr_steps=sum('witness' in s for s in st), rup_units=sum('witness' not in s for s in st), proof_lines=len(proof))

    def write(name, steps_, proof_):
        (work / f'{name}.cnf').write_bytes(raw)
        p = work / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-19', kind='sr_symmetry_rup', cnf_sha256=hashlib.sha256(raw).hexdigest(), steps=steps_, proof=proof_)))
        return p

    def check(p):
        t = time.time()
        r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v19.py', str(p)], capture_output=True, text=True)
        info = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else dict(stderr=r.stderr[-300:])
        usr = next((float(x.split()[2].replace(',', '.')) for x in r.stderr.splitlines() if 'user' in x and 'real' in x), None)
        rss = next((int(x.split()[0]) for x in r.stderr.splitlines() if 'maximum resident set size' in x), None)
        return dict(returncode=r.returncode, verified=info.get('verified'), reason=info.get('reason'), user_cpu=usr,
                    wall=round(time.time() - t, 1), max_rss_mb=rss and round(rss / 2 ** 20))
    out['v19'] = check(write('tarry6u18sr', st, proof))
    print(json.dumps(out), flush=True)
    base = U1.steps()
    muts = {'symbols-only witness': base + [dict(clause=[-b(1, 0, v)], witness=conj(v, True)) for v in (3, 4, 5)] + [dict(clause=[b(1, 0, 2)])],
            'unit without SR steps': base + [dict(clause=[b(1, 0, 2)])]}
    out['mutations'] = {k: check(write(f'mut{i}', s, [[]])) for i, (k, s) in enumerate(muts.items())}
    out['mutations']['truncated proof'] = check(write('mut_trunc', st, proof[:-1]))
    out['mutations_rejected'] = all(not m['verified'] for m in out['mutations'].values())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
