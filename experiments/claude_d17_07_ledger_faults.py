"""D17-07: what happens to published counts if a ledger row is missing, duplicated or has a checker error?
A validating reporter for the two frozen ledgers (AG1: experiments/results/ag1-complement-ledger/ledger.jsonl against
the noon audit's 41 ids; AC17: experiments/results/ac17-lineages/eval.jsonl against its manifest's 24 names) and the
faults injected into temporary copies (the committed files are only read; their sha256 is recorded before and after):
  missing      the first row removed
  duplicate    the first row appended again
  checker_err  in the first row with a certified arm, that arm's replay replaced by 'error: verifier crashed'
Reporter rules: the row keys must equal the manifest's key set exactly (missing -> REJECT naming the key; duplicate ->
REJECT naming the key); a certified arm whose replay is not '...:ok' counts as UNKNOWN, never as decided or undecided,
and the per-arm count is published as an interval [decided, decided + unknown].
For comparison the naive counts (AG1's summary and AC17's eval.json style: certified-and-replayed rows, no key check)
are computed on every copy.
Run from the repository root: python3 -m experiments.claude_d17_07_ledger_faults WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-07.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/d17-07-ledger-faults')
LEDGERS = {
    'AG1': dict(path='experiments/results/ag1-complement-ledger/ledger.jsonl', key='id', arms=lambda r: r['portfolio'],
                expected=lambda: [u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']],
                filter_expected=True),
    'AC17': dict(path='experiments/results/ac17-lineages/eval.jsonl', key='name', arms=lambda r: {a: r[a] for a in ('v7k23', 'v7j', 'v7k23t')},
                 expected=lambda: [m['name'] for m in json.load(open('experiments/results/ac17-lineages/manifest.json'))], filter_expected=False),
}


def decided(v):
    return v['result'] == 'certified' and str(v.get('replay', '')).endswith('ok')


def unknown(v):
    return v['result'] == 'certified' and not str(v.get('replay', '')).endswith('ok')


def report(rows, spec, expected):
    keys = [r[spec['key']] for r in rows]
    exp = set(expected)
    if spec['filter_expected']:
        keys_in = [k for k in keys if k in exp]
        rows = [r for r in rows if r[spec['key']] in exp]
    else:
        keys_in = keys
    dup = sorted({k for k in keys_in if keys_in.count(k) > 1})
    miss = sorted(exp - set(keys_in))
    extra = sorted(set(keys_in) - exp)
    if dup or miss or extra:
        return dict(status='REJECT', duplicate=dup, missing=miss, extra=extra)
    arms = spec['arms'](rows[0]).keys()
    out = {}
    for a in arms:
        d = sum(decided(spec['arms'](r)[a]) for r in rows)
        u = [r[spec['key']] for r in rows if unknown(spec['arms'](r)[a])]
        out[a] = dict(decided=d, unknown=len(u), unknown_keys=u, interval=[d, d + len(u)])
    return dict(status='OK' if not any(v['unknown'] for v in out.values()) else 'OK_WITH_UNKNOWN', per_arm=out, rows=len(rows))


def naive(rows, spec, expected):
    exp = set(expected)
    rows = [r for r in rows if r[spec['key']] in exp] if spec['filter_expected'] else rows
    arms = spec['arms'](rows[0]).keys()
    return dict(rows=len(rows), per_arm={a: sum(decided(spec['arms'](r)[a]) for r in rows) for a in arms})


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    res = {}
    for name, spec in LEDGERS.items():
        p = Path(spec['path'])
        h0 = hashlib.sha256(p.read_bytes()).hexdigest()
        rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        expected = spec['expected']()
        first = next(r for r in rows if r[spec['key']] in set(expected))
        variants = {'original': rows}
        variants['missing'] = [r for r in rows if r is not first]
        variants['duplicate'] = rows + [copy.deepcopy(first)]
        ce = copy.deepcopy(rows)
        tgt = next(r for r in ce if r[spec['key']] in set(expected) and any(decided(v) for v in spec['arms'](r).values()))
        arm = next(a for a, v in spec['arms'](tgt).items() if decided(v))
        spec['arms'](tgt)[arm]['replay'] = 'error: verifier crashed'
        variants['checker_err'] = ce
        res[name] = dict(sha256_before=h0, faulted_key=first[spec['key']], checker_err=dict(key=tgt[spec['key']], arm=arm))
        for v, rs in variants.items():
            q = work / f'{name}_{v}.jsonl'
            q.write_text(''.join(json.dumps(r) + '\n' for r in rs))
            rr = [json.loads(l) for l in q.read_text().splitlines()]
            res[name][v] = dict(copy_sha256=hashlib.sha256(q.read_bytes()).hexdigest(), reporter=report(rr, spec, expected), naive=naive(rr, spec, expected))
        res[name]['sha256_after'] = hashlib.sha256(p.read_bytes()).hexdigest()
        assert res[name]['sha256_after'] == h0
    for name in res:
        for v in ('original', 'missing', 'duplicate', 'checker_err'):
            r = res[name][v]['reporter']
            r.pop('per_arm', None) if r['status'] == 'REJECT' else [x.pop('unknown_keys') for x in r['per_arm'].values() if not x['unknown']]
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
