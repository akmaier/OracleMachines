"""M23-01: the L22-04 acceptance classification replaced, in a separate audit, by one that requires an explicit success.
L22-04 counts any witness-bearing ref whose result lacks a recognised replay prefix as an 'in-run check', whatever the
result says. Here a ref earns credit only when all of these hold:
  protocol   the named verifier implies the witness kinds it checks: verify_model -> model.json; v11 / v13 /
             verify_certificate_v11 -> cert.json; check_rup / check_saved -> rup. The ref must carry a witness role of a
             kind its verifier checks (required role), and the cnf role.
  result     the result string, split at ';', is classified clause by clause against that protocol's vocabulary:
               accept      'accepted (...)', '[verify_certificate_v11 ]rc 0 ACCEPT', 'ACCEPT (...)',
                           'verify_certificate_v4_fast rc 0 {"total": n, "failed": 0}' with n > 0, 'positive' (check_rup),
                           'None (G22-11 bundle replay)' for verify_model only: G22-11's wrapper prints verify()'s reason,
                           which is None exactly when the model satisfies every clause (no exit code was recorded);
                           'recorded success' is the producer's own claim (kept apart from later checks);
               control     'SAT subset and bare empty rejected' (check_saved's negative controls behaving as expected);
               reject      REJECT / rejected / FAIL / falsified / mismatch / 'rc n' with n != 0 / '"failed": n' with n > 0;
               not run     'not run ...';
             a non-string result is malformed, None / '' / missing is absent, anything else unrecognised; a result with
             an accept and a reject clause is contradictory;
  status     status and timeout flag must agree: success / certified / historical * with timeout false, timeout * with
             timeout true; otherwise the status is contradictory;
  copies     every ref naming the same witness digest (over all runs) is compared: an accept and a reject on one witness
             make every ref of that witness contradictory (no credit).
Origin: 'producer' for 'recorded success' (the run's own record), 'later' for every other accept (E21-11, the reviews'
verify_archives.py, G22-02 / G22-04 / G22-11 replays, check_saved), and the Dec 14 trials (K22-04) are producer records
('certified' with a witness digest).
Per original: verdict from the witness roles as in L22-04 (two labels -> conflict, no verdict); completed = verdict and a
credited ref on a completed or historical (non-timeout) record, or a completed Dec 14 trial; inclusive = verdict and any
credited ref or trial. Producer and later credit are reported separately.
The real index is classified and compared with L22-04 row by row. Fixtures on copies, each run through L22-04's
rows_from (imported unchanged) and through this audit: the three abd18d3c results set to 'REJECT: control'; absent,
None, empty, malformed, unrecognised and not-run results; a contradictory result; a contradicting later copy; a timeout;
a status that contradicts its timeout flag; a missing witness role; a protocol mismatch; and an added later replay.
Output: experiments/results/m23-01-acceptance/acceptance.json.
Run from the repository root: python3 -m experiments.claude_m23_01_acceptance
Written by Opus (Claude Opus 5.5) for todo.md task M23-01.
"""
from collections import Counter, defaultdict
import copy
import json
from pathlib import Path
import re

from experiments.claude_l22_04_selection_reconcile import WITNESS, jl, rows_from as l22_04_rows, tally as l22_04_tally, timing_index

OUT = Path('experiments/results/m23-01-acceptance')
SKY = 'abd18d3ca409479a6d9d2602af3713189228f4b90351db5de399db0e6b1ed667'
FAMILY = [('check_rup', 'rup'), ('check_saved', 'rup'), ('verify_model', 'model.json'), ('verify_certificate_v11', 'cert.json'),
          ('v11', 'cert.json'), ('v13', 'cert.json')]
ACCEPT = [re.compile(p) for p in (r'accepted \(.+\)', r'(verify_certificate_v11 )?rc 0 ACCEPT', r'ACCEPT \(.+\)')]
V4 = re.compile(r'verify_certificate_v4_fast rc 0 \{"total": (\d+), "failed": 0\}')
REJECT = re.compile(r'\b(REJECT|[Rr]ejected|FAIL(ED)?|[Ff]ailed|falsified|mismatch)\b|\brc [1-9]\d*\b|"failed": [1-9]')
COMPLETED, HISTORICAL = ('success', 'certified'), ('historical witness', 'historical proof')


def kinds(verifier):
    v = verifier if isinstance(verifier, str) else ''
    return sorted({k for name, k in FAMILY if re.search(rf'\b{name}\b', v)})


def clause(c, ks):
    c = c.strip()
    if c == 'recorded success':
        return 'accept', 'producer'
    if c == 'positive' and 'rup' in ks:
        return 'accept', 'later'
    if c == 'SAT subset and bare empty rejected' and 'rup' in ks:
        return 'control', None
    if c == 'None (G22-11 bundle replay)' and ks == ['model.json']:
        return 'accept', 'later'
    if c.startswith('not run'):
        return 'not run', None
    m = V4.fullmatch(c)
    if m:
        return ('accept', 'later') if int(m.group(1)) > 0 else ('unrecognised', None)
    if REJECT.search(c):
        return 'reject', None
    if any(p.fullmatch(c) for p in ACCEPT):
        return 'accept', 'later'
    return 'unrecognised', None


def clauses(r):
    """split at ';' outside parentheses and braces"""
    out, depth, cur = [], 0, ''
    for ch in r:
        depth += ch in '({'
        depth -= ch in ')}'
        if ch == ';' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    return out + [cur]


def result_class(x):
    if 'result' not in x or x['result'] is None or x['result'] == '':
        return 'absent', None
    r = x['result']
    if not isinstance(r, str):
        return 'malformed', None
    cs = [clause(c, kinds(x.get('verifier'))) for c in clauses(r)]
    got = {k for k, _ in cs}
    if 'accept' in got and 'reject' in got:
        return 'contradictory', None
    if got <= {'accept', 'control'} and 'accept' in got:
        return 'accept', 'producer' if any(o == 'producer' for _, o in cs) else 'later'
    for k in ('reject', 'not run', 'unrecognised', 'control'):
        if k in got:
            return k, None


def status_class(x):
    s, t = x.get('status'), x.get('timeout')
    if not isinstance(t, bool) or not isinstance(s, str):
        return 'malformed'
    if s in COMPLETED and not t:
        return 'completed'
    if s in HISTORICAL and not t:
        return 'historical'
    if s.startswith('timeout') and t:
        return 'timeout'
    return 'contradictory'


E21_CODE = '(E21-11 fresh)'


def classify(x, by_code=False):
    ks = kinds(x.get('verifier'))
    if by_code and isinstance(x.get('result'), str) and x['result'].endswith(E21_CODE):
        ks = ['cert.json', 'model.json']   # E21-11 -> E21-03 replay_unit / D21-03 replay_isolated dispatch by witness role
    roles = x.get('roles') if isinstance(x.get('roles'), dict) else {}
    wit = sorted(r for r in roles if r in WITNESS)
    res, origin = result_class(x)
    st = status_class(x)
    if not ks:
        role = 'no recognised protocol'
    elif not wit:
        role = 'no witness role'
    elif not set(wit) & set(ks):
        role = 'protocol mismatch'
    elif 'cnf' not in roles:
        role = 'no cnf role'
    else:
        role = 'ok'
    return dict(result=res, origin=origin, status=st, role=role, protocol=ks, witness_roles=wit,
                witness=sorted(roles[r] for r in wit if r in ks and isinstance(roles[r], str)))


def rows_strict(i05, k04, by_code=False):
    by = defaultdict(lambda: dict(refs=[], trials=[]))
    for r in i05:
        by[r['source']]['refs'] += r['refs']
    for t in k04:
        by[t['original_sha256']]['trials'].append(t)
    cls = {}
    per_witness = defaultdict(set)
    for src in by:
        for i, x in enumerate(by[src]['refs']):
            c = cls[(src, i)] = classify(x, by_code)
            for w in c['witness']:
                per_witness[w].add(c['result'])
    contra = {w for w, s in per_witness.items() if 'accept' in s and s & {'reject', 'contradictory'}}
    out = []
    for src in sorted(by):
        refs, trials = by[src]['refs'], by[src]['trials']
        labels = Counter(WITNESS[role] for x in refs for role in (x.get('roles') or {}) if role in WITNESS)
        labels.update(t['label'] for t in trials if t['completed'])
        verdict = next(iter(labels)) if len(labels) == 1 else None
        ref_outcome, credit = Counter(), dict(producer=set(), later=set())
        for i, x in enumerate(refs):
            c = cls[(src, i)]
            copies_ok = not set(c['witness']) & contra
            ok = c['result'] == 'accept' and c['role'] == 'ok' and c['status'] in ('completed', 'historical', 'timeout') and copies_ok
            ref_outcome[('credited' if ok else 'contradicting copies' if c['result'] == 'accept' and not copies_ok else
                         c['result'] if c['result'] != 'accept' else f"accept, role {c['role']}" if c['role'] != 'ok' else f"accept, status {c['status']}")
                        + f" / {c['status']}"] += 1
            if ok:
                credit[c['origin']].add((x.get('run'), x.get('call'), c['status'] == 'timeout'))
        for t in trials:
            if t['completed'] and t['witness_sha256'] and t['result'] == 'certified':
                credit['producer'].add(('Dec 14', f"{t['id']}__{t['arm']}", False))
        on_completed = {o: sum(not tmo for _, _, tmo in v) for o, v in credit.items()}
        on_timeout = {o: sum(tmo for _, _, tmo in v) for o, v in credit.items()}
        any_completed = sum(on_completed.values()) > 0
        any_credit = any(credit.values())
        out.append(dict(source=src, verdict=verdict, label_conflict=len(labels) > 1,
                        producer_credit_completed=on_completed['producer'], producer_credit_timeout=on_timeout['producer'],
                        later_credit_completed=on_completed['later'], later_credit_timeout=on_timeout['later'],
                        credit=('later and producer' if credit['later'] and credit['producer'] else 'later only' if credit['later']
                                else 'producer only' if credit['producer'] else 'none'),
                        ref_outcomes=dict(sorted(ref_outcome.items())),
                        in_completed=verdict is not None and any_completed, in_inclusive=verdict is not None and any_credit))
    return out


def tally(rows):
    sel = lambda k: [r for r in rows if r[k]]
    return {k: dict(total=len(sel(k)), by_label=dict(sorted(Counter(r['verdict'] for r in sel(k)).items()))) for k in ('in_completed', 'in_inclusive')}


def run_l22_04(i05, k04, w6, timing):
    try:
        rs = l22_04_rows(i05, k04, w6, timing)
        return dict(error=None, rows={r['source']: r for r in rs}, tally=l22_04_tally(rs))
    except Exception as e:
        return dict(error=f'{type(e).__name__}: {e}', rows={}, tally=None)


def fixtures(i05, k04, w6, timing, base_strict, base_l22):
    def sky(f):
        def g(c):
            for r in c:
                if r['source'] == SKY:
                    for x in r['refs']:
                        f(x)
            return SKY
        return g

    def set_(**kw):
        return lambda x: x.update(kw)

    def drop_result(x):
        del x['result']

    def add_copy(result):
        def g(c):
            r = next(r for r in c if r['source'] != SKY and len(r['refs']) == 1 and r['refs'][0]['result'].startswith('accepted (E21-11'))
            y = copy.deepcopy(r['refs'][0])
            y.update(run='fixture later copy', call='fixture', result=result)
            r['refs'].append(y)
            return r['source']
        return g

    def sky_later(c):
        r = next(r for r in c if r['source'] == SKY)
        y = copy.deepcopy(r['refs'][0])
        y.update(run='fixture later replay', call='fixture', verifier='verify_model (fixture replay)', result='accepted (fixture replay)')
        r['refs'].append(y)
        return SKY

    def sky_reject_and_later(c):
        sky(set_(result='REJECT: control'))(c)
        return sky_later(c)

    F = [
        ('the three abd18d3c results set to REJECT: control', sky(set_(result='REJECT: control')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result key removed', sky(drop_result), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result None', sky(set_(result=None)), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result empty string', sky(set_(result='')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result malformed (integer 0)', sky(set_(result=0)), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result malformed (object)', sky(set_(result={'ok': True})), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result unrecognised ("looks fine")', sky(set_(result='looks fine')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result not run', sky(set_(result='not run (no file)')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c result contradictory ("recorded success; REJECT: clause 1 falsified")',
         sky(set_(result='recorded success; REJECT: clause 1 falsified')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c calls marked timeout (status timeout artifact)', sky(set_(timeout=True, status='timeout artifact')),
         dict(in_completed=False, in_inclusive=True)),
        ('abd18d3c status success but timeout flag true', sky(set_(timeout=True)), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c witness role removed (cnf only)', sky(lambda x: x['roles'].pop('model.json')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c verifier names only a certificate checker (v11)', sky(set_(verifier='v11')), dict(in_completed=False, in_inclusive=False)),
        ('abd18d3c: a later independent replay added (accepted)', sky_later, dict(in_completed=True, in_inclusive=True, credit='later and producer')),
        ('abd18d3c: producer results rejected, a later replay of the same model accepts', sky_reject_and_later,
         dict(in_completed=False, in_inclusive=False)),
        ('single-ref replayed original: a later copy of the same witness says REJECT', add_copy('REJECT: clause 3 falsified'),
         dict(in_completed=False, in_inclusive=False)),
        ('single-ref replayed original: a later copy of the same witness also accepts', add_copy('accepted (fixture copy)'),
         dict(in_completed=True, in_inclusive=True)),
    ]
    out = []
    for name, mut, want in F:
        c = copy.deepcopy(i05)
        src = mut(c)
        s = {r['source']: r for r in rows_strict(c, k04)}
        changed = sorted(k for k in s if s[k] != base_strict[k])
        l = run_l22_04(c, k04, w6, timing)
        lr = l['rows'].get(src)
        got = s[src]
        ok = all(got[k] == v for k, v in want.items()) and set(changed) <= {src}
        out.append(dict(fixture=name, original=src[:16], strict={k: got[k] for k in ('verdict', 'credit', 'in_completed', 'in_inclusive')},
                        strict_ref_outcomes=got['ref_outcomes'], strict_rows_changed=len(changed), expected=want, ok=ok,
                        l22_04=dict(error=l['error']) if l['error'] else dict(verified=lr['verified'], completion=lr['completion'],
                                                                              in_completed=lr['in_completed'], in_inclusive=lr['in_inclusive']),
                        l22_04_unchanged_from_real=None if l['error'] else all(lr[k] == base_l22[src][k] for k in ('verified', 'in_completed', 'in_inclusive'))))
    return out


def main():
    i05 = jl('i22-05-aggregate-index/index.json')['rows']
    k04 = jl('k22-04-dec14-index/index.json')['trials']
    w6 = {r['bytes_sha256']: r for r in map(json.loads, Path('experiments/results/x251-php-table/w6/run.jsonl').read_text().splitlines())}
    timing = timing_index()
    strict = rows_strict(i05, k04)
    base_strict = {r['source']: r for r in strict}
    l22 = run_l22_04(i05, k04, w6, timing)
    assert l22['error'] is None
    refs = [x for r in i05 for x in r['refs']]
    ref_cls = [classify(x) for x in refs]
    vocab = Counter((str(x['result'])[:60], c['result'], c['origin'] or '-', c['status'], c['role']) for x, c in zip(refs, ref_cls))
    diff = []
    for src, s in base_strict.items():
        l = l22['rows'][src]
        if (s['in_completed'], s['in_inclusive']) != (l['in_completed'], l['in_inclusive']):
            diff.append(dict(source=src, w6_id=l['w6_id'], l22_04=dict(verified=l['verified'], in_completed=l['in_completed'], in_inclusive=l['in_inclusive']),
                             strict={k: s[k] for k in ('credit', 'in_completed', 'in_inclusive', 'ref_outcomes')}))
    cross = Counter((l22['rows'][k]['verified'], s['credit']) for k, s in base_strict.items())
    code = {r['source']: r for r in rows_strict(i05, k04, by_code=True)}
    sens = dict(rule="refs whose result is E21-11's take the protocol from E21-11's code (E21-03 replay_unit: cert.json -> v11, "
                     "otherwise D21-03 replay_isolated -> verify_model) instead of the ref's named verifier",
                selections=tally(code.values()), changed=[dict(source=k[:16], w6_id=l22['rows'][k]['w6_id'], named=base_strict[k]['in_completed'], by_code=v['in_completed'])
                                                          for k, v in code.items() if v != base_strict[k]])
    fx = fixtures(i05, k04, w6, timing, base_strict, l22['rows'])
    summ = dict(
        originals=len(strict), refs=len(refs), trials=len(k04),
        strict=tally(strict), l22_04=l22['tally'], selection_differences=len(diff), sensitivity_e21_11_protocol_by_code=sens,
        ref_result_classes=dict(Counter(c['result'] for c in ref_cls)), ref_origins=dict(Counter(c['origin'] or '-' for c in ref_cls)),
        ref_status_classes=dict(Counter(c['status'] for c in ref_cls)), ref_role_checks=dict(Counter(c['role'] for c in ref_cls)),
        credit=dict(Counter(r['credit'] for r in strict)),
        credit_in_completed=dict(Counter(r['credit'] for r in strict if r['in_completed'])),
        l22_04_verified_x_strict_credit={f'{a} / {b}': n for (a, b), n in sorted(cross.items())},
        producer_only=[dict(source=r['source'][:16], w6_id=l22['rows'][r['source']]['w6_id'], verdict=r['verdict'], ref_outcomes=r['ref_outcomes'])
                       for r in strict if r['credit'] == 'producer only'],
        fixtures_ok=sum(f['ok'] for f in fx), fixtures=len(fx))
    assert all(f['ok'] for f in fx), [f for f in fx if not f['ok']]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'acceptance.json').write_text(json.dumps(dict(
        summary=summ, vocabulary=[dict(result=k[0], cls=k[1], origin=k[2], status=k[3], role=k[4], refs=n) for k, n in sorted(vocab.items(), key=lambda kv: (-kv[1], kv[0]))],
        differences=diff, fixtures=fx, rows=strict), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for f in fx:
        print(f['ok'], f['fixture'], f['strict'], f['l22_04'])


if __name__ == '__main__':
    main()
