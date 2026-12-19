"""D17-04: which timed-out W6 bytes were included in later capacity panels under other names? Joins the 41 AG1
hashes (ag1-complement-ledger/ledger.jsonl; each first checked against the regenerated W6 bytes, W6.prepare into
SCRATCH/w6) against the inputs of AF12 (its run.jsonl rows: set 'w6' by W6 id -> regenerated W6 bytes; set 'x253' by
its recorded paths if present), AR6 (AR6's 134 sources, SCRATCH/ar6/src) and AS10 (d17-pa-inventory's frozen
as10 manifest). Categories: exact match (same full sha256), unmatched, ambiguous (one hash under several names in a
panel); one checkable example of each nonempty category is kept.
Run from the repository root: python3 -m experiments.claude_d17_04_ag1_joins SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task D17-04.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/d17-04-ag1-joins')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(scratch):
    scratch = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    ag1 = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    audit = {u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']}
    ag1 = [r for r in ag1 if r['id'] in audit]
    check = {r['id']: sha(scratch / 'w6' / 'src' / f"{r['id']}.cnf") == r['sha256'] for r in ag1}
    panels = {}
    names = defaultdict(set)
    for l in open('experiments/results/af12-v7k25/run.jsonl'):
        r = json.loads(l)
        if r['set'] == 'w6':
            names[sha(scratch / 'w6' / 'src' / f"{r['id']}.cnf")].add(f"w6:{r['id']}")
        elif Path(r['path']).exists():
            names[sha(r['path'])].add(f"x253:{r['id']}")
    panels['AF12'] = names
    names = defaultdict(set)
    for p in (scratch / 'ar6' / 'src').glob('*.cnf'):
        names[sha(p)].add(p.stem)
    panels['AR6'] = names
    names = defaultdict(set)
    for m in json.loads(Path('experiments/results/d17-pa-inventory/as10-up-front-100k.manifest.json').read_text()):
        names[m['sha256']].add(m['name'])
    panels['AS10'] = names
    res = dict(ag1_rows=len(ag1), ag1_bytes_verified=sum(check.values()), panels={})
    for pn, names in panels.items():
        match = {r['id']: sorted(names[r['sha256']]) for r in ag1 if r['sha256'] in names}
        res['panels'][pn] = dict(inputs=sum(len(v) for v in names.values()), distinct_hashes=len(names),
                                 exact_matches=len(match), unmatched=41 - len(match),
                                 ambiguous=sorted(k for k, v in match.items() if len(v) > 1),
                                 matches={k: v for k, v in match.items()},
                                 other_names=sorted(k for k, v in match.items() if any(n != f'w6:{k}' for n in v)),
                                 example_match=next(iter(match.items()), None),
                                 example_unmatched=next((r['id'] for r in ag1 if r['sha256'] not in names), None))
    res['ag1_unverified'] = sorted(k for k, v in check.items() if not v)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: (v if k != 'panels' else {p: {x: y for x, y in d.items() if x != 'matches'} for p, d in v.items()}) for k, v in res.items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
