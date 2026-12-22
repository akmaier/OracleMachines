"""J22-08: the exact overlap of records, file sets and input hashes, rebuilt from the underlying record files (records only).
Records (661), each read from its own file rather than from I22-05's index:
  h22-02-crosswalk/crosswalk.json        557 supporting records (W6 / X251 calls; roles as recorded there);
  i22-02-format-ledger/ledger.json        92 X253 archive witnesses (roles: cnf, model.json / cert.json, rup);
  cnf-opus-dec16-noon/proof-audit.jsonl   12 raw RUP proofs (roles: cnf, rup; result from proof-checks.json).
A file set is a record's {role: sha256}, compared as a canonical JSON object. Partition:
  completed       the set occurs on at least one non-timeout record (expected 346 = 285 crosswalk + 65 X253, 4 shared);
  timeout only    the set has a witness role but occurs only on timeout records (expected 2);
  source only     the set is {cnf} alone (expected 1).
Every role digest is checked against the deposits through J22-07's typed location records (content digest verified
when J22-07 ran; re-verified here for the digests of the listed sets). Inputs: an input (original CNF digest) is
credited when it has a completed set; counts by label (expected 305 = 164 SAT + 141 UNSAT).
Listed: the sets shared between the crosswalk and the X253 records with every supporting observation, and the six
completed sets that also occur on timeout records with their success and timeout observations.
Duplication test (in memory): each kind of record (a crosswalk success, an X253 witness, a raw proof, a timeout-only
record, the source-only record) is duplicated once; records rise by one, set and input counts must not change.
Output: experiments/results/j22-08-set-overlap/overlap.json; compared with I22-05's refs and the noon review.
Run from the repository root: python3 -m experiments.claude_j22_08_set_overlap
Written by Opus (Claude Opus 5.5) for todo.md task J22-08.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

R = Path('experiments/results')
OUT = R / 'j22-08-set-overlap'


def js(p):
    return json.loads((R / p).read_bytes())


def jl(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def key(roles):
    return json.dumps(roles, sort_keys=True)


def load_records():
    recs = []
    cw = js('h22-02-crosswalk/crosswalk.json')
    for row in cw['rows']:
        for i, t in enumerate(row['supporting']):
            recs.append(dict(origin='crosswalk', ref=f"h22-02-crosswalk/crosswalk.json#source={row['source']}&supporting={i}", input=row['source'],
                             label=row['label'], w6_id=row['w6_id'], evidence=t['evidence'], run=t['run'], call=t['call'], status=t['status'],
                             timeout=t['timeout'], roles=t['roles']))
    checked = {(c['id'], c['archive'], c['member']): c for c in js('cnf-opus-dec22-morning-review/checked.json')['candidates']}
    for c in js('i22-02-format-ledger/ledger.json'):
        roles = {'cnf': c['source_sha256'], ('model.json' if c['kind'] == 'model' else 'cert.json'): c['witness_sha256']}
        if c['proof_sha256']:
            roles['rup'] = c['proof_sha256']
        assert c['source_sha256'] == c['original_sha256']
        recs.append(dict(origin='X253 archive witness', ref=f"i22-02-format-ledger/ledger.json#id={c['id']}&member={c['member']}", input=c['original_sha256'],
                         label=checked[(c['id'], c['archive'], c['member'])]['verdict'], w6_id=None, evidence='X253 archive bundle',
                         run=Path(c['archive']).parent.name, call=c['member'], status='historical witness', timeout=False, roles=roles))
    chk = {r['id']: r for r in js('cnf-opus-dec16-noon/proof-checks.json')}
    for a in jl('cnf-opus-dec16-noon/proof-audit.jsonl'):
        p = chk[a['id']]
        assert p['positive'] and p['sat_control_rejected'] and p['bare_empty_rejected']
        recs.append(dict(origin='X253 raw proof', ref=f"cnf-opus-dec16-noon/proof-audit.jsonl#id={a['id']}", input=a['sha256'], label='UNSAT', w6_id=None,
                         evidence='X253 raw RUP proof', run='cnf-opus-dec16-noon', call=a['id'], status='historical proof', timeout=False,
                         roles={'cnf': a['sha256'], 'rup': a['proof_sha256']}))
    return recs


def account(recs):
    sets = defaultdict(list)
    for r in recs:
        assert r['roles']['cnf'] == r['input']
        sets[key(r['roles'])].append(r)
    part = {}
    for k, rs in sets.items():
        witness = [x for x in json.loads(k) if x != 'cnf']
        part[k] = 'source only' if not witness else 'completed' if any(not r['timeout'] for r in rs) else 'timeout only'
    completed = {k for k, p in part.items() if p == 'completed'}
    cw = {k for k in completed if any(r['origin'] == 'crosswalk' and not r['timeout'] for r in sets[k])}
    x253 = {k for k in completed if any(r['origin'] != 'crosswalk' for r in sets[k])}
    credited = {}
    for k in completed:
        for r in sets[k]:
            assert credited.setdefault(r['input'], r['label']) == r['label'], r['input']
    inputs_all = {r['input'] for r in recs}
    return dict(records=len(recs), records_by_origin=dict(Counter(r['origin'] for r in recs)), sets=len(sets), partition=dict(Counter(part.values())),
                completed_from_crosswalk=len(cw), completed_from_x253=len(x253), shared=len(cw & x253),
                completed_also_on_timeout=sum(any(r['timeout'] for r in sets[k]) for k in completed),
                inputs_recorded=len(inputs_all), inputs_credited=len(credited), credited_by_label=dict(sorted(Counter(credited.values()).items())),
                inputs_not_credited=len(inputs_all - set(credited))), sets, part, cw, x253


def member_digests(digests):
    """digest -> ok, through J22-07's typed locations (one location per digest re-hashed here)."""
    locs = json.loads((R / 'j22-07-typed-locations/locations.json').read_bytes())
    first = {}
    for r in locs:
        first.setdefault(r['digest'], r)
    found, need = {}, defaultdict(dict)
    for d in digests:
        r = first.get(d)
        if r is None:
            found[d] = 'not located'
        elif r['member'] is None:
            raw = Path(r['container']).read_bytes()
            found[d] = 'ok' if sha256(gzip.decompress(raw) if r['layers'] == ['gzip'] else raw).hexdigest() == d else 'mismatch'
        else:
            need[r['container']][r['member']] = d
    for c, mem in need.items():
        with tarfile.open(c, 'r:gz') as tf:
            for m in tf.getmembers():
                if m.name in mem:
                    found[mem[m.name]] = 'ok' if sha256(tf.extractfile(m).read()).hexdigest() == mem[m.name] else 'mismatch'
    return found


def obs(r):
    return {k: r[k] for k in ('origin', 'ref', 'evidence', 'run', 'call', 'status', 'timeout')}


def main():
    recs = load_records()
    summ, sets, part, cw, x253 = account(recs)
    assert summ['records'] == 661 and summ['partition'] == {'completed': 346, 'timeout only': 2, 'source only': 1}
    assert (summ['completed_from_crosswalk'], summ['completed_from_x253'], summ['shared'], summ['completed_also_on_timeout']) == (285, 65, 4, 6)
    assert summ['inputs_credited'] == 305 and summ['credited_by_label'] == {'SAT': 164, 'UNSAT': 141}
    digests = {d for k in sets for d in json.loads(k).values()}
    dep = member_digests(digests)
    summ['role_digests'] = len(digests)
    summ['role_digests_in_deposits'] = dict(Counter(dep.values()))
    assert summ['role_digests_in_deposits'] == {'ok': len(digests)}
    shared = [dict(roles=json.loads(k), input=sets[k][0]['input'], label=sets[k][0]['label'], observations=[obs(r) for r in sets[k]])
              for k in sorted(cw & x253)]
    six = [dict(roles=json.loads(k), input=sets[k][0]['input'], label=sets[k][0]['label'], w6_ids=sorted({r['w6_id'] for r in sets[k] if r['w6_id']}),
                success=[obs(r) for r in sets[k] if not r['timeout']], timeout=[obs(r) for r in sets[k] if r['timeout']])
           for k in sorted(part) if part[k] == 'completed' and any(r['timeout'] for r in sets[k])]
    excluded = [dict(partition=part[k], roles=json.loads(k), input=sets[k][0]['input'], label=sets[k][0]['label'],
                     w6_ids=sorted({r['w6_id'] for r in sets[k] if r['w6_id']}), observations=[obs(r) for r in sets[k]],
                     input_credited_elsewhere=any(part[k2] == 'completed' and sets[k2][0]['input'] == sets[k][0]['input'] for k2 in sets))
                for k in sorted(part) if part[k] != 'completed']
    # duplication test
    pick = {'crosswalk success': next(r for r in recs if r['origin'] == 'crosswalk' and not r['timeout']),
            'X253 archive witness': next(r for r in recs if r['origin'] == 'X253 archive witness'),
            'X253 raw proof': next(r for r in recs if r['origin'] == 'X253 raw proof'),
            'timeout-only record': next(r for k in part if part[k] == 'timeout only' for r in sets[k]),
            'source-only record': next(r for k in part if part[k] == 'source only' for r in sets[k])}
    base = {k: v for k, v in summ.items() if k not in ('records', 'records_by_origin', 'role_digests', 'role_digests_in_deposits')}
    dup = {}
    for name, r in pick.items():
        s2 = account(recs + [dict(r)])[0]
        rest = {k: v for k, v in s2.items() if k not in ('records', 'records_by_origin')}
        dup[name] = dict(records=s2['records'], unchanged=rest == base, sets=s2['sets'], inputs_credited=s2['inputs_credited'])
    assert all(v['unchanged'] and v['records'] == 662 for v in dup.values())
    # cross-checks
    idx = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())
    iroles = Counter((x['ref'], key(x['roles'])) for r in idx['rows'] for x in r['refs'])
    mine = Counter((r['ref'], key(r['roles'])) for r in recs)
    rev = json.loads((R / 'cnf-opus-dec22-noon-review/audit.json').read_bytes())['deposits']
    comparison = dict(i22_05_refs_identical=iroles == mine,
                      noon_review=dict(completed_sets=rev['completed_sets'], shared_sets=rev['shared_sets'], timeout_on_completed=rev['timeout_on_completed'],
                                       timeout_only=rev['timeout_only'], source_only=rev['source_only'], credited=rev['credited']),
                      agree=(rev['completed_sets'], rev['shared_sets'], rev['timeout_on_completed'], rev['timeout_only'], rev['source_only'], rev['credited']) ==
                      (346, summ['shared'], summ['completed_also_on_timeout'], summ['partition']['timeout only'], summ['partition']['source only'], summ['credited_by_label']))
    assert comparison['i22_05_refs_identical'] and comparison['agree']
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(summary=summ, shared_sets=shared, completed_sets_also_on_timeout=six, excluded_sets=excluded, duplication_test=dup, comparison=comparison)
    (OUT / 'overlap.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(dict(summary=summ, duplication_test=dup, comparison=comparison), indent=1))
    for s in shared:
        print('shared', s['label'], s['input'][:10], sorted(s['roles']), [(o['origin'], o['run'], o['call'][:20], o['status']) for o in s['observations']])
    for s in six:
        print('six', s['label'], s['input'][:10], s['w6_ids'], sorted(s['roles']), [(o['run'], o['call'][:16], o['status']) for o in s['success']], [(o['run'], o['call'][:16], o['status']) for o in s['timeout']])
    for s in excluded:
        print('excl', s['partition'], s['label'], s['w6_ids'], sorted(s['roles']), s['input_credited_elsewhere'], [(o['run'], o['call'], o['status']) for o in s['observations']])


if __name__ == '__main__':
    main()
