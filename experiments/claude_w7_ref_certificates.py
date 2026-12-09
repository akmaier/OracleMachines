"""W7: standalone check of key-reused modular certificates.

Emits W3's certificates (Tseitin mod 3 / mod 5 sources, original, renamed,
charge-perturbed) twice in the `oracle-cert-1` linear_modq format:
  plain   every vertex term enumerated (verifier/verify_certificate.py)
  ref     each vertex's groups listed in W3's canonical order, and a vertex
          term whose (positional form, positional coefficients, c) repeats
          an earlier term's cites it with "ref" (verifier/verify_linear_ref.py)
Tamper suite on the ref certificates (each must be rejected):
  wrong_ref      a ref pointing at a term with a different positional form or
                 different coefficients
  form_change    one local clause of a referencing vertex dropped from its list
                 (the positional form no longer matches; the clause list is
                 still a subset of the source)
  coef_shift     one coefficient of a referencing term shifted by one
  ref_forward    a ref to a later term
Also: the plain certificates checked by verify_linear_ref.py (it must accept
ref-free certificates exactly as the original verifier does).

Run from the repository root: python3 -m experiments.claude_w7_ref_certificates [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task W7.
"""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import experiments.claude_v100_emit_parity as V100
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_w3_equation_reuse as W3

OUT = Path('experiments/results/w7-ref-certificates')


def build(cnf, q):
    cert = W3.find(cnf, q, {}, Counter())
    if cert is None:
        return None, None
    groups = cert['groups']
    gindex = {tuple(g): i for i, g in enumerate(groups)}
    vertices, vmap = [], {}
    plain_terms, ref_terms, first = [], [], {}
    for t in cert['terms']:
        V105.Q = q
        base = dict(kind=t['kind'], index=t['index'], coef={str(l): a for l, a in t['coef'].items()}, c=t['c'],
                    mult=t['mult'])
        if t['kind'] == 'edge':
            plain_terms.append(base)
            ref_terms.append(dict(base))
            continue
        vi = t['index']
        if vi not in vmap:
            gs, local = cert['verts'][vi]
            key, order = W3.canonical(gs, local)
            order = order if order is not None else list(range(len(gs)))
            vmap[vi] = len(vertices)
            vertices.append([[gindex[tuple(gs[gi])] for gi in order], [list(x) for x in local]])
        nb = dict(base, index=vmap[vi])
        plain_terms.append(nb)
        gs, local = cert['verts'][vi]
        key, order = W3.canonical(gs, local)
        sig = None
        if key is not None:
            sig = (key, tuple(sorted(W3.positional(t['coef'], gs, order).items())), t['c'] % q)
        if sig is not None and sig in first:
            ref_terms.append(dict(nb, ref=first[sig]))
        else:
            if sig is not None:
                first[sig] = len(ref_terms)
            ref_terms.append(dict(nb))
    head = dict(kind='linear_modq', q=q, groups=groups, vertices=vertices)
    return dict(head, terms=plain_terms), dict(head, terms=ref_terms)


def write(d, name, cnf, cert):
    V100.write(d, name, cnf, cert)


def run_verifier(script, d):
    out = subprocess.run([sys.executable, script, str(d)], capture_output=True, text=True)
    return {json.loads(l)['certificate'][:-len('.cert.json')]: json.loads(l)
            for l in out.stdout.splitlines() if l.startswith('{"certificate"')}


def tampers(cert):
    out = {}
    refs = [i for i, t in enumerate(cert['terms']) if 'ref' in t]
    if not refs:
        return out
    i = refs[0]
    t = cert['terms'][i]
    other = next((j for j, u in enumerate(cert['terms']) if u['kind'] == 'vertex' and 'ref' not in u and j != t['ref']
                  and (u['coef'] != cert['terms'][t['ref']]['coef'] or True)), None)
    if other is not None:
        c = copy.deepcopy(cert)
        cands = [j for j, u in enumerate(c['terms']) if u['kind'] == 'vertex' and 'ref' not in u and j < i and j != t['ref']]
        if cands:
            c['terms'][i]['ref'] = cands[0]
            out['wrong_ref'] = c
    c = copy.deepcopy(cert)
    v = c['vertices'][c['terms'][i]['index']]
    if len(v[1]) > 1:
        v[1] = v[1][:-1]
        out['form_change'] = c
    c = copy.deepcopy(cert)
    k = next(iter(c['terms'][i]['coef']))
    c['terms'][i]['coef'][k] = (c['terms'][i]['coef'][k] + 1) % c['q']
    out['coef_shift'] = c
    c = copy.deepcopy(cert)
    c['terms'][i]['ref'] = len(c['terms']) - 1
    out['ref_forward'] = c
    return out


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / 'certs'
    for sub in ('plain', 'ref', 'tampered'):
        (d / sub).mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows, tampered = [], {}
    for i, src in enumerate(W3.sources_with_perturbation()):
        if src['truth']:
            continue
        cnf = [tuple(c) for c in src['raw']]
        plain, ref = build(cnf, src['q'])
        if plain is None:
            rows.append(dict(name=f's{i}', status='not_found'))
            continue
        name = f's{i:02d}_q{src["q"]}_d{src["d"]}_v{src["v"]}_{src["kind"]}'
        write(d / 'plain', name, cnf, plain)
        write(d / 'ref', name, cnf, ref)
        for m, c in tampers(ref).items():
            write(d / 'tampered', f'{name}__{m}', cnf, c)
            tampered[f'{name}__{m}'] = m
        rows.append(dict(name=name, vertex_terms=sum(t['kind'] == 'vertex' for t in ref['terms']),
                         ref_terms=sum('ref' in t for t in ref['terms'])))
    old_plain = run_verifier('verifier/verify_certificate.py', d / 'plain')
    new_plain = run_verifier('verifier/verify_linear_ref.py', d / 'plain')
    new_ref = run_verifier('verifier/verify_linear_ref.py', d / 'ref')
    tv = run_verifier('verifier/verify_linear_ref.py', d / 'tampered')
    for r in rows:
        if 'vertex_terms' not in r:
            continue
        n = r['name']
        r.update(old_plain=old_plain[n]['verified'], old_plain_cpu=old_plain[n]['cpu'],
                 new_plain=new_plain[n]['verified'], new_plain_cpu=new_plain[n]['cpu'],
                 ref=new_ref[n]['verified'], ref_cpu=new_ref[n]['cpu'], enumerated=new_ref[n].get('enumerated'),
                 by_ref=new_ref[n].get('by_ref'), reason=new_ref[n]['reason'])
    ok = [r for r in rows if 'ref' in r]
    s = dict(certificates=len(ok), old_plain_verified=sum(r['old_plain'] for r in ok),
             new_plain_verified=sum(r['new_plain'] for r in ok), ref_verified=sum(r['ref'] for r in ok),
             disagreements=[r['name'] for r in ok if not (r['old_plain'] == r['new_plain'] == r['ref'])],
             cpu=dict(old_plain=round(sum(r['old_plain_cpu'] for r in ok), 2),
                      ref=round(sum(r['ref_cpu'] for r in ok), 2)),
             vertex_terms=sum(r['vertex_terms'] for r in ok), by_ref=sum(r['by_ref'] or 0 for r in ok),
             tampered=dict(Counter(tampered.values())),
             tampered_accepted=[n for n, x in tv.items() if x['verified']],
             tampered_rejected=sum(not x['verified'] for x in tv.values()),
             tamper_reasons=dict(Counter(x['reason'] for x in tv.values())))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
