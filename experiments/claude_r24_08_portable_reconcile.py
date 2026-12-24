"""R24-08: a portable reconciliation of the 312 checked originals from R24-01, 02, 03 and 05.
Inputs (read only): R24-01's portable.json and control.json, R24-02's missing.json, R24-03's deposits.json and R24-05's
witness_logs.json (all pinned); L22-04's selection (the 312 originals, the 215 timed); I22-05's refs (run, call, roles,
deposits); the eight original logs; the deposits named by the refs (N23-01's Store). Optionally a scratch root, used
only for host annotations.
  stored      per reference: every role's bytes fetched from its deposit, digest = recorded, witness cnf_sha256 =
              source, and the proof a certificate names present as its own role (R24-02's rule: presence first);
  replayable  a stored reference whose recorded checker exists in verifier/ (or, for the twelve proof-only refs, the
              review script that checked them); nothing is re-run here;
  identified  per reference: the execution record holds the witness digest, or only the input digest, or neither
              (R24-05 outside the eight; the eight logs scanned the same way);
  x251        the 41 X251 misses (P24-08) kept apart: those inside the 312 and those outside;
  overlap     by source digest and by invocation (run, call) between stored, replayable and identified, and between
              the eight logs and the other runs;
  scratch     the whole recount is run with a fresh empty scratch root and, if given, with a host root; the status of
              every one of the 312 must be identical, and the set must equal L22-04's. Two host-dependent rules are
              evaluated for contrast (promote an AS9 input when a host witness matches the manifest; discard an
              original whose producer work file is missing): the rules used here depend on neither.
No solver, producer or checker is run.
Output: experiments/results/r24-08-portable-reconcile/reconcile.json
Run from the repository root: python3 -m experiments.claude_r24_08_portable_reconcile [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task R24-08.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_r24_01_as9_portable import host as as9_host, repository as as9_repository
from experiments.claude_r24_05_witness_logs import EIGHT, digests

R = Path('experiments/results')
OUT = Path('experiments/results/r24-08-portable-reconcile')
PINS = {
    'r24-01-as9-portable/portable.json': '6c4b585fc67d69789aa07cc04130ff05b002b53f5007bba5b1f09b55d0d80913',
    'r24-01-as9-portable/control.json': '4e578831aae15010ffd73bfbe286ea8dc2f822b5c3710b78e0c17fa3a7f4ba4a',
    'r24-02-missing-files/missing.json': '1e9fa6c294456e891d141640176db34c9ce1f5a09d9663b8ed217695edc26c66',
    'r24-03-deposit-portable/deposits.json': '3c97af2ee7323ab8dd879db1eb3353ca55e562f41f95130f5b37ea7d3575a61c',
    'r24-05-witness-logs/witness_logs.json': '00819f41b0c7131d096ef1833fd134d696aa308eb3fcceb5a9abee494ed8bc36',
}
P8 = ('p24-08-unknowns/unknowns.json', '7f7d7722b0721d3b24983d133e752ad1b24fb4b98881f33ae337bdf5e687417b')
WROLES = ('model.json', 'cert.json', 'rup')
DEC14_COMMIT = '50f7b5ba1'
DEC14_CODE = 'cnf-opus-dec14-review/check_w6.py'
DEC14_RECORD = 'cnf-opus-dec14-review/w6-audit.json'
DEC14_SNIPPETS = ("result = aa1.call(policies[name], src, out, prefix)",
                  "result['checked_artifact_sha256'] = sha256(cert.read_bytes()).hexdigest()")


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def first_commit(p):
    return git('log', '--diff-filter=A', '--format=%h', '--', str(R / p)).strip().splitlines()[-1]


def pinned(p, h):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == h, p
    return json.loads(b)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def checker_files(verifier):
    """recorded checker names -> files that must exist"""
    names = set(re.findall(r'v\d+(?:_fast)?', verifier.replace('verify_certificate_', '')))
    files = [f'verifier/verify_certificate_{n}.py' for n in names]
    if 'verify_model' in verifier or 'model' in verifier:
        files.append('verifier/verify_model.py')
    if 'check_saved.py' in verifier:
        files.append('experiments/results/cnf-opus-dec16-noon/check_saved.py')
    return sorted(set(files))


def stored(src, x, store):
    roles, deps = x['roles'], x['deposits']
    body, missing = {}, []
    for role, d in roles.items():
        b = None
        for loc in deps.get(role, []):
            b = store.get(loc)
            if b is not None and sha256(b).hexdigest() == d:
                break
            b = None
        if b is None:
            missing.append(role)
        else:
            body[role] = b
    if 'cnf' not in roles or roles['cnf'] != src:
        return False, 'no cnf role for the source'
    if missing:
        return False, 'missing: ' + '+'.join(sorted(missing))
    wit = next((r for r in ('model.json', 'cert.json') if r in body), None)
    if wit is None:
        return ('rup' in body), ('proof only' if 'rup' in body else 'no witness role')
    w = json.loads(body[wit])
    if w.get('cnf_sha256') != src:
        return False, 'witness names another input'
    if wit == 'cert.json' and isinstance(w.get('proof'), str) and 'rup' not in body:
        return False, 'named proof not deposited'
    return True, 'complete'


def recount(scratch):
    """Everything that decides a status reads the repository only; scratch feeds annotations."""
    sel = {r['source']: r for r in load('l22-04-selection-reconcile/selection.json')['rows']}
    refs = defaultdict(list)
    for r in load('i22-05-aggregate-index/index.json')['rows']:
        if r['source'] in sel:
            for x in r['refs']:
                refs[r['source']].append(x)
    r5 = pinned('r24-05-witness-logs/witness_logs.json', PINS['r24-05-witness-logs/witness_logs.json'])
    outside = {(run, row['source'], row['call']): row for run, v in r5['runs'].items() for row in v['rows']}
    logs = {run: set(digests(load(p))) for run, p in EIGHT.items()}
    store = valid.Store()
    # K22-04's December 14 trials: the review's own execution record (check_w6.py hashes each checked artifact right
    # after aa1.call; record and code first committed together in 50f7b5ba1); not among I22-05's refs
    code = git('show', f'{DEC14_COMMIT}:{R}/{DEC14_CODE}')
    assert all(x in code for x in DEC14_SNIPPETS)
    assert first_commit(DEC14_CODE) == first_commit(DEC14_RECORD) == DEC14_COMMIT
    audit = {r['id']: r for r in load(DEC14_RECORD)['selected_replay']}
    k4 = load('k22-04-dec14-index/index.json')
    where = {}
    for loc in k4['locations']:
        where.setdefault(loc['digest'], f"{loc['container']}!{loc['member']}")
    for t in k4['trials']:
        if t['original_sha256'] in sel and t['completed']:
            role = 'model.json' if t['member'].endswith('.model.json') else 'cert.json'
            bound = audit[t['id']][t['arm']].get('checked_artifact_sha256') == t['witness_sha256']
            refs[t['original_sha256']].append(dict(
                run='K22-04 (Dec 14 review)', call=f"{t['id']}__{t['arm']}", timeout=False, status='completed trial',
                verifier='verify_model' if role == 'model.json' else 'verify_certificate_v4',
                roles={'cnf': t['original_sha256'], role: t['witness_sha256']},
                deposits={'cnf': [where[t['original_sha256']]], role: [where[t['witness_sha256']]]}, dec14_bound=bound))
    status, invocations = {}, []
    for src, xs in sorted(refs.items()):
        per = []
        for x in xs:
            ok, why = stored(src, x, store)
            files = checker_files(x['verifier'])
            have = all(Path(f).is_file() for f in files) and bool(files)
            if 'dec14_bound' in x:
                ident = 'witness digest' if x['dec14_bound'] else 'input digest'
            elif x['run'] in EIGHT:
                wd = {x['roles'][r] for r in WROLES if r in x['roles']}
                ident = ('witness digest' if wd & logs[x['run']] else
                         'input digest' if src in logs[x['run']] else 'neither')
            else:
                o = outside[(x['run'], src, x['call'])]
                own = [r for r, b in o['bound_roles'].items() if b['execution'] == x['run']]
                ident = ('witness digest' if own else 'copy of another execution\'s witness' if o['bound_roles'] else
                         'input digest' if o['source_digest_in_execution_record'] else 'neither')
            inv = dict(source=src, run=x['run'], call=x['call'], eight=x['run'] in EIGHT, stored=ok, why=why,
                       replayable=ok and have, checker=files, identified=ident, timeout=x['timeout'], status=x['status'])
            per.append(inv)
            invocations.append(inv)
        rank = ('witness digest', 'copy of another execution\'s witness', 'input digest', 'neither')
        status[src] = dict(
            verdict=sel[src]['verdict'], x251_miss=sel[src]['x251_miss'], timing=sel[src]['timing'],
            l22_04_verified=sel[src]['verified'], completion=sel[src]['completion'],
            stored=any(i['stored'] for i in per), replayable=any(i['replayable'] for i in per),
            identified=min((i['identified'] for i in per), key=rank.index),
            replayable_on_completed=any(i['replayable'] and not i['timeout'] for i in per),
            invocations=len(per))
    # host annotations: never read by any status above
    with_root = Path(scratch)
    ann = dict(
        as9=as9_host(as9_repository(), with_root)['summary'],
        k2021_work_files=sum((with_root / 'k2021' / f"{x['call']}.{s}").is_file() for xs in refs.values() for x in xs
                             if x['run'] == 'K20-21' for s in ('cert.json', 'model.json', 'rup')),
        aj11_work_files=len(list((with_root / 'aj11').glob('*__*'))) if (with_root / 'aj11').is_dir() else 0)
    return status, invocations, ann


def contrast(status, ann, refs_k2021_aj11):
    """two host-dependent rules, for contrast only"""
    promote = ann['as9']['t19_15_calls_by_result_and_witness_digest'].get('certified / equals manifest', 0)
    discard = sorted(s for s in refs_k2021_aj11 if ann['k2021_work_files'] == 0 and ann['aj11_work_files'] == 0)
    return dict(promote_as9_calls_by_host_witness=promote, discard_if_no_work_file=len(discard))


def overlap(status, invocations):
    s = status
    sets = {k: {x for x, v in s.items() if f(v)} for k, f in (
        ('stored', lambda v: v['stored']), ('replayable', lambda v: v['replayable']),
        ('witness digest in an execution record', lambda v: v['identified'] == 'witness digest'),
        ('input digest in an execution record (at best)', lambda v: v['identified'] == 'input digest'),
        ('neither', lambda v: v['identified'] == 'neither'))}
    by_src = defaultdict(set)
    for i in invocations:
        by_src[i['source']].add('eight' if i['eight'] else 'other')
    inv = Counter((i['eight'], i['stored'], i['replayable'], i['identified']) for i in invocations)
    return dict(
        sources={k: len(v) for k, v in sets.items()},
        stored_and_identified={k: len(sets['stored'] & v) for k, v in sets.items() if k not in ('stored', 'replayable')},
        sources_by_log_group=dict(Counter('+'.join(sorted(g)) for g in by_src.values())),
        invocations=len(invocations), distinct_invocations=len({(i['run'], i['call'], i['source']) for i in invocations}),
        invocations_by=dict(sorted({f"{'eight' if e else 'other'} · stored {st} · replayable {rp} · {idf}": n
                                    for (e, st, rp, idf), n in inv.items()}.items())))


def tally(status, keep):
    xs = [v for v in status.values() if keep(v)]
    c = Counter(v['verdict'] for v in xs)
    return dict(total=len(xs), SAT=c.get('SAT', 0), UNSAT=c.get('UNSAT', 0))


def main(scratch=None):
    for p, h in PINS.items():
        pinned(p, h)
    r2 = load('r24-02-missing-files/missing.json')
    assert r2['summary']['absent_counted_as_rejection'] == 0
    r3 = load('r24-03-deposit-portable/deposits.json')
    with tempfile.TemporaryDirectory() as empty:
        st_e, inv_e, ann_e = recount(empty)
        assert not any(Path(empty).iterdir())
    sel = {r['source'] for r in load('l22-04-selection-reconcile/selection.json')['rows']}
    assert set(st_e) == sel and len(sel) == 312
    host_report = None
    if scratch is not None:
        st_h, inv_h, ann_h = recount(scratch)
        assert json.dumps(st_h, sort_keys=True) == json.dumps(st_e, sort_keys=True)
        assert json.dumps(inv_h, sort_keys=True) == json.dumps(inv_e, sort_keys=True)
        host_report = dict(annotations=ann_h)
    k_aj = {r['source'] for r in r3['k20_21'] if r['witness_role'] == 'cert.json'} | {r['source'] for r in r3['aj11']}
    p8 = pinned(*P8)
    misses = {m['source']: m for m in p8['misses']}
    assert len(misses) == 41
    s = st_e
    summary = dict(
        originals=tally(s, lambda v: True), timed=tally(s, lambda v: v['timing'] == 'fit'),
        stored=tally(s, lambda v: v['stored']), replayable=tally(s, lambda v: v['replayable']),
        replayable_on_a_completed_call=tally(s, lambda v: v['replayable_on_completed']),
        identified=dict(Counter(v['identified'] for v in s.values())),
        not_stored=sorted((x[:16], v['verdict']) for x, v in s.items() if not v['stored']),
        stored_but_l22_04_in_run_check_only=sorted(x[:16] for x, v in s.items()
                                                   if v['replayable'] and v['l22_04_verified'] != 'replayed'),
        x251_misses=dict(
            total=41, inside_312=sum(m in s for m in misses), outside_312=sum(m not in s for m in misses),
            by_category={c: dict(n=sum(1 for m in misses.values() if m['category'] == c),
                                 inside_312=sum(1 for x, m in misses.items() if m['category'] == c and x in s),
                                 replayable=sum(1 for x, m in misses.items() if m['category'] == c and x in s and s[x]['replayable']))
                         for c in sorted({m['category'] for m in misses.values()})},
            inside_312_identified=dict(Counter(s[x]['identified'] for x in misses if x in s))),
        overlap=overlap(s, inv_e),
        empty_scratch=dict(
            status_identical_with_a_host_root='asserted whenever a scratch root is given (not recorded here, so this '
                                              'file does not depend on the host)',
            set_equals_l22_04=True, promoted=0, discarded=0,
            host_dependent_rules_for_contrast=dict(
                empty=contrast(s, ann_e, k_aj),
                reading='under an empty root a "discard if the producer work file is missing" rule would drop the '
                        f'{len(k_aj)} K20-21 / AJ11 UNSAT originals whose work files Q24-06 / Q24-07 compared; a '
                        '"promote on a matching host witness" rule would add AS9 inputs only where the host still has '
                        'files. Neither rule is used: every status above reads the repository only.')),
        inputs=dict(pins={k: v[:8] for k, v in PINS.items()}, p24_08=P8[1][:8]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'reconcile.json').write_text(json.dumps(dict(summary=summary, originals=s, invocations=inv_e),
                                                   indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('overlap',)}, indent=1, sort_keys=True))
    print(json.dumps(summary['overlap'], indent=1, sort_keys=True))
    if host_report:
        print('HOST (printed only):', json.dumps(dict(as9=host_report['annotations']['as9']['t19_15_calls_by_result_and_witness_digest'],
                                                      k2021=host_report['annotations']['k2021_work_files'],
                                                      aj11=host_report['annotations']['aj11_work_files'],
                                                      contrast=contrast(st_h, host_report['annotations'], k_aj))))


if __name__ == '__main__':
    main(*sys.argv[1:])
