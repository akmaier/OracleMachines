"""AG6: AC14's 452 presentations -- where do the four duplicates come from, and is any damaged or shuffled source
identical or merely equivalent to another?

Every presentation is regenerated exactly as AC14 did (AC4's ledger rows; M.mixed with rotate / drop; AB3.signed_perm
with AC4's seed) and its bytes hashed (the noon audit's chains.jsonl hashes must match). Reported:
  presentations                  452 rows
  unique bytes                   distinct sha256 of the DIMACS bytes, and every duplicate group traced to its generation
                                 inputs (s, t, pattern, tag, presentation, control, AC4's random pattern draw)
  clause-set classes             distinct sets of clauses (literals sorted within, clauses sorted): catches sources that
                                 differ only in order
  generation classes             distinct (s, t, pattern, tag, control): the logical instance
  symmetry classes               canonical / signed pairs of one generation class: equivalent by construction; witness =
                                 the signed permutation recovered from AB3.signed_perm's seed and checked to map the
                                 canonical clause set onto the signed one
  damage                         rotated / missing controls compared with their undamaged instance (same s, t, pattern,
                                 tag, presentation): identical bytes, identical clause set, or different
uniqueness_check(items) is the check to put in front of the next untouched protocol: it raises on any repeated byte hash
or clause set, naming both generation inputs.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag6_presentation_audit
Written by Opus (Claude Opus 5.5) for todo.md task AG6.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random

OUT = Path('experiments/results/ag6-presentation-audit')


def enc(cnf):
    return (f'p cnf {max(abs(l) for c in cnf for l in c)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def clause_set(cnf):
    return hashlib.sha256(repr(sorted(tuple(sorted(c)) for c in cnf)).encode()).hexdigest()


def generate(r):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    s, t, pat, tag, pres, ctl = r['s'], r['t'], r['pattern'], r['tag'], r['pres'], r['control']
    St, Ru, Rs = E.end_sets(s, t)
    R = Ru if tag == 'unsat' else Rs
    kw = {}
    if ctl == 'rotated':
        kw['rotate_at'] = t // 2
    elif ctl == 'missing':
        kw['drop'] = (t // 2 + 1, f'ac4:drop:{s}:{t}:{tag}')
    cnf, _, _ = M.mixed(s, t, pat, R, **kw)
    seed = f'ac4:perm:{s}:{t}:{pat}:{tag}:{ctl}'
    src = cnf if pres == 'canonical' else AB3.signed_perm(cnf, seed)
    return cnf, src, seed


def perm_witness(cnf, signed, seed):
    """The signed permutation AB3.signed_perm draws from seed (shuffle of 1..n, then one sign per variable), checked to
    map cnf's clause set onto signed's."""
    rng = random.Random(seed)
    n = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, n + 1)}
    f = lambda l: sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1)
    ok = clause_set([tuple(f(l) for l in c) for c in cnf]) == clause_set(signed)
    return ok, hashlib.sha256(json.dumps([[v, sg[v] * perm[v - 1]] for v in range(1, n + 1)]).encode()).hexdigest()


def uniqueness_check(items):
    """items: iterable of (generation_inputs, cnf). Raises ValueError on a repeated byte hash or clause set."""
    seen_b, seen_c = {}, {}
    for gen, cnf in items:
        b, c = hashlib.sha256(enc(cnf)).hexdigest(), clause_set(cnf)
        if b in seen_b:
            raise ValueError(f'identical bytes: {seen_b[b]} and {gen}')
        if c in seen_c:
            raise ValueError(f'identical clause set: {seen_c[c]} and {gen}')
        seen_b[b], seen_c[c] = gen, gen


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ac4-mixed-chain/run.jsonl')]
    noon = [json.loads(l) for l in open('experiments/results/cnf-opus-dec16-noon/chains.jsonl')]
    recs = []
    canon_of = {}
    for k, r in enumerate(rows):
        cnf, src, seed = generate(r)
        b = hashlib.sha256(enc(src)).hexdigest()
        assert b == noon[k]['sha256'], k
        gen = (r['s'], r['t'], r['pattern'], r['tag'], r['control'])
        rec = dict(k=k, gen=list(gen), pres=r['pres'], set=r['set'], sha256=b, clause_set=clause_set(src), seed=seed)
        if r['pres'] == 'signed':
            ok, wid = perm_witness(cnf, src, seed)
            rec.update(witness_ok=ok, witness_sha256=wid)
        recs.append(rec)
    by_b, by_c, by_g = defaultdict(list), defaultdict(list), defaultdict(list)
    for x in recs:
        by_b[x['sha256']].append(x['k'])
        by_c[x['clause_set']].append(x['k'])
        by_g[tuple(x['gen'])].append(x['k'])
    dup = [dict(sha256=h[:16], ks=ks, gens=[recs[k]['gen'] + [recs[k]['pres']] for k in ks]) for h, ks in by_b.items() if len(ks) > 1]
    pats = {}
    for s, t in sorted({(r['s'], r['t']) for r in rows}):
        fixed = ['TA' * (t // 2), 'AT' * (t // 2), 'T' * (t // 2) + 'A' * (t // 2), 'T' * t, 'A' * t]
        drawn = []
        for i in range(2):                               # one generator per draw, as AC4's evaluation does
            rng = random.Random(f'ac4:pat:{s}:{t}:{i}')
            drawn.append(''.join(rng.choice('TA') for _ in range(t)))
        pats[f'{s}/{t}'] = dict(drawn=drawn, collides_with_fixed=[p for p in drawn if p in fixed], drawn_equal=drawn[0] == drawn[1])
    damage = []
    for x in recs:
        g = x['gen']
        if g[4] is None:
            continue
        base = [y for y in recs if y['gen'][:4] == g[:4] and y['gen'][4] is None and y['pres'] == x['pres']]
        damage.append(dict(k=x['k'], control=g[4], pres=x['pres'], same_bytes_as_positive=any(y['sha256'] == x['sha256'] for y in base),
                           same_clause_set_as_positive=any(y['clause_set'] == x['clause_set'] for y in base), positives=len(base)))
    sym = defaultdict(set)
    for x in recs:
        sym[(tuple(x['gen']))].add(x['clause_set'])
    s = dict(presentations=len(recs), unique_bytes=len(by_b), unique_clause_sets=len(by_c), generation_classes=len(by_g),
             symmetry_classes=len(sym), duplicates=dup, random_patterns=pats,
             only_order_differs=[ks for c, ks in by_c.items() if len({recs[k]['sha256'] for k in ks}) > 1],
             signed_witnesses=dict(n=sum('witness_ok' in x for x in recs), ok=sum(x.get('witness_ok', False) for x in recs)),
             signed_equal_to_canonical_bytes=sum(1 for g, ks in by_g.items() if len({recs[k]['sha256'] for k in ks if recs[k]['pres'] == 'signed'}
                                                                                  & {recs[k]['sha256'] for k in ks if recs[k]['pres'] == 'canonical'})),
             damage=dict(n=len(damage), identical_bytes=sum(d['same_bytes_as_positive'] for d in damage),
                         identical_clause_set=sum(d['same_clause_set_as_positive'] for d in damage), without_positive=sum(d['positives'] == 0 for d in damage)))
    try:
        uniqueness_check(((tuple(x['gen']) + (x['pres'],)), generate(rows[x['k']])[1]) for x in recs)
        s['uniqueness_check_on_ac14'] = 'passed'
    except ValueError as e:
        s['uniqueness_check_on_ac14'] = f'raised: {e}'
    (OUT / 'presentations.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in recs))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'random_patterns'}, indent=1))
    print(json.dumps(s['random_patterns']))


if __name__ == '__main__':
    main()
