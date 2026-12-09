"""V73: negative control -- signed renaming against V68's capacity certificates.

V68's direct proofs compute supports from the clauses in which an auxiliary is
the only POSITIVE literal, and its pigeons are the all-positive clauses. Both
are polarity assumptions. Renamings of V62's frozen panel (satisfiability is
preserved, so truth is unchanged):
  aux     flip the sign of every auxiliary variable (variables in no
          all-positive clause of length >= 2);
  pigeon  flip the sign of every pigeon variable.
Route: V68 (direct proofs, CDCL fallback, V68.check). Comparator: V68 on the
unrenamed panel (its run.json). 10 CPU s each via trial().

Run from the repository root: python3 -m experiments.claude_v73_signed_renaming
Written by Opus (Claude Opus 5.5) for todo.md task V73.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v68_direct_proofs as V68
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v73-signed-renaming')


def rename(raw, which):
    pvars = {abs(l) for c in raw if len(c) >= 2 and all(l > 0 for l in c) for l in c}
    flip = (lambda v: v not in pvars) if which == 'aux' else (lambda v: v in pvars)
    return [tuple(-l if flip(abs(l)) else l for l in c) for c in raw]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(V62.MANIFEST.read_text())['inputs']
    base = {(r['family'], r['k'], r['size']): r for r in json.loads((V68.OUT / 'run.json').read_text())['rows']}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, k, n, raw, truth), m in zip(V62.instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            if truth:
                continue                                  # UNSAT instances only: the question is coverage
            b = base[(f, k, n)]
            row = dict(family=f, k=k, size=n, v68=b['v68'], v68_direct=b['direct'], v68_fallback=b['fallback'])
            for which in ('aux', 'pigeon'):
                t = trial(rename(raw, which), truth, V68.route, cutoff=True)
                row[which] = t['answer'] is not None
                row[f'{which}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{which}_direct'] = t['work'].get('v68_direct', 0)
                row[f'{which}_fallback'] = t['work'].get('v68_fallback', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(n=len(rows), v68=sum(r['v68'] for r in rows), aux=sum(r['aux'] for r in rows),
             pigeon=sum(r['pigeon'] for r in rows),
             direct=dict(v68=sum(r['v68_direct'] for r in rows), aux=sum(r['aux_direct'] for r in rows),
                         pigeon=sum(r['pigeon_direct'] for r in rows)),
             fallback=dict(v68=sum(r['v68_fallback'] for r in rows), aux=sum(r['aux_fallback'] for r in rows),
                           pigeon=sum(r['pigeon_fallback'] for r in rows)),
             by_encoding={e: dict(v68=sum(r['v68'] for r in rows if e in r['family']),
                                  aux=sum(r['aux'] for r in rows if e in r['family']),
                                  pigeon=sum(r['pigeon'] for r in rows if e in r['family']),
                                  n=sum(e in r['family'] for r in rows))
                          for e in ('subset', 'sinz', 'totalizer')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
