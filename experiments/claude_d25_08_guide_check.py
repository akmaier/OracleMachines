"""D25-08: checks of the replay and recovery guide.
For research/opus-results/2026-12-25-D25-08-replay-recovery-guide.md this script checks
  links     every relative Markdown link resolves to a file tracked at HEAD;
  digests   every row of the guide's digest table equals the file's sha256;
  lists     replay_files.txt and recovery_files.txt hold 59 and 103 tracked paths with the stated byte totals;
  commands  the guide's two `git archive ... | tar -x` blocks, run as written in a temporary directory with bash,
            produce 59 and 103 files with those byte totals;
  controls  the guide's expected replay controls equal those recorded in the noon checked.json;
  counts    the counts quoted in the guide equal those in the linked outputs (checked.json, coverage.json, D25-02..07).
The full replay and the recovery scripts are not rerun here; their outputs are pinned by digest.
Output: experiments/results/d25-08-guide-check/guide_check.json
Run from the repository root: python3 -m experiments.claude_d25_08_guide_check
Written by Opus (Claude Opus 5.5) for todo.md task D25-08.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

GUIDE = Path('research/opus-results/2026-12-25-D25-08-replay-recovery-guide.md')
R = Path('experiments/results')
OUT = R / 'd25-08-guide-check'


def js(p):
    return json.loads((R / p).read_bytes())


def main():
    text = GUIDE.read_text()
    tracked = set(subprocess.run(['git', 'ls-files', '--', 'experiments', 'research', 'verifier'],
                                 capture_output=True, text=True, check=True).stdout.split())

    # links
    links = re.findall(r'\]\(([^)#]+)\)', text)
    resolved = {}
    for link in links:
        if re.match(r'[a-z]+://', link):
            continue
        p = os.path.normpath(GUIDE.parent / link)
        resolved[link] = p in tracked
    bad_links = sorted(k for k, v in resolved.items() if not v)
    assert not bad_links, bad_links

    # digest table
    rows = re.findall(r'^\| `([^`]+)` \| `([0-9a-f]{64})` \|$', text, re.M)
    digests = {f: sha256(Path(f).read_bytes()).hexdigest() == h for f, h in rows}
    assert rows and all(digests.values()) and all(f in tracked for f, _ in rows), digests

    # lists
    lists = {}
    for name, n, size in (('replay_files.txt', 59, 46085283), ('recovery_files.txt', 103, 60826374)):
        paths = (R / 'd25-02-recovery-export' / name).read_text().split()
        assert len(paths) == len(set(paths)) == n and set(paths) <= tracked
        assert sum(Path(p).stat().st_size for p in paths) == size
        assert f'{n:,}' in text or str(n) in text
        assert f'{size:,}' in text
        lists[name] = dict(files=n, bytes=size)

    # the export commands, as written
    blocks = re.findall(r'```sh\n(.*?)```', text, re.S)
    exports = [b for b in blocks if 'git archive' in b]
    assert len(exports) == 2
    commands = {}
    for block, (name, expect) in zip(exports, (('replay_files.txt', lists['replay_files.txt']),
                                               ('recovery_files.txt', lists['recovery_files.txt']))):
        assert name in block
        with tempfile.TemporaryDirectory() as tmp:
            script = block.replace('dst=$(mktemp -d)', f'dst={tmp}')
            script += f'\nfind "$dst" -type f -print0 | xargs -0 stat -f %z | awk \'{{s+=$1}} END {{print "BYTES", s}}\'\n'
            p = subprocess.run(['bash', '-euo', 'pipefail', '-c', script], capture_output=True, text=True, timeout=600)
            assert p.returncode == 0, p.stderr
            lines = p.stdout.split()
            files, size = int(lines[0]), int(lines[lines.index('BYTES') + 1])
        assert (files, size) == (expect['files'], expect['bytes']), (name, files, size)
        commands[name] = dict(files=files, bytes=size)

    # controls and counts
    checked = js('cnf-opus-dec25-noon-review/checked.json')
    c = checked['controls']
    assert c['absent role: UNSAT without its RUP proof'] == c['absent role: SAT without its model'] == 'unavailable'
    assert c['wrong role: UNSAT certificate as the SAT model'] == 'not accepted'
    assert c['swapped source: SAT model with another SAT cnf (00051)'] == 'not accepted'
    assert c['swapped source: timeout certificate with the UNSAT cnf'] == 'not accepted'
    assert sorted({x[0] for x in c['manifest copy with two cnf roles swapped']}) == ['00003', '00051']
    assert {x[2] for x in c['manifest copy with two cnf roles swapped']} == {'not the source', 'hashes differ'}
    assert checked['checks'] == 312 and checked['verdicts'] == {'SAT': 169, 'UNSAT': 143}
    assert checked['references'] == {'entries': 312, 'failed': [], 'roles': 690}
    assert checked['by_checker'] == {'experiments/results/cnf-opus-dec16-noon/check_saved.py': 12,
                                     'verifier/verify_certificate_v11.py': 102,
                                     'verifier/verify_certificate_v13.py': 29, 'verifier/verify_model.py': 169}
    assert checked['timeout_only'] == ['02498', '02902'] and checked['export']['files'] == 59

    cov = js('d25-01-backup-coverage/coverage.json')
    s = cov['surviving_every_single_omission']
    assert (s['export']['selected']['n'], s['export']['any_checked']['n']) == (2, 4)
    assert s['archive']['selected'] == {'n': 204, 'SAT': 116, 'UNSAT': 88}
    assert s['archive']['any_checked'] == {'n': 207, 'SAT': 117, 'UNSAT': 90}
    rc = cov['reconcile_200_37']
    assert rc['export_worst']['selected']['n'] == 200 and rc['archive_worst']['selected'] == 37
    ex = cov['excluded_files']
    assert ex['d21-05-y2018-deposit/objects.tar.gz']['with_export']['selected']['gained']['n'] == 198
    assert ex['d21-05-y2018-deposit/objects.tar.gz']['with_export']['any_checked']['gained_only_by_alternative'] == ['02156']
    assert ex['g22-11-aj5-replication/bundles.tar.gz']['with_export']['selected']['gained']['n'] == 4
    rec = js('d25-02-recovery-export/recovery_export.json')
    by_reason = {k: v['files'] for k, v in rec['recovery']['by_reason'].items()}
    assert by_reason == {'deposit outside the replay export': 4, 'export script': 5, 'read by the archive comparison': 9,
                         'read only by the noon audit (timing part)': 26, 'replay export': 59}
    assert len(rec['history_references']) == 9 and all(r['ancestor_of_head'] and r['same_as_head']
                                                        for r in rec['history_references'])
    assert {v['id'] for v in rec['restore'].values()} == {'00003', '00054'}
    sv = js('d25-03-surviving-sets/surviving.json')['originals']
    assert sorted(sv) == ['02894', '4779d39ea2f2b052', '992c071e4b8fe218', 'a2e7b37318bada8d']
    y = js('d25-04-y2018-loss/y2018_loss.json')
    assert {v['id'] for v in y['checks'].values()} == {'00051', '00134', '02156'}
    ov = js('d25-06-timing-overlap/overlap.json')
    assert ov['positions'] == 282 and ov['supported'] == 252 and len(ov['different_positions']) == 6
    assert ov['inputs_by_selected_vs_own_supported'] == {'selected equals a supported set': 215}
    uc = js('d25-07-unverified-cases/unverified_cases.json')
    assert len(uc['x251']['unchecked_22']) == 22 and uc['as9']['certified_inputs'] == 10
    u24 = js('u24-08-archive-table/archive_table.json')['summary']
    assert u24['timed'] == {'SAT': 123, 'UNSAT': 92} and u24['timing'] == {'pooled': 199, 'serial': 16}

    result = dict(task='D25-08', guide=str(GUIDE), guide_sha256=sha256(GUIDE.read_bytes()).hexdigest(),
                  links=dict(checked=len(resolved), unresolved=bad_links),
                  digests=dict(checked=len(digests), mismatched=sorted(k for k, v in digests.items() if not v)),
                  lists=lists, export_commands=commands, controls='as recorded in checked.json',
                  counts='equal to the linked outputs')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'guide_check.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
