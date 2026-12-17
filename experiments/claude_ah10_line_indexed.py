"""AH10 / AI10: line-indexed ordering certificates (verifier/verify_ordering_lines.py) against v10 -- equal verdicts on
AF7's 30 certificates plus mutations of the new 'lines' field, and CPU at n = 52 .. 160.

Producer (not timed as verification): for each AF7 certificate with a per-line source (AF7's layout preconditions),
every body line is indexed once by its token set; each required clause is looked up and its line and literal order are
written into 'lines' (verify_ordering_lines' format). Certificates whose source fails the preconditions, or that lack
a required clause, get no 'lines' field (the new verifier then is v10).
Mutations of 'lines' on the n = 52 and n = 160 certificates (each keeps v10's verdict ACCEPT, so the new verifier must
fall back and accept): a transitivity line pointing at another clause, a wrong literal-order digit, a wrong block order, two predecessor
lines swapped, an out-of-range line, a bool entry, a truncated transitivity list. Plus each AF7 rejecting certificate
with a 'lines' field forced from its unmutated sibling where possible (the fast path must not accept).
CPU: each certificate through both CLIs in separate processes (user + system of the child), twice; the smaller value.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah10_line_indexed AF7DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks AH10 / AI10.
"""
import json
import os
from pathlib import Path
import shutil
import sys

import experiments.claude_af7_stream_verifier as AF7

sys.path.insert(0, 'verifier')
import verify_ordering_lines as VL   # noqa: E402

OUT = Path('experiments/results/ah10-line-indexed')
NEW, OLD = 'verifier/verify_ordering_lines.py', 'verifier/verify_certificate_v10.py'


def produce(raw, cert):
    lines, why = VL.preconditions(raw, cert)
    if lines is None:
        return None, why
    pos = {}
    for t, ln in enumerate(lines):
        if ln:
            pos.setdefault(frozenset(ln.split()), (t, ln.split()[:-1]))
    n, lit = cert['n'], cert['lit']
    z = b'0'
    B = [[b'%d' % x for x in r] for r in lit]
    NB = [[b'%d' % -x for x in r] for r in lit]

    def find(toks):
        hit = pos.get(frozenset(list(toks) + [z]))
        return None if hit is None else hit

    pred, anti = [], [[0] * n for _ in range(n)]
    for i in range(n):
        h = find([B[j][i] for j in range(n) if j != i])
        if h is None:
            return None, f'no predecessor {i}'
        pred.append(h[0])
        for j in range(i + 1, n):
            h = find((NB[i][j], NB[j][i]))
            if h is None:
                return None, f'no antisymmetry {i} {j}'
            anti[i][j] = h[0]
    trans = [[None] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            row, ords = [], []
            for k in range(n):
                if k in (i, j):
                    continue
                t3 = (NB[i][j], NB[j][k], B[i][k])
                h = find(t3)
                if h is None:
                    return None, f'no transitivity {i} {j} {k}'
                written = tuple(h[1])
                o = next((o for o, g in enumerate(VL.GET) if g(t3) == written), None)
                if o is None:
                    return None, f'transitivity {i} {j} {k}: line is not the three literals'
                row.append(h[0])
                ords.append(str(o))
            trans[i][j] = [row, ''.join(ords)]
    return dict(pred=pred, anti=anti, trans=trans), None


def mutants(cert):
    L = cert['lines']
    n = cert['n']
    out = []
    m = json.loads(json.dumps(L)); r = m['trans'][0][1][0]; r[0], r[1] = r[1], r[0]
    out.append(('trans_line_swapped', m))
    m = json.loads(json.dumps(L)); o = m['trans'][1][0][1]; m['trans'][1][0][1] = o[:2] + str((int(o[2]) + 1) % 6) + o[3:]
    out.append(('trans_order_code', m))
    m = json.loads(json.dumps(L)); o = m['trans'][2][0][1]; m['trans'][2][0][1] = str((int(o[0]) + 1) % 6) * len(o)
    out.append(('trans_order_block', m))
    m = json.loads(json.dumps(L)); m['pred'][0], m['pred'][1] = m['pred'][1], m['pred'][0]
    out.append(('pred_swapped', m))
    m = json.loads(json.dumps(L)); m['trans'][n - 1][0][0][0] = 10 ** 12
    out.append(('trans_out_of_range', m))
    m = json.loads(json.dumps(L)); m['trans'][2][3][0][0] = True
    out.append(('trans_bool', m))
    m = json.loads(json.dumps(L)); m['trans'][3][2][0] = m['trans'][3][2][0][:-1]
    out.append(('trans_truncated', m))
    return out


def run_pair(cert):
    best = {}
    for v in (OLD, NEW):
        r = [AF7.cli(v, cert) for _ in range(2)]
        best[v] = (r[0][0], min(x[1] for x in r))
    return best


def main(af7, work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    rows, made = [], {}
    for c in sorted(Path(af7).glob('*.cert.json')):
        name = c.name[:-len('.cert.json')]
        raw = c.with_name(name + '.cnf').read_bytes()
        cert = json.loads(c.read_text())
        L, why = produce(raw, cert)
        if L is not None:
            cert = dict(cert, lines=L)
            made[name] = cert
        shutil.copyfile(c.with_name(name + '.cnf'), d / f'{name}.cnf')
        (d / f'{name}.cert.json').write_text(json.dumps(cert))
        r = run_pair(d / f'{name}.cert.json')
        lines_raw = raw.count(b'\n')
        rows.append(dict(cert=name, n=cert.get('n'), mb=round(len(raw) / 1e6, 1), lines_field=L is not None, producer=why,
                         v10=r[OLD][0], new=r[NEW][0], equal=r[OLD][0] == r[NEW][0], fast=VL.fast_accept(raw, cert)[0] is True,
                         v10_cpu=r[OLD][1], new_cpu=r[NEW][1], source_lines=lines_raw))
        print(json.dumps(rows[-1]), flush=True)
    # 'lines' mutations
    for base in ('found_ae6t_ordering__52_renamed', 'ordering__160_renamed'):
        if base not in made:
            continue
        for kind, L in mutants(made[base]):
            name = f'mut_{kind}_{base}'
            shutil.copyfile(Path(af7) / f'{base}.cnf', d / f'{name}.cnf')
            cert = dict(made[base], lines=L)
            (d / f'{name}.cert.json').write_text(json.dumps(cert))
            r = run_pair(d / f'{name}.cert.json')
            raw = (d / f'{name}.cnf').read_bytes()
            rows.append(dict(cert=name, n=cert['n'], mutation=kind, v10=r[OLD][0], new=r[NEW][0], equal=r[OLD][0] == r[NEW][0],
                             fast=VL.fast_accept(raw, cert)[0] is True, v10_cpu=r[OLD][1], new_cpu=r[NEW][1]))
            print(json.dumps(rows[-1]), flush=True)
    # rejecting AF7 mutants with the n = 52 sibling's 'lines' forced in
    if 'found_ae6t_ordering__52_renamed' in made:
        for c in sorted(Path(af7).glob('m_*.cert.json')):
            name = c.name[:-len('.cert.json')]
            cert = dict(json.loads(c.read_text()), lines=made['found_ae6t_ordering__52_renamed']['lines'])
            shutil.copyfile(c.with_name(name + '.cnf'), d / f'forced_{name}.cnf')
            (d / f'forced_{name}.cert.json').write_text(json.dumps(cert))
            r = run_pair(d / f'forced_{name}.cert.json')
            raw = (d / f'forced_{name}.cnf').read_bytes()
            rows.append(dict(cert=f'forced_{name}', n=cert.get('n'), mutation='af7_mutant_with_sibling_lines', v10=r[OLD][0], new=r[NEW][0],
                             equal=r[OLD][0] == r[NEW][0], fast=VL.fast_accept(raw, cert)[0] is True, v10_cpu=r[OLD][1], new_cpu=r[NEW][1]))
            print(json.dumps(rows[-1]), flush=True)
    s = dict(certificates=len(rows), equal=sum(r['equal'] for r in rows),
             accept=sum(r['v10'] == 'ACCEPT' for r in rows), reject=sum(r['v10'] != 'ACCEPT' for r in rows),
             fast_accepts=sum(r['fast'] for r in rows),
             fast_accepts_on_v10_reject=sum(r['fast'] and r['v10'] != 'ACCEPT' for r in rows),
             with_lines=sum(bool(r.get('lines_field', True)) for r in rows),
             cost=[dict(cert=r['cert'], n=r['n'], mb=r['mb'], v10=r['v10_cpu'], new=r['new_cpu'], fast=r['fast'])
                   for r in rows if 'mutation' not in r and r['v10'] == 'ACCEPT'],
             load=os.getloadavg())
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'cost'}, indent=1))
    for r in sorted(s['cost'], key=lambda r: (r['n'], r['cert'])):
        print(r)


if __name__ == '__main__':
    main(*sys.argv[1:3])
