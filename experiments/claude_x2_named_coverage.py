"""X2: coverage of a named input (recount of W34's W24 / W27 rows).

W34's frozen run decided presentations (original, renamings, shuffles) as
separate rows. Recounted here for both arms (w34, v85), paired on the same
bytes (the rows already are: both arms ran on each row's CNF):
  hash      by normalized hash (the manifest's sha256 of
            R.physical_normalize): a hash is covered if decided on its first
            row in manifest order ('hash_first'); also 'hash_all' / 'hash_any'
            over all rows sharing it
  first     by named input (presentation suffix stripped), its first
            frozen presentation (manifest order) only
  every     by named input, decided on every tested presentation
  first_distinct  as first, named inputs merged when their first
            presentations have the same normalized hash
  any       by named input, decided on some presentation (after-the-fact
            alias choice; reported to show what it would inflate)
Per denominator and verdict: counts, intersection, w34-only (gains),
v85-only (losses). Witnesses: named inputs whose verdict (covered or not)
differs between 'first' and 'any', and normalized hashes whose rows
disagree.

Run from the repository root: python3 -m experiments.claude_x2_named_coverage
Written by Opus (Claude Opus 5.5) for todo.md task X2.
"""
from collections import defaultdict
import json
from pathlib import Path
import re

OUT = Path('experiments/results/x2-named-coverage')
ARMS = ('w34', 'v85')


def base(panel, name):
    if panel == 'w14':
        return name.rsplit(':', 1)[0], name.rsplit(':', 1)[1]
    if panel in ('w22', 'w23'):
        return name.replace('_renamed_', '_'), 'renamed' if '_renamed_' in name else 'original'
    if panel == 'w21':
        return name, 'original'
    m = re.match(r'(.*?)_(original|renamed_shuffled|renamed|shuffle\d+)$', name)
    return m.group(1), m.group(2)


def tally(units, pred):
    """units: {key: (truth, rows)} -> per truth: counts per arm, both, gains, losses."""
    out = {}
    for truth in ('True', 'False', 'all'):
        ks = [k for k, (t, _) in units.items() if truth == 'all' or str(t) == truth]
        cov = {a: {k for k in ks if pred(units[k][1], a)} for a in ARMS}
        out[truth] = dict(n=len(ks), w34=len(cov['w34']), v85=len(cov['v85']), both=len(cov['w34'] & cov['v85']),
                          w34_only=len(cov['w34'] - cov['v85']), v85_only=len(cov['v85'] - cov['w34']))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/w34-freeze/run.jsonl')]
    rows = [r for r in rows if r['source'] in ('w24', 'w27')]
    named, hashed = defaultdict(list), defaultdict(list)
    for r in rows:
        b, pres = base(r['panel'], r['name'])
        r['base'], r['presentation'] = f"{r['source']}:{r['panel']}:{b}", pres
        named[r['base']].append(r)
        hashed[r['sha256']].append(r)
    nu = {k: (rs[0]['truth'], rs) for k, rs in named.items()}
    hu = {k: (rs[0]['truth'], rs) for k, rs in hashed.items()}
    first = lambda rs, a: rs[0][a]
    every = lambda rs, a: all(r[a] for r in rs)
    anyp = lambda rs, a: any(r[a] for r in rs)
    s = dict(rows=len(rows), named_inputs=len(nu), normalized_hashes=len(hu),
             presentations_per_named=dict(sorted({len(rs): sum(len(x) == len(rs) for x in named.values())
                                                  for rs in named.values()}.items())),
             rows_tally=tally({i: (r['truth'], [r]) for i, r in enumerate(rows)}, first),
             hash_first=tally(hu, first), hash_all=tally(hu, every), hash_any=tally(hu, anyp),
             named_first=tally(nu, first), named_every=tally(nu, every), named_any=tally(nu, anyp))
    dedup = {}                                       # named inputs whose first presentation is the same normalized
    for k, (t, rs) in nu.items():                    # CNF as an earlier one's (W24 and W27 share instances)
        dedup.setdefault(rs[0]['sha256'], (t, rs))
    s['named_first_distinct'] = tally(dedup, first)
    s['named_cross_panel_duplicates'] = len(nu) - len(dedup)
    wit = []
    for k, (t, rs) in nu.items():
        for a in ARMS:
            if first(rs, a) != anyp(rs, a) or anyp(rs, a) != every(rs, a):
                wit.append(dict(named=k, arm=a, truth=t, first=first(rs, a), every=every(rs, a), any=anyp(rs, a),
                                rows=[(r['presentation'], r[a], r[f'{a}_cpu']) for r in rs]))
    hwit = [dict(sha256=k, truth=t, rows=[(r['name'], r['w34'], r['v85']) for r in rs])
            for k, (t, rs) in hu.items() if len(rs) > 1 and len({(r['w34'], r['v85']) for r in rs}) > 1]
    flips = [w for w in wit if w['first'] != w['any']]
    pair_flip = []
    for k, (t, rs) in nu.items():
        d_first = (first(rs, 'w34'), first(rs, 'v85'))
        d_any = (anyp(rs, 'w34'), anyp(rs, 'v85'))
        if (d_first[0] and not d_first[1]) != (d_any[0] and not d_any[1]) or (d_first[1] and not d_first[0]) != (d_any[1] and not d_any[0]):
            pair_flip.append(dict(named=k, truth=t, first=d_first, any=d_any,
                                  rows=[(r['presentation'], r['w34'], r['v85']) for r in rs]))
    s['witnesses'] = dict(named_first_vs_any=len(flips), named_any_vs_every=sum(w['any'] != w['every'] for w in wit),
                          hash_rows_disagree=len(hwit), paired_conclusion_changes=len(pair_flip))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, witnesses=wit, hash_witnesses=hwit,
                                                  paired_conclusion_changes=pair_flip), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
