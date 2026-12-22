"""L22-02: the later witness joins behind the twelve fitting originals, traced to inventory and deposit.
The 13 sets are K22-05's fitting calls grouped by (source, witness roles and digests), with the roles taken from H22-01.
For every digest of a set (source and witness) the script lists, as separate records:
  inventories   every later record that names the digest for a call: D20-01 inventory rows (run, id, arm, files),
                D20-02 r1902-receipts rows, D20-03 repeat / archive files, D20-05 replay-index units (per-call paths),
                D20-10 original / rerun files (with the recorded mtime), F21-04 trials (with first_measured);
  deposit       the D21-01 manifest object with that sha256 and its units, and the bytes: the objects.tar.gz member
                named by the digest, a member of cnf-opus-dec14-review/source-witnesses.tar.gz (J22-07's location of
                02582's source) or a cnf-opus-dec17-review/evidence gzip file, each hashed after reading;
  receipt       whether the call's own raw receipt row names the digest (L22-01).
Identical bytes reused across calls: the units that the deposit and the inventories assign to one digest. Direct
execution evidence: a digest in the call's own receipt row. The two are counted apart.
02583's two models and 02401's single call are listed explicitly. Each 02583 model is checked against the exact source
bytes by verifier/verify_model.py (unchanged), run by absolute path under python -I in an empty temporary directory.
Join: unit -> role -> digest over all manifests; a unit whose role resolves to two digests is a conflict and gets no
witness. Tests on copies (nothing tracked is edited): the manifests and the D21-01 objects in reversed order must give
the identical join; one conflicting manifest (a copy of D21-01 that also assigns the other 02583 model to
S19-02/02583__v7k23) must yield a conflict for that unit only, and a copy whose object digest no longer matches its
member bytes must be reported as a byte mismatch.
Output: experiments/results/l22-02-witness-joins/joins.json.
Run from the repository root: python3 -m experiments.claude_l22_02_witness_joins
Written by Opus (Claude Opus 5.5) for todo.md task L22-02.
"""
from collections import Counter, defaultdict
import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'l22-02-witness-joins'
DEP = R / 'd21-01-deposit'
EVID = R / 'cnf-opus-dec17-review/evidence'
DEC14 = R / 'cnf-opus-dec14-review/source-witnesses.tar.gz'
MODEL = Path('verifier/verify_model.py').resolve()


def jl(p):
    return json.loads((R / p).read_bytes())


def unit_of(run, call):
    return f'{run}/{call}'


def manifests():
    """(name, [(unit, role, digest, where)]) for every later record, in a fixed order"""
    out = []
    rows = []
    for i, r in enumerate(jl('d20-01-inventory/inventory.json')['rows']):
        tag = f"{r['id']}__{r['arm']}"
        for role, f in r['files'].items():
            rows.append((unit_of(r['run'], tag), role, f['sha256'], f'$.rows[{i}].files.{role}'))
    out.append(('D20-01 inventory', rows))
    rows = []
    for i, r in enumerate(jl('d20-02-r1902-receipts/run.json')['rows']):
        tag = f"{r['id']}_p{r['pair']}_{r['arm']}"
        for role, f in r['files'].items():
            rows.append((unit_of('R19-02', tag), role, f['sha256'], f'$.rows[{i}].files.{role}'))
    out.append(('D20-02 r1902-receipts', rows))
    rows = []
    for i, r in enumerate(jl('d20-03-witness-identity/run.json')['rows']):
        tag = f"{r['id']}_p{r['pair']}_{r['arm']}"
        for side, unit in (('repeat', unit_of('D17-01', tag)), ('archive', unit_of('Dec 17 evidence', f"{r['id']}__{r['arm']}"))):
            if isinstance(r.get(side), dict) and r[side].get('sha256'):
                role = 'model.json' if 'model' in r[side]['file'] else 'cert.json'
                rows.append((unit, role, r[side]['sha256'], f"$.rows[{i}].{side} ({r[side]['file']})"))
    out.append(('D20-03 witness identity', rows))
    rows = []
    for i, u in enumerate(jl('d20-05-replay-index/index.json')['units']):
        for role, f in u['files'].items():
            rows.append((unit_of(u['run'], u['tag']), role, f['sha256'], f"$.units[{i}].files.{role} ({f['path']})"))
    out.append(('D20-05 replay index', rows))
    rows = []
    for i, r in enumerate(jl('d20-10-t1924-links/run.json')['s19_07']):
        for side, run in (('original', 'S19-07'), ('rerun', 'T19-24-S19-07')):
            for role, f in ((r.get(side) or {}).get('files') or {}).items():
                rows.append((unit_of(run, f"{r['id']}__{r['arm']}"), role, f['sha256'],
                             f"$.s19_07[{i}].{side}.files.{role} (mtime {f.get('mtime')})"))
    out.append(('D20-10 T19-24 links', rows))
    rows = []
    for o in jl('f21-04-original-inventory/inventory.json')['originals']:
        for t in o['trials']:
            for role, w in t['witnesses'].items():
                rows.append((unit_of(t['run'], t['call']), role, w['sha256'], f"trial {t['deposit']} ({w.get('first_measured')})"))
    out.append(('F21-04 original inventory', rows))
    return out


def deposit_rows(man):
    return [(u, role, o['sha256'], f'$.objects[{i}]') for i, o in enumerate(man['objects']) for role in o['roles'] for u in o['units']]


def join(named):
    """unit -> role -> {digest: [(manifest, where)]}; order of manifests and rows must not matter"""
    j = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for name, rows in named:
        for u, role, d, where in rows:
            j[u][role][d].append((name, where))
    return {u: {role: dict(status='single' if len(ds) == 1 else 'conflict', digests={d: sorted(v) for d, v in sorted(ds.items())})
                for role, ds in sorted(roles.items())} for u, roles in sorted(j.items())}


def resolved(j):
    """the join without row positions: unit -> role -> (status, {digest: sorted manifest names})"""
    return {u: {role: (v['status'], {d: sorted(n for n, _ in w) for d, w in v['digests'].items()}) for role, v in rl.items()} for u, rl in j.items()}


def stored_bytes(man):
    out, mismatch = {}, []
    with tarfile.open(DEP / 'objects.tar.gz') as tf:
        for m in tf.getmembers():
            if m.isfile():
                b = tf.extractfile(m).read()
                out[m.name] = (str(DEP / 'objects.tar.gz') + ':' + m.name, b)
                if sha256(b).hexdigest() != m.name:
                    mismatch.append(m.name)
    with tarfile.open(DEC14) as tf:                  # J22-07's location of 02582's source (Dec 14 review deposit)
        for m in tf.getmembers():
            if m.isfile():
                b = tf.extractfile(m).read()
                out.setdefault(sha256(b).hexdigest(), (str(DEC14) + ':' + m.name, b))
    for p in sorted(EVID.glob('*.gz')):
        b = gzip.decompress(p.read_bytes())
        out.setdefault(sha256(b).hexdigest(), (str(p), b))
    listed = {o['sha256'] for o in man['objects']}
    return out, mismatch, sorted(listed - {n for n in out if out[n][0].startswith(str(DEP))})


def check_model(src, model):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'w.cnf').write_bytes(src)
        (Path(tmp) / 'w.model.json').write_bytes(model)
        p = subprocess.run([sys.executable, '-I', str(MODEL), str(Path(tmp) / 'w.model.json')], cwd=tmp, capture_output=True, text=True, timeout=600)
    return dict(exit=p.returncode, last=p.stdout.strip().splitlines()[-1] if p.stdout.strip() else None, stderr=p.stderr.strip()[-300:])


def main():
    k05 = jl('k22-05-x251-misses/misses.json')['rows']
    h01 = {(r['run'], r['call']): r for r in jl('h22-01-execution-digests/ledger.json')['rows']}
    l01 = {(r['run'], r['call']): r for r in jl('l22-01-receipt-reread/reread.json')['calls']}
    man = jl('d21-01-deposit/manifest.json')
    named = manifests() + [('D21-01 deposit manifest', deposit_rows(man))]
    joined = join(named)
    blobs, member_mismatch, listed_without_member = stored_bytes(man)
    sets = defaultdict(list)
    for r in k05:
        for c in r['calls']:
            if c['fits']:
                roles = tuple(sorted((k, v['sha256']) for k, v in h01[(c['run'], c['call'])]['roles'].items()))
                sets[(r['w6_id'], r['source'], roles)].append(unit_of(c['run'], c['call']))
    assert len(sets) == 13
    by_digest = defaultdict(set)
    for u, roles in joined.items():
        for role, v in roles.items():
            for d in v['digests']:
                by_digest[d].add(u)
    out = []
    for (wid, src, roles), fit_units in sorted(sets.items()):
        dig = dict(roles, cnf=src)
        per = {}
        for role, d in sorted(dig.items()):
            units = sorted(by_digest[d])
            recs = [dict(manifest=name, unit=u, where=w) for name, rows in named for u, rl, dd, w in rows if dd == d]
            obj = next((dict(index=i, units=o['units'], roles=o['roles'], bytes=o['bytes']) for i, o in enumerate(man['objects']) if o['sha256'] == d), None)
            per[role] = dict(digest=d, units_naming_digest=units, records=recs, records_by_manifest=dict(Counter(x['manifest'] for x in recs)),
                             d21_01_object=obj, stored_at=blobs[d][0] if d in blobs else None,
                             stored_bytes_match=d in blobs and sha256(blobs[d][1]).hexdigest() == d)
        receipts = {u: {role: l01[tuple(u.split('/', 1))]['hashes']['witness_in_row'].get(role, False) if role != 'cnf'
                        else l01[tuple(u.split('/', 1))]['hashes']['source_in_row'] for role in dig} for u in fit_units}
        conflicts = {u: {role: v for role, v in joined.get(u, {}).items() if v['status'] == 'conflict'} for u in fit_units}
        wit_units = set.intersection(*(set(per[r]['units_naming_digest']) for r in dict(roles)))
        out.append(dict(w6_id=wid, source=src, witness=dict(roles), fitting_calls=sorted(fit_units),
                        units_with_same_witness_bytes=sorted(wit_units), reused_across_units=len(wit_units),
                        fitting_units_in_join={u: {role: joined.get(u, {}).get(role, {}).get('status') for role in dig} for u in fit_units},
                        conflicts={u: c for u, c in conflicts.items() if c},
                        receipt_names_digest=receipts, digests=per))
    # explicit cases
    m583 = [r for r in out if r['w6_id'] == '02583']
    src583 = blobs[m583[0]['source']][1]
    models583 = []
    for r in m583:
        (role, d), = r['witness'].items()
        models583.append(dict(model=d, fitting_calls=r['fitting_calls'], units=r['units_with_same_witness_bytes'],
                              verify_model_own_source=check_model(src583, blobs[d][1])))
    a, b = (json.loads(blobs[x['model']][1]) for x in models583)
    diff = sorted(set(a['true']) ^ set(b['true']))
    s401, = [r for r in out if r['w6_id'] == '02401']
    explicit = {'02583': dict(models=models583, same_cnf_sha256=a['cnf_sha256'] == b['cnf_sha256'] == m583[0]['source'],
                              variables_assigned_differently=len(diff), units_with_either_model=sorted(set(models583[0]['units']) | set(models583[1]['units']))),
                '02401': dict(fitting_calls=s401['fitting_calls'], units_with_same_witness_bytes=s401['units_with_same_witness_bytes'],
                              records=s401['digests'][next(iter(s401['witness']))]['records'],
                              receipt_names_digest=s401['receipt_names_digest'])}
    # tests on copies
    tests = []
    rev = [(n, list(reversed(rows))) for n, rows in reversed(named[:-1])]
    man_r = copy.deepcopy(man)
    man_r['objects'].reverse()
    rev.append(('D21-01 deposit manifest', deposit_rows(man_r)))
    tests.append(dict(test='manifests and deposit objects in reversed order', ok=resolved(join(rev)) == resolved(joined)))
    man_c = copy.deepcopy(man)
    target = 'S19-02/02583__v7k23'
    holder = next(m['model'] for m in models583 if target in m['units'])
    other = next(o for o in man_c['objects'] if o['sha256'] in {m['model'] for m in models583} - {holder})
    other['units'] = other['units'] + [target]
    jc = resolved(join(named[:-1] + [('D21-01 deposit manifest', deposit_rows(man_c))]))
    rj = resolved(joined)
    changed = sorted(u for u in jc if jc[u] != rj.get(u))
    tests.append(dict(test=f'conflicting manifest copy: one 02583 model also assigned to {target}',
                      conflicting_units=sorted(u for u, rl in jc.items() for v in rl.values() if v[0] == 'conflict'),
                      changed_units=changed, ok=changed == [target] and jc[target]['model.json'][0] == 'conflict'))
    man_m = copy.deepcopy(man)
    obj = next(o for o in man_m['objects'] if o['sha256'] == s401['witness']['model.json'])
    obj['sha256'] = '0' * 64
    bad = [o['sha256'] for o in man_m['objects'] if o['sha256'] not in blobs or sha256(blobs[o['sha256']][1]).hexdigest() != o['sha256']]
    tests.append(dict(test="manifest copy with 02401's model digest replaced (member bytes unchanged)", unmatched_objects=bad, ok=bad == ['0' * 64]))
    assert all(t['ok'] for t in tests), tests
    assert all(m['verify_model_own_source']['exit'] == 0 for m in models583), models583
    all_conf = sorted(u for u, rl in joined.items() for v in rl.values() if v['status'] == 'conflict')
    summ = dict(
        sets=len(out), originals=len({r['w6_id'] for r in out}), fitting_calls=sum(len(r['fitting_calls']) for r in out),
        manifests={n: len(rows) for n, rows in named},
        witness_bytes_stored=sum(all(r['digests'][k]['stored_bytes_match'] for k in r['witness']) for r in out),
        source_bytes_stored=sum(r['digests']['cnf']['stored_bytes_match'] for r in out),
        stored_at=dict(Counter(r['digests'][k]['stored_at'].split(':')[0] for r in out for k in r['witness'])),
        source_stored_at=dict(Counter(r['digests']['cnf']['stored_at'].split(':')[0] for r in out)),
        source_in_d21_01_manifest=sum(bool(r['digests']['cnf']['d21_01_object']) for r in out),
        witness_in_d21_01_manifest=sum(all(r['digests'][k]['d21_01_object'] for k in r['witness']) for r in out),
        units_sharing_witness_bytes={r['w6_id'] + ' ' + next(iter(r['witness'].values()))[:8]: r['reused_across_units'] for r in out},
        sets_reused_by_several_units=sum(r['reused_across_units'] > 1 for r in out),
        fitting_calls_whose_receipt_names_witness=sum(any(v for k, v in rr.items() if k != 'cnf') for r in out for rr in r['receipt_names_digest'].values()),
        fitting_calls_whose_receipt_names_source=sum(rr['cnf'] for r in out for rr in r['receipt_names_digest'].values()),
        fitting_calls_with_conflict=sum(len(r['conflicts']) for r in out), units_with_conflict_in_join=all_conf,
        d21_01_member_mismatches=member_mismatch, d21_01_listed_without_member=listed_without_member,
        explicit=explicit, tests=tests)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'joins.json').write_text(json.dumps(dict(summary=summ, sets=out), indent=1) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'explicit'}, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'records'} for k, v in explicit.items()}, indent=1))


if __name__ == '__main__':
    main()
