"""R24-01: make the AS9 trace (Q24-01) reproducible without host files.
Inputs (read only): Q24-01's historical trace (pinned by sha256, never rewritten); at ad0395385 the AS9 manifest and
T19-15's log (asserted equal to HEAD); the AS9, AT1 and T19-15 deposits and the ten named indexes Q24-01 searched; the
producer snippets Q24-01 asserted. Q24-01's helper functions are imported unchanged.
  repository  the manifest join of the 72 log positions, the reference search in the three deposits and ten named
              indexes, AT1 and AS9 eval joins: everything Q24-01 derived from Git alone. Written to portable.json, which
              must be byte-identical whatever scratch root is given.
  compare     every repository field of portable.json against the same field of the historical trace (calls,
              entries without 'scratch', summary without 'scratch'), field by field.
  host        optional scratch observations at the producers' exact paths under a given root, kept in a separate
              object. A missing file is {'status': 'unavailable'}; a missing time range is reported as unavailable
              instead of taking the minimum of an empty list.
  control     the repository pass and the host pass are run with a fresh empty directory as scratch root; the
              repository output must equal the one made with the given root, and every host field must be unavailable.
No checker, producer or solver is run; nothing is copied or regenerated.
Output: experiments/results/r24-01-as9-portable/{portable.json, control.json}
Run from the repository root: python3 -m experiments.claude_r24_01_as9_portable [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task R24-01.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

from experiments.claude_q24_01_as9_trace import (ARMS, DEPOSITS, INDEXES, PINNED, R, REV, SNIPPETS, git, load, stat,
                                                 walk)

OUT = Path('experiments/results/r24-01-as9-portable')
HIST = 'q24-01-as9-trace/trace.json'
HIST_SHA = 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369'
ROLES = ('model.json', 'cert.json', 'rup', 'cnf')
UNAVAILABLE = dict(status='unavailable')


def repository():
    for p in PINNED:
        assert git('show', f'{REV}:{R}/{p}', text=False) == (R / p).read_bytes(), p
    for f, s in SNIPPETS:
        assert s in git('show', f'{REV}:{f}'), (f, s)
    man = load(PINNED[0])
    log = load(PINNED[1])['T19-15']
    assert len(man) == 12 and len(log) == 72
    key = lambda r: (r['n'], r['k'], r['kind'], r['truth'])
    lookup = {key(m): m for m in man}
    assert len(lookup) == 12
    calls = []
    for i, row in enumerate(log):
        m = lookup[key(row)]
        assert m is man[i // 6] and row['pair'] == (i % 6) // 2 and row['arm'] == ARMS[i % 6]
        assert not ({'sha256', 'witness_sha256'} & set(row)) and m['sha256'] not in json.dumps(row)
        tag = f"{m['name']}_{row['pair']}_{row['arm']}"
        calls.append(dict(at=f'{R}/t19-15-23/run.json $.T19-15[{i}]', name=m['name'], tag=tag, result=row['result'],
                          replay=row.get('replay'), scratch_input=f"SCRATCH/as9/src/{m['name']}.cnf",
                          witness_prefix=f'WORK/certs/{tag}.'))
    files = [(g, p) for g, ps in DEPOSITS.items() for p in ps] + [('named index', p) for p in INDEXES]
    needles = {m['sha256']: dict(full_digest=m['sha256'], canonical_digest=m['canonical_sha256'], name=m['name'],
                                 tags=sorted({c['tag'] for c in calls if c['name'] == m['name']})) for m in man}
    refs = {m['sha256']: [] for m in man}
    searched = {}
    for g, p in files:
        n = 0
        for path, s in walk(load(p)):
            n += 1
            for d, nd in needles.items():
                hit = [k for k in ('full_digest', 'canonical_digest') if nd[k] in s]
                hit += ['tag ' + t for t in nd['tags'] if t in s]
                if not hit and nd['name'] in s:
                    hit = ['name']
                if hit:
                    refs[d].append(dict(deposit=g, file=p, path=path, matched=hit,
                                        value=s if len(s) <= 120 else s[:117] + '...'))
        searched[p] = dict(group=g, strings=n, sha256=sha256((R / p).read_bytes()).hexdigest()[:16])
    at1 = [r for r in load('at1-latin-complete/run.json')['rows'] if r['set'] == 'as9-futoshiki-large']
    assert len(at1) == 12 and {key(r) for r in at1} == set(lookup)
    at1_by = {lookup[key(r)]['sha256']: dict(verdict=r['verdict'], cpu=r['cpu'], nodes=r['nodes']) for r in at1}
    as9_eval = {r['name']: r for r in load('as9-futoshiki-large/eval.jsonl')}
    assert set(as9_eval) == {m['name'] for m in man}
    entries = []
    for m in man:
        d = m['sha256']
        cs = [c for c in calls if c['name'] == m['name']]
        named = [r for r in refs[d] if r['deposit'] == 'named index']
        entries.append(dict(
            full_digest=d, name=m['name'], canonical_digest=m['canonical_sha256'], n=m['n'], k=m['k'], kind=m['kind'],
            truth=m['truth'], t19_15=dict(Counter(c['result'] for c in cs)),
            references=refs[d], reference_files=sorted({r['file'] for r in refs[d]}), named_index_refs=len(named),
            as9_eval=dict(result=as9_eval[m['name']]['result'], replay=as9_eval[m['name']].get('replay'), tag=m['name']),
            at1=at1_by[d], as3=m.get('as3')))
    summary = dict(
        revision=REV, calls=len(calls), entries=len(man),
        t19_15_results=dict(Counter(c['result'] for c in calls)),
        entries_by_t19_15=dict(Counter(json.dumps(e['t19_15'], sort_keys=True) for e in entries)),
        references=dict(
            by_file={p: sum(r['file'] == p for e in entries for r in e['references']) for p in searched},
            named_index_refs=sum(e['named_index_refs'] for e in entries),
            tag_refs=sum(any(x.startswith('tag ') for x in r['matched']) for e in entries for r in e['references']),
            at1='joined by (n, k, kind, truth) only; no name, digest or tag in the rows'),
        stored_bytes_in_deposits=sum(e['named_index_refs'] for e in entries),
        searched=searched)
    return dict(summary=summary, entries=entries, calls=calls)


def observe(path):
    x = stat(path)
    return dict(status='present', **x) if x else dict(UNAVAILABLE)


def host(repo, scratch):
    """Optional scratch observations at the exact producer paths; nothing here enters the repository object."""
    scratch = Path(scratch)
    t1915, as9 = scratch / 't1915' / 'certs', scratch / 'as9'
    entries, times, binds = [], [], Counter()
    for e in repo['entries']:
        per_call = []
        for c in (c for c in repo['calls'] if c['name'] == e['name']):
            w = {s: observe(t1915 / f"{c['tag']}.{s}") for s in ROLES}
            proof = next((x.get('names_proof') for x in w.values() if x.get('names_proof')), None)
            if proof:
                w['named proof ' + proof] = observe(t1915 / proof)
            got = sorted({x['witness_cnf_sha256'] for x in w.values() if x.get('witness_cnf_sha256')})
            bind = 'unavailable' if not got else 'equals manifest' if got == [e['full_digest']] else 'differs'
            binds[(c['result'], bind)] += 1
            times += [x['mtime'] for x in w.values() if x['status'] == 'present']
            per_call.append(dict(at=c['at'], tag=c['tag'], files=w, witness_digest=bind))
        entries.append(dict(full_digest=e['full_digest'], input=observe(as9 / 'src' / f"{e['name']}.cnf"),
                            as9_witness={s: observe(as9 / 'certs' / f"{e['name']}.{s}") for s in ROLES},
                            t19_15_calls=per_call))
    files = [x for e in entries for x in [e['input'], *e['as9_witness'].values()] +
             [y for c in e['t19_15_calls'] for y in c['files'].values()]]
    summary = dict(
        deposited=False, reproducible_from_repository=False,
        files=dict(Counter(x['status'] for x in files)),
        inputs_present=sum(e['input']['status'] == 'present' for e in entries),
        as9_witness_files=sum(x['status'] == 'present' for e in entries for x in e['as9_witness'].values()),
        t19_15_calls_by_result_and_witness_digest={f'{r} / {b}': n for (r, b), n in sorted(binds.items())},
        mtime_range=dict(status='present', first=min(times), last=max(times)) if times else
        dict(UNAVAILABLE, reason='no file present, so no file time'))
    return dict(summary=summary, entries=entries)


def compare(repo, hist):
    """Every repository field against the historical trace, field by field."""
    out = Counter()
    diffs = []
    def eq(where, a, b):
        out['equal' if a == b else 'different'] += 1
        if a != b:
            diffs.append(where)
    assert len(repo['calls']) == len(hist['calls']) and len(repo['entries']) == len(hist['entries'])
    for i, (a, b) in enumerate(zip(repo['calls'], hist['calls'])):
        assert a.keys() == b.keys()
        for k in a:
            eq(f'calls[{i}].{k}', a[k], b[k])
    host_only = set()
    for i, (a, b) in enumerate(zip(repo['entries'], hist['entries'])):
        host_only |= set(b) - set(a)
        for k in a:
            eq(f'entries[{i}].{k}', a[k], b[k])
    hs = hist['summary']
    host_only |= {'summary.' + k for k in set(hs) - set(repo['summary'])}
    for k in repo['summary']:
        eq(f'summary.{k}', repo['summary'][k], hs[k])
    return dict(fields=dict(out), different=diffs, historical_host_fields_not_compared=sorted(host_only))


def dump(o):
    return json.dumps(o, indent=1, sort_keys=True) + '\n'


def main(scratch=None):
    hb = (R / HIST).read_bytes()
    assert sha256(hb).hexdigest() == HIST_SHA
    hist = json.loads(hb)
    repo = repository()
    with tempfile.TemporaryDirectory() as empty:
        assert not any(Path(empty).iterdir())
        repo_empty = repository()
        control_host = host(repo_empty, empty)
    assert dump(repo) == dump(repo_empty)
    assert all(x['status'] == 'unavailable' for e in control_host['entries'] for x in
               [e['input'], *e['as9_witness'].values()] + [y for c in e['t19_15_calls'] for y in c['files'].values()])
    cmp = compare(repo, hist)
    assert cmp['different'] == []
    assert (R / HIST).read_bytes() == hb
    OUT.mkdir(parents=True, exist_ok=True)
    portable = dict(repository=repo, historical_trace=dict(path=f'{R}/{HIST}', sha256=HIST_SHA, comparison=cmp))
    (OUT / 'portable.json').write_text(dump(portable))
    control = dict(scratch_root='fresh empty temporary directory', repository_output_identical=True,
                   host=control_host['summary'],
                   host_files_unavailable=sum(len(e['as9_witness']) + 1 + sum(len(c['files']) for c in e['t19_15_calls'])
                                              for e in control_host['entries']))
    (OUT / 'control.json').write_text(dump(control))
    report = dict(repository_fields=cmp['fields'], historical_host_fields_not_compared=cmp[
        'historical_host_fields_not_compared'], control=control['host'])
    if scratch is not None:
        # Host-only: printed, never written to the repository output.
        report['host'] = host(repo, scratch)['summary']
    print(dump(report), end='')


if __name__ == '__main__':
    main(*sys.argv[1:])
