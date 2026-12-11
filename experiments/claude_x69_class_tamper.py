"""X69: tampered shape-class certificates must be rejected (negative control, after X60).

Base certificates: X60's construct on its generated mixed-encoding weak PHP
(sinz/order, totalizer/commander, bubble/adder alternating, and one order
hole among Sinz holes) at k = 2, n = 16; each base certificate verifies.
Edits (each applied to a fresh copy, checked by verify_certificate_v4.py):
  cross_ref       a member of class A refers to class B's carrier
  swap_lits       two holes from different classes exchange their literal
                  lists (each hole keeps its own local clauses)
  drop_proof_line the first proof line of one class carrier is removed
  drop_last_line  the final (empty) line of one carrier's proof is removed
  self_ref        a class carrier is replaced by a ref to itself
  unsigned_ref    the 'signed' flag is removed from a ref whose literals'
                  signs differ from its carrier's (renamed source only)
The last edit needs signs that differ, so it is applied to a V88 sign
renaming of each source (certificate rebuilt on the renamed bytes).
Requirement: every edit rejected; reasons recorded.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x69_class_tamper
Written by Opus (Claude Opus 5.5) for todo.md task X69.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys

import experiments.claude_w6_cold_union as W6
import experiments.claude_x48_shape_construct as X48
import experiments.claude_x58_shape_refusal as X58
import experiments.claude_x60_shape_classes as X60

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x69-class-tamper')


def check(d, text, cert):
    (d / 'r.cnf').write_bytes(text)
    p = d / 'r.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    return V4.verify(p)


def classes(cert):
    car = [i for i, h in enumerate(cert['holes']) if 'proof' in h]
    mem = {c: [i for i, h in enumerate(cert['holes']) if h.get('ref') == c] for c in car}
    return car, mem


def edits(cert):
    car, mem = classes(cert)
    a, b = car[0], car[1]
    out = {}
    t = copy.deepcopy(cert)
    m = (mem[a] or mem[b])[0]
    t['holes'][m]['ref'] = b if t['holes'][m]['ref'] == a else a
    out['cross_ref'] = t
    t = copy.deepcopy(cert)
    x, y = (mem[a] or [a])[0], (mem[b] or [b])[0]
    t['holes'][x]['lits'], t['holes'][y]['lits'] = t['holes'][y]['lits'], t['holes'][x]['lits']
    out['swap_lits'] = t
    t = copy.deepcopy(cert)
    t['holes'][a]['proof'] = t['holes'][a]['proof'][1:]
    out['drop_proof_line'] = t
    t = copy.deepcopy(cert)
    t['holes'][a]['proof'] = t['holes'][a]['proof'][:-1]
    out['drop_last_line'] = t
    t = copy.deepcopy(cert)
    h = t['holes'][a]
    h.pop('proof')
    h.update(ref=a, signed=True)
    out['self_ref'] = t
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    srcs = [(f'{a}/{b}', X58.php(2, 16, [a if j % 2 == 0 else b for j in range(16)]))
            for a, b in (('sinz', 'order'), ('totalizer', 'commander'), ('bubble', 'adder'))]
    srcs.append(('one order among sinz', X58.php(2, 16, ['order' if j == 5 else 'sinz' for j in range(16)])))
    rows = []
    for name, cnf in srcs:
        for renamed in (False, True):
            c = X48.rename(cnf, f'x69:{name}') if renamed else cnf
            text = W6.dimacs([list(x) for x in c]).encode()
            cert, info = X60.construct(c)
            base = check(d, text, cert)
            row = dict(source=name, renamed=renamed, classes=info.get('classes'), base_verified=base[0], edits={})
            es = edits(cert)
            if renamed:
                t = copy.deepcopy(cert)
                for h in t['holes']:
                    h.pop('signed', None)          # every ref falls back to v1's sign-keeping canon
                es['unsigned_ref'] = t
            for e, t in es.items():
                ok, why = check(d, text, t)
                row['edits'][e] = dict(accepted=ok, reason=why)
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = dict(n_bases=len(rows), bases_verified=sum(r['base_verified'] for r in rows),
             edits=sum(len(r['edits']) for r in rows), accepted=sum(e['accepted'] for r in rows for e in r['edits'].values()),
             reasons=sorted({e['reason'].split(':')[-1].strip() for r in rows for e in r['edits'].values() if e['reason']}))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
