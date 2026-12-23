"""O23-02: provenance of the 220 distinct file combinations behind the evening review's 252 checked entries.
Inputs (read only): the evening audit's ledger (cnf-opus-dec23-evening-review/audit.json, 252 entries), N23-09's records
(their log positions, resolved with M23-07's resolve), I22-05's index (roles and every recorded deposit location),
the per-call file records (E21-01's index for K20-22 / K20-21, D20-05's units for D17-01, D17-02, R19-02, S19-02) and
the deposits themselves.
  reconcile  per entry, the digest of every required role (cnf; model.json or cert.json; rup when the certificate names
             a proof file) from the index ref, compared with the ledger's hashes and with the witness's own fields;
  locations  every recorded deposit location of every role, rehashed; per bundle, the union of locations by kind
             (digest-named archive member, file named by call, gzip copy);
  per call   the call's own file record, if any: the digests of the files that call left, and how each was bound
             (digest witnessed at execution, first measured after the call, original digest fixed before the call);
  classes    per bundle: single entry, or a repeat (several recorded calls, each with its own per-call file record of the
             same bytes), or shared without a per-call record; per location: alias (same bytes, other name or archive)
             or inconsistent bytes; per source: one bundle, or identical source with different evidence (which roles
             differ);
  counts     log positions (recorded calls), distinct bundles (distinct byte evidence) and checker replays are counted
             separately; equal bytes are never taken as one execution, nor replays as executions.
No checker or solver is run; bytes and digests only.
Output: experiments/results/o23-02-bundle-provenance/provenance.json
Run from the repository root: python3 -m experiments.claude_o23_02_bundle_provenance
Written by Opus (Claude Opus 5.5) for todo.md task O23-02.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from experiments.claude_m23_07_call_identity import resolve
from experiments.claude_n23_01_digest_validation import Store

R = Path('experiments/results')
OUT = Path('experiments/results/o23-02-bundle-provenance')


def read(p):
    return json.loads((R / p).read_bytes())


def call_of(entry, w6, prefixes):
    """the evening audit's join of a timing record to its (run, call)"""
    name, pos = entry['at'].split(' ', 1)
    raw = resolve(str(R / name), pos)
    run = name[:6].upper()
    if run == 'K20-21':
        return run, f"{raw['name']}_{raw['run']}", prefixes[raw['name']], raw
    source = w6[raw['id']]
    if run == 'K20-22':
        return run, raw['id'], source, raw
    if 'pair' in raw:
        return run, f"{raw['id']}_p{raw['pair']}_{raw['arm']}", source, raw
    if run == 'T19-15':
        run = 'T19-23'
    return run, f"{raw['id']}__{raw['arm']}", source, raw


def kind(loc):
    f, sep, m = loc.partition('!')
    name = m if sep else Path(f.split(' (')[0]).name
    by = 'named by digest' if re.match(r'[0-9a-f]{64}', name) else 'named by input id'
    gz = ' (gzip)' if not sep and f.split(' (')[0].endswith('.gz') else ''
    return f"{'archive member' if sep else 'file'} {by}{gz}"


def main():
    store = Store()
    ledger = read('cnf-opus-dec23-evening-review/audit.json')['verified']
    assert len(ledger) == 252
    idx = read('i22-05-aggregate-index/index.json')['rows']
    refs = {(x['run'], x['call']): (r['source'], x) for r in idx for x in r['refs']}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in read('r19-08-skyscrapers9/manifest.json')}
    at = {}
    for e in read('n23-09-timing-records/records.json')['records']:
        run, call, src, raw = call_of(e, w6, prefixes)
        at[run, call] = (e['at'], src)
    e21 = read('e21-01-timer-deposit/index.json')
    own = {('K20-22', r['id']): r for r in e21['k20_22_y2018']}
    own.update({('K20-21', r['tag']): r for r in e21['k20_21']})
    for u in read('d20-05-replay-index/index.json')['units']:
        own[u['run'], u['tag']] = dict(files={k: dict(sha256=v['sha256'], binding=f"per-call file hashed by {u['task'].upper()} after the call")
                                             for k, v in u['files'].items()})
    rehash, entries = {}, []
    for e in ledger:
        key = (e['run'], e['call'])
        src, x = refs[key]
        log, src2 = at[key]
        assert src == src2 == e['hashes']['cnf']
        roles = x['roles']
        wit = 'model.json' if 'model.json' in roles else 'cert.json'
        body = store.get(x['deposits'][wit][-1])
        w = json.loads(body)
        required = {'cnf', wit} | ({'rup'} if isinstance(w.get('proof'), str) else set())
        problems = []
        if set(roles) != required:
            problems.append('roles differ from required')
        if roles != e['hashes']:
            problems.append('index digests differ from the ledger')
        if w['cnf_sha256'] != src:
            problems.append('witness cnf_sha256 differs')
        locs = {}
        for role, ls in x['deposits'].items():
            for loc in ls:
                if loc not in rehash:
                    b = store.get(loc)
                    rehash[loc] = hashlib.sha256(b).hexdigest() if b is not None else None
                locs.setdefault(role, []).append(dict(location=loc, kind=kind(loc), sha256_matches=rehash[loc] == roles[role]))
                if rehash[loc] != roles[role]:
                    problems.append(f'{role}: location bytes differ')
        rec = own.get(key)
        if rec is None:
            per_call = None
        else:
            per_call = {k: dict(sha256_matches=v['sha256'] == roles.get(k), binding=v.get('binding'))
                        for k, v in rec['files'].items() if k in roles}
            if 'recorded_witness_sha256' in rec:
                per_call['log witness_sha256'] = dict(sha256_matches=rec['recorded_witness_sha256'] == roles[wit],
                                                      binding='digest in the producer log row')
            if set(per_call) - {'log witness_sha256'} != set(roles):
                assert set(per_call) == {wit}
                problems.append('per-call record covers the witness only (no per-call cnf)')
            if not all(v['sha256_matches'] for v in per_call.values()):
                problems.append('per-call record digest differs')
        entries.append(dict(run=e['run'], call=e['call'], log=log, source=src, bundle=tuple(sorted(roles.items())),
                            required=sorted(required), per_call=per_call, locations=locs, problems=problems))
    assert len({x['log'] for x in entries}) == 252
    by_bundle = defaultdict(list)
    for x in entries:
        by_bundle[x['bundle']].append(x)
    bundles = []
    for b, xs in sorted(by_bundle.items()):
        roles = dict(b)
        union = {role: sorted({l['location'] for x in xs for l in x['locations'][role]}) for role in roles}
        all_own = all(x['per_call'] is not None for x in xs)
        cls = ('single entry' if len(xs) == 1 else
               'repeat: separate calls, each with its own per-call file of the same bytes' if all_own else
               'shared: some calls have no per-call file record')
        bundles.append(dict(
            source=roles['cnf'], digests=roles, entries=[f"{x['run']} {x['call']}" for x in xs],
            runs=dict(Counter(x['run'] for x in xs)), cls=cls,
            locations={role: dict(count=len(ls), kinds=dict(Counter(kind(l) for l in ls)),
                                  all_rehash=all(rehash[l] == roles[role] for l in ls)) for role, ls in union.items()},
            bindings=sorted({f"{k}: {v['binding']}" for x in xs for k, v in (x['per_call'] or {}).items()})))
    by_source = defaultdict(list)
    for bd in bundles:
        by_source[bd['source']].append(bd)
    sources = []
    for s, bs in sorted(by_source.items()):
        differ = sorted({role for role in set().union(*(b['digests'] for b in bs))
                         if len({b['digests'].get(role) for b in bs}) > 1})
        sources.append(dict(source=s, bundles=len(bs), entries=sum(len(b['entries']) for b in bs),
                            cls='one bundle' if len(bs) == 1 else 'identical source, different evidence',
                            roles_differing=differ,
                            runs=sorted({e.split()[0] for b in bs for e in b['entries']})))
    alias = Counter()
    for bd in bundles:
        for role, l in bd['locations'].items():
            alias[(role, 'one location' if l['count'] == 1 else 'aliases (same bytes, several locations)')] += 1
    summary = dict(
        entries=len(entries), log_positions=len({x['log'] for x in entries}), checker_replays_in_evening_audit=len(ledger),
        distinct_bundles=len(bundles), distinct_sources=len(sources),
        problems=dict(Counter(p for x in entries for p in x['problems'])),
        entries_with_per_call_record=sum(x['per_call'] is not None for x in entries),
        bundle_classes=dict(Counter(b['cls'] for b in bundles)),
        entries_by_bundle_class=dict(Counter(b['cls'] for b in bundles for _ in b['entries'])),
        repeat_groups=[dict(entries=b['entries'], digests={k: v[:12] for k, v in b['digests'].items()})
                       for b in bundles if len(b['entries']) > 1],
        locations_per_role=dict(sorted((f'{r} / {c}', n) for (r, c), n in alias.items())),
        location_kinds=dict(Counter(l['kind'] for x in entries for ls in x['locations'].values() for l in ls)),
        inconsistent_locations=sum(not b['locations'][r]['all_rehash'] for b in bundles for r in b['locations']),
        source_classes=dict(Counter(s['cls'] for s in sources)),
        different_evidence=[dict(source=s['source'][:12], bundles=s['bundles'], entries=s['entries'],
                                 roles_differing=s['roles_differing'], runs=s['runs'])
                            for s in sources if s['bundles'] > 1],
        bindings=dict(Counter(f"{k}: {v['binding']}" for x in entries for k, v in (x['per_call'] or {}).items())))
    for x in entries:
        x['bundle'] = {k: v for k, v in x['bundle']}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'provenance.json').write_text(json.dumps(dict(summary=summary, bundles=bundles, sources=sources, entries=entries),
                                                    indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
