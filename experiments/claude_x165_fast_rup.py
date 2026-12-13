"""X165: verifier v6 (verify_certificate_v4 with a faster RUP checker) against v4: same verdicts, same RUP decisions on
tampered proofs, and verify CPU.

Certificates: every oracle-cert-4 certificate available from X100 (adders), X152 / X157 / X158 / X159 (class-cache
certificates for renamed k = 3 mixes) in the scratchpad panels given on the command line.
  agreement  v4.verify and v6.verify on every certificate: identical (ok, reason)
  RUP        for every carrier proof (the problem v4 builds: local clauses + tree_at_least counter), check_rup of v1 and
             of v6 on the proof and on 5 seeded tampers: one literal negated in a random line, one random line dropped,
             the final (empty) line dropped, a non-RUP line (a fresh positive unit) inserted first, two adjacent lines
             swapped: decisions must be identical (v6 must accept exactly what v1 accepts)
  CPU        v4 vs v6 verify per certificate (interleaved), and v1 vs v6 check_rup on the untampered proofs
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x165_fast_rup CERT_DIR...
Written by Opus (Claude Opus 5.5) for todo.md task X165.
"""
import json
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402
import verify_certificate_v6 as V6   # noqa: E402

OUT = Path('experiments/results/x165-fast-rup')


def carrier_problems(cert):
    for i, h in enumerate(cert['holes']):
        if 'proof' not in h:
            continue
        local = h.get('local') or []
        lits = h['lits']
        top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
        counter = h.get('counter', 'sequential')
        if counter == 'tree':
            prob = V1.normalize(local + V1.tree_at_least(list(lits), h['c'] + 1, top))
        else:
            prob = V1.normalize(local + V1.at_least(list(lits), h['c'] + 1, top))
        yield i, prob, h['proof']


def tampers(proof, rng):
    out = {}
    p = [list(x) for x in proof]
    k = rng.choice([i for i, l in enumerate(p) if l])
    q = [list(x) for x in p]
    q[k][rng.randrange(len(q[k]))] *= -1
    out['negate_literal'] = q
    k = rng.randrange(len(p) - 1)
    out['drop_line'] = p[:k] + p[k + 1:]
    out['drop_final'] = p[:-1]
    nv = max(abs(l) for x in p for l in x)
    out['bogus_first'] = [[nv + 1]] + p
    k = rng.randrange(len(p) - 2)
    out['swap_adjacent'] = p[:k] + [p[k + 1], p[k]] + p[k + 2:]
    return out


def main(dirs):
    OUT.mkdir(parents=True, exist_ok=True)
    certs = sorted({str(p) for d in dirs for p in Path(d).glob('*.cert.json')})
    rows, rup_rows = [], []
    for j, c in enumerate(certs):
        cert = json.loads(Path(c).read_text())
        if cert.get('format') != 'oracle-cert-4' or cert.get('kind') != 'capacity_hall':
            continue
        res = {}
        for arm in (('v4', 'v6') if j % 2 == 0 else ('v6', 'v4')):
            fn = V4.verify if arm == 'v4' else V6.verify
            t = time.process_time()
            ok = fn(c)
            res[arm] = (ok, time.process_time() - t)
        r = dict(cert=Path(c).name, agree=res['v4'][0] == res['v6'][0], ok=res['v4'][0][0], v4=round(res['v4'][1], 3), v6=round(res['v6'][1], 3))
        rows.append(r)
        print(json.dumps(r), flush=True)
        rng = random.Random(f'x165:{Path(c).name}')
        for i, prob, proof in carrier_problems(cert):
            t = time.process_time()
            a1 = V1.check_rup(prob, proof)[0]
            c1 = time.process_time() - t
            t = time.process_time()
            a6 = V6.check_rup(prob, proof)[0]
            c6 = time.process_time() - t
            tr = {}
            for name, tp in tampers(proof, rng).items():
                tr[name] = (V1.check_rup(prob, tp)[0], V6.check_rup(prob, tp)[0])
            rup_rows.append(dict(cert=Path(c).name, hole=i, lines=len(proof), v1=a1, v6=a6, v1_cpu=round(c1, 3), v6_cpu=round(c6, 3),
                                 tampers={k: dict(v1=v[0], v6=v[1]) for k, v in tr.items()}))
    agree_t = sum(all(v['v1'] == v['v6'] for v in r['tampers'].values()) and r['v1'] == r['v6'] for r in rup_rows)
    s = dict(certificates=len(rows), verdicts_agree=sum(r['agree'] for r in rows), accepted=sum(r['ok'] for r in rows),
             verify_cpu=dict(v4=round(sum(r['v4'] for r in rows), 2), v6=round(sum(r['v6'] for r in rows), 2)),
             carrier_proofs=len(rup_rows), rup_decisions_agree=agree_t,
             rup_cpu=dict(v1=round(sum(r['v1_cpu'] for r in rup_rows), 2), v6=round(sum(r['v6_cpu'] for r in rup_rows), 2)),
             tamper_accepted_by_both={k: sum(r['tampers'][k]['v1'] and r['tampers'][k]['v6'] for r in rup_rows) for k in ('negate_literal', 'drop_line', 'drop_final', 'bogus_first', 'swap_adjacent')},
             tamper_disagreements=sum(r['tampers'][k]['v1'] != r['tampers'][k]['v6'] for r in rup_rows for k in r['tampers']))
    by = {}
    for tag, pred in (('adders', lambda n: n.startswith('adder')), ('class_cache', lambda n: not n.startswith('adder'))):
        g = [r for r in rows if pred(r['cert'])]
        if g:
            by[tag] = dict(n=len(g), v4=round(sum(r['v4'] for r in g), 2), v6=round(sum(r['v6'] for r in g), 2),
                           speedup=round(sum(r['v4'] for r in g) / max(1e-9, sum(r['v6'] for r in g)), 2))
    s['by_set'] = by
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, certificates=rows, carriers=rup_rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
