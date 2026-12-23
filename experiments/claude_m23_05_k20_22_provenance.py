"""M23-05: provenance of K20-22's y2018 timing rows (200 calls, keyed by raw ID only), traced to byte digests without
L22-04 or I22-05.
Per ID every record that ties it to source bytes is read separately:
  work file   E21-01's k20-22-y2018.tar.gz: the run's own work file SCRATCH/k2022/y2018/<id>.cnf, hashed by E21-01 after
              the call; the member bytes are rehashed here and must match E21-01's index;
  witness     the run's certificate / model in the same bundle (written by the run): its cnf_sha256 field is the
              source digest the producer embedded at execution; the witness bytes are rehashed here;
  manifest    the noon C7 audit's original_sample_sha256_via_manifest (fixed before the call), by ID;
  W6 table    x251-php-table/w6/run.jsonl bytes_sha256, by ID (the table K20-22's regenerated W6 sources come from);
  Y20-18      D21-05's index (another run on the same IDs), by ID.
Class per row:
  direct            the work-file bytes are present and rehash to one digest, and the run's witness (if one exists)
                    names the same digest; the ID-keyed records are compared with it and any disagreement is listed;
  unique inferred   no direct bytes; every ID-keyed record that names the ID gives the same single digest;
  ambiguous         no direct bytes and the ID-keyed records disagree, or one record maps the ID to several digests;
  none              nothing names the ID.
A duplicated ID in the K20-22 rows is reported as such and keeps its rows apart (no merge).
Timing per row: worker cpu + checker_cpu (Decimal) against 10, compared with the row's own total and fits_10s.
Fixtures on deep copies: a duplicated K20-22 ID with different readings; a manifest that gives one ID another digest;
the W6 table holding one ID twice with two digests; the work-file member removed for one ID. Each must change only
its own ID.
Output: experiments/results/m23-05-k20-22-provenance/provenance.json.
Run from the repository root: python3 -m experiments.claude_m23_05_k20_22_provenance
Written by Opus (Claude Opus 5.5) for todo.md task M23-05.
"""
from collections import Counter, defaultdict
import copy
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import tarfile

R = Path('experiments/results')
OUT = R / 'm23-05-k20-22-provenance'
LIMIT = Decimal('10')


def load():
    rows = json.loads((R / 'k20-22-replay-cpu/run.json').read_bytes())['y2018']['rows']
    idx = json.loads((R / 'e21-01-timer-deposit/index.json').read_bytes())['k20_22_y2018']
    with tarfile.open(R / 'e21-01-timer-deposit/k20-22-y2018.tar.gz') as tf:
        blobs = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    man = json.loads((R / 'cnf-opus-dec20-c7-audit/audit.json').read_bytes())['original_sample_sha256_via_manifest']
    w6 = [json.loads(l) for l in (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines()]
    y18 = json.loads((R / 'd21-05-y2018-deposit/index.json').read_bytes())['ids']
    return dict(rows=rows, idx=idx, blobs=blobs, man=[(k, v) for k, v in man.items()], w6=[(r['id'], r['bytes_sha256']) for r in w6],
                y18=[(e['id'], e.get('manifest_sha256') or e['files'].get('cnf', {}).get('sha256')) for e in y18])


def multimap(pairs):
    m = defaultdict(set)
    for k, v in pairs:
        if v:
            m[k].add(v)
    return m


def classify(d):
    by_id = defaultdict(list)
    for i, r in enumerate(d['rows']):
        by_id[r['id']].append(i)
    work = defaultdict(list)
    for e in d['idx']:
        work[e['id']].append(e)
    srcs = dict(manifest=multimap(d['man']), w6_table=multimap(d['w6']), y20_18=multimap(d['y18']))
    out = []
    for i, r in enumerate(d['rows']):
        sid = r['id']
        es = work.get(sid, [])
        direct, wit = set(), set()
        for e in es:
            f = e['files'].get('cnf')
            if f and f['sha256'] in d['blobs'] and sha256(d['blobs'][f['sha256']]).hexdigest() == f['sha256']:
                direct.add(f['sha256'])
            for role in ('cert.json', 'model.json'):
                g = e['files'].get(role)
                if g and g['sha256'] in d['blobs'] and sha256(d['blobs'][g['sha256']]).hexdigest() == g['sha256']:
                    try:
                        wit.add(json.loads(d['blobs'][g['sha256']]).get('cnf_sha256'))
                    except ValueError:
                        wit.add('unreadable')
        named = {k: sorted(v.get(sid, set())) for k, v in srcs.items()}
        id_digests = {h for v in named.values() for h in v}
        if len(direct) == 1 and (not wit or wit == direct):
            cls = 'direct'
            digest = next(iter(direct))
        elif direct or wit:
            cls = 'ambiguous'
            digest = None
        elif len(id_digests) == 1 and all(len(v) <= 1 for v in named.values()):
            cls = 'unique inferred'
            digest = next(iter(id_digests))
        elif id_digests:
            cls = 'ambiguous'
            digest = None
        else:
            cls, digest = 'none', None
        disagree = sorted(k for k, v in named.items() if digest and v and v != [digest])
        total = Decimal(str(r['cpu'])) + Decimal(str(r['checker_cpu'])) if isinstance(r.get('checker_cpu'), (int, float)) else None
        out.append(dict(row=i, id=sid, duplicate_id=len(by_id[sid]) > 1, cls=cls, digest=digest, work_file=sorted(direct),
                        witness_cnf_sha256=sorted(x for x in wit if x), id_keyed=named, id_keyed_disagree_with_digest=disagree,
                        result=r['result'], replay=r.get('replay'), cpu=r['cpu'], checker_cpu=r.get('checker_cpu'),
                        total=str(total) if total is not None else None, recorded_total=r.get('total'),
                        fit=total is not None and total <= LIMIT and r['result'] == 'certified',
                        recorded_fits=r.get('fits_10s'), total_matches_record=total is not None and total == Decimal(str(r['total']))))
    return out


def tally(rows):
    return dict(rows=len(rows), distinct_ids=len({r['id'] for r in rows}), duplicate_id_rows=sum(r['duplicate_id'] for r in rows),
                by_class=dict(Counter(r['cls'] for r in rows)), fit=sum(r['fit'] for r in rows),
                fit_by_class=dict(Counter(r['cls'] for r in rows if r['fit'])),
                fit_distinct_digests=len({r['digest'] for r in rows if r['fit'] and r['digest']}),
                id_keyed_disagreements=sum(bool(r['id_keyed_disagree_with_digest']) for r in rows))


def main():
    d = load()
    rows = classify(d)
    base = {(r['row'], r['id']): r for r in rows}

    def fixture(name, mut, target, want):
        c = copy.deepcopy(d)
        mut(c)
        rs = classify(c)
        ch = sorted({r['id'] for r in rs if base.get((r['row'], r['id'])) != r})
        t = [dict(row=r['row'], cls=r['cls'], duplicate_id=r['duplicate_id'], fit=r['fit'], disagree=r['id_keyed_disagree_with_digest'])
             for r in rs if r['id'] == target]
        return dict(fixture=name, target=target, changed_ids=ch, target_rows=t, tally=tally(rs), ok=ch == [target] and want(t, tally(rs)))
    T = '02814'
    U = next(r['id'] for r in rows if r['cls'] == 'direct' and r['fit'] and r['id'] != T)

    def dup(c):
        x = copy.deepcopy(next(r for r in c['rows'] if r['id'] == T))
        x.update(cpu=9.9, total=round(9.9 + x['checker_cpu'], 3), fits_10s=False)
        c['rows'].append(x)

    def man_conflict(c):
        c['man'] = [(k, '0' * 64 if k == T else v) for k, v in c['man']]

    def w6_twice(c):
        c['w6'].append((U, 'f' * 64))
        c['idx'] = [e for e in c['idx'] if e['id'] != U]

    def drop_work(c):
        c['idx'] = [e for e in c['idx'] if e['id'] != U]
    fx = [
        fixture('a K20-22 row duplicated with other readings (cpu 9.9)', dup, T,
                lambda t, s: len(t) == 2 and all(r['duplicate_id'] for r in t) and s['rows'] == 201 and s['distinct_ids'] == 200),
        fixture('manifest gives the ID another digest', man_conflict, T,
                lambda t, s: t[0]['cls'] == 'direct' and t[0]['disagree'] == ['manifest']),
        fixture('W6 table holds the ID twice with two digests, and no work file', w6_twice, U,
                lambda t, s: t[0]['cls'] == 'ambiguous'),
        fixture('work-file member removed for one ID', drop_work, U,
                lambda t, s: t[0]['cls'] == 'unique inferred'),
    ]
    named = lambda sid: next(r for r in rows if r['id'] == sid)
    summ = dict(tally=tally(rows),
                totals_match_records=sum(r['total_matches_record'] for r in rows),
                fit_matches_recorded_fits=sum(r['fit'] == r['recorded_fits'] for r in rows),
                not_fit=[dict(id=r['id'], total=r['total'], cls=r['cls']) for r in rows if not r['fit']],
                named_rows={sid: {k: named(sid)[k] for k in ('cls', 'digest', 'result', 'replay', 'cpu', 'checker_cpu', 'total', 'fit', 'witness_cnf_sha256', 'id_keyed')}
                            for sid in ('01257', '02780')},
                id_keyed_records=dict(manifest=len(d['man']), w6_table=len(d['w6']), y20_18=len(d['y18'])),
                w6_ids_with_several_digests=sum(len(v) > 1 for v in multimap(d['w6']).values()),
                work_file_entries=len(d['idx']), work_file_members=len(d['blobs']),
                e21_01_bindings=dict(Counter(f"{role}: {f['binding']}; mtime before results commit {f['mtime_before_results_commit']}"
                                             for e in d['idx'] for role, f in sorted(e['files'].items()))),
                e21_01_missing=dict(Counter(m for e in d['idx'] for m in e['missing'])),
                y20_18_recorded_for_named={sid: next((e for e in json.loads((R / 'd21-05-y2018-deposit/index.json').read_bytes())['ids'] if e['id'] == sid), {}).get('recorded_result')
                                           for sid in ('01257', '02780')},
                fixtures_ok=sum(f['ok'] for f in fx))
    assert all(f['ok'] for f in fx), fx
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'provenance.json').write_text(json.dumps(dict(summary=summ, fixtures=fx, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for f in fx:
        print(f['ok'], f['fixture'], f['changed_ids'], f['target_rows'])


if __name__ == '__main__':
    main()
