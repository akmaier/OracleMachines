"""V44: forgery suite for V40's GF(2) and V41's counting certificates (as V1 for separator tables).

Genuine certificates: V40 on Tseitin (6 / 20 / 100 vertices), V41 on PHP(n+1,n)
(n = 4 / 8 / 12). Each forgery modifies the certificate (or pairs a genuine
certificate with a different source) and must be REJECTED by the checker:
GF(2) (V40.check):
  drop_equation      -- certificate misses one equation (sum not empty);
  flip_rhs           -- one equation's right-hand side flipped;
  missing_clause     -- source with one clause of a certified equation removed;
  even_charge_source -- the genuine certificate against the SATISFIABLE
                        even-charge Tseitin on the same graph;
  foreign_equation   -- an equation over variables absent from the source.
Counting (V41.check):
  hole_not_clique    -- source with one (-a v -b) of a hole removed;
  shared_variable    -- two pigeons sharing a variable;
  cover_gap          -- a pigeon variable missing from every hole;
  double_cover       -- a variable placed in two holes;
  equal_count        -- one pigeon dropped (|P| = |H|);
  non_source_pigeon  -- a pigeon clause not in the source;
  negative_pigeon    -- a pigeon with a negative literal.
Renaming: genuine certificates transported by a variable PERMUTATION must be
accepted; under a SIGNED renaming the GF(2) certificate is transported (rhs
flips with the parity of negated variables) and must be accepted, while the
counting format (all-positive pigeons) does not apply -- recorded as a
format limitation, together with whether V41's search still finds a
certificate on the signed source.

Run from the repository root: python3 -m experiments.claude_v44_certificate_forgeries
Written by Opus (Claude Opus 5.5) for todo.md task V44.
"""
import copy
import json
from pathlib import Path
import random

import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v41_cardinality as V41
from experiments.claude_v3_transfer_panel import php
from experiments.claude_v8_growing_families import tseitin

OUT = Path('experiments/results/claude-v44-certificate-forgeries')


def rename(raw, perm, signs):
    return [tuple((perm[abs(l)] if (l > 0) == (signs[abs(l)] > 0) else -perm[abs(l)]) for l in c) for c in raw]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(44)
    out = dict(gf2=[], counting=[])
    for v in (6, 20, 100):
        raw = [tuple(c) for c in tseitin(rng, v)]
        cnf = raw
        eqs = V40.detect(cnf)
        cert = V40.solve(eqs)
        assert cert and V40.check(cnf, eqs, cert)
        r = dict(vertices=v, genuine=True, forgeries={})
        f = r['forgeries']
        f['drop_equation'] = not V40.check(cnf, eqs, cert[1:])
        e2 = list(eqs)
        vs, b = e2[cert[0]]
        e2[cert[0]] = (vs, 1 - b)
        f['flip_rhs'] = not V40.check(cnf, e2, cert)
        vs0, b0 = eqs[cert[0]]
        cls = {frozenset(c) for c in cnf}
        victim = next(c for c in cnf if tuple(sorted(abs(l) for l in c)) == tuple(sorted(vs0)))
        f['missing_clause'] = not V40.check([c for c in cnf if c != victim], eqs, cert)
        # even charge: flip the parity of the first certified equation's clauses (its 4 clauses negated)
        flip = {frozenset(c) for c in cnf if tuple(sorted(abs(l) for l in c)) == tuple(sorted(vs0))}
        even = [tuple(-l if l == c[0] else l for l in c) if frozenset(c) in flip else c for c in cnf]
        f['even_charge_source'] = not V40.check(even, eqs, cert)
        top = max(abs(l) for c in cnf for l in c)
        e3 = list(eqs) + [((top + 1, top + 2), 1)]
        f['foreign_equation'] = not V40.check(cnf, e3, list(cert) + [len(e3) - 1])
        vars_ = sorted({abs(l) for c in cnf for l in c})
        perm = dict(zip(vars_, rng.sample(vars_, len(vars_))))
        plus = {x: 1 for x in vars_}
        signs = {x: rng.choice((1, -1)) for x in vars_}
        for tag, sg in (('permutation', plus), ('signed', signs)):
            src = rename(cnf, perm, sg)
            eqr = [(tuple(perm[x] for x in vs), b ^ (sum(sg[x] < 0 for x in vs) % 2)) for vs, b in eqs]
            r[f'renamed_{tag}_accepted'] = V40.check(src, eqr, cert)
            r[f'renamed_{tag}_found_by_search'] = V40.solve(V40.detect(src)) is not None
        out['gf2'].append(r)
        print(json.dumps(r), flush=True)
    for n in (4, 8, 12):
        cnf = [tuple(c) for c in php(n + 1, n)]
        cert = V41.find(cnf)
        assert cert and V41.check(cnf, cert)
        r = dict(n=n, genuine=True, forgeries={})
        f = r['forgeries']
        h = cert['holes'][0]
        f['hole_not_clique'] = not V41.check([c for c in cnf if frozenset(c) != frozenset((-h[0], -h[1]))], cert)
        c2 = copy.deepcopy(cert)
        c2['pigeons'][1] = c2['pigeons'][1] + [c2['pigeons'][0][0]]
        f['shared_variable'] = not V41.check(cnf, c2)
        c3 = copy.deepcopy(cert)
        c3['holes'][0] = c3['holes'][0][1:]
        f['cover_gap'] = not V41.check(cnf, c3)
        c4 = copy.deepcopy(cert)
        c4['holes'][1] = c4['holes'][1] + [c4['holes'][0][0]]
        f['double_cover'] = not V41.check(cnf, c4)
        c5 = copy.deepcopy(cert)
        drop = set(c5['pigeons'].pop())
        c5['holes'] = [[v for v in hh if v not in drop] for hh in c5['holes']]
        c5['holes'] = [hh for hh in c5['holes'] if hh]
        f['equal_count'] = not V41.check(cnf, c5)
        c6 = copy.deepcopy(cert)
        c6['pigeons'][0] = c6['pigeons'][0][:-1]
        f['non_source_pigeon'] = not V41.check(cnf, c6)
        c7 = copy.deepcopy(cert)
        c7['pigeons'][0] = [-c7['pigeons'][0][0]] + c7['pigeons'][0][1:]
        f['negative_pigeon'] = not V41.check(cnf, c7)
        vars_ = sorted({abs(l) for c in cnf for l in c})
        perm = dict(zip(vars_, rng.sample(vars_, len(vars_))))
        src = rename(cnf, perm, {x: 1 for x in vars_})
        cr = dict(pigeons=[[perm[v] for v in p] for p in cert['pigeons']],
                  holes=[[perm[v] for v in hh] for hh in cert['holes']])
        r['renamed_permutation_accepted'] = V41.check(src, cr)
        r['renamed_permutation_found_by_search'] = V41.find(src) is not None
        signs = {x: rng.choice((1, -1)) for x in vars_}
        src2 = rename(cnf, perm, signs)
        r['signed_renaming_format_applies'] = False
        r['signed_renaming_found_by_search'] = V41.find(src2) is not None
        out['counting'].append(r)
        print(json.dumps(r), flush=True)
    s = dict(
        gf2_forgeries=sum(len(r['forgeries']) for r in out['gf2']),
        gf2_rejected=sum(sum(r['forgeries'].values()) for r in out['gf2']),
        counting_forgeries=sum(len(r['forgeries']) for r in out['counting']),
        counting_rejected=sum(sum(r['forgeries'].values()) for r in out['counting']),
        gf2_renamed_accepted=all(r['renamed_permutation_accepted'] and r['renamed_signed_accepted'] for r in out['gf2']),
        counting_permuted_accepted=all(r['renamed_permutation_accepted'] for r in out['counting']),
        counting_signed_found=sum(r['signed_renaming_found_by_search'] for r in out['counting']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, **out), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
