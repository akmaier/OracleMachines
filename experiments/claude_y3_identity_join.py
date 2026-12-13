"""Y3: close the identity gap in the records (December 12 review).

The panels' sources.json store one field `sha256` with two meanings: W6 and W24 store the declared normalized
hash (`measure_cnf_one_bit_bounds.source_hash` of `cnf_two_center_router.physical_normalize`, W6's grouping), the
other panels store the file-byte sha256. X104 used both under one name; X105's compact ledger stores panel and id
only. Here every source of the eleven panels used by X99-Y2 (W6, W24, W94, X26, W114, X83, X96, X102, X13; the
panel directories prepared under SCRATCH) is joined to its actual bytes:
  byte_sha256      sha256 of the source file as given to the workers
  norm_sha256      the declared normalization (source_hash of physical_normalize), computed for every source
  stored_is        which of the two the stored `sha256` equals ('bytes', 'normalized' or 'neither' = irrecoverable)
  stable id        '<panel>:<id>' plus base / presentation names where the panel records them
Joins and checks:
  - X105's ledger (panel, id) -> both digests and the certificate / model path the worker writes
    (<panel dir>/certs_x105/<id>__x105.{cert,model}.json; overwritten by later runs, so regenerable, not archived)
  - archived byte hashes: X102's ledger (80 rows) and X13's ledger (96) must equal byte_sha256; X1's W6 ledger
    stores ids only, so its 3,500 ids are checked to exist and to map one-to-one
  - deduplication: distinct byte and normalized hashes across all panels, and cross-panel duplicates
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y3_identity_join SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task Y3.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/y3-identity-join')
PANELS = {'w6': 'w6', 'w24': 'w24', 'w94': 'w94', 'x26': 'x26', 'w114': 'w114', 'x83': 'x83', 'x96': 'x96p', 'x102': 'x102p', 'x13': 'x13p'}


class Ctr(Counter):
    pass


def digest(path):
    from experiments.measure_cnf_one_bit_bounds import source_hash
    import experiments.cnf_two_center_router as R
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    return hashlib.sha256(raw).hexdigest(), source_hash(R.physical_normalize(cnf, Counter())), len(cnf)


def main(scratch):
    scratch = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for panel, d in PANELS.items():
        for s in json.loads((scratch / d / 'sources.json').read_text()):
            al = (s.get('aliases') or [{}])[0]
            items.append(dict(panel=panel, id=s['id'], stable_id=f"{panel}:{s['id']}", stored_sha256=s.get('sha256'),
                              base=s.get('base') or al.get('name') or s.get('name'), presentation=s.get('presentation') or (f"seed {s['seed']}" if s.get('seed') else None),
                              truth=s.get('truth'), path=str(scratch / d / 'src' / f"{s['id']}.cnf")))
    with ProcessPoolExecutor(3) as ex:
        dg = list(ex.map(digest, [it['path'] for it in items], chunksize=16))
    for it, (b, n, c) in zip(items, dg):
        it.update(byte_sha256=b, norm_sha256=n, clauses=c,
                  stored_is='bytes' if it['stored_sha256'] == b else 'normalized' if it['stored_sha256'] == n else 'neither')
        it['path'] = str(Path(it['path']).relative_to(scratch))
    by_key = {(it['panel'], it['id']): it for it in items}
    ledger = [json.loads(l) for l in open('experiments/results/x105-policy-v7/run.jsonl')]
    joined = []
    for r in ledger:
        it = by_key.get((r['panel'], r['id']))
        route = r['x105'].get('route') or ''
        kind = 'model' if route.startswith(('pair_first', 'hole_model')) or route in ('cdcl_sat', 'v67_sat') else 'cert'
        joined.append(dict(stable_id=f"{r['panel']}:{r['id']}", found=it is not None, byte_sha256=(it or {}).get('byte_sha256'),
                           norm_sha256=(it or {}).get('norm_sha256'), result=r['x105']['result'], route=route,
                           artifact=f"{PANELS[r['panel']]}/certs_x105/{r['id']}__x105.{kind}.json" if r['x105']['result'] == 'certified' else None))
    checks = {}
    x102 = {json.loads(l)['id']: json.loads(l)['sha256'] for l in open('experiments/results/x102-untouched-mixes-policy/run.jsonl')}
    checks['x102_ledger_vs_bytes'] = dict(n=len(x102), equal=sum(by_key[('x102', k)]['byte_sha256'] == v for k, v in x102.items()))
    x13 = {json.loads(l)['id']: json.loads(l)['sha256'] for l in open('experiments/results/x13-locked-holdout/run.jsonl')}
    checks['x13_ledger_vs_bytes'] = dict(n=len(x13), equal=sum(by_key[('x13', k)]['byte_sha256'] == v for k, v in x13.items()))
    x1 = [json.loads(l)['id'] for l in open('experiments/results/x1-one-clock/run.jsonl')]
    checks['x1_ids'] = dict(rows=len(x1), distinct=len(set(x1)), found_in_w6=sum(('w6', i) in by_key for i in set(x1)))
    byte_groups, norm_groups = defaultdict(set), defaultdict(set)
    for it in items:
        byte_groups[it['byte_sha256']].add(it['stable_id'])
        norm_groups[it['norm_sha256']].add(it['stable_id'])
    cross = [sorted(v) for v in norm_groups.values() if len({x.split(':')[0] for x in v}) > 1]
    s = dict(sources=len(items), by_panel=dict(Counter(it['panel'] for it in items)),
             stored_is={p: dict(Counter(it['stored_is'] for it in items if it['panel'] == p)) for p in PANELS},
             irrecoverable=[it['stable_id'] for it in items if it['stored_is'] == 'neither'],
             distinct_bytes=len(byte_groups), distinct_normalized=len(norm_groups),
             cross_panel_duplicate_groups=len(cross), cross_panel_examples=cross[:10],
             ledger_rows=len(joined), ledger_joined=sum(j['found'] for j in joined),
             ledger_certified_distinct_normalized=len({j['norm_sha256'] for j in joined if j['result'] == 'certified'}),
             ledger_certified_rows=sum(j['result'] == 'certified' for j in joined), checks=checks)
    with (OUT / 'sources.jsonl').open('w') as f:
        for it in items:
            f.write(json.dumps({k: v for k, v in it.items()}) + '\n')
    with (OUT / 'x105-joined.jsonl').open('w') as f:
        for j in joined:
            f.write(json.dumps(j) + '\n')
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
