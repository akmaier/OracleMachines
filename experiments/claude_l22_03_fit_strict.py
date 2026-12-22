"""L22-03: K22-05's fit classification tested on incomplete records, and a separate strict audit.
Reproduction: K22-05's own assess() (imported, unchanged) on an in-memory copy of 02401's calls with every witness map
cleared still returns 'fit' -- it requires a witness for 'checked without fit' but not for 'fit'.
Strict audit (separate, this file): a call fits only when ONE completed call carries everything:
  key       its (run, call) occurs once among the original's calls (a repeated key, identical or not, is ambiguous);
  source    the call's own cnf role digest is present and equals the original's digest;
  roles     SAT: model.json; UNSAT: cert.json, plus every file the certificate names under 'proof' (read from the
            archived certificate bytes; certificate bytes not located -> roles cannot be established); every role
            digest is 64 lower-case hex;
  readings  worker and checker bound to this call (K22-05's bound(), unchanged), each a real number (not bool),
            finite and >= 0;
  budget    worker + checker <= 10.0 by Decimal of the recorded values (10.0 fits, anything above does not).
Fixtures (in memory, from stored calls of 02401 (SAT) and 02582 (UNSAT)): each necessary component removed, negative /
NaN / inf / bool / string readings, a repeated key (identical and conflicting), a mismatched or missing source digest,
a model on the UNSAT input, a certificate naming a missing proof, totals of exactly 10.0 and just over.
Every stored call of K22-05's 41 inputs is then classified by both and every disagreement listed.
Output: experiments/results/l22-03-fit-strict/strict.json.
Run from the repository root: python3 -m experiments.claude_l22_03_fit_strict
Written by Opus (Claude Opus 5.5) for todo.md task L22-03.
"""
from collections import Counter
import copy
from decimal import Decimal
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import tarfile

import experiments.claude_k22_05_x251_misses as K5

R = Path('experiments/results')
OUT = R / 'l22-03-fit-strict'
HEX = re.compile(r'[0-9a-f]{64}')
LIMIT = Decimal('10.0')
ARCHIVES = [R / 'd21-01-deposit/objects.tar.gz', R / 'cnf-opus-dec14-review/source-witnesses.tar.gz',
            R / 'g22-02-unlinked-successes/leftovers.tar.gz']


def certificates():
    """digest -> parsed JSON of every archived *.json witness (certificates are read for their 'proof' field)"""
    out = {}

    def add(b):
        try:
            j = json.loads(b)
        except (ValueError, UnicodeDecodeError):
            return
        if isinstance(j, dict):
            out.setdefault(sha256(b).hexdigest(), j)
    for a in ARCHIVES:
        with tarfile.open(a) as tf:
            for m in tf.getmembers():
                if m.isfile() and m.size < 64 << 20:
                    add(tf.extractfile(m).read())
    for p in sorted((R / 'cnf-opus-dec17-review/evidence').glob('*.json.gz')):
        add(gzip.decompress(p.read_bytes()))
    return out


def number(v):
    if v is None:
        return 'missing'
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return 'not a number'
    if not math.isfinite(v):
        return 'not finite'
    if v < 0:
        return 'negative'
    return None


def strict(c, source, label, certs, keys):
    why = []
    if not c['completed']:
        why.append('not completed')
    n = keys[(c['run'], c['call'])]
    if n > 1:
        why.append(f'key repeated ({n} rows)')
    cnf = c.get('cnf')
    if cnf is None:
        why.append('source digest missing')
    elif cnf != source:
        why.append('source digest mismatch')
    w = c['witness'] or {}
    need = ['model.json'] if label == 'SAT' else ['cert.json']
    if label == 'UNSAT' and 'cert.json' in w:
        cert = certs.get(w['cert.json'])
        if cert is None:
            why.append('certificate bytes not located: named files unknown')
        elif isinstance(cert.get('proof'), str):
            need.append(cert['proof'].rsplit('.', 1)[-1])
    for role in need:
        if role not in w:
            why.append(f'missing role {role}')
    for role, d in w.items():
        if not (isinstance(d, str) and HEX.fullmatch(d)):
            why.append(f'malformed digest for {role}')
    for role in w:
        if role not in need and role in ('model.json', 'cert.json'):
            why.append(f'unexpected role {role} for a {label} input')
    b, bind = K5.bound(c)
    if b is None:
        why.append(f'readings unbound: {bind}')
        total = None
    else:
        bad = {k: number(b[k]) for k in ('worker', 'checker')}
        why += [f'{k} {v}' for k, v in bad.items() if v]
        total = None if any(bad.values()) else Decimal(str(b['worker'])) + Decimal(str(b['checker']))
        if total is not None and total > LIMIT:
            why.append(f'total {total} > 10.0')
    return not why, why, None if total is None else str(total)


def stored_calls(row, i05, dec):
    """K22-05's calls_of (unchanged) plus each call's own cnf role (I22-05 ref, or K22-04's original digest)"""
    calls = K5.calls_of(row, i05, dec)
    refs = {(x['run'], x['call']): x for x in i05[row['source']]['refs']} if row['source'] in i05 else {}
    for c in calls:
        if c['run'] == K5.DEC14:
            t = next(t for t in dec[row['source']] if f"{t['id']}__{t['arm']}" == c['call'])
            c['cnf'] = t['original_sha256']
        else:
            x = refs.get((c['run'], c['call']))
            c['cnf'] = x['roles'].get('cnf') if x else None
    return calls


def audit(row, calls, certs):
    keys = Counter((c['run'], c['call']) for c in calls)
    k5_group, k5_calls = K5.assess(row, calls)
    res = []
    for c, kc in zip(calls, k5_calls):
        ok, why, total = strict(c, row['source'], row['label'], certs, keys)
        res.append(dict(run=c['run'], call=c['call'], k22_05_fits=kc['fits'], strict_fits=ok, reasons=why, total=total))
    timing = ('readings unbound', 'worker ', 'checker ', 'total ')
    group = 'fit' if any(r['strict_fits'] for r in res) else 'checked without fit' if any(
        not [x for x in r['reasons'] if not x.startswith(timing)] for r in res) else 'outside'
    return k5_group, group, res


def fixtures(rows, i05, dec, certs):
    out = []

    def case(name, row, calls, call, expect_strict, expect_k5=None):
        keys = Counter((c['run'], c['call']) for c in calls)
        c = next(c for c in calls if c['call'] == call and c['run'] == {'02401': 'R19-02', '02582': 'S19-02'}[row['w6_id']])
        ok, why, total = strict(c, row['source'], row['label'], certs, keys)
        try:
            k5 = K5.assess(row, calls)[1][calls.index(c)]['fits']
        except Exception as e:                      # K22-05 itself raises on some readings
            k5 = f'raises {type(e).__name__}'
        out.append(dict(fixture=name, input=row['w6_id'], call=call, k22_05_fits=k5, strict_fits=ok, reasons=why, total=total,
                        ok=ok == expect_strict and (expect_k5 is None or k5 == expect_k5)))
        return calls

    r401, r582 = rows['02401'], rows['02582']
    base401, base582 = stored_calls(r401, i05, dec), stored_calls(r582, i05, dec)
    c401 = next(c['call'] for c in base401 if c['run'] == 'R19-02' and c['completed'])
    c582 = '02582__v7k23'
    cp = lambda b: copy.deepcopy(b)

    def edit(base, call, f, run='S19-02'):
        cs = cp(base)
        f(next(c for c in cs if c['call'] == call and (c['run'] == run or run is None)))
        return cs
    case('stored 02401 call (control)', r401, cp(base401), c401, True, True)
    case('stored 02582 call (control)', r582, cp(base582), c582, True, True)
    case('02401: witness map cleared', r401, edit(base401, c401, lambda c: c['witness'].clear(), None), c401, False, True)
    case('02582: witness map cleared', r582, edit(base582, c582, lambda c: c['witness'].clear()), c582, False, True)
    case('02401: source role removed', r401, edit(base401, c401, lambda c: c.update(cnf=None), None), c401, False)
    case('02401: source role of another original', r401, edit(base401, c401, lambda c: c.update(cnf=r582['source']), None), c401, False)
    case('02401: model digest malformed', r401, edit(base401, c401, lambda c: c['witness'].update({'model.json': 'f3c6'}), None), c401, False)
    case('02582: model.json instead of cert.json', r582,
         edit(base582, c582, lambda c: c.update(witness={'model.json': c['witness']['cert.json']})), c582, False)
    cert = certs[next(c for c in base582 if c['call'] == c582 and c['run'] == 'S19-02')['witness']['cert.json']]
    fake = dict(cert, proof='w.rup')
    fb = json.dumps(fake).encode()
    certs_x = dict(certs, **{sha256(fb).hexdigest(): fake})
    cs = edit(base582, c582, lambda c: c['witness'].update({'cert.json': sha256(fb).hexdigest()}))
    keys = Counter((c['run'], c['call']) for c in cs)
    c = next(c for c in cs if c['call'] == c582 and c['run'] == 'S19-02')
    ok, why, _ = strict(c, r582['source'], r582['label'], certs_x, keys)
    out.append(dict(fixture="02582: certificate copy naming proof 'w.rup', no rup role", input='02582', call=c582, strict_fits=ok, reasons=why, ok=not ok))
    cs = edit(base582, c582, lambda c: c['witness'].update({'cert.json': sha256(fb).hexdigest(), 'rup': '0' * 64}))
    c = next(c for c in cs if c['call'] == c582 and c['run'] == 'S19-02')
    ok, why, _ = strict(c, r582['source'], r582['label'], certs_x, keys)
    out.append(dict(fixture="02582: the same with a rup role present", input='02582', call=c582, strict_fits=ok, reasons=why, ok=ok))
    case('02582: certificate bytes not located', r582, edit(base582, c582, lambda c: c['witness'].update({'cert.json': '1' * 64})), c582, False)
    for k in ('worker', 'checker'):
        case(f'02401: {k} reading removed', r401, edit(base401, c401, lambda c: c['readings'].update({k: None}), None), c401, False)
        for v, nm in ((-0.5, 'negative'), (float('nan'), 'NaN'), (float('inf'), 'inf'), (True, 'bool'), ('4.8', 'string')):
            case(f'02401: {k} {nm}', r401, edit(base401, c401, lambda c: c['readings'].update({k: v}), None), c401, False)
    case('02401: readings removed', r401, edit(base401, c401, lambda c: c.update(readings=None), None), c401, False, False)
    case('02401: not completed', r401, edit(base401, c401, lambda c: c.update(completed=False), None), c401, False, False)
    cs = cp(base401)
    cs.append(cp(next(c for c in cs if c['call'] == c401 and c['run'] == 'R19-02')))
    case('02401: key repeated, identical row', r401, cs, c401, False, True)
    cs = cp(base401)
    d = cp(next(c for c in cs if c['call'] == c401 and c['run'] == 'R19-02'))
    d['readings']['checker'] = 9.9
    cs.append(d)
    case('02401: key repeated, conflicting checker', r401, cs, c401, False, True)
    case('02401: worker 9.943 + checker 0.057 = exactly 10.0', r401,
         edit(base401, c401, lambda c: c['readings'].update(worker=9.943), None), c401, True, True)
    case('02401: worker 9.944 + checker 0.057 = 10.001', r401,
         edit(base401, c401, lambda c: c['readings'].update(worker=9.944), None), c401, False, False)
    case('02401: worker 5.0 + checker 5.0000001', r401,
         edit(base401, c401, lambda c: c['readings'].update(worker=5.0, checker=5.0000001), None), c401, False, False)
    case('02401: worker 0.1 + checker 9.9 (binary sum 10.0)', r401,
         edit(base401, c401, lambda c: c['readings'].update(worker=0.1, checker=9.9), None), c401, True, True)
    return out


def main():
    h03, i05, dec = K5.load()
    rows = {r['w6_id']: r for r in h03}
    certs = certificates()
    k05 = {r['w6_id']: r for r in json.loads((R / 'k22-05-x251-misses/misses.json').read_bytes())['rows']}
    r401 = rows['02401']
    cleared = stored_calls(r401, i05, dec)
    for c in cleared:
        c['witness'] = {}
    repro = dict(input='02401', k22_05_group_stored=k05['02401']['group'], k22_05_group_witness_cleared=K5.assess(r401, cleared)[0],
                 strict_group_witness_cleared=audit(r401, cleared, certs)[1])
    assert repro['k22_05_group_witness_cleared'] == 'fit' and repro['strict_group_witness_cleared'] != 'fit'
    fx = fixtures(rows, i05, dec, certs)
    assert all(f['ok'] for f in fx), [f for f in fx if not f['ok']]
    per = []
    for wid, row in sorted(rows.items()):
        calls = stored_calls(row, i05, dec)
        g5, g, res = audit(row, calls, certs)
        assert g5 == k05[wid]['group']
        per.append(dict(w6_id=wid, label=row['label'], k22_05_group=g5, strict_group=g, calls=res))
    allc = [c for p in per for c in p['calls']]
    dis = [f"{p['w6_id']} {c['run']}/{c['call']}: K22-05 {c['k22_05_fits']}, strict {c['strict_fits']} {c['reasons']}"
           for p in per for c in p['calls'] if c['k22_05_fits'] != c['strict_fits']]
    summ = dict(reproduction=repro, fixtures=len(fx), fixtures_ok=sum(f['ok'] for f in fx),
                fixtures_where_k22_05_fits_but_strict_does_not=[f['fixture'] for f in fx if f.get('k22_05_fits') is True and not f['strict_fits']],
                fixtures_where_k22_05_raises={f['fixture']: f['k22_05_fits'] for f in fx if isinstance(f.get('k22_05_fits'), str)},
                stored_calls=len(allc), k22_05_fits=sum(c['k22_05_fits'] for c in allc), strict_fits=sum(c['strict_fits'] for c in allc),
                disagreements=dis,
                groups=dict(Counter((p['k22_05_group'], p['strict_group']) for p in per).most_common()),
                no_fit_reasons=dict(Counter(re.sub(r'^total .*', 'total > 10.0', x) for c in allc if not c['strict_fits'] for x in c['reasons']).most_common()),
                certificates_indexed=len(certs))
    summ['groups'] = {f'{a} -> {b}': n for (a, b), n in summ['groups'].items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'strict.json').write_text(json.dumps(dict(summary=summ, fixtures=fx, inputs=per), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
