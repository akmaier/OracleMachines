"""F25-07: what changes between the compact 43-deposit option and the complete 45-deposit archive.
Two separate questions, answered separately:
  1. Losses. For each file set (option: E25-01's 43 deposits; archive: the Dec 25 morning review's 45) every single
     omission is tested against every accepted set of every original (the morning review's sets with checked
     receipts). A loss pair is (file, original) with no accepted set left. Pairs are reconciled 118 versus 116 and
     broken down by verdict, by whether the original is timed and its E25-05 match class, by input and by the roles
     the omitted file alone held. Both the number of loss pairs and the number of affected originals are reported.
  2. Verdict without the chosen evidence. For a timed original the chosen call's set is its selected set (asserted
     against the Dec 23 evening records). Where an omission removes that set and another accepted set survives, the
     verdict is kept but the chosen call's evidence is not. Each case is listed with the surviving set and whether
     that set has a qualifying timed position of its own among the 282.
Copies come from E25-01's members.tsv (option) and the morning review's content index (archive), which must agree on
the 43 shared deposits. The afternoon review's rows for both file sets must be reproduced. No payload is copied and no
checker is run; F25-06 checks the bytes.
Outputs: experiments/results/f25-07-option-vs-archive/{loss_pairs.tsv, option_vs_archive.json}
Run from the repository root: python3 -m experiments.claude_f25_07_option_vs_archive
Written by Opus (Claude Opus 5.5) for todo.md task F25-07.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy

R = Path('experiments/results')
OUT = R / 'f25-07-option-vs-archive'
PINS = {'e25-01-backup-index/deposits.tsv': 'd3aab72afce415fc1dcda1f47379a6d9f601abf342d4e3aa10635fce8c9fdf82',
        'e25-01-backup-index/members.tsv': '9ea227530fc054add161b22e2a8758324b04fbf0a2bff939d85e6d574e55e483',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'e25-05-timing-companion/positions.csv': '44a78233072e9070d4dc9c698f3a2aa11d68033e8de62d614eb97f08e18988dc',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec25-afternoon-review/audit.json':
            '03e152615a90db92f6a9176d17f4b9a652a1a5f265359df189d110381e7061ca'}
ADDED = ['d21-05-y2018-deposit/objects.tar.gz', 'g22-01-aj5-witnesses/focus-sources.tar.gz',
         'g22-11-aj5-replication/bundles.tar.gz',
         'cnf-opus-dec17-review/evidence/1eff9688fed841678da9b540ce94839e2ff82e0691c52a14e2557ae30a28f8da_v7k23.model.json.gz']


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def tsv(p):
    head, *body = pinned(p).decode().splitlines()
    keys = head.split('\t')
    return [dict(zip(keys, line.split('\t'))) for line in body]


def short(path):
    return str(Path(path).relative_to(R)) if str(path).startswith(str(R)) else str(path)


def analyse(files, copies, sets, selected):
    """Single omissions over `files`: loss pairs and rescues by a non-selected accepted set."""
    held = lambda d: copies.get(d, set()) & files
    losses, rescues, sel_pairs = [], [], 0
    for h in sorted(sets):
        sel = selected[h]
        for f in sorted({x for _, d in sel for x in held(d)}):
            lost_roles = sorted(r for r, d in sel if held(d) == {f})
            if not lost_roles:
                continue
            sel_pairs += 1
            alive = sorted(k for k in sets[h] if k != sel and all(held(d) - {f} for _, d in k))
            if alive:
                rescues.append(dict(source=h, file=f, lost_roles=lost_roles, surviving=alive))
            else:
                losses.append(dict(source=h, file=f, lost_roles=lost_roles))
    return losses, rescues, sel_pairs


def main():
    deposits = tsv('e25-01-backup-index/deposits.tsv')
    members = tsv('e25-01-backup-index/members.tsv')
    manifest = {e['source']: e for e in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']}
    companion = {r['source']: r for r in csv.DictReader(io.StringIO(
        pinned('e25-05-timing-companion/timing_companion.csv').decode()))}
    positions = list(csv.DictReader(io.StringIO(pinned('e25-05-timing-companion/positions.csv').decode())))
    verified = json.loads(pinned('cnf-opus-dec23-evening-review/audit.json'))['verified']
    afternoon = json.loads(pinned('cnf-opus-dec25-afternoon-review/audit.json'))
    pinned('cnf-opus-dec25-morning-review/audit.py')
    stream = io.StringIO()
    with redirect_stdout(stream):
        morning = runpy.run_path(str(R / 'cnf-opus-dec25-morning-review/audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')

    option = {d['path'] for d in deposits}
    archive = {str(R / p) for p in map(short, morning['paths'])}
    assert len(option) == 43 and len(archive) == 45 and option < archive
    outside = sorted(short(p) for p in archive - option)
    assert outside == sorted(a for a in ADDED if not any(d['path'] == str(R / a) for d in deposits))
    assert len(outside) == 2
    copies45 = {d: {str(R / f) for f in fs} for d, fs in morning['copies'].items()}
    copies43 = defaultdict(set)
    for m in members:
        copies43[m['content_sha256']].add(m['deposit'])
    assert all(copies45.get(d, set()) & option == s for d, s in copies43.items())
    sets = {h: set(v) for h, v in morning['answers'].items()}
    selected = {h: tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items())) for h, e in manifest.items()}
    assert all(selected[h] in sets[h] for h in sets) and len(sets) == 312

    res = {}
    for label, files, copies in (('option', option, copies43), ('archive', archive, copies45)):
        losses, rescues, sel_pairs = analyse(files, copies, sets, selected)
        per_file = Counter(x['file'] for x in losses)
        keep_any = set(sets) - {x['source'] for x in losses}
        keep_sel = keep_any - {x['source'] for x in rescues}
        added = sorted(short(p) for p in files - {d['path'] for d in deposits if d['group'] == 'export'})
        row = next(r for r in afternoon['comparisons'] if r['added'] == added)
        for kind, keep, pairs in (('selected', keep_sel, sel_pairs), ('any_checked', keep_any, len(losses))):
            c = Counter(manifest[h]['verdict'] for h in keep)
            got = dict(surviving=dict(SAT=c['SAT'], UNSAT=c['UNSAT'], n=len(keep)), loss_pairs=pairs,
                       worst=max(per_file.values()) if kind == 'any_checked' else row[kind]['worst'])
            assert got == row[kind], (label, kind, got, row[kind])
        res[label] = dict(losses=losses, rescues=rescues, sel_pairs=sel_pairs, row=row)
    assert len(res['option']['losses']) == 118 and len(res['archive']['losses']) == 116

    # question 1: reconcile the pairs
    def key(x):
        return x['file'], x['source']
    o = {key(x): x for x in res['option']['losses']}
    a = {key(x): x for x in res['archive']['losses']}
    assert a.keys() <= o.keys()
    extra = [o[k] for k in sorted(o.keys() - a.keys())]
    assert {short(x['file']): 1 for x in extra} == afternoon['two_deposit_extra_losses']
    for k in a:
        assert a[k]['lost_roles'] == o[k]['lost_roles']

    def timing(h):
        c = companion.get(h)
        return ('timed, ' + c['match']) if c else 'untimed'

    def breakdown(pairs):
        orig = {x['source'] for x in pairs}
        return dict(
            loss_pairs=len(pairs), originals=len(orig),
            by_verdict=dict(pairs=dict(Counter(manifest[x['source']]['verdict'] for x in pairs)),
                            originals=dict(Counter(manifest[h]['verdict'] for h in orig))),
            by_timing=dict(pairs=dict(Counter(timing(x['source']) for x in pairs)),
                           originals=dict(Counter(timing(h) for h in orig))),
            by_role=dict(Counter('+'.join(x['lost_roles']) for x in pairs)),
            originals_by_pairs=dict(Counter(Counter(x['source'] for x in pairs).values())))
    recon = dict(option=breakdown(list(o.values())), archive=breakdown(list(a.values())),
                 shared_pairs=len(a), option_only=[dict(id=manifest[x['source']]['id'], file=short(x['file']),
                                                        verdict=manifest[x['source']]['verdict'],
                                                        timing=timing(x['source']), lost_roles=x['lost_roles'],
                                                        protected_in_archive_by=None) for x in extra])
    for row, x in zip(recon['option_only'], extra):
        h = x['source']
        for k in sorted(sets[h]):
            if all((copies45.get(d, set()) & archive) - {x['file']} for _, d in k):
                row['protected_in_archive_by'] = dict(
                    set='selected' if k == selected[h] else 'alternate',
                    files=sorted({short(f) for _, d in k for f in (copies45[d] & archive) - {x['file']}}),
                    roles=[r for r, _ in k])
                break
    assert all(r['protected_in_archive_by'] for r in recon['option_only'])
    assert recon['option']['originals'] == recon['archive']['originals'] == 105

    # question 2: verdict kept, chosen evidence lost
    retained = {(v['run'], v['call'], v['hashes']['cnf']): tuple(sorted(v['hashes'].items())) for v in verified}
    timed_sets = defaultdict(list)
    for p in positions:
        k = retained.get((p['run'], p['tag'], p['source']))
        if k:
            timed_sets[k].append(p['position'])
    for h, c in companion.items():
        assert retained[(c['match_run'], c['match_tag'], h)] == selected[h]
    rescue_rows = {}
    for label in ('option', 'archive'):
        rows = []
        for x in res[label]['rescues']:
            h = x['source']
            rows.append(dict(id=manifest[h]['id'], verdict=manifest[h]['verdict'], timing=timing(h),
                             omitted=short(x['file']), chosen_roles_lost=x['lost_roles'],
                             surviving=[dict(set={r: d for r, d in k},
                                             changed_roles=sorted(r for r, d in k if (r, d) not in selected[h]),
                                             qualifying_timed_positions=sorted(timed_sets.get(k, [])))
                                        for k in x['surviving']],
                             verdict_kept=True, chosen_call_evidence_kept=False))
        rescue_rows[label] = rows
    assert len(rescue_rows['option']) == 4
    only_archive = sorted({(r['id'], r['omitted']) for r in rescue_rows['archive']} -
                          {(r['id'], r['omitted']) for r in rescue_rows['option']})

    OUT.mkdir(parents=True, exist_ok=True)
    lines = ['\t'.join(['file', 'id', 'verdict', 'timing', 'lost_roles', 'in_option', 'in_archive'])]
    for k in sorted(o):
        x = o[k]
        lines.append('\t'.join([short(x['file']), manifest[x['source']]['id'], manifest[x['source']]['verdict'],
                                timing(x['source']), '+'.join(x['lost_roles']), 'loss', 'loss' if k in a else
                                'protected']))
    (OUT / 'loss_pairs.tsv').write_text('\n'.join(lines) + '\n')
    result = dict(task='F25-07', inputs=PINS, files=dict(option=43, archive=45, outside_option=outside),
                  afternoon_rows=dict(option=res['option']['row'], archive=res['archive']['row']),
                  question_1_losses=recon,
                  question_2_verdict_without_chosen_evidence=dict(
                      option=rescue_rows['option'], archive=rescue_rows['archive'],
                      archive_only=[dict(id=i, omitted=f) for i, f in only_archive],
                      selected_loss_pairs=dict(option=res['option']['sel_pairs'],
                                               archive=res['archive']['sel_pairs'])))
    (OUT / 'option_vs_archive.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(option=recon['option'], archive=recon['archive'], option_only=recon['option_only'],
                          rescues={k: [(r['id'], r['omitted'], [(len(x['changed_roles']), x['qualifying_timed_positions'])
                                                                for x in r['surviving']]) for r in v]
                                   for k, v in rescue_rows.items()}),
                     indent=1))


if __name__ == '__main__':
    main()
