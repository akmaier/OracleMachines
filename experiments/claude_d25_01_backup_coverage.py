"""D25-01: which backups protect the portable export.
The Dec 25 noon review counted, per file list, the originals whose checked answer survives every single-file omission:
the 41 deposits of the C25-08 export lose up to 200 answers to one omission, the 45 deposits of I22-05 at most 37.
This script reconciles the two by the four deposits outside the export. For each of them it records
  file           the actual size, git blob and sha256 of the tracked file;
  content        members, distinct (uncompressed) digests, the digests that checked sets read, and those held by no
                 file of the export;
  recovery       for the export plus this file alone: the originals whose selected set (C25-07) or any checked set
                 (replay, timed, alternate; as in the morning review) survives every single omission, with ids and
                 verdicts, the worst single loss, and the originals it restores when the K20-22 y2018 bundle is lost.
All 16 combinations of the four files are then counted by verdict, from 2/4 survivors (export) to 204/207 (archive).
Content comes from the Dec 25 morning review module (run unchanged; its stdout must equal its tracked audit.json).
Each excluded deposit is re-read here and its digests compared with that module's. Controls on temporary copies:
a copy of each excluded deposit with one needed member altered loses exactly the originals that depended on it.
No producer, solver or checker is run, and no deposit is written.
Output: experiments/results/d25-01-backup-coverage/coverage.json
Run from the repository root: python3 -m experiments.claude_d25_01_backup_coverage
Written by Opus (Claude Opus 5.5) for todo.md task D25-01.
"""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
import io
from itertools import combinations
import json
from pathlib import Path
import runpy
import subprocess
import tarfile
import tempfile

R = Path('experiments/results')
OUT = R / 'd25-01-backup-coverage'
MORNING = R / 'cnf-opus-dec25-morning-review'
PINS = {'cnf-opus-dec25-morning-review/audit.py': 'c2c0a0b6a6ddcc9173ce205889e3cc16f1333e20d52ff4df8ea7e3966943d770',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'cnf-opus-dec25-noon-review/audit.json': '3c69b56987d6d06e09f78f964cf07d5df451bce4a6eb7ca17a836db920ac2e88',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4'}
Y2018 = 'e21-01-timer-deposit/k20-22-y2018.tar.gz'
PAIRED = 'cnf-opus-dec16-noon/paired-evidence.tar.gz'


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def scan(path):
    """(member, stored bytes) for a deposit; a loose file is one member named None."""
    if path.name.endswith(('.tar.gz', '.tar', '.tgz')):
        with tarfile.open(path, 'r|*') as t:
            for item in t:
                if item.isfile():
                    yield item.name, t.extractfile(item).read()
    else:
        yield None, path.read_bytes()


def digest(data):
    return sha256(gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data).hexdigest()


class Universe:
    """Availability of checked sets by content over a list of files."""

    def __init__(self, copies):
        self.copies = copies                       # digest -> set of file names

    def available(self, key, files):
        return all(self.copies.get(d, set()) & files for _, d in key)

    def robust(self, files, accepted):
        """originals with some accepted set available after every single omission; per-file losses"""
        losses = {}
        keep = set(accepted)
        for f in sorted(files):
            rest = files - {f}
            lost = {h for h, sets in accepted.items() if not any(self.available(k, rest) for k in sets)}
            losses[f] = lost
            keep -= lost
        full = {h for h, sets in accepted.items() if any(self.available(k, files) for k in sets)}
        return keep, losses, full


def main():
    stream = io.StringIO()
    pinned('cnf-opus-dec25-morning-review/audit.py')
    with redirect_stdout(stream):
        morning = runpy.run_path(str(MORNING / 'audit.py'))
    assert stream.getvalue().encode() == pinned('cnf-opus-dec25-morning-review/audit.json')
    noon = json.loads(pinned('cnf-opus-dec25-noon-review/audit.json'))
    manifest = json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']
    archive = {r['source']: r for r in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    name = {h: r['id'] for h, r in archive.items()}
    verdict = {h: r['verdict'] for h, r in archive.items()}

    chosen = {e['source']: {tuple(sorted((k, x['sha256']) for k, x in e['set']['roles'].items()))} for e in manifest}
    anyset = {h: set(v) for h, v in morning['answers'].items()}
    assert chosen.keys() == anyset.keys() == archive.keys() and all(chosen[h] <= anyset[h] for h in chosen)
    export = {str(Path(x['deposit']).relative_to(R)) for e in manifest for x in e['set']['roles'].values()}
    archive45 = {str(p.relative_to(R)) for p in morning['paths']}
    excluded = sorted(archive45 - export)
    assert len(export) == 41 and len(archive45) == 45 and export < archive45 and len(excluded) == 4
    U = Universe({d: set(f) for d, f in morning['copies'].items()})

    def by_verdict(hs):
        c = Counter(verdict[h] for h in hs)
        return dict(n=len(hs), SAT=c['SAT'], UNSAT=c['UNSAT'])

    def ids(hs):
        return sorted(name[h] for h in hs)

    def state(files):
        out = {}
        for label, acc in (('selected', chosen), ('any_checked', anyset)):
            keep, losses, full = U.robust(files, acc)
            worst = max(len(v) for v in losses.values())
            out[label] = dict(keep=keep, losses=losses, full=full, worst=worst,
                              worst_files=sorted(f for f, v in losses.items() if len(v) == worst))
        return out

    # reproduce the noon review's four counts and two worst losses
    base, whole = state(export), state(archive45)
    for files, st in (('41', base), ('45', whole)):
        for label, key in (('selected', 'chosen'), ('any_checked', 'any_checked')):
            ref = noon['availability'][files][key]
            got = by_verdict(st[label]['keep'])
            assert (got['n'], got['SAT'], got['UNSAT'], st[label]['worst']) == \
                   (ref['total'], ref['surviving'].get('SAT', 0), ref['surviving'].get('UNSAT', 0), ref['worst'])
            assert {f: len(v) for f, v in st[label]['losses'].items()} == ref['losses']
    assert ids(base['selected']['keep']) == noon['remaining_chosen_ids']
    assert base['selected']['worst_files'] == [Y2018] and len(base['selected']['full']) == 312

    def readers(ds, accepted):
        return {h for h, sets in accepted.items() if any(d in ds for k in sets for _, d in k)}

    # the 200 versus 37: who holds the other copies of what K20-22 y2018 alone holds in the export
    lost_y = base['selected']['losses'][Y2018]
    lost_y_any = base['any_checked']['losses'][Y2018]
    y_backed = {}
    for e in excluded:
        y_backed[e] = {h for h in lost_y if any(U.available(k, export - {Y2018} | {e}) for k in chosen[h])}
    reconcile = dict(
        export_worst=dict(file=Y2018, selected=by_verdict(lost_y), any_checked=by_verdict(lost_y_any)),
        y2018_losses_restored_by_each_excluded_file={e: by_verdict(v) for e, v in y_backed.items()},
        y2018_losses_restored_by_all_four=by_verdict({h for h in lost_y
                                                      if any(U.available(k, archive45 - {Y2018}) for k in chosen[h])}),
        y2018_losses_not_restored_ids=ids({h for h in lost_y
                                           if not any(U.available(k, archive45 - {Y2018}) for k in chosen[h])}),
        paired_evidence_loss_only_in_export=ids(base['selected']['losses'][PAIRED] - whole['selected']['losses'][PAIRED]),
        archive_worst=dict(files=whole['selected']['worst_files'], selected=whole['selected']['worst'],
                           any_checked=whole['any_checked']['worst'],
                           any_checked_files=whole['any_checked']['worst_files']),
        same_file_in_export=dict((f, dict(export=len(base['selected']['losses'][f]),
                                          archive=len(whole['selected']['losses'][f]),
                                          export_any=len(base['any_checked']['losses'][f]),
                                          archive_any=len(whole['any_checked']['losses'][f])))
                                 for f in sorted(export) if base['selected']['losses'][f] or
                                 base['any_checked']['losses'][f]))

    # the four excluded deposits, re-read and compared with the morning module's content
    needed_any = {d for sets in anyset.values() for k in sets for _, d in k}
    needed_sel = {d for sets in chosen.values() for k in sets for _, d in k}
    in_export = {d for d, f in U.copies.items() if f & export}
    files = {}
    tmp = Path(tempfile.mkdtemp(prefix='d25-01-'))
    controls = {}
    for e in excluded:
        p = R / e
        members = list(scan(p))
        digests = Counter(digest(b) for _, b in members)
        mine = {d for d, f in U.copies.items() if e in f}
        assert set(digests) == mine, e
        blob = subprocess.run(['git', 'hash-object', str(p)], capture_output=True, text=True, check=True).stdout.strip()
        tracked = subprocess.run(['git', 'ls-files', '--error-unmatch', str(p)], capture_output=True, text=True)
        assert tracked.returncode == 0, e
        only_here = {d for d in mine if U.copies[d] == {e}}
        new = mine - in_export
        st = state(export | {e})
        gain = {label: st[label]['keep'] - base[label]['keep'] for label in ('selected', 'any_checked')}
        drop = {label: base[label]['keep'] - st[label]['keep'] for label in ('selected', 'any_checked')}
        assert not drop['selected'] and not drop['any_checked']
        files[e] = dict(
            bytes=p.stat().st_size, sha256=sha256(p.read_bytes()).hexdigest(), git_blob=blob,
            members=len(members), member_kind='tar members' if len(members) > 1 or members[0][0] else 'loose file',
            distinct_digests=len(digests), digests_at_several_members=sum(1 for n in digests.values() if n > 1),
            digests_read_by_checked_sets=len(mine & needed_any), digests_read_by_selected_sets=len(mine & needed_sel),
            digests_not_in_export=len(new), checked_digests_not_in_export=len(new & needed_any),
            digests_in_no_other_of_45=len(only_here),
            originals_reading_its_digests=dict(selected=by_verdict(readers(mine, chosen)),
                                               any_checked=by_verdict(readers(mine, anyset))),
            originals_reading_digests_only_here=dict(selected=ids(readers(only_here, chosen)),
                                                     any_checked=ids(readers(only_here, anyset))),
            with_export=dict(
                selected=dict(surviving=by_verdict(st['selected']['keep']), gained=by_verdict(gain['selected']),
                              gained_ids=ids(gain['selected']), worst=st['selected']['worst'],
                              worst_files=st['selected']['worst_files']),
                any_checked=dict(surviving=by_verdict(st['any_checked']['keep']),
                                 gained=by_verdict(gain['any_checked']),
                                 gained_only_by_alternative=ids(gain['any_checked'] - gain['selected']),
                                 worst=st['any_checked']['worst'], worst_files=st['any_checked']['worst_files'])),
            restores_when_y2018_lost=dict(selected=by_verdict(y_backed[e]),
                                          any_checked=by_verdict({h for h in lost_y_any if any(
                                              U.available(k, export - {Y2018} | {e}) for k in anyset[h])})))

        # control: a temporary copy of this deposit with one needed member altered
        gained = gain['any_checked']
        target = None
        for d in sorted(mine & needed_any):
            dep = {h for h in gained if any(d in dict(k).values() for k in anyset[h])}
            if dep:
                target = d
                break
        if target is None:
            controls[e] = dict(skipped='adds no original that survives every single omission')
            continue
        bad = tmp / Path(e).name
        if members[0][0] is None:
            raw = gzip.decompress(members[0][1]) if members[0][1].startswith(b'\x1f\x8b') else members[0][1]
            bad.write_bytes(gzip.compress(raw + b' ', mtime=0))
        else:
            with tarfile.open(p, 'r|*') as src, tarfile.open(bad, 'w:gz') as dst:
                for item in src:
                    data = src.extractfile(item).read() if item.isfile() else None
                    if data is not None and digest(data) == target:
                        raw = gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data
                        data = gzip.compress(raw + b' ', mtime=0) if data.startswith(b'\x1f\x8b') else raw + b' '
                        item.size = len(data)
                    dst.addfile(item, io.BytesIO(data) if data is not None else None)
        altered = {digest(b) for _, b in scan(bad)}
        assert target not in altered and len(set(digests) - altered) == 1
        V = Universe({d: (f - {e}) | ({e} if d in altered else set()) for d, f in U.copies.items()})
        for d in altered - set(digests):
            V.copies[d] = {e}
        keep_bad, _, _ = V.robust(export | {e}, anyset)
        expect = {h for h in st['any_checked']['keep']
                  if not V.robust(export | {e}, {h: anyset[h]})[0]}
        assert st['any_checked']['keep'] - keep_bad == expect and expect
        assert expect <= gained and all(any(target in dict(k).values() for k in anyset[h]) for h in expect)
        controls[e] = dict(altered_digest=target, lost=ids(expect), others_unchanged=True)
        bad.unlink()
    tmp.rmdir()

    # every combination of the four
    combos = []
    for n in range(5):
        for extra in combinations(excluded, n):
            st = state(export | set(extra))
            combos.append(dict(added=list(extra), files=41 + n,
                               selected=by_verdict(st['selected']['keep']), selected_worst=st['selected']['worst'],
                               any_checked=by_verdict(st['any_checked']['keep']),
                               any_checked_worst=st['any_checked']['worst']))
    assert combos[0]['selected']['n'] == 2 and combos[0]['any_checked']['n'] == 4
    assert combos[-1]['selected']['n'] == 204 and combos[-1]['any_checked']['n'] == 207
    singles = {e: files[e]['with_export']['selected']['gained_ids'] for e in excluded}
    interaction = sorted(name[h] for h in whole['selected']['keep'] - base['selected']['keep']
                         if not any(name[h] in v for v in singles.values()))

    result = dict(
        task='D25-01', inputs={p: PINS[p] for p in sorted(PINS)},
        export_files=len(export), archive_files=len(archive45), excluded=excluded,
        surviving_every_single_omission=dict(
            export=dict(selected=by_verdict(base['selected']['keep']), any_checked=by_verdict(base['any_checked']['keep']),
                        selected_ids=ids(base['selected']['keep']), any_checked_ids=ids(base['any_checked']['keep'])),
            archive=dict(selected=by_verdict(whole['selected']['keep']),
                         any_checked=by_verdict(whole['any_checked']['keep']),
                         any_only_by_alternative=ids(whole['any_checked']['keep'] - whole['selected']['keep']))),
        reconcile_200_37=reconcile, excluded_files=files,
        gained_only_with_two_or_more_excluded_files=interaction, combinations=combos, controls=controls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'coverage.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(combinations=[(c['added'] and [Path(a).parent.name for a in c['added']], c['selected']['n'],
                                         c['any_checked']['n'], c['selected_worst']) for c in combos]), indent=0))


if __name__ == '__main__':
    main()
