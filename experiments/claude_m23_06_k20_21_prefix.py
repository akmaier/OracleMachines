"""M23-06: K20-21's prefix joins audited. K20-21 names each source by a 16-hex prefix ('name'); its rows join to full
digests only through that prefix.
Uniqueness of each prefix, checked separately in:
  manifest   r19-08-skyscrapers9/manifest.json (R19-08's four n = 9 members; the run's declared source list);
  archive    every tracked file at the pin 84c63e0b7 (git grep <pin>) and every member name
             and member body of the tracked .tar.gz / .tgz archives: all distinct 64-hex digests starting with the prefix.
Per receipt (12 rows): the row's witness_sha256 (recorded at execution) against the witness bytes in E21-01's k20-21
bundle (rehashed here); the witness's cnf_sha256 against the manifest digest; the source work file's digest against the
manifest; for a certificate, its named proof sidecar (field 'proof'), whether that member exists, and its digest; the
required components (model: cnf + model.json; certificate: cnf + cert.json + the named proof) present or missing; and
which digests were recorded at execution, fixed before the call (manifest) or first measured afterwards (E21-01).
Timing per receipt: worker cpu + checker_cpu (Decimal) against 10 and the row's own total.
Inert collision: a copy of the manifest with one extra member whose digest shares a prefix (different full digest);
the join must turn ambiguous for that prefix only, and a join over a copy of the 312-original selection with the same
extra digest must also turn ambiguous.
Output: experiments/results/m23-06-k20-21-prefix/prefix.json.
Run from the repository root: python3 -m experiments.claude_m23_06_k20_21_prefix
Written by Opus (Claude Opus 5.5) for todo.md task M23-06.
"""
from collections import Counter, defaultdict
import copy
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'm23-06-k20-21-prefix'
LIMIT = Decimal('10')
PIN = '84c63e0b7'   # this row's base; the archive search reads the tree at this commit
SELF = ('experiments/claude_m23_06_k20_21_prefix.py', 'experiments/results/m23-06-k20-21-prefix/', 'research/opus-results/2026-12-23-M23-06')


def git(*a, binary=False):
    return subprocess.run(['git', *a], capture_output=True, text=not binary, check=True).stdout


def join(prefix, digests):
    hits = sorted({d for d in digests if d.startswith(prefix)})
    return dict(state='unique' if len(hits) == 1 else 'absent' if not hits else 'ambiguous', digests=hits)


def archive_scan(prefixes):
    rx = re.compile(r'(' + '|'.join(prefixes) + r')[0-9a-f]{48}(?![0-9a-f])')
    found = defaultdict(lambda: defaultdict(set))
    out = git('grep', '-I', '-oE', '(' + '|'.join(prefixes) + ')[0-9a-f]{48}', PIN)
    for line in out.splitlines():
        path, d = line[len(PIN) + 1:].rsplit(':', 1)
        if path.startswith(SELF) or len(d) != 64:
            continue
        found[d[:16]][d].add(path)
    for a in git('ls-tree', '-r', '--name-only', PIN).splitlines():
        if not a.endswith(('.tar.gz', '.tgz')) or a.startswith(SELF):
            continue
        with tarfile.open(fileobj=io.BytesIO(git('show', f'{PIN}:{a}', binary=True))) as tf:
            for m in tf.getmembers():
                for mm in rx.finditer(m.name):
                    found[mm.group(1)][mm.group(0)].add(f'{a}!{m.name} (name)')
                if m.isfile():
                    b = tf.extractfile(m).read()
                    h = sha256(b).hexdigest()
                    if h[:16] in prefixes:
                        found[h[:16]][h].add(f'{a}!{m.name} (bytes)')
                    for mm in rx.finditer(b.decode('latin-1')):
                        found[mm.group(1)][mm.group(0)].add(f'{a}!{m.name} (body)')
    return {p: {d: sorted(v) for d, v in sorted(found[p].items())} for p in prefixes}


def main():
    pin = git('rev-parse', PIN).strip()
    rows = json.loads((R / 'k20-21-r1908-fresh/run.json').read_bytes())['rows']
    man = json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())
    idx = {e['tag']: e for e in json.loads((R / 'e21-01-timer-deposit/index.json').read_bytes())['k20_21']}
    with tarfile.open(R / 'e21-01-timer-deposit/k20-21.tar.gz') as tf:
        blobs = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    prefixes = sorted({r['name'] for r in rows})
    man_d = [m['sha256'] for m in man]
    sel = [r['source'] for r in json.loads((R / 'l22-04-selection-reconcile/selection.json').read_bytes())['rows']]
    arch = archive_scan(prefixes)
    pref = {p: dict(manifest=join(p, man_d), selection_312=join(p, sel), archive=dict(distinct_digests=len(arch[p]), digests={d: len(v) for d, v in arch[p].items()},
                                                                                       state='unique' if len(arch[p]) == 1 else 'absent' if not arch[p] else 'ambiguous'))
            for p in prefixes}
    full = {p: pref[p]['manifest']['digests'][0] for p in prefixes if pref[p]['manifest']['state'] == 'unique'}
    recs = []
    for r in rows:
        tag = f"{r['name']}_{r['run']}"
        e = idx.get(tag)
        files = e['files'] if e else {}
        wrole = next((k for k in ('model.json', 'cert.json') if k in files), None)
        wb = blobs.get(files[wrole]['sha256']) if wrole else None
        wobj = json.loads(wb) if wb else {}
        proof_name = wobj.get('proof') if wrole == 'cert.json' else None
        rup = files.get('rup')
        rb = blobs.get(rup['sha256']) if rup else None
        cnf = files.get('cnf')
        cb = blobs.get(cnf['sha256']) if cnf else None
        need = ['cnf', wrole] + (['proof'] if wrole == 'cert.json' else [])
        have = dict(cnf=cb is not None and sha256(cb).hexdigest() == cnf['sha256'],
                    **{wrole: wb is not None and sha256(wb).hexdigest() == files[wrole]['sha256']} if wrole else {},
                    **(dict(proof=rb is not None and sha256(rb).hexdigest() == rup['sha256'] and bool(proof_name)) if wrole == 'cert.json' else {}))
        total = Decimal(str(r['cpu'])) + Decimal(str(r['checker_cpu']))
        recs.append(dict(
            tag=tag, prefix=r['name'], kind=r['kind'], result=r['result'], replay=r['replay'],
            source=full.get(r['name']), witness_role=wrole,
            witness_recorded_at_execution=r.get('witness_sha256'),
            witness_bundle_rehash=sha256(wb).hexdigest() if wb else None,
            witness_matches_execution_record=bool(wb) and sha256(wb).hexdigest() == r.get('witness_sha256'),
            witness_cnf_sha256_is_manifest=wobj.get('cnf_sha256') == full.get(r['name']),
            work_cnf_is_manifest=bool(cb) and sha256(cb).hexdigest() == full.get(r['name']),
            proof_named=proof_name, proof_sha256=rup['sha256'] if rup else None, proof_bundle_rehash_ok=have.get('proof'),
            required=need, missing=[k for k in need if not have.get(k)],
            hash_timing=dict(source='fixed before the call (manifest); work file hashed after (E21-01)',
                             witness='recorded at execution (row witness_sha256)',
                             **(dict(proof='first measured after the call (E21-01)') if wrole == 'cert.json' else {})),
            cpu=r['cpu'], checker_cpu=r['checker_cpu'], total=str(total), total_matches=total == Decimal(str(r['total'])), fit=total <= LIMIT and r['result'] == 'certified'))
    # inert collision
    victim = prefixes[0]
    fake = victim + 'f' * 48
    man2 = copy.deepcopy(man) + [dict(name=victim, sha256=fake)]
    coll_man = {p: join(p, [m['sha256'] for m in man2])['state'] for p in prefixes}
    coll_sel = {p: join(p, sel + [fake])['state'] for p in prefixes}
    tests = [dict(test=f'inert collision in a manifest copy ({victim} + 48 f)', states=coll_man,
                  ok=coll_man[victim] == 'ambiguous' and all(v == 'unique' for p, v in coll_man.items() if p != victim)),
             dict(test='the same extra digest in a copy of the 312-original selection', states=coll_sel,
                  ok=coll_sel[victim] == 'ambiguous' and all(v == 'unique' for p, v in coll_sel.items() if p != victim)),
             dict(test='the real manifest and selection joins are unique for every prefix',
                  ok=all(pref[p]['manifest']['state'] == pref[p]['selection_312']['state'] == 'unique' and pref[p]['manifest']['digests'] == pref[p]['selection_312']['digests'] for p in prefixes))]
    by_prefix = {p: dict(calls=sum(x['prefix'] == p for x in recs), fit=sum(x['fit'] for x in recs if x['prefix'] == p),
                         witnesses=sorted({x['witness_recorded_at_execution'][:16] for x in recs if x['prefix'] == p}),
                         proofs=sorted({x['proof_sha256'][:16] for x in recs if x['prefix'] == p and x['proof_sha256']})) for p in prefixes}
    summ = dict(pin=pin, prefixes={p: dict(manifest=pref[p]['manifest']['state'], selection_312=pref[p]['selection_312']['state'],
                                           archive=pref[p]['archive']['state'], archive_distinct_digests=pref[p]['archive']['distinct_digests'],
                                           archive_locations=sum(pref[p]['archive']['digests'].values())) for p in prefixes},
                receipts=len(recs), witness_matches_execution_record=sum(x['witness_matches_execution_record'] for x in recs),
                witness_cnf_sha256_is_manifest=sum(x['witness_cnf_sha256_is_manifest'] for x in recs), work_cnf_is_manifest=sum(x['work_cnf_is_manifest'] for x in recs),
                required_complete=sum(not x['missing'] for x in recs), certificates=sum(x['witness_role'] == 'cert.json' for x in recs),
                certificates_with_named_proof_present=sum(bool(x['proof_bundle_rehash_ok']) for x in recs),
                totals_match=sum(x['total_matches'] for x in recs), fit=sum(x['fit'] for x in recs), by_prefix=by_prefix,
                originals_with_a_fit=sum(v['fit'] > 0 for v in by_prefix.values()),
                tests=tests)
    assert all(t['ok'] for t in tests), tests
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'prefix.json').write_text(json.dumps(dict(summary=summ, prefixes=pref, archive_locations=arch, receipts=recs), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
