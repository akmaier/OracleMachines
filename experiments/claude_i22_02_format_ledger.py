"""I22-02: H22-04's lost format field repaired in a separate ledger (H22-04's scope.json is read, never written).
Cause: H22-04's main() copied each witness hit into per-digest records without its 'format' key (the scan read it and
used it for 'kind'), so every candidate's format is null in scope.json although the kind is right.
For each of the 92 candidates in scope.json (id, archive, member) this reads the witness from its archive again and
records: the member's sha256 (= scope.json's witness digest), the witness JSON's own 'format', the kind derived from it
(oracle-model-* = model, oracle-cert-* = certificate) next to scope.json's kind, the witness's cnf_sha256, the source
member that sits beside it (same archive; plain archives: <stem>.cnf, G22-11: the deposit.json entry's cnf role) and its
sha256, the manifest's original digest, and the proof member named by the witness (name, sha256 of the stored bytes).
Checks: round trip -- the ledger is serialised canonically, parsed back and compared equal, re-serialised to identical
bytes, and every record is re-derived from the archives in a second independent pass and compared; comparison with the
review's 92 checked records (cnf-opus-dec22-morning-review/checked.json) on (id, archive, member): format, verdict,
witness, proof and source digests; the scan is preserved (scope.json digest = committed blob, before and after).
Controls on copies: a ledger with one format flipped, one with a witness digest altered, one with a record dropped and one
with a duplicated record must each fail the archive comparison.
Output: experiments/results/i22-02-format-ledger/ledger.json (records) and check.json (checks and controls).
Run from the repository root: python3 -m experiments.claude_i22_02_format_ledger
Written by Opus (Claude Opus 5.5) for todo.md task I22-02.
"""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'i22-02-format-ledger'
SCOPE = R / 'h22-04-x253-scope/scope.json'
G11 = 'experiments/results/g22-11-aj5-replication/bundles.tar.gz'


def h(b):
    return sha256(b).hexdigest()


def tar(path):
    with tarfile.open(path) as tf:
        return {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}


def kind_of(fmt):
    return 'model' if fmt.startswith('oracle-model') else 'certificate' if fmt.startswith('oracle-cert') else None


def derive(cands, manifest):
    """one record per candidate, read from the archive bytes"""
    cache = {}
    dep = json.loads((R / 'g22-11-aj5-replication/deposit.json').read_bytes())
    by_wit = {}
    for e in dep['entries']:
        w = e['files'][e['kind'] + '.json']
        by_wit[w['sha256']] = {role: f for role, f in e['files'].items()}
    recs = []
    for sid, c in cands:
        arc, member = c['witness']
        data = cache.setdefault(arc, tar(arc))
        raw = data[member]
        obj = json.loads(raw)
        fmt = obj.get('format')
        if arc == G11:
            roles = by_wit[member]
            src_member = roles['cnf']['sha256']
            names = {f['name']: f['sha256'] for f in roles.values()}
            proof_member = names.get(obj.get('proof')) if obj.get('proof') else None
            wit_name = roles[('model' if kind_of(fmt) == 'model' else 'cert') + '.json']['name']
        else:
            src_member = member.rsplit('.', 2)[0] + '.cnf'
            proof_member = obj.get('proof') if obj.get('proof') else None
            wit_name = member
        proof = data.get(proof_member) if proof_member else None
        recs.append(dict(id=sid, archive=arc, member=member, witness_name=wit_name, witness_sha256=h(raw), witness_size=len(raw),
                         format=fmt, kind=kind_of(fmt), scan_kind=c['kind'], scan_format=c['format'],
                         cnf_sha256=obj.get('cnf_sha256'), source_member=src_member,
                         source_sha256=h(data[src_member]) if src_member in data else None, original_sha256=manifest[sid],
                         proof_name=obj.get('proof'), proof_member=proof_member, proof_sha256=h(proof) if proof is not None else None,
                         proof_size=len(proof) if proof is not None else None))
    return recs


def canon(x):
    return json.dumps(x, indent=1, sort_keys=True) + '\n'


def compare(ledger, fresh):
    """ledger records vs records re-derived from the archives: (ok, reasons)"""
    why = []
    keys = [(r['id'], r['archive'], r['member']) for r in ledger]
    if len(set(keys)) != len(keys):
        why.append('duplicate record key')
    fk = {(r['id'], r['archive'], r['member']): r for r in fresh}
    if set(keys) != set(fk):
        why.append(f'key sets differ: {len(set(keys) - set(fk))} extra, {len(set(fk) - set(keys))} missing')
    for r in ledger:
        f = fk.get((r['id'], r['archive'], r['member']))
        if f is not None and f != r:
            why.append(f"record differs: {r['id']} {r['member']} fields {sorted(k for k in r if r[k] != f.get(k))}")
    return not why, why


def main():
    scope_before = h(SCOPE.read_bytes())
    scope_blob = h(subprocess.run(['git', 'show', f'HEAD:{SCOPE}'], capture_output=True, check=True).stdout)
    scope = json.loads(SCOPE.read_bytes())
    cands = [(r['id'], c) for r in scope['rows'] for c in r['candidates']]
    manifest = {json.loads(l)['id']: json.loads(l)['sha256'] for l in (R / 'x253-heldout13/j3/run.jsonl').read_text().splitlines() if l.strip()}
    recs = derive(cands, manifest)
    text = canon(recs)
    back = json.loads(text)
    second = derive(cands, manifest)
    rt = dict(parsed_equal=back == recs, reserialised_identical=canon(back) == text, second_pass_equal=compare(back, second)[0],
              ledger_sha256=h(text.encode()))
    # comparison with the review's checked records
    chk = {(c['id'], c['archive'], c['member']): c for c in json.loads((R / 'cnf-opus-dec22-morning-review/checked.json').read_bytes())['candidates']}
    cmpr = []
    for r in recs:
        c = chk.get((r['id'], r['archive'], r['member']))
        cmpr.append(dict(key=[r['id'], r['member']], present=c is not None,
                         format=c is not None and c['format'] == r['format'],
                         verdict=c is not None and c['verdict'] == ('SAT' if r['kind'] == 'model' else 'UNSAT'),
                         witness=c is not None and c['witness'] == r['witness_sha256'],
                         proof=c is not None and c['proof'] == r['proof_sha256'],
                         source=c is not None and c['source'] == r['source_sha256']))
    fields = ('present', 'format', 'verdict', 'witness', 'proof', 'source')
    review = dict(review_records=len(chk), ledger_records=len(recs), agree={f: sum(x[f] for x in cmpr) for f in fields},
                  review_keys_not_in_ledger=len(set(chk) - {(r['id'], r['archive'], r['member']) for r in recs}),
                  disagreements=[x for x in cmpr if not all(x[f] for f in fields)])
    scan_w = {(sid, *w['where']): w['sha256'] for sid, _ in cands for row in scope['rows'] if row['id'] == sid for w in row['witnesses']}
    integrity = dict(witness_equals_scan_digest=sum(scan_w[(r['id'], r['archive'], r['member'])] == r['witness_sha256'] for r in recs),
                     kind_equals_scan_kind=sum(r['kind'] == r['scan_kind'] for r in recs),
                     scan_format_null=sum(r['scan_format'] is None for r in recs),
                     cnf_sha256_equals_original=sum(r['cnf_sha256'] == r['original_sha256'] for r in recs),
                     source_member_equals_original=sum(r['source_sha256'] == r['original_sha256'] for r in recs),
                     certificates_with_proof=sum(r['kind'] == 'certificate' and r['proof_sha256'] is not None for r in recs),
                     models_with_proof=sum(r['kind'] == 'model' and r['proof_name'] is not None for r in recs))
    # controls on copies
    def mutate(fn):
        led = copy.deepcopy(back)
        fn(led)
        ok, why = compare(led, second)
        return dict(rejected=not ok, reasons=why[:3])
    i_cert = next(i for i, r in enumerate(back) if r['kind'] == 'certificate')
    controls = {'format flipped (cert-11 -> cert-1 or reverse)': mutate(lambda l: l[i_cert].update(format='oracle-cert-1' if l[i_cert]['format'] != 'oracle-cert-1' else 'oracle-cert-11')),
                'witness digest altered': mutate(lambda l: l[0].update(witness_sha256='0' * 64)),
                'record dropped': mutate(lambda l: l.pop()),
                'record duplicated': mutate(lambda l: l.append(copy.deepcopy(l[0]))),
                'unchanged copy (positive control)': mutate(lambda l: None)}
    controls_ok = all(v['rejected'] for k, v in controls.items() if 'positive' not in k) and not controls['unchanged copy (positive control)']['rejected']
    scope_after = h(SCOPE.read_bytes())
    summary = dict(records=len(recs), formats=dict(Counter(r['format'] for r in recs)), kinds=dict(Counter(r['kind'] for r in recs)),
                   by_archive=dict(Counter(r['archive'] for r in recs)), distinct_witnesses=len({r['witness_sha256'] for r in recs}),
                   inputs=len({r['id'] for r in recs}), integrity=integrity, round_trip=rt,
                   review=dict((k, v) for k, v in review.items() if k != 'disagreements') | dict(disagreements=len(review['disagreements'])),
                   controls_ok=controls_ok,
                   scan_preserved=dict(sha256=scope_before, unchanged=scope_before == scope_after == scope_blob),
                   cause='experiments/claude_h22_04_x253_scope.py main(): per-digest witness records built as dict(where, kind, proof, size, sha256) without format; candidates then read w.get("format") = None')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ledger.json').write_text(text)
    (OUT / 'check.json').write_text(json.dumps(dict(summary=summary, review_disagreements=review['disagreements'], controls=controls), indent=1) + '\n')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
