"""P24-01: which timed calls identify the entire witness in their original log?
Inputs (read only): N23-09's 282 fitting records (252 matched to I22-05 refs by the evening audit, 30 unmatched repeats
from O23-04), each resolved to its own log row with M23-07's resolve; the whole producer log file of each record; I22-05's
index (full role digests per call); the deposited certificates (to read whether they name a separate proof and whether
they carry its digest); O23-02's per-call bindings (E21-01, D20-05); L22-04's verdicts.
  scan       every 64-hex string in the call's own row and in the rest of its log file, matched by full digest against
             the call's input and role digests (cnf, model.json, cert.json, rup); any field holding a model itself
             (key named model / assignment / witness / proof, or a list of integers) is reported;
  classes    per call, in order:
               complete witness identified in the log   model digest (SAT), or certificate digest of a certificate with no
                                                        separate proof (UNSAT), in the call's own row;
               certificate identified, separate proof not identified
                                                        certificate digest in the row, the certificate names a proof file,
                                                        and neither the row, the log nor the certificate holds its digest;
               witness identified only by a later deposit
                                                        no witness digest in the log; the call's witness is digested by a
                                                        per-call file hashed after the call or first measured after it;
               no witness identified                    no digest in the log and no per-call deposit (the 30 repeats);
  input      separately, whether the row carries the full input digest, or the input is joined by id or name;
  controls   the six K20-21 certificate rows must land in the second class; on in-memory copies, adding the proof digest
             to one row moves it to the first class, and altering one SAT row's digest drops it out.
Counts are given per call and per original (best class over its calls), split SAT / UNSAT.
No checker or solver is run.
Output: experiments/results/p24-01-log-witness/log_witness.json
Run from the repository root: python3 -m experiments.claude_p24_01_log_witness
Written by Opus (Claude Opus 5.5) for todo.md task P24-01.
"""
from collections import Counter, defaultdict
import copy
import json
from pathlib import Path
import re

from experiments.claude_m23_07_call_identity import resolve
from experiments.claude_n23_01_digest_validation import Store
from experiments.claude_o23_02_bundle_provenance import call_of

R = Path('experiments/results')
OUT = Path('experiments/results/p24-01-log-witness')
HEX = re.compile(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
CLASSES = ['complete witness identified in the log', 'certificate identified, separate proof not identified',
           'witness identified only by a later deposit', 'no witness identified']
MODEL_KEYS = {'model', 'assignment', 'witness', 'proof', 'cert', 'certificate'}


def read(p):
    return json.loads((R / p).read_bytes())


def walk(o, p='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f'{p}.{k}')
    elif isinstance(o, list):
        yield p, o
        for i, v in enumerate(o):
            yield from walk(v, f'{p}[{i}]')
    else:
        yield p, o


def row_digests(row):
    return {(p, h) for p, v in walk(row) if isinstance(v, str) for h in HEX.findall(v)}


def embedded_models(row):
    out = []
    for p, v in walk(row):
        key = re.sub(r'\[\d+\]', '', p).rsplit('.', 1)[-1]
        if key in MODEL_KEYS and not (isinstance(v, str) and HEX.fullmatch(v)):
            out.append(p)
        elif isinstance(v, list) and len(v) > 8 and all(isinstance(x, int) for x in v):
            out.append(p)
    return out


def classify(row_hex, log_hex, roles, cert, per_call):
    """roles: full role digests of the call (None for an unmatched repeat); cert: the deposited certificate or None"""
    found = {r for r, d in (roles or {}).items() if d in row_hex}
    if roles is None:
        return CLASSES[3], found
    wit = 'model.json' if 'model.json' in roles else 'cert.json'
    if wit in found:
        if wit == 'model.json' or not isinstance(cert.get('proof'), str):
            return CLASSES[0], found
        rup = roles.get('rup')
        if rup in row_hex:
            return CLASSES[0], found
        assert rup not in log_hex and rup not in json.dumps(cert)
        return CLASSES[1], found
    if per_call and wit in per_call:
        return CLASSES[2], found
    return CLASSES[3], found


def main():
    store = Store()
    recs = [e for e in read('n23-09-timing-records/records.json')['records'] if e['fit']]
    assert len(recs) == 282
    ledger = {(e['run'], e['call']) for e in read('cnf-opus-dec23-evening-review/audit.json')['verified']}
    refs = {(x['run'], x['call']): x for r in read('i22-05-aggregate-index/index.json')['rows'] for x in r['refs']}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in read('r19-08-skyscrapers9/manifest.json')}
    verdict = {r['source']: r['verdict'] for r in read('l22-04-selection-reconcile/selection.json')['rows']}
    prov = {(x['run'], x['call']): x for x in read('o23-02-bundle-provenance/provenance.json')['entries']}
    repeats = {x['at'] for x in read('o23-04-unindexed-repeats/repeats.json')['rows']}
    logs = {}
    calls = []
    for e in recs:
        name, pos = e['at'].split(' ', 1)
        run, call, src, raw = call_of(e, w6, prefixes)
        if name not in logs:
            logs[name] = set(HEX.findall((R / name).read_text()))
        matched = (run, call) in ledger
        roles = refs[run, call]['roles'] if matched else None
        assert matched != (e['at'] in repeats), e['at']
        cert = None
        if roles and 'cert.json' in roles:
            cert = json.loads(store.get(refs[run, call]['deposits']['cert.json'][-1]))
        per_call = prov[run, call]['per_call'] if matched else None
        rh = row_digests(raw)
        row_hex = {h for _, h in rh}
        cls, found = classify(row_hex, logs[name], roles, cert, per_call)
        in_log_elsewhere = sorted(r for r, d in (roles or {}).items() if d in logs[name] and r not in found)
        calls.append(dict(
            at=e['at'], run=run, call=call, source=src, verdict=verdict[src], matched=matched, cls=cls,
            row_digests=[dict(field=p, sha256=h, role=next((r for r, d in (roles or {}).items() if d == h),
                                                          'input' if h == src else 'unmatched')) for p, h in sorted(rh)],
            input_in_row=src in row_hex, roles_in_row=sorted(found), roles_elsewhere_in_log=in_log_elsewhere,
            witness_role=None if roles is None else ('model.json' if 'model.json' in roles else 'cert.json'),
            separate_proof=None if cert is None else isinstance(cert.get('proof'), str),
            proof_digest_in_certificate=None if cert is None or 'rup' not in roles else roles['rup'] in json.dumps(cert),
            later_deposit=None if per_call is None else {k: v['binding'] for k, v in per_call.items()},
            embedded_model_fields=embedded_models(raw)))
    assert len({c['at'] for c in calls}) == 282 and sum(c['matched'] for c in calls) == 252
    # controls: the six K20-21 certificate rows, and two in-memory alterations
    k21 = [c for c in calls if c['run'] == 'K20-21']
    k21_cert = [c for c in k21 if c['witness_role'] == 'cert.json']
    assert len(k21) == 12 and len(k21_cert) == 6 and all(c['cls'] == CLASSES[1] for c in k21_cert)
    assert all(c['cls'] == CLASSES[0] for c in k21 if c['witness_role'] == 'model.json')
    controls = []
    c0 = k21_cert[0]
    x = refs[c0['run'], c0['call']]
    cert0 = json.loads(store.get(x['deposits']['cert.json'][-1]))
    raw0 = copy.deepcopy(resolve(str(R / c0['at'].split(' ', 1)[0]), c0['at'].split(' ', 1)[1]))
    raw0['rup_sha256'] = x['roles']['rup']
    controls.append(dict(control='K20-21 certificate row copy with the proof digest added', call=c0['call'],
                         cls=classify({h for _, h in row_digests(raw0)}, set(), x['roles'], cert0, None)[0]))
    s0 = next(c for c in k21 if c['witness_role'] == 'model.json')
    xs = refs[s0['run'], s0['call']]
    raw1 = copy.deepcopy(resolve(str(R / s0['at'].split(' ', 1)[0]), s0['at'].split(' ', 1)[1]))
    raw1['witness_sha256'] = raw1['witness_sha256'][:-1] + ('0' if raw1['witness_sha256'][-1] != '0' else '1')
    controls.append(dict(control='K20-21 model row copy with one digest character altered', call=s0['call'],
                         cls=classify({h for _, h in row_digests(raw1)}, set(), xs['roles'], None, None)[0]))
    assert controls[0]['cls'] == CLASSES[0] and controls[1]['cls'] == CLASSES[3]
    # per original: best class over its calls
    by_src = defaultdict(list)
    for c in calls:
        by_src[c['source']].append(c)
    originals = []
    for s, cs in sorted(by_src.items()):
        best = min(cs, key=lambda c: CLASSES.index(c['cls']))['cls']
        originals.append(dict(source=s, verdict=cs[0]['verdict'], calls=len(cs), best=best,
                              classes=dict(Counter(c['cls'] for c in cs)), runs=sorted({c['run'] for c in cs})))

    def split(items, key):
        out = {}
        for k in CLASSES:
            sel = [i for i in items if i[key] == k]
            out[k] = dict(total=len(sel), SAT=sum(i['verdict'] == 'SAT' for i in sel),
                          UNSAT=sum(i['verdict'] == 'UNSAT' for i in sel))
        return out
    summary = dict(
        calls=len(calls), matched=252, unmatched_repeats=30, originals=len(originals),
        originals_by_verdict=dict(Counter(o['verdict'] for o in originals)),
        per_call=split(calls, 'cls'), per_original_best=split(originals, 'best'),
        per_call_by_run={run: dict(Counter(c['cls'] for c in calls if c['run'] == run))
                         for run in sorted({c['run'] for c in calls})},
        input_digest_in_row=dict(Counter(f"{c['run']}: {'full input digest in row' if c['input_in_row'] else 'joined by id or name'}"
                                         for c in calls)),
        row_digest_roles=dict(Counter(f"{c['run']} {d['field']}: {d['role']}" for c in calls for d in c['row_digests'])),
        role_digests_elsewhere_in_log=sum(bool(c['roles_elsewhere_in_log']) for c in calls),
        embedded_model_fields=sum(bool(c['embedded_model_fields']) for c in calls),
        later_deposit_coverage=dict(Counter(
            f"{c['verdict']} {c['witness_role']}{' + rup' if c['separate_proof'] else ''}: deposit covers "
            f"{'+'.join(sorted(c['later_deposit']))}; input digest {'in row' if c['input_in_row'] else 'not in row'}"
            for c in calls if c['cls'] == CLASSES[2])),
        later_deposit_bindings_all_roles=dict(Counter(f"{k}: {v}" for c in calls if c['cls'] == CLASSES[2]
                                            for k, v in c['later_deposit'].items())),
        separate_proof_among_unsat_calls=dict(Counter(
            f"{'certificate names a separate proof' if c['separate_proof'] else 'self-contained certificate'}"
            for c in calls if c['witness_role'] == 'cert.json')),
        proof_digest_in_certificate=dict(Counter(str(c['proof_digest_in_certificate']) for c in calls
                                                 if c['proof_digest_in_certificate'] is not None)),
        k20_21_controls=[dict(call=c['call'], verdict=c['verdict'], witness=c['witness_role'], cls=c['cls'],
                              source=c['source']) for c in k21],
        altered_controls=controls,
        complete_originals=[dict(source=o['source'], verdict=o['verdict']) for o in originals if o['best'] == CLASSES[0]])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'log_witness.json').write_text(json.dumps(dict(summary=summary, originals=originals, calls=calls),
                                                     indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
