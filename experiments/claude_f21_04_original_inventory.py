"""F21-04: one inventory per original source (by source sha256; a Y20-18 call whose source copy is not
deposited -- 02780 -- is keyed by the noon manifest's original digest) over the four deposits:
  D20      the 90-unit D20-05 index (objects: ten tracked recoveries + D21-01), calls from E21-06's ledger;
  Y20-18   the D21-05 sample (200 calls), calls from E21-06's ledger;
  K20-22   E21-01's k20-22-y2018 bundle (200 fresh calls on the Y20-18 IDs);
  K20-21   E21-01's k20-21 bundle (12 calls on R19-08's four Skyscraper sources).
Per original: every call as a trial key (deposit, run, call tag), its recorded status, the witness / sidecar digests with
the time their digest was first measured where known (E21-06 / E21-01 labels: 'at execution' only for K20-21's witnesses;
otherwise at a later inventory or today); the W6 join (y3 manifest byte_sha256 -> ID, truth) and the X251-miss join
(D21-10's 41 IDs); answer labels (SAT for a model, UNSAT for a certificate, none for a timeout).
Checks: a trial key appears once (duplicate input rows are rejected); an original must not carry both SAT and UNSAT
witness labels, nor a label contradicting the W6 truth (conflicts are listed, the inventory still written). Fixtures:
a duplicated call row and a model attached to a W6-UNSAT source must each be detected.
Run from the repository root: python3 -m experiments.claude_f21_04_original_inventory
Written by Opus (Claude Opus 5.5) for todo.md task F21-04.
"""
from collections import defaultdict
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'f21-04-original-inventory'


def calls():
    led = json.loads((R / 'e21-06-evidence-ledger/ledger.json').read_text())['rows']
    man = {e['id']: e['manifest_sha256'] for e in json.loads((R / 'd21-05-y2018-deposit/index.json').read_text())['ids']}
    out = []
    for c in led:
        cnf = c['files'].get('cnf') or ({'sha256': man[c['call']]} if c['archive'] == 'Y20-18' else None)   # source not deposited: original by manifest
        wit = {r: f for r, f in c['files'].items() if r != 'cnf'}
        out.append(dict(deposit=c['archive'], run=c['run'], call=c['call'], status=c['recorded_status'],
                        source=cnf['sha256'] if cnf else None, witnesses={r: dict(sha256=f['sha256'], first_measured=f['digest_first_measured']) for r, f in wit.items()}))
    e = json.loads((R / 'e21-01-timer-deposit/index.json').read_text())
    for name, key, idf in (('K20-22', 'k20_22_y2018', 'id'), ('K20-21', 'k20_21', 'tag')):
        for r in e[key]:
            st = 'success' if r['recorded_result'] == 'certified' else r['recorded_result']
            out.append(dict(deposit=name, run=name, call=r[idf], status=st, source=r['files'].get('cnf', {}).get('sha256') or r['original_sha256'],
                            witnesses={ro: dict(sha256=f['sha256'], first_measured=f['binding']) for ro, f in r['files'].items() if ro != 'cnf'}))
    return out


def build(cs, w6, misses):
    seen, dups = set(), []
    for c in cs:
        k = (c['deposit'], c['run'], c['call'])
        if k in seen:
            dups.append(k)
        seen.add(k)
    inv = defaultdict(lambda: dict(trials=[], labels=set()))
    y18 = {c['call']: c for c in cs if c['deposit'] == 'Y20-18'}
    for c in cs:
        src = c['source']
        lab = 'SAT' if 'model.json' in c['witnesses'] else 'UNSAT' if 'cert.json' in c['witnesses'] else None
        e = inv[src]
        e['trials'].append(dict(deposit=c['deposit'], run=c['run'], call=c['call'], status=c['status'], label=lab, witnesses=c['witnesses']))
        if lab and c['status'] == 'success':
            e['labels'].add(lab)
    out, conflicts = [], []
    for src, e in inv.items():
        m = w6.get(src)
        row = dict(source=src, w6_id=m['id'] if m else None, w6_truth=('SAT' if m['truth'] else 'UNSAT') if m else None,
                   x251_miss=bool(m and m['id'] in misses), labels=sorted(e['labels']), trials=e['trials'],
                   deposits=sorted({t['deposit'] for t in e['trials']}), trial_keys=len(e['trials']))
        if len(e['labels']) > 1 or (m and e['labels'] and row['w6_truth'] not in e['labels']):
            conflicts.append(src)
        out.append(row)
    return out, dups, conflicts


def main():
    w6 = {r['byte_sha256']: r for r in (json.loads(l) for l in (R / 'y3-identity-join/sources.jsonl').read_text().splitlines()) if r['panel'] == 'w6'}
    misses = {r['id'] for r in json.loads((R / 'd21-10-x251-misses/run.json').read_text())['rows']}
    cs = calls()
    inv, dups, conflicts = build(cs, w6, misses)
    # fixtures
    f1 = cs + [dict(cs[0])]
    _, d1, _ = build(f1, w6, misses)
    unsat_src = next(r['source'] for r in inv if r['w6_truth'] == 'UNSAT')
    f2 = cs + [dict(deposit='FIXTURE', run='FIXTURE', call='x', status='success', source=unsat_src, witnesses={'model.json': dict(sha256='0' * 64, first_measured='fixture')})]
    _, _, c2 = build(f2, w6, misses)
    fixtures = dict(duplicate_call_detected=len(d1) == 1, conflicting_label_detected=unsat_src in c2)
    per_dep = {d: len({r['source'] for r in inv if d in r['deposits']}) for d in ('D20', 'Y20-18', 'K20-22', 'K20-21')}
    summ = dict(calls=len(cs), originals=len(inv), originals_per_deposit=per_dep,
                w6_originals=sum(r['w6_id'] is not None for r in inv), outside_w6=[r['source'][:16] for r in inv if r['w6_id'] is None],
                x251_miss_originals=sorted(r['w6_id'] for r in inv if r['x251_miss']),
                originals_with_success=dict(SAT=sum(r['labels'] == ['SAT'] for r in inv), UNSAT=sum(r['labels'] == ['UNSAT'] for r in inv),
                                            none=sum(not r['labels'] for r in inv)),
                multi_deposit_originals=sum(len(r['deposits']) > 1 for r in inv), duplicate_trial_keys=dups, label_conflicts=conflicts,
                first_measured=dict(sorted({w['first_measured']: 0 for t in (x for r in inv for x in r['trials']) for w in t['witnesses'].values()}.items())),
                fixtures=fixtures)
    fm = defaultdict(int)
    for r in inv:
        for t in r['trials']:
            for w in t['witnesses'].values():
                fm[w['first_measured']] += 1
    summ['first_measured'] = dict(sorted(fm.items()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'inventory.json').write_text(json.dumps(dict(summary=summ, originals=sorted(inv, key=lambda r: (r['w6_id'] or 'z', r['source']))), indent=1, default=sorted) + '\n')
    print(json.dumps(summ, indent=1))
    assert all(fixtures.values()) and not dups and not conflicts


if __name__ == '__main__':
    main()
