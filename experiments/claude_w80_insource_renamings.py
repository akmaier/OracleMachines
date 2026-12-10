"""W80: in-source renamings that are not positional isomorphisms (v2 checker).

Soundness note. If a ref hole's expanded clauses are all in the source and
the referenced hole's literals map onto THIS hole's literals, then any
assignment putting c + 1 true literals in this hole contradicts the
image of the referenced refutation (a substitution instance of an
unsatisfiable clause set is unsatisfiable), so the hole claim holds even
if the map is not injective or not an isomorphism. The remaining risk is
a map whose literal images are NOT this hole's literals; v1's canonical
comparison numbers hole literals by this hole's "lits", so it rejects
those. v1 is also conservative: it rejects some sound maps.
Mutants (v2 format, all images in the source), on weak PHP(n + 1, n)
with the pairwise (subset, k = 1) encoding, whose holes have
automorphisms, and with the binary encoding:
  M1 swap   hole 1 = image of hole 0 with literal images 0 and 1 swapped,
            hole 1's lits unchanged (an automorphism: sound, expected
            conservative reject)
  M2 swap+  as M1 with hole 1's "lits" reordered the same way (expected accept)
  M3 other  hole 1 claims its own lits but the map sends hole 0 onto hole 2's
            clauses (all in the source; expected reject)
  M4 merge  pairwise: map two of hole 0's literals to one of hole 1's (the
            images (-a v -a) are not source clauses; expected reject)
  M5 binary M1 for the binary encoding (images leave the source; reject)
plus the two unmodified controls.

Run from the repository root: python3 -m experiments.claude_w80_insource_renamings
Written by Opus (Claude Opus 5.5) for todo.md task W80.
"""
import json
from pathlib import Path
import sys

import experiments.claude_w66_up_amo_php as W66
import experiments.claude_w69_up_k_exclusive as W69
import experiments.claude_w75_renamed_refs as W75

sys.path.insert(0, 'verifier')
import verify_certificate_v2 as VC2   # noqa: E402

OUT = Path('experiments/results/w80-insource-renamings')


def base(enc, n):
    if enc == 'subset':
        raw, cert, _ = W69.certificate(1, n, 'subset')
    else:
        raw, cert, _ = W66.certificate(n, enc)
    return raw, W75.to_v2(cert, force_rename_to=True)


def srcvars(cert, i=0):
    return sorted({abs(l) for c in cert['holes'][i]['local'] for l in c})


def mutants():
    out = {}
    for enc in ('subset', 'binary'):
        raw, c = base(enc, 8)
        out[f'{enc}_control'] = (raw, c, 'accept')
    raw, c = base('subset', 8)
    sv = srcvars(c)
    h0, h1 = c['holes'][0], c['holes'][1]
    pos = {v: sv.index(v) for v in sv}
    a, b = abs(h0['lits'][0]), abs(h0['lits'][1])
    m = json.loads(json.dumps(c))
    rt = m['holes'][1]['rename_to']
    rt[pos[a]], rt[pos[b]] = rt[pos[b]], rt[pos[a]]
    out['M1_swap'] = (raw, m, 'reject (conservative)')
    m2 = json.loads(json.dumps(m))
    L = m2['holes'][1]['lits']
    L[0], L[1] = L[1], L[0]
    out['M2_swap_reordered'] = (raw, m2, 'accept')
    m3 = json.loads(json.dumps(c))
    m3['holes'][1]['rename_to'] = list(c['holes'][2]['rename_to'])
    out['M3_other_hole'] = (raw, m3, 'reject')
    m4 = json.loads(json.dumps(c))
    rt = m4['holes'][1]['rename_to']
    rt[pos[b]] = rt[pos[a]]
    out['M4_merge'] = (raw, m4, 'reject')
    raw, c = base('binary', 8)
    sv = srcvars(c)
    pos = {v: sv.index(v) for v in sv}
    a, b = abs(c['holes'][0]['lits'][0]), abs(c['holes'][0]['lits'][1])
    m5 = json.loads(json.dumps(c))
    rt = m5['holes'][1]['rename_to']
    rt[pos[a]], rt[pos[b]] = rt[pos[b]], rt[pos[a]]
    out['M5_binary_swap'] = (raw, m5, 'reject')
    return out


def in_source(raw, cert, i):
    src = {frozenset(c) for c in raw}
    h = VC2.expand(cert['holes'])[i]
    return all(frozenset(c) in src for c in h['local'])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (raw, cert, expect) in mutants().items():
        p = W75.write_v2(OUT, name, raw, cert)
        ok, why = VC2.verify(p)
        rows.append(dict(mutant=name, expected=expect, verified=ok, reason=why, images_in_source=in_source(raw, cert, 1)))
        print(json.dumps(rows[-1]), flush=True)
        p.unlink()
        (OUT / f'{name}.cnf').unlink()
    s = dict(n=len(rows), as_expected=sum(r['verified'] == r['expected'].startswith('accept') for r in rows),
             false_accepts=[r['mutant'] for r in rows if r['verified'] and not r['expected'].startswith('accept')])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
