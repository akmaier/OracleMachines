"""X9: independent capacity-certificate controls on W112 (adder) and W111 (modulo totalizer).

Small instances: weak PHP(kn + 1, n), k = 2, n = 3, 4, 5 (W112 adder; W111
modulo totalizer with p = 2). Each control edits the bytes or the
certificate in ONE way, writes the edited CNF and certificate with the
correct sha256 of the edited bytes (so the checker reaches its semantic
rules), and runs the standalone verifier, unchanged. Independently, the
edited CNF is solved by V89's CDCL (60 CPU s cap; 'UNKNOWN' past it); a SAT answer's model is checked on the
edited bytes by verifier/verify_model.py. An accepted refutation of a
satisfiable CNF is a soundness failure and is saved with its model.
Edits (seeded, several per kind):
  sign_local    flip one literal of one defining (local) clause of a hole
  sign_pigeon   flip one literal of one pigeon clause
  drop_local    remove one defining clause
  drop_pigeon   remove one pigeon clause
  ref_perm      in one `ref` hole, permute its `lits` (CNF unchanged)
  ref_target    point one `ref` hole at itself / a later hole (CNF unchanged)
  sign_local_both_{carrier,ref} / drop_local_both_{carrier,ref}
                the same local-clause edit applied to the CNF AND to the hole's
                `local` list (proof-carrying hole 0, or a `ref` hole), so the
                membership check passes and the RUP / reference rules decide
Harmless controls (must still be accepted):
  shuffle       clause order of the CNF permuted
  duplicate     one clause duplicated
  relabel_rows  two pigeon rows swapped in CNF and certificate (variables
                <= m n; counter ids above a hole's top variable untouched)
  relabel_signs W98's un-flip on a random 30 % sign set (CNF and certificate)

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x9_capacity_controls
Written by Opus (Claude Opus 5.5) for todo.md task X9.
"""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import random
import sys

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_w98_unflip as W98
import experiments.claude_w111_modulo_totalizer as W111
import experiments.claude_w112_adder_linear as W112

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x9-capacity-controls')
PER_KIND = 6
CDCL_CAP = 60.0


def base(fam, n):
    k = 2
    if fam == 'adder':
        raw, cert, _, _ = W112.certificate(n, k)
        return [list(c) for c in raw], cert, k * n + 1
    raw, pigeons, holes = W111.instance(k, n, 2)
    vs0, local0, regs0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=W111.proof(vs0, local0, regs0, k, 2))]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return [list(c) for c in raw], dict(kind='capacity_hall', pigeons=pigeons, holes=hs), k * n + 1


def check(d, name, cnf, cert):
    text = W6.dimacs(cnf).encode()
    (d / f'{name}.cnf').write_bytes(text)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    ok, why = VC.verify(p)
    try:
        r = V93.run_slice(lambda: V89.cdcl([tuple(c) for c in cnf], Counter()), CDCL_CAP)
    except (V93.Slice, TimeoutError):
        r = None
    st, model = r if r else ('UNKNOWN', None)
    res = dict(accepted=ok, reason=why, sat=st == 'SAT', cdcl=st)
    if ok and st == 'UNKNOWN':
        res['accepted_unknown'] = True            # an acceptance not cross-checked; reported
    if st == 'SAT':
        mp = d / f'{name}.model.json'
        true = sorted(v for v, b in model.items() if b)
        mp.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(text).hexdigest(), true=true)))
        res['model_ok'], _ = VM.verify(mp)
        if ok:
            res['unsound'] = True                 # keep CNF, certificate and model
            return res
        mp.unlink()
    p.unlink()
    (d / f'{name}.cnf').unlink()
    return res


def edits(cnf, cert, m, n, rng):
    pig = {tuple(p) for p in cert['pigeons']}
    loc_idx = [i for i, c in enumerate(cnf) if tuple(c) not in pig]
    pig_idx = [i for i, c in enumerate(cnf) if tuple(c) in pig]
    for _ in range(PER_KIND):
        i = rng.choice(loc_idx)
        c = list(cnf[i])
        j = rng.randrange(len(c))
        c[j] = -c[j]
        yield 'sign_local', cnf[:i] + [c] + cnf[i + 1:], cert
        i = rng.choice(pig_idx)
        c = list(cnf[i])
        j = rng.randrange(len(c))
        c[j] = -c[j]
        yield 'sign_pigeon', cnf[:i] + [c] + cnf[i + 1:], cert
        i = rng.choice(loc_idx)
        yield 'drop_local', cnf[:i] + cnf[i + 1:], cert
        i = rng.choice(pig_idx)
        yield 'drop_pigeon', cnf[:i] + cnf[i + 1:], cert
        c2 = copy.deepcopy(cert)
        h = rng.randrange(1, len(c2['holes']))
        rng.shuffle(c2['holes'][h]['lits'])
        yield 'ref_perm', cnf, c2
        c2 = copy.deepcopy(cert)
        h = rng.randrange(1, len(c2['holes']))
        c2['holes'][h]['ref'] = rng.choice([h] + list(range(h + 1, len(c2['holes']))) + [h])
        yield 'ref_target', cnf, c2
        for tag, h in (('carrier', 0), ('ref', rng.randrange(1, len(cert['holes'])))):
            c2 = copy.deepcopy(cert)
            hole = c2['holes'][h]
            li = rng.randrange(len(hole['local']))
            old_cl = list(hole['local'][li])
            i = next(x for x, c in enumerate(cnf) if c == old_cl)
            new_cl = list(old_cl)
            j = rng.randrange(len(new_cl))
            new_cl[j] = -new_cl[j]
            hole['local'][li] = new_cl
            yield f'sign_local_both_{tag}', cnf[:i] + [new_cl] + cnf[i + 1:], c2
            c2 = copy.deepcopy(cert)
            del c2['holes'][h]['local'][li]
            yield f'drop_local_both_{tag}', cnf[:i] + cnf[i + 1:], c2
        sh = list(cnf)
        rng.shuffle(sh)
        yield 'shuffle', sh, cert
        i = rng.randrange(len(cnf))
        yield 'duplicate', cnf[:i + 1] + [cnf[i]] + cnf[i + 1:], cert
        a, b = rng.sample(range(m), 2)
        swap = {}
        for j in range(n):
            swap[a * n + j + 1], swap[b * n + j + 1] = b * n + j + 1, a * n + j + 1
        f = lambda l: (1 if l > 0 else -1) * swap.get(abs(l), abs(l))
        c2 = copy.deepcopy(cert)
        c2['pigeons'] = [[f(l) for l in p] for p in c2['pigeons']]
        for hh in c2['holes']:
            top = max([abs(l) for cl in hh['local'] for l in cl] + [abs(l) for l in hh['lits']])
            hh['lits'] = [f(l) for l in hh['lits']]
            hh['local'] = [[f(l) for l in cl] for cl in hh['local']]
            if 'proof' in hh:
                hh['proof'] = [[f(l) if abs(l) <= top else l for l in cl] for cl in hh['proof']]
        yield 'relabel_rows', [[f(l) for l in c] for c in cnf], c2
        nv = max(abs(l) for c in cnf for l in c)
        G = {v for v in range(1, nv + 1) if rng.random() < 0.3}
        c2 = W98.unflip(cert, G)
        c2['holes'] = W98.dedupe(c2['holes'])
        yield 'relabel_signs', [[-l if abs(l) in G else l for l in c] for c in cnf], c2


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    rows = []
    for fam in ('adder', 'mto'):
        for n in (3, 4, 5):
            cnf, cert, m = base(fam, n)
            r0 = check(d, f'{fam}_{n}_base', cnf, cert)
            rows.append(dict(family=fam, n=n, edit='none', **r0))
            rng = random.Random(f'x9:{fam}:{n}')
            for i, (kind, ec, ecert) in enumerate(edits(cnf, cert, m, n, rng)):
                r = check(d, f'{fam}_{n}_{kind}_{i}', ec, ecert)
                rows.append(dict(family=fam, n=n, edit=kind, **r))
                print(json.dumps(rows[-1]), flush=True)
    s = {}
    for kind in dict.fromkeys(r['edit'] for r in rows):
        g = [r for r in rows if r['edit'] == kind]
        s[kind] = dict(n=len(g), accepted=sum(r['accepted'] for r in g), sat=sum(r['sat'] for r in g),
                       sat_models_ok=sum(bool(r.get('model_ok')) for r in g),
                       accepted_while_sat=sum(r['accepted'] and r['sat'] for r in g),
                       cdcl_unknown=sum(r['cdcl'] == 'UNKNOWN' for r in g),
                       reasons=dict(Counter((r['reason'] or 'accepted').split(':')[-1].strip()[:50] for r in g)))
    s['unsound'] = sum(bool(r.get('unsound')) for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
