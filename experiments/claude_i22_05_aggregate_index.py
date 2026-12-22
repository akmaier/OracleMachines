"""I22-05: the 305-input aggregate as a downloadable index, extending H22-02 by reference (records only, no copies).
Stages, all keyed by the full sha256 of the original CNF:
  255  H22-02's credited originals (crosswalk.json rows with a non-timeout record; each supporting record referenced by
       its index in that row and repeated with its evidence, run, call, verifier, verdict and role digests);
  297  + the X253 inputs with a replayed bundle in the two December 16 archives (I22-02's ledger: archive, member,
       format, role digests; verifier verify_model / v11 and the review's result from checked.json);
  305  + the X253 inputs with a raw RUP proof only (cnf-opus-dec16-noon proofs: paths, digests, check_saved.py result).
Deposit paths: every role digest is located in tracked storage -- members of the 15 tracked experiments/results/*.tar.gz
(member bytes hashed here), E21-06's per-file locations and cnf-opus-dec21-review/replayed.json's locations (each file
hashed here; .gz decompressed) -- and listed as path!member; nothing is copied. Digests with no tracked location are
listed. Exclusions are kept as rows of their own: the two timeout-only originals (02498, 02902) and every call without
a witness file (02780's 'timeout, no file' record). W6 intersections (y3-identity-join w6 panel): per stage, per label,
X251's 41 misses, the X253 inputs, and the exclusions.
Output: experiments/results/i22-05-aggregate-index/index.json and index.csv (one line per original, 305 + 2).
Run from the repository root: python3 -m experiments.claude_i22_05_aggregate_index
Written by Opus (Claude Opus 5.5) for todo.md task I22-05.
"""
from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'i22-05-aggregate-index'
EXPECT = {255: (125, 130), 297: (164, 133), 305: (164, 141)}


def h(b):
    return sha256(b).hexdigest()


def jl(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def js(p):
    return json.loads((R / p).read_bytes())


def locations(wanted):
    loc = {}
    tars = subprocess.run(['git', 'ls-files', 'experiments/results/*.tar.gz'], capture_output=True, text=True, check=True).stdout.split()
    for p in sorted(tars):
        with tarfile.open(p) as tf:
            for m in tf.getmembers():
                if m.isfile():
                    d = h(tf.extractfile(m).read())
                    if d in wanted:
                        loc.setdefault(d, set()).add(f'{p}!{m.name}')
    files = set()
    for r in js('e21-06-evidence-ledger/ledger.json')['rows']:
        for f in r['files'].values():
            if '!' not in f['location']:
                files.add(f['location'])
    files |= set(js('cnf-opus-dec21-review/replayed.json')['locations'].values())
    for f in sorted(files):
        p = Path(f) if Path(f).exists() else R / f
        if p.exists():
            b = p.read_bytes()
            for x in {b, gzip.decompress(b)} if p.suffix == '.gz' else {b}:
                if h(x) in wanted:
                    loc.setdefault(h(x), set()).add(str(p))
    for p in sorted((R / 'cnf-opus-dec16-noon/proofs').iterdir()):
        b = p.read_bytes()
        d = h(gzip.decompress(b)) if p.suffix == '.gz' else h(b)
        if d in wanted:
            loc.setdefault(d, set()).add(str(p) + (' (gzip)' if p.suffix == '.gz' else ''))
    return {d: sorted(v) for d, v in loc.items()}


def main():
    cw = js('h22-02-crosswalk/crosswalk.json')
    rows = {r['source']: r for r in cw['rows']}
    led = js('i22-02-format-ledger/ledger.json')
    checked = {(c['id'], c['archive'], c['member']): c for c in js('cnf-opus-dec22-morning-review/checked.json')['candidates']}
    audit = {r['id']: r for r in jl('cnf-opus-dec16-noon/proof-audit.jsonl')}
    pchk = {r['id']: r for r in js('cnf-opus-dec16-noon/proof-checks.json')}
    man = {r['sha256']: r for r in jl('x253-heldout13/j3/run.jsonl')}
    w6 = {r['byte_sha256']: r for r in jl('y3-identity-join/sources.jsonl') if r['panel'] == 'w6'}
    misses = {r['bytes_sha256'] for r in jl('x251-php-table/w6/run.jsonl') if r['v7k17']['result'] == 'timeout'}
    index = {}
    for s, r in rows.items():
        refs = [dict(ref=f'h22-02-crosswalk/crosswalk.json#source={s}&supporting={i}', evidence=t['evidence'], run=t['run'], call=t['call'],
                     status=t['status'], timeout=t['timeout'], historical=t['historical'], verifier=t['verifier'], result=t['verdict'],
                     roles=t['roles']) for i, t in enumerate(r['supporting'])]
        index[s] = dict(source=s, label=r['label'], stage=255 if r['credit'] == 'credited' else 'excluded: timeout only', refs=refs)
    for c in led:
        s = c['original_sha256']
        roles = {'cnf': c['source_sha256'], ('model.json' if c['kind'] == 'model' else 'cert.json'): c['witness_sha256']}
        if c['proof_sha256']:
            roles['rup'] = c['proof_sha256']
        k = checked[(c['id'], c['archive'], c['member'])]
        ref = dict(ref=f"i22-02-format-ledger/ledger.json#id={c['id']}&member={c['member']}", evidence='X253 archive bundle (H22-04 / review)',
                   run=Path(c['archive']).parent.name, call=c['member'], status='historical witness', timeout=False, historical=True,
                   verifier='verify_model' if c['kind'] == 'model' else 'v11', result=f"accepted ({k['format']}; review verify_archives.py)",
                   roles=roles)
        e = index.setdefault(s, dict(source=s, label=k['verdict'], stage=297, refs=[]))
        assert e['label'] == k['verdict']
        e['refs'].append(ref)
    for sid, a in audit.items():
        s = a['sha256']
        p = pchk[sid]
        ok = p['positive'] and p['sat_control_rejected'] and p['bare_empty_rejected']
        ref = dict(ref=f'cnf-opus-dec16-noon/proof-audit.jsonl#id={sid}', evidence='X253 raw RUP proof (dec16-noon)', run='cnf-opus-dec16-noon',
                   call=sid, status='historical proof', timeout=False, historical=True, verifier='check_saved.py (verify_certificate.check_rup)',
                   result='positive; SAT subset and bare empty rejected' if ok else 'failed', roles={'cnf': s, 'rup': a['proof_sha256']})
        e = index.setdefault(s, dict(source=s, label='UNSAT', stage=305, refs=[]))
        assert e['label'] == 'UNSAT'
        e['refs'].append(ref)
    wanted = {d for e in index.values() for r in e['refs'] for d in r['roles'].values()}
    loc = locations(wanted)
    for e in index.values():
        for r in e['refs']:
            r['deposits'] = {role: loc.get(d, []) for role, d in r['roles'].items()}
        e.update(w6_id=w6[e['source']]['id'] if e['source'] in w6 else None, x253_id=man[e['source']]['id'] if e['source'] in man else None,
                 x251_miss=e['source'] in misses,
                 witness_refs=sum(len(r['roles']) > 1 and not r['timeout'] for r in e['refs']),
                 no_file_calls=[r['call'] for r in e['refs'] if len(r['roles']) == 1])
    cum = {}
    for st in (255, 297, 305):
        sel = [e for e in index.values() if isinstance(e['stage'], int) and e['stage'] <= st]
        cum[st] = dict(total=len(sel), SAT=sum(e['label'] == 'SAT' for e in sel), UNSAT=sum(e['label'] == 'UNSAT' for e in sel),
                       w6=sum(e['w6_id'] is not None for e in sel), w6_SAT=sum(e['w6_id'] is not None and e['label'] == 'SAT' for e in sel),
                       w6_UNSAT=sum(e['w6_id'] is not None and e['label'] == 'UNSAT' for e in sel),
                       x251_misses=sum(e['x251_miss'] for e in sel), x253=sum(e['x253_id'] is not None for e in sel),
                       w6_and_x253=sum(e['w6_id'] is not None and e['x253_id'] is not None for e in sel),
                       matches_review=(sum(e['label'] == 'SAT' for e in sel), sum(e['label'] == 'UNSAT' for e in sel)) == EXPECT[st])
    excl = [e for e in index.values() if not isinstance(e['stage'], int)]
    no_file = [(e['source'], e['w6_id'], c) for e in index.values() for c in e['no_file_calls']]
    unlocated = sorted({(role, d) for e in index.values() for r in e['refs'] for role, d in r['roles'].items() if not loc.get(d)})
    unlocated_by_ev = Counter(r['evidence'] for e in index.values() for r in e['refs'] if any(not loc.get(d) for d in r['roles'].values()))
    summ = dict(originals_indexed=len(index), stages=dict(Counter(str(e['stage']) for e in index.values())), cumulative=cum,
                exclusions=dict(timeout_only=[(e['source'], e['w6_id'], e['label'], len(e['refs'])) for e in excl],
                                calls_without_witness_file=no_file,
                                calls_without_file_on_credited=[x for x in no_file if index[x[0]]['stage'] == 255]),
                w6=dict(panel=len(w6), in_aggregate=cum[305]['w6'], excluded_in_w6=sum(e['w6_id'] is not None for e in excl),
                        added_after_255=cum[305]['w6'] - cum[255]['w6'], x253_in_w6=cum[305]['w6_and_x253']),
                refs=sum(len(e['refs']) for e in index.values()), role_digests=len(wanted),
                role_digests_located=len(wanted) - len({d for _, d in unlocated}),
                unlocated=dict(n=len({d for _, d in unlocated}), by_role=dict(Counter(r for r, _ in unlocated)), by_evidence=dict(unlocated_by_ev)),
                multi_location_digests=sum(len(v) > 1 for v in loc.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    order = sorted(index.values(), key=lambda e: (str(e['stage']), e['source']))
    (OUT / 'index.json').write_text(json.dumps(dict(summary=summ, unlocated=unlocated, rows=order), indent=1) + '\n')
    with open(OUT / 'index.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['source', 'stage', 'label', 'w6_id', 'x253_id', 'x251_miss', 'refs', 'witness_refs', 'evidence', 'verifiers', 'first_witness_deposit'])
        for e in order:
            first = next((d[0] for r in e['refs'] if not r['timeout'] for role, d in r['deposits'].items() if role != 'cnf' and d), '')
            w.writerow([e['source'], e['stage'], e['label'], e['w6_id'] or '', e['x253_id'] or '', int(e['x251_miss']), len(e['refs']), e['witness_refs'],
                        ';'.join(sorted({r['evidence'] for r in e['refs']})), ';'.join(sorted({r['verifier'] for r in e['refs']})), first])
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
