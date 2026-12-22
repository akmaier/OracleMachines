"""H22-06: G22-03's count table regenerated from its data (deps.json, joint.json), with a partition check and fixtures.
Classes of the 41 traced files: individually required (leave-one-out fails); required as a group (a group of files with
identical decompressed content whose joint removal fails, any one member suffices); merely read (a group whose removal
leaves the output digest unchanged). Checks:
  partition   every traced file (deps required + merely_read) is in exactly one class; the groups cover exactly the
              merely_read list; no file twice; sizes add to 41;
  consistency each class agrees with the recorded runs: required <=> leave-one-out failed; a group's status <=> its
              recorded removal run; every group member's decompressed sha256 = the group's content digest, every file's
              sha256 at HEAD = deps.json; minimal set = required + one member of each required group (31) and its recorded
              run passed;
  fixtures    on copies of the two JSON objects: a duplicated member, a missing member and a misclassified member (a
              required group relabelled merely read) are each detected by the same checks.
The review's saved controls (cnf-opus-dec22-early-review/portable-controls.json) are referenced, not rerun: the four
pair substitutions (one member of each required pair, all four choices) and the three omission controls (either pair or
both removed).
Output: experiments/results/h22-06-g22-03-tables/tables.json.
Run from the repository root: python3 -m experiments.claude_h22_06_g22_03_tables
Written by Opus (Claude Opus 5.5) for todo.md task H22-06.
"""
import copy
import gzip
import hashlib
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'h22-06-g22-03-tables'
DIGEST = '008d9d6f027d4bbe1c92d9ac16f5f46ce4cf08c889437dc3bb5dc417c85191ed'


def problems(deps, joint, disk=True):
    out = []
    req = [f['path'] for f in deps['required']]
    read = [f['path'] for f in deps['merely_read']]
    traced = req + read
    if len(set(traced)) != len(traced):
        out.append('a file appears twice in deps (required / merely_read)')
    grouped = [p for g in joint['groups'] for p in g['files']]
    if len(set(grouped)) != len(grouped):
        out.append('a file appears in two groups or twice in one group: ' + ', '.join(sorted({p for p in grouped if grouped.count(p) > 1})))
    if set(grouped) != set(read):
        out.append('groups do not cover exactly the merely-read files: missing ' + str(sorted(set(read) - set(grouped))) + ', extra ' + str(sorted(set(grouped) - set(read))))
    if set(grouped) & set(req):
        out.append('a required file is also in a group')
    loo = deps['leave_one_out']
    for p in req:
        if loo.get(p, {}).get('rc') == 0:
            out.append(f'required but its leave-one-out passed: {p}')
    for p in read:
        if loo.get(p, {}).get('rc') not in (0, None):
            out.append(f'merely read but its leave-one-out failed: {p}')
    for g in joint['groups']:
        ok = g['removing_the_group']['ok']
        want = 'merely read' if ok else 'required as a group (any one member suffices)'
        if g['status'] != want:
            out.append(f"group {g['content_sha256'][:8]} labelled {g['status']!r} but its removal {'passed' if ok else 'failed'}")
        if disk:
            for p in g['files']:
                if hashlib.sha256(gzip.decompress(Path(p).read_bytes())).hexdigest() != g['content_sha256']:
                    out.append(f'decompressed content differs from the group digest: {p}')
    if disk:
        for f in deps['required'] + deps['merely_read']:
            if hashlib.sha256(Path(f['path']).read_bytes()).hexdigest() != f['sha256']:
                out.append(f"sha256 at HEAD differs from deps.json: {f['path']}")
    req_groups = [g for g in joint['groups'] if not g['removing_the_group']['ok']]
    mset = set(joint['minimal_portable_set'])
    if not set(req) <= mset or any(len(mset & set(g['files'])) != 1 for g in req_groups) or len(mset) != len(req) + len(req_groups):
        out.append('minimal portable set is not required + one member of each required group')
    if not joint['minimal_portable_set_run']['ok']:
        out.append('minimal portable set run did not pass')
    return out


def table(deps, joint):
    req_groups = [g for g in joint['groups'] if not g['removing_the_group']['ok']]
    opt_groups = [g for g in joint['groups'] if g['removing_the_group']['ok']]
    return dict(traced=len(deps['required']) + len(deps['merely_read']),
                individually_required=len(deps['required']),
                required_groups=len(req_groups), required_group_files=sum(len(g['files']) for g in req_groups),
                required_group_sizes=sorted(len(g['files']) for g in req_groups),
                optional_groups=len(opt_groups), optional_group_files=sum(len(g['files']) for g in opt_groups),
                optional_group_sizes=sorted(len(g['files']) for g in opt_groups),
                minimal_portable_set=len(joint['minimal_portable_set']),
                not_individually_required=len(deps['merely_read']))


def main():
    deps = json.loads((R / 'g22-03-offline-deps/deps.json').read_text())
    joint = json.loads((R / 'g22-03-offline-deps/joint.json').read_text())
    t = table(deps, joint)
    base = problems(deps, joint)
    fx = {}
    d2, j2 = copy.deepcopy(deps), copy.deepcopy(joint)
    j2['groups'][2]['files'].append(j2['groups'][0]['files'][0])
    fx['duplicated member'] = problems(d2, j2, disk=False)
    d2, j2 = copy.deepcopy(deps), copy.deepcopy(joint)
    j2['groups'][-1]['files'].pop()
    fx['missing member'] = problems(d2, j2, disk=False)
    d2, j2 = copy.deepcopy(deps), copy.deepcopy(joint)
    j2['groups'][0]['status'] = 'merely read'
    fx['misclassified member (required group relabelled merely read)'] = problems(d2, j2, disk=False)
    d2, j2 = copy.deepcopy(deps), copy.deepcopy(joint)
    moved = d2['merely_read'].pop(next(i for i, f in enumerate(d2['merely_read']) if f['path'] == j2['groups'][0]['files'][0]))
    d2['required'].append(moved)
    fx['misclassified member (group member listed as individually required)'] = problems(d2, j2, disk=False)
    fixtures = {k: dict(detected=bool(v), problems=v) for k, v in fx.items()}
    ctl = json.loads((R / 'cnf-opus-dec22-early-review/portable-controls.json').read_text())
    req_groups = [g for g in joint['groups'] if not g['removing_the_group']['ok']]
    member = {p: i for i, g in enumerate(req_groups) for p in g['files']}
    subs = {k: v for k, v in ctl.items() if k.startswith('pair_choice')}
    choices = {k: tuple(sorted(v['files'])) for k, v in subs.items()}
    omits = {k: v for k, v in ctl.items() if k.startswith('omit') or k == 'required'}
    saved = dict(substitutions={k: dict(files=[Path(p).name for p in v['files']], paths=v['paths'], verdict=v['verdict'], digest_ok=v['summary_sha256'] == DIGEST)
                                for k, v in subs.items()},
                 substitutions_cover_all_four_choices=len(set(choices.values())) == 4 and all(sorted(member[p] for p in c) == [0, 1] for c in choices.values()),
                 omissions={k: dict(kept=[Path(p).name for p in v['files']], paths=v['paths'], verdict=v['verdict'], reason=(v['reason'] or '')[:120]) for k, v in omits.items()},
                 all_substitutions_pass=all(v['verdict'] == 'PASS' and v['summary_sha256'] == DIGEST and v['paths'] == 31 for v in subs.values()),
                 all_omissions_fail=all(v['verdict'] == 'FAIL' for v in omits.values()) and len(omits) == 3)
    doc = Path('research/opus-results/2026-12-22-G22-03-offline-deps.md').read_text()
    claims = {'41 files are read': '41 files are read' in doc, '29 required': '29 required' in doc,
              'eight more files in six optional groups': 'eight more files in six optional groups' in doc,
              'minimal portable set of 31 files': 'minimal portable set of 31 files' in doc,
              'Two groups are required as a group': 'Two groups are required as a group' in doc}
    expect = dict(traced=41, individually_required=29, required_groups=2, required_group_files=4, optional_groups=6, optional_group_files=8, minimal_portable_set=31)
    out = dict(table=t, table_matches_corrected_text={k: t[k] == v for k, v in expect.items()}, doc_phrases_present=claims,
               partition_and_consistency_problems=base, partition_ok=not base,
               fixtures=fixtures, fixtures_all_detected=all(v['detected'] for v in fixtures.values()),
               saved_review_controls=saved,
               groups=[dict(content_sha256=g['content_sha256'], status=g['status'], files=[Path(p).name for p in g['files']],
                            removal=dict(ok=g['removing_the_group']['ok'], out=g['removing_the_group']['out'][:160])) for g in joint['groups']])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'tables.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'groups'}, indent=1))


if __name__ == '__main__':
    main()
