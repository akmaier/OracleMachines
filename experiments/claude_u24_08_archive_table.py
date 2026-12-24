"""U24-08: one reproducible table for the archive, one row per checked original (312).
Inputs (read only, pinned): R24-08 (originals, invocations, identification); L22-04 (ids); the noon review's audit
(replay of all 312, witness matches, timeout-only files); T24-08 (282 positions, call-level input); S24-03 / S24-04
(per-invocation located rows); U24-01 (K20-20 rows, four moves), U24-02 (scope), U24-03 (file boundaries), U24-04
(02582), U24-05 (two summaries); P24-08 (41 X251 misses); S24-08 (timeout files, AS9); T24-02 (30 unsupported joins);
R24-05's run -> record map (imported unchanged) to resolve links.
  row        id, source, verdict, replay; timed or not and serial / pooled; the qualifying class with links to the
             qualifying positions; the strongest class over all records with links to the records that carry it (the exact
             JSON path of the digest where one exists); X251 miss category, timeout-only, unsupported joins; control notes;
  checks     verdict totals, the strongest partition against the evening audit, the qualifying partition against U24-05,
             the 30 joins, 41 misses, two timeout-only files and AS9 limits retained;
  outputs    archive_table.json (every link) and archive_table.csv (one line per original, first links only).
No producer, solver or checker is run.
Run from the repository root: python3 -m experiments.claude_u24_08_archive_table
Written by Opus (Claude Opus 5.5) for todo.md task U24-08.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

from experiments.claude_r24_05_witness_logs import EIGHT, PRODUCER

R = Path('experiments/results')
OUT = R / 'u24-08-archive-table'
PINS = {'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        'l22-04-selection-reconcile/selection.json': '5dd74dba9accf00ee75edc732d60d22f2dae38dc68f52dbd89bd18c89e12ca50',
        'cnf-opus-dec24-noon-review/audit.json': 'a5437d40820b9f0679d147b61538e055a0fa1818903cf2b1f78fb847e13023ad',
        'cnf-opus-dec24-evening-review/audit.json': '045d4bae28d3e43def650dbf4c84e5aa87239021839ce98cef9bc2c9d42b7ac7',
        't24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        's24-08-reconcile/reconcile.json': 'bec3c29821797b7fd8614a59c469f0cc5a1f3addc8386ef3db1ed0ef701a8315',
        'p24-08-unknowns/unknowns.json': '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d',
        'u24-02-log-scope/scope.json': 'f13af034dbe80dea2324c3fdd59b1ae5368b0b5f4eea035e0fb5ce5f134a5b44',
        'u24-03-file-boundaries/boundaries.json': '797da9c68eb197700b03430019eeeb73e4659d30e69bd9c6abfb6ef86bbb5583',
        'u24-04-02582-control/control.json': 'd983de2ea5e3007830b6899b618e48e84395432b9c7cecfdfa053cd2dc0851d7',
        'u24-05-two-summaries/summaries.json': 'fac3e90be0749ce52ae0b1610b75a349627db88d047b5a018885f0675227e38b'}
# where each witness-digest run wrote the digest at execution (R24-05 EXEC / R24-08 DEC14)
WITNESS_RECORD = {'K22-04 (Dec 14 review)': 'cnf-opus-dec14-review/w6-audit.json',
                  'K20-21': 'k20-21-r1908-fresh/run.json',
                  'cnf-opus-dec16-noon': 'cnf-opus-dec16-noon/proof-audit.jsonl',
                  'cnf-opus-dec16-review': 'cnf-opus-dec16-review/review.json'}


def js(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def paths(o, s, at='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from paths(v, s, f'{at}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from paths(v, s, f'{at}[{i}]')
    elif isinstance(o, str) and o == s:
        yield at


def main():
    rec = js('r24-08-portable-reconcile/reconcile.json')
    orig, inv = rec['originals'], rec['invocations']
    l22 = {r['source']: r for r in js('l22-04-selection-reconcile/selection.json')['rows']}
    assert len(orig) == len(l22) == 312
    noon = js('cnf-opus-dec24-noon-review/audit.json')
    assert noon['replayed'] == {'SAT': 169, 'UNSAT': 143}
    t08 = js('t24-08-position-provenance/provenance.json')['positions']
    u05 = {r['source']: r for r in js('u24-05-two-summaries/summaries.json')['per_input']}
    u03 = js('u24-03-file-boundaries/boundaries.json')['originals']
    u01 = js('u24-01-02830-check/check.json')
    u04 = js('u24-04-02582-control/control.json')
    u02 = js('u24-02-log-scope/scope.json')['summary']
    s3 = js('s24-03-input-rows/input_rows.json')['invocations']
    s4 = js('s24-04-remaining-scope/scope.json')
    s8 = js('s24-08-reconcile/reconcile.json')
    p8 = js('p24-08-unknowns/unknowns.json')
    t02 = js('t24-02-positions-table/positions.json')['table']
    files = dict(EIGHT, **PRODUCER)
    cache = {}

    def rec_of(p):
        if p not in cache:
            cache[p] = load(p)
        return cache[p]

    # strongest class over all records (U24-05 for the timed; the same rules for the rest)
    best = {h: r['best'] for h, r in s4['originals'].items()} | {h: r['best'] for h, r in js('s24-03-input-rows/input_rows.json')['originals'].items()}
    complete = {m['source'] for m in noon['matches'] if m['complete']}
    moved = {v: k for k, v in u01['moved_to_producing_row'].items()}

    def strongest(h):
        if orig[h]['identified'] == 'witness digest':
            return f"witness digest, {'every' if h in complete else 'not every'} witness file identified"
        if h in moved:
            return 'input digest: producing row'
        return ('input digest: ' if orig[h]['identified'] == 'input digest' else 'neither: ') + best[h]

    # links for the strongest class
    k20_lines = {r['line']: r for r in u01['rows']}

    def strongest_links(h, cls):
        out = []
        if cls.startswith('witness digest'):
            for m in sorted(noon['matches'], key=lambda m: (m['run'], m['call'])):
                if m['source'] != h:
                    continue
                p = WITNESS_RECORD[m['run']]
                where = own_path(m, p)
                out.append(f"{p} {where}"
                           f" [{m['run']} {m['call']}{', qualifying' if m['timed'] else ''}{', complete' if m['complete'] else ''}]")
            return out
        if cls == 'input digest: producing row':
            for x in s3:
                if x['source'] == h and x['cls'] == 'producing row':
                    out.append(f"{x['record'].split('experiments/results/')[1]} {x['field'][0]} [{x['run']} {x['call']}]")
            for ln, r in sorted(k20_lines.items()):
                if r['digest'] == h:
                    out.append(f"k20-20-exit-records/runs.jsonl line {ln} $.exit.last_event.sha256 "
                               f"[K20-20 {r['id']}__{r['arm']}{', qualifying' if r['fits_10s'] else ', over 10 s'}]")
            return out
        if cls == 'input digest: elsewhere in the producing record: file header':
            for x in s3:
                if x['source'] == h:
                    out += [f"{x['record'].split('experiments/results/')[1]} {f} [{x['run']} {x['call']}, header]" for f in x['header_fields']]
            return sorted(set(out))
        want = cls.split(': ', 1)[1]
        for x in s4['invocations']:
            if x['source'] == h and x['cls'] == want:
                out.append(f"{files.get(x['run'], x['run'])} {x['position']} [{x['run']} {x['call']}"
                           f"{', ' + x['identity']['table'] if x.get('identity', {}).get('table') else ''}]")
        return out

    def own_path(m, p):
        """the JSON path of this call's own witness digest in the record that wrote it at execution"""
        r, run, call = rec_of(p), m['run'], m['call']
        if run == 'K22-04 (Dec 14 review)':
            i, arm = call.split('__')
            cand = [f'$.selected_replay[{k}].{arm}.checked_artifact_sha256' for k, x in enumerate(r['selected_replay'])
                    if x['id'] == i and x.get(arm, {}).get('checked_artifact_sha256') == m['digest']]
        elif run == 'K20-21':
            name, j = call.rsplit('_', 1)
            cand = [f'$.rows[{k}].witness_sha256' for k, x in enumerate(r['rows'])
                    if x['name'] == name and x['run'] == int(j) and x.get('witness_sha256') == m['digest']]
        elif run == 'cnf-opus-dec16-noon':
            cand = [f'$[{k}].proof_sha256' for k, x in enumerate(r) if x['id'] == call and x['proof_sha256'] == m['digest']]
        else:
            sha, arm = call[:64], call[64:].split('.')[0]
            cand = [f'$.cold_runs[{k}].arms.{arm}.artifact_sha256' for k, x in enumerate(r['cold_runs'])
                    if x['sha256'] == sha and x['arms'].get(arm, {}).get('artifact_sha256') == m['digest']]
        assert len(cand) == 1, (run, call, cand)
        return cand[0]

    # qualifying positions
    qpos = defaultdict(list)
    for p in t08:
        qpos[p['source']].append(p)

    # retained limits
    misses = {m['source']: m['category'] for m in p8['misses']}
    assert len(p8['misses']) == 41
    timeout_only = set(noon['timeout_only'])
    assert timeout_only == set(s8['timeout_files']['originals'])
    unsupported = Counter(r['source'] for r in t02 if not r['roles'])
    assert sum(unsupported.values()) == 30

    rows = []
    for h in sorted(orig, key=lambda x: (l22[x]['w6_id'] or l22[x]['x253_id'] or x)):
        o, l = orig[h], l22[h]
        cls = strongest(h)
        q = qpos.get(h, [])
        timing = sorted({p['timing'] for p in q})
        notes = []
        if h in moved and moved[h] == '02830':
            notes.append('U24-01: producing-row digest only in two K20-20 calls over 10 s; its qualifying calls (S19-02 lines 21-23) rely on a pre-call table check')
        if h == u04['source']:
            notes.append('U24-04: witness digest from the untimed Dec 14 review certificate 1798322b; the timed calls produced certificate 2d34805d, hashed later')
        if h in moved and moved[h] != '02830':
            notes.append('U24-01 / T24-08: input digest in the qualifying K20-20 final event')
        rows.append(dict(
            id=l['w6_id'] or l['x253_id'] or h[:16], source=h, verdict=o['verdict'], replay='replayed (noon review, Dec 24)',
            l22_04_label=l['verified'], timed=bool(q), timing=timing[0] if timing else None,
            qualifying_class=u05[h]['qualifying'] if q else None,
            qualifying_records=sorted(p['position'] for p in q),
            strongest_class=cls, strongest_records=strongest_links(h, cls),
            input_digest_location_u24_03=u03[h]['strongest_referenced'],
            x251_miss=misses.get(h), timeout_only=h in timeout_only, unsupported_join_positions=unsupported.get(h, 0),
            invocations=o['invocations'], notes=notes))
    assert len(rows) == 312

    # checks
    v = Counter(r['verdict'] for r in rows)
    assert v == {'SAT': 169, 'UNSAT': 143}
    part = defaultdict(Counter)
    for r in rows:
        part[r['strongest_class']][r['verdict']] += 1
    part = {k: dict(total=sum(c.values()), SAT=c['SAT'], UNSAT=c['UNSAT']) for k, c in sorted(part.items())}
    ev = js('cnf-opus-dec24-evening-review/audit.json')['input_rows']['counts']['all_312']['all_events']
    assert part['input digest: producing row'] == ev['producing row'] and part['neither: table + check'] == ev['table + check']
    s8i = s8['identification_per_original']
    for k in part:
        if k not in ('input digest: producing row', 'neither: table + check'):
            assert part[k] == s8i[k], k
    timed = [r for r in rows if r['timed']]
    assert Counter(r['verdict'] for r in timed) == {'SAT': 123, 'UNSAT': 92}
    assert Counter(r['qualifying_class'] for r in timed) == {'worker digest in its witness, measured later': 199,
                                                             'pre-call table and check': 10, 'digest in own row': 6}
    assert sum(len(r['qualifying_records']) for r in rows) == 282
    assert all(r['strongest_records'] for r in rows), [r['id'] for r in rows if not r['strongest_records']][:5]
    mc = Counter(r['x251_miss'] for r in rows if r['x251_miss'])
    assert mc == {'qualifying timing (in the 215)': 12, 'other completed evidence': 5, 'files only after timeouts': 2}
    assert {r['source'] for r in rows if r['x251_miss'] == 'files only after timeouts'} == timeout_only
    outside = Counter(m['category'] for m in p8['misses'] if m['source'] not in orig)
    assert outside == {'unavailable (no checked file)': 22}
    as9 = u02['as9']
    assert as9['rows'] == 72 and as9['certified'] == 60 and as9['inputs_certified'] == 10 and as9['inputs_in_312'] == 0
    assert sum(r['unsupported_join_positions'] for r in rows) == 30

    summary = dict(
        originals=dict(v), timed=dict(Counter(r['verdict'] for r in timed)), strongest_partition=part,
        qualifying_partition=dict(Counter(r['qualifying_class'] for r in timed)),
        qualifying_positions=282, timing=dict(Counter(r['timing'] for r in timed)),
        retained=dict(
            unsupported_joins=dict(positions=30, originals=len(unsupported), note='T19-23 25 and K20-20 5: no indexed witness of their own run'),
            x251_misses=dict(total=41, in_312=dict(mc), outside_312=dict(outside)),
            timeout_only=sorted(r['id'] for r in rows if r['timeout_only']),
            as9=dict(rows=72, certified=60, inputs=10, where='t19-15-23/run.json $.T19-15', in_312=0,
                     note='generated inputs with no source digest; no replay credit')),
        controls=dict(c02830=[r['notes'] for r in rows if r['id'] == '02830'][0],
                      c02582=[r['notes'] for r in rows if r['id'] == '02582'][0]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'archive_table.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1, sort_keys=True) + '\n')
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    cols = ['id', 'source', 'verdict', 'replay', 'timed', 'timing', 'qualifying_class', 'qualifying_records',
            'first_qualifying_record', 'strongest_class', 'strongest_records', 'first_strongest_record',
            'input_digest_location_u24_03', 'x251_miss', 'timeout_only', 'unsupported_join_positions', 'notes']
    w.writerow(cols)
    for r in rows:
        w.writerow([r['id'], r['source'], r['verdict'], r['replay'], r['timed'], r['timing'] or '', r['qualifying_class'] or '',
                    len(r['qualifying_records']), (r['qualifying_records'] or [''])[0], r['strongest_class'],
                    len(r['strongest_records']), r['strongest_records'][0], r['input_digest_location_u24_03'],
                    r['x251_miss'] or '', r['timeout_only'], r['unsupported_join_positions'], ' | '.join(r['notes'])])
    (OUT / 'archive_table.csv').write_text(buf.getvalue())
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
