"""G26-05: reconcile the alternate answers with all historical timing records used here.
The five alternates that keep a verdict after a single omission (F25-05 / F25-07 / midnight audit): 02156, 02582,
02807 and the two K20-21 replacements (992c071e4b8fe218, a2e7b37318bada8d). For each, the primary (selected, C25-07
manifest) and the surviving (Dec 25 early review checked_alternatives) set are listed role by role, and every role
digest is checked against the timing records of the eight logs (each equal to its D25-02 history revision, via the
F25-08 module imported unchanged):
  retained   the 252 matched positions (E25-05 positions.csv), each with its retained record in the Dec 23 evening
             verified list: which positions retain the digest, in which role;
  logged     the digest fields of all 282 positions (F25-01 digest_columns.csv: top-level input, nested input,
             witness);
  bytes      the raw bytes of the eight logs: the full digest and its 16-hex prefix (the K20-21 names) anywhere.
The 30 unmatched positions are listed separately with what they log. The scope of each negative claim is stated.
Outputs: experiments/results/g26-05-alternate-timings/{roles.tsv, alternate_timings.json}
Run from the repository root: python3 -B -m experiments.claude_g26_05_alternate_timings
Written by Opus (Claude Opus 5.5) for todo.md task G26-05.
"""
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from experiments import claude_f25_08_companion as f8

R = Path('experiments/results')
OUT = R / 'g26-05-alternate-timings'
F25_08 = ('experiments/claude_f25_08_companion.py', 'eb56947f141d46c8742e56dcecab5dcc1a7a415947dd86d87f92682fc7e4567e')
PINS = {'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-early-review/audit.json': '48751580c9e983c6482b01a4b9de22b80b41e8914d50cd68e6d7b11638f086b6',
        'f25-01-digest-columns/digest_columns.csv': '16b9fd0244442c2d73058acaa06f419838253bc359e434c1226c536ac645a07c',
        'f25-05-recovery-locations/locations.tsv': '61aaa8406521e3c55974a8de7dd2ff30f3e1d8a3fc95db742d881db50c155b01',
        'cnf-opus-dec26-midnight-review/audit.json': '7812a7665c5e8a11aeea7e0775d660cedd36fbfbd55f40b47e400eb19358663e'}
ORIGINALS = ['02156', '02582', '02807', '992c071e4b8fe218', 'a2e7b37318bada8d']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def rows(p, delimiter=','):
    return list(csv.DictReader(io.StringIO(pinned(p).decode()), delimiter=delimiter))


def main():
    assert sha256(Path(F25_08[0]).read_bytes()).hexdigest() == F25_08[1]
    src = f8.sources()                       # asserts every log equals its D25-02 history revision
    logs = {log: (R / log).read_bytes() for log in sorted({p['log'] for p in src['positions'].values()})}
    assert len(logs) == 8
    manifest = {m['id']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    positions = rows('e25-05-timing-companion/positions.csv')
    assert len(positions) == 282
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    digests = {r['position']: r for r in rows('f25-01-digest-columns/digest_columns.csv')}
    early = json.loads(pinned('cnf-opus-dec25-early-review/audit.json'))['checked_alternatives']
    matched = [p for p in positions if p['verified_record']]
    unmatched = [p for p in positions if not p['verified_record']]
    assert len(matched) == 252 and len(unmatched) == 30 and {p['cls'] for p in unmatched} == {'unsupported'}

    retained = {}
    for p in matched:
        i = int(re.fullmatch(r'cnf-opus-dec23-evening-review/audit\.json \$\.verified\[(\d+)\]',
                             p['verified_record'])[1])
        v = verified[i]
        assert v['hashes']['cnf'] == p['source'] and v['run'] == p['run'] and v['call'] == p['tag']
        retained[p['position']] = v['hashes']
    by_digest = defaultdict(list)
    for loc, hs in retained.items():
        for role, d in hs.items():
            by_digest[d].append((loc, role))
    logged = defaultdict(list)
    for loc, r in digests.items():
        for field in ('top_input', 'nested_input', 'witness'):
            if r[field + '_sha256']:
                logged[r[field + '_sha256']].append((loc, field))

    # the surviving sets: early review checked_alternatives, cross-checked with F25-05 and the midnight audit
    alts = {}
    for a in early:
        if a['id'] in ORIGINALS:
            assert a['id'] not in alts
            alts[a['id']] = a
    assert sorted(alts) == ORIGINALS
    answer = {(r['id'], r['omitted']): r for r in rows('f25-05-recovery-locations/locations.tsv', '\t')
              if r['outcome'] == 'another answer'}
    assert len(answer) == 4
    mid = json.loads(pinned('cnf-opus-dec26-midnight-review/audit.json'))['availability']
    swaps = {(x['id'], x['omitted']) for x in mid['45']['alternate_only']}
    assert swaps == {(i, f) for i, a in alts.items() for f in a['survives_when_omitted']}
    assert {(i, str(Path(f).relative_to(R))) for i, f in answer} == {
        (i, f) for i, a in alts.items() for f in a['survives_when_omitted'] if i != '02807'}

    def where(d):
        hits = [dict(position=loc, role=role) for loc, role in sorted(by_digest.get(d, []))]
        logs_hits = {log: dict(full=b.count(d.encode()), prefix16=b.count(d[:16].encode()))
                     for log, b in logs.items() if d[:16].encode() in b}
        return dict(retained_at=hits, logged_at=[dict(position=l, field=f) for l, f in sorted(logged.get(d, []))],
                    in_log_bytes=logs_hits)

    out_rows, per = [], {}
    for ident in ORIGINALS:
        m, a = manifest[ident], alts[ident]
        primary = {k: v['sha256'] for k, v in m['set']['roles'].items()}
        surviving = a['checked']['hashes']
        assert primary['cnf'] == surviving['cnf'] == m['source'] and primary != surviving
        own = [p for p in positions if p['source'] == m['source']]
        roles = {}
        for role in sorted(set(primary) | set(surviving)):
            pd, sd = primary.get(role), surviving.get(role)
            roles[role] = dict(primary=pd, surviving=sd, same=pd == sd,
                               primary_where=where(pd) if pd else None,
                               surviving_where=where(sd) if sd and sd != pd else None)
            for which, d in (('primary', pd), ('surviving', sd)):
                if d is None or (which == 'surviving' and sd == pd):
                    continue
                w = where(d)
                out_rows.append(dict(id=ident, role=role, set=which if pd != sd else 'both', digest=d,
                                     retained_at=';'.join(f"{h['position']} [{h['role']}]" for h in w['retained_at']),
                                     n_retained=len(w['retained_at']),
                                     logged_at=';'.join(f"{h['position']} [{h['field']}]" for h in w['logged_at']),
                                     in_log_bytes=';'.join(f"{k} full {v['full']} prefix16 {v['prefix16']}"
                                                           for k, v in w['in_log_bytes'].items())))
        # every role of the surviving set that differs from the primary: never retained, logged or in the logs
        new = {r: d for r, d in surviving.items() if primary.get(r) != d}
        for r, d in new.items():
            w = where(d)
            assert not w['retained_at'] and not w['logged_at'] and not w['in_log_bytes'], (ident, r)
        # the surviving set as a whole is retained at no matched position
        assert not any(retained[p['position']] == surviving for p in own if p['position'] in retained)
        per[ident] = dict(
            verdict=m['verdict'], source=m['source'], primary=primary, surviving=surviving,
            surviving_run=a['run'], surviving_call=a['call'], keeps_verdict_when_omitted=a['survives_when_omitted'],
            roles=roles, roles_only_in_surviving=sorted(new),
            positions=[dict(position=p['position'], run=p['run'], tag=p['tag'], cls=p['cls'], clock=p['clock'],
                            retained=retained.get(p['position']),
                            retained_equals=('primary' if retained.get(p['position']) == primary else
                                             'surviving' if retained.get(p['position']) == surviving else
                                             'another set' if p['position'] in retained else 'not retained'))
                       for p in own])

    unm = []
    for p in unmatched:
        d = digests[p['position']]
        unm.append(dict(position=p['position'], id=p['id'], run=p['run'], tag=p['tag'],
                        logged={f: d[f + '_sha256'] for f in ('top_input', 'nested_input', 'witness')
                                if d[f + '_sha256']},
                        one_of_the_five=p['id'] in ORIGINALS))
    assert all(set(u['logged']) <= {'nested_input'} for u in unm)
    assert all(u['logged'].get('nested_input', manifest[u['id']]['source']) == manifest[u['id']]['source']
               for u in unm)

    summary = dict(
        originals=len(per),
        retained_positions={i: dict((k, sum(1 for x in p['positions'] if x['retained_equals'] == k))
                                    for k in ('primary', 'surviving', 'another set', 'not retained'))
                            for i, p in per.items()},
        surviving_only_roles={i: p['roles_only_in_surviving'] for i, p in per.items()},
        unmatched=dict(total=len(unm), by_run={r: len([u for u in unm if u['run'] == r])
                                               for r in sorted({u['run'] for u in unm})},
                       with_nested_input=len([u for u in unm if u['logged']]),
                       of_the_five={i: len([u for u in unm if u['id'] == i]) for i in ORIGINALS}))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'roles.tsv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(out_rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(out_rows)
    out = dict(task='G26-05', inputs=PINS, module=dict(zip(('path', 'sha256'), F25_08)),
               logs={k: sha256(v).hexdigest() for k, v in logs.items()}, summary=summary, originals=per,
               unmatched=unm)
    (OUT / 'alternate_timings.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1))
    for r in out_rows:
        print(r['id'], r['role'], r['set'], r['digest'][:8], r['n_retained'], r['logged_at'][:60], '|', r['in_log_bytes'][:80])


if __name__ == '__main__':
    main()
