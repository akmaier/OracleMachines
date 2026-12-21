"""D21-07 and D21-08, from tracked records only (no checker runs).
D21-07: the D20-05 replay cache keys -- claude_d20_05_replay_index.verify's key: sorted (role, sha256) of the unit's
archived files, plus the tracked source's sha256 when the source is a tracked file -- normalised by file role and digest
(cnf-opus-dec21-review/verify_saved.signature: a tracked source counts as role 'cnf' with its digest). Crosswalk: each
key -> its normalised file set, its units, and the keys it merges with. Check: two units with the same source but
different witness bytes (e.g. two models of one input) never share a set.
D21-08: the 90-unit index's units that are not recorded successes (verify_saved.recorded_successes; 81 successes) mapped
to run, ID, arm, receipt (D20-01 inventory / D20-02 rows), witness and source digests, D21-02's replay verdict and the
reason for exclusion; the separate empty file in the index's object list. Check: per-unit credit is the receipt's, so
for every normalised set holding both a recorded success and a timeout, the timeout unit stays uncredited although the
set's one cached check accepted (shown for 02870, whose R19-02 completed and timed-out calls share bytes, if they do).
Run from the repository root: python3 -m experiments.claude_d21_07_08_keys_timeouts
Written by Opus (Claude Opus 5.5) for todo.md tasks D21-07 and D21-08.
"""
from collections import defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

IDX = Path('experiments/results/d20-05-replay-index/index.json')
REV = Path('experiments/results/cnf-opus-dec21-review/verify_saved.py')
D2102 = Path('experiments/results/d21-02-validate/run.json')
OUT7 = Path('experiments/results/d21-07-cache-keys')
OUT8 = Path('experiments/results/d21-08-timeouts')
EMPTY = sha256(b'').hexdigest()


def key(u):
    return tuple(sorted((e, f['sha256']) for e, f in u['files'].items())) + ((u['source_tracked']['sha256'],) if u.get('source_tracked') else ())


def main():
    spec = importlib.util.spec_from_file_location('verify_saved', REV)
    vs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vs)
    idx = json.loads(IDX.read_bytes())
    units = idx['units']
    success = vs.recorded_successes()
    replay = {(r['run'], r['tag']): r for r in json.loads(D2102.read_bytes())['rows']}

    # D21-07
    keys, sets = {}, {}
    for u in units:
        k, s = key(u), vs.signature(u)
        keys.setdefault(k, dict(signature=s, units=[]))['units'].append(f"{u['run']}/{u['tag']}")
        sets.setdefault(s, set()).add(k)
    kid = {k: f'K{i:02d}' for i, k in enumerate(sorted(keys, key=lambda k: keys[k]['units'][0]))}
    sid = {s: f'S{i:02d}' for i, s in enumerate(sorted(sets, key=lambda s: min(keys[k]['units'][0] for k in sets[s])))}
    cross = []
    for k, v in sorted(keys.items(), key=lambda kv: kid[kv[0]]):
        d = dict(v['signature'])
        cross.append(dict(key=kid[k], set=sid[v['signature']], source_sha256=d['cnf'],
                          source_from='tracked file' if len(k) and isinstance(k[-1], str) else 'archive object',
                          files={r: h for r, h in v['signature']}, key_parts=[list(p) if isinstance(p, tuple) else ['tracked source', p] for p in k],
                          units=v['units'], merges_with=sorted(kid[o] for o in sets[v['signature']] if o != k)))
    merged = {sid[s]: sorted(kid[k] for k in ks) for s, ks in sets.items() if len(ks) > 1}
    by_src = defaultdict(set)
    for s in sets:
        d = dict(s)
        by_src[d['cnf']].add(tuple(sorted((r, h) for r, h in s if r != 'cnf')))
    multi = {src: len(w) for src, w in by_src.items() if len(w) > 1}
    sep_ok = all(len({sid[s] for s in sets if dict(s)['cnf'] == src}) == n for src, n in multi.items())
    out7 = dict(units=len(units), keys=len(keys), sets=len(sets), merged_sets=merged, sources_with_several_witnesses=multi,
                several_witnesses_stay_separate=sep_ok, crosswalk=cross)
    OUT7.mkdir(parents=True, exist_ok=True)
    (OUT7 / 'crosswalk.json').write_text(json.dumps(out7, indent=1) + '\n')
    print('D21-07', json.dumps({k: v for k, v in out7.items() if k != 'crosswalk'}))

    # D21-08
    rec = {}
    for r in json.loads(Path('experiments/results/d20-01-inventory/inventory.json').read_bytes())['rows']:
        rec[(r['run'], f"{r['id']}__{r['arm']}")] = dict(result=r['recorded_result'], worker_cpu=r['worker_cpu'], load=r['load'],
                                                         route=r['route'], source='d20-01-inventory')
    for r in json.loads(Path('experiments/results/d20-02-r1902-receipts/run.json').read_bytes())['rows']:
        rec[('R19-02', f"{r['id']}_p{r['pair']}_{r['arm']}")] = dict(result=r['recorded'], worker_cpu=r['worker_cpu'], load=r['load'],
                                                                     route=r['route'], source='d20-02-r1902-receipts')
    tos = []
    for u in units:
        k = (u['run'], u['tag'])
        if k in success:
            continue
        tag = u['tag']
        ident, arm = (tag.split('__') + [None])[:2] if '__' in tag else (tag.split('_p')[0], tag.rsplit('_', 1)[1])
        s = vs.signature(u)
        tos.append(dict(run=u['run'], tag=tag, id=ident, arm=arm, receipt=rec.get(k), witness=u['witness'],
                        witness_sha256=u['files'][u['witness']]['sha256'], source_sha256=dict(s)['cnf'], set=sid[s],
                        replay_accepted=replay[k]['accepted'],
                        excluded_because='recorded timeout: the worker missed its deadline; the artifact was written afterwards and is not a decision'))
    credit = {(u['run'], u['tag']): (u['run'], u['tag']) in success for u in units}
    mixed = []
    for s, ks in sets.items():
        us = [u for u in units if vs.signature(u) == s]
        succ = [f"{u['run']}/{u['tag']}" for u in us if credit[(u['run'], u['tag'])]]
        fail = [f"{u['run']}/{u['tag']}" for u in us if not credit[(u['run'], u['tag'])]]
        if succ and fail:
            mixed.append(dict(set=sid[s], credited=succ, uncredited=fail, check_accepted=all(replay[(u['run'], u['tag'])]['accepted'] for u in us)))
    no_transfer = sum(credit.values()) == len(success) and all(not credit[(t['run'], t['tag'])] for t in tos)
    empty = [dict(path=p, sha256=h, in_any_unit=any(f['path'] == p for u in units for f in u['files'].values()),
                  receipt=rec.get(('D17-02', Path(p).name.split('.')[0]))) for p, h in idx['objects'].items() if h == EMPTY]
    out8 = dict(units=len(units), recorded_successes=len(success), timeout_artifacts=len(tos), timeouts=tos,
                mixed_sets=mixed, success_never_transferred=no_transfer, empty_file=empty)
    OUT8.mkdir(parents=True, exist_ok=True)
    (OUT8 / 'run.json').write_text(json.dumps(out8, indent=1) + '\n')
    print('D21-08', json.dumps(dict(timeouts=len(tos), mixed_sets=mixed, success_never_transferred=no_transfer, empty_file=empty)))


if __name__ == '__main__':
    main()
