"""D21-09: original identity of the W6 IDs in X238, X251 and L20-24 / L20-25, reconciled against the immutable manifest.
Manifest: experiments/results/y3-identity-join/sources.jsonl, panel 'w6' (3,500 rows; added in 618491c39 on December 13 and
never changed since): id -> byte_sha256, truth.
Hash provenance per record:
  witnessed  X238 (claude_x238_w6) and X251 (which runs claude_x238_w6's loop): bytes_sha256 = sha256 of the source file
             read by the run itself, right after the calls, written into the same row;
  inferred   L20-24 / L20-25 (claude_l20_24_v7k54_w6, exec'd by L20-25): no hash recorded; the source is SCRATCH/w6/src/
             <id>.cnf, so identity rests on the ID alone. As a later (not execution-time) check, the current scratch
             bytes are hashed and compared with the manifest, reported separately.
Reconciliation (reconcile()): every record has unique IDs equal to the manifest's set; truth equals the manifest's;
a witnessed hash equals the manifest's. Controls feed mutated copies to reconcile(): a duplicated ID, a conflicting
hash, a conflicting truth, a missing ID and an extra ID; each must be reported.
Reference-only IDs: ref = X238 v7k18a decided (certified, answer = truth); L20-24 / L20-25 decided = certified,
answer = truth, replay ok (the December 21 recount's receipt()); ref - L20-24 and ref - L20-25, their intersection, by truth.
Run from the repository root: python3 -m experiments.claude_d21_09_identity [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task D21-09.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'd21-09-identity'


def load(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def reconcile(rows, man, hash_key=None):
    issues = []
    ids = Counter(r['id'] for r in rows)
    issues += [('duplicate id', i) for i, n in ids.items() if n > 1]
    issues += [('missing id', i) for i in sorted(man.keys() - ids.keys())]
    issues += [('unknown id', i) for i in sorted(ids.keys() - man.keys())]
    for r in rows:
        m = man.get(r['id'])
        if m is None:
            continue
        if r.get('truth') is not m['truth']:
            issues.append(('truth conflict', r['id']))
        if hash_key and r.get(hash_key) != m['byte_sha256']:
            issues.append(('hash conflict', r['id']))
    return issues


def main(scratch=None):
    man = {r['id']: r for r in load('y3-identity-join/sources.jsonl') if r['panel'] == 'w6'}
    assert len(man) == 3500 and len({r['byte_sha256'] for r in man.values()}) == 3500
    recs = dict(X238=(load('x238-v7k18a/w6/run.jsonl'), 'bytes_sha256'), X251=(load('x251-php-table/w6/run.jsonl'), 'bytes_sha256'),
                L20_24=(load('l20-24-v7k54-w6/run.jsonl'), None), L20_25=(load('l20-25-v7k55-w6/run.jsonl'), None))
    out = dict(manifest=dict(path='experiments/results/y3-identity-join/sources.jsonl', panel='w6', ids=len(man)), records={})
    for k, (rows, hk) in recs.items():
        iss = reconcile(rows, man, hk)
        out['records'][k] = dict(rows=len(rows), hash_provenance='witnessed at execution' if hk else 'inferred via ID (no hash recorded)',
                                 hashes_match=sum(r.get(hk) == man[r['id']]['byte_sha256'] for r in rows) if hk else None,
                                 issues=iss[:20], issue_count=len(iss))
    if scratch:
        src = Path(scratch) / 'w6' / 'src'
        cur = {i: sha256((src / f'{i}.cnf').read_bytes()).hexdigest() if (src / f'{i}.cnf').exists() else None for i in man}
        sj = {s['id']: s.get('truth') for s in json.loads((Path(scratch) / 'w6' / 'sources.json').read_text())}
        out['scratch_now'] = dict(note='hashed now, after the runs; not an execution-time witness',
                                  present=sum(v is not None for v in cur.values()),
                                  match_manifest=sum(cur[i] == man[i]['byte_sha256'] for i in man),
                                  sources_json_ids_equal=set(sj) == set(man), sources_json_truth_equal=all(sj.get(i) is man[i]['truth'] for i in man))

    # controls
    base = recs['X238'][0]
    ctl = {}
    cases = {
        'duplicated id': base + [dict(base[5])],
        'conflicting hash': [dict(r, bytes_sha256='0' * 64) if r['id'] == base[7]['id'] else r for r in base],
        'conflicting truth': [dict(r, truth=not r['truth']) if r['id'] == base[9]['id'] else r for r in base],
        'missing id': base[:-1],
        'extra id': base + [dict(base[0], id='99999')],
    }
    for label, rows in cases.items():
        iss = reconcile(rows, man, 'bytes_sha256')
        ctl[label] = dict(detected=bool(iss), issues=iss)

    # reference-only
    truth = {i: m['truth'] for i, m in man.items()}
    hit = lambda r: r['result'] == 'certified' and r.get('answer') is truth[r['id']]
    rec = lambda r: hit(r) and r.get('replay') == ('model:ok' if truth[r['id']] else 'cert:ok')
    ref = {r['id'] for r in recs['X238'][0] if hit(r['v7k18a'] | {'id': r['id']})}
    l24 = {r['id'] for r in recs['L20_24'][0] if rec(r)}
    l25 = {r['id'] for r in recs['L20_25'][0] if rec(r)}
    split = lambda s: dict(n=len(s), SAT=sum(truth[i] for i in s), UNSAT=sum(not truth[i] for i in s), ids=sorted(s))
    out['reference_only'] = dict(reference_decided=len(ref), l20_24_decided=len(l24), l20_25_decided=len(l25),
                                 ref_minus_l20_24=split(ref - l24), ref_minus_l20_25=split(ref - l25),
                                 intersection=split((ref - l24) & (ref - l25)), union=split((ref - l24) | (ref - l25)))
    out['controls'] = ctl
    out['controls_all_detected'] = all(v['detected'] for v in ctl.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    s = {k: v for k, v in out.items() if k not in ('controls',)}
    for k in ('ref_minus_l20_24', 'ref_minus_l20_25', 'intersection', 'union'):
        s['reference_only'][k] = {a: b for a, b in s['reference_only'][k].items()}
    print(json.dumps(s, indent=1))
    print('controls', {k: (v['detected'], v['issues'][:2]) for k, v in ctl.items()})


if __name__ == '__main__':
    main(*sys.argv[1:])
