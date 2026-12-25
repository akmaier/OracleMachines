"""C25-04: the twelve standalone (bare RUP) proof records of Dec 16 noon.
Locations: every member of I22-05's 45 deposit files is read by content (B25-03's bodies_of(), unchanged import). For
each of the twelve originals of proof-audit.jsonl the script lists every location of its cnf bytes and of its RUP bytes,
and classes the original:
  independent   both roles have a copy outside the loose proofs/ files;
  proof-only    the cnf has another copy, the RUP only its loose file (one loose file is critical);
  split         neither role has another copy: losing either loose file removes the answer.
Isolated replay of the original checker for the independent originals: the tracked Dec 16 noon check_saved.py is copied
unchanged (byte-compared with git HEAD) into a fresh temporary directory, whose proofs/ holds only the cnf and RUP bytes
taken from the other deposit (the RUP gzip-compressed, as check() reads it). check() runs in a subprocess with an audit
hook that records every opened path; no path under the loose cnf-opus-dec16-noon/proofs/ may be opened. check() itself
runs the positive check, the SAT control and the bare-empty control.
Controls, in the same isolation:
  swapped pair     the cnf of one independent original with the RUP of another (row digests set to those bytes) must be
                   rejected by check_rup, not by a digest assertion;
  split, absent    a split original with the loose files excluded and nothing in their place is unavailable
                   (FileNotFoundError), not accepted;
  proof-only       a proof-only original with its cnf from the other deposit and no RUP is unavailable.
No producer or solver is run. Temporary directories are deleted; no deposit is written.
Output: experiments/results/c25-04-bare-proofs/bare_proofs.json
Run from the repository root: python3 -m experiments.claude_c25_04_bare_proofs
Written by Opus (Claude Opus 5.5) for todo.md task C25-04.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import experiments.claude_b25_03_replay_inventory as B03

R = Path('experiments/results')
OUT = R / 'c25-04-bare-proofs'
NOON = R / 'cnf-opus-dec16-noon'
LOOSE = 'cnf-opus-dec16-noon/proofs/'
PINS = {'cnf-opus-dec16-noon/proof-audit.jsonl': '77f95361f69e1fdc68c1e1a41f26cb3a5998fe68149f85232781b5fd7c285379',
        'cnf-opus-dec16-noon/proof-checks.json': 'cfab529b5865229e5e0388120e864bced1ff0653b9bede5e335aaed59d2ce249',
        'cnf-opus-dec25-morning-review/audit.json': '0606b3885fadbd470e862bbffcf0fdd932384edbff54389b97990a59699ab111',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba'}

RUNNER = r'''
import json, os, sys
opened = []
sys.addaudithook(lambda ev, args: opened.append(os.fsdecode(args[0])) if ev == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)) else None)
sys.path.insert(0, sys.argv[1])
import runpy
mod = runpy.run_path(sys.argv[2])
row = json.loads(sys.argv[3])
try:
    out = dict(result=mod['check'](row))
except FileNotFoundError as e:
    out = dict(error='FileNotFoundError', file=e.filename)
except AssertionError:
    import traceback
    tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    out = dict(error='AssertionError', line=tb.lineno, code=tb.line)
out['opened'] = opened
print(json.dumps(out))
'''


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def isolated(row, cnf=None, rup=None):
    """run the unchanged check_saved.check(row) in a fresh directory holding only the given bytes"""
    src = (NOON / 'check_saved.py').read_bytes()
    assert src == subprocess.run(['git', 'show', f'HEAD:{NOON}/check_saved.py'], capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'proofs').mkdir()
        (d / 'check_saved.py').write_bytes(src)
        if cnf is not None:
            (d / 'proofs' / (row['id'] + '.cnf')).write_bytes(cnf)
        if rup is not None:
            (d / 'proofs' / (row['id'] + '.rup.gz')).write_bytes(gzip.compress(rup, mtime=0))
        p = subprocess.run([sys.executable, '-B', '-c', RUNNER, str(Path.cwd()), str(d / 'check_saved.py'), json.dumps(row)],
                           capture_output=True, text=True, cwd=tmp)
        assert p.returncode == 0, p.stderr
        out = json.loads(p.stdout)
    loose = str((Path.cwd() / R / LOOSE).resolve())
    opened = out.pop('opened')
    out['opened_loose'] = sorted(x for x in opened if str(Path(x).resolve()).startswith(loose))
    out['opened_tmp_inputs'] = sorted(Path(x).name for x in opened if Path(x).parent.name == 'proofs' and str(Path(x).resolve()).startswith(str(Path(tmp).resolve())))
    return out


def main():
    rows = sorted((json.loads(s) for s in raw('cnf-opus-dec16-noon/proof-audit.jsonl').decode().splitlines()), key=lambda r: r['id'])
    recorded = {c['id']: c for c in json.loads(raw('cnf-opus-dec16-noon/proof-checks.json'))}
    morning = json.loads(raw('cnf-opus-dec25-morning-review/audit.json'))['bare_proof_critical_roles']
    assert len(rows) == 12 and recorded.keys() == {r['id'] for r in rows}

    index = json.loads(raw('i22-05-aggregate-index/index.json'))['rows']
    files = sorted({B03.rel(loc.removesuffix(' (gzip)').split('!')[0]) for r in index for x in r['refs']
                    for locs in x.get('deposits', {}).values() for loc in locs})
    assert len(files) == 45
    want = {d for r in rows for d in (r['sha256'], r['proof_sha256'])}
    where, body = defaultdict(list), {}
    for f in files:
        for m, b in B03.bodies_of(f):
            d = sha256(b).hexdigest()
            if d in want:
                where[d].append(f if m is None else f'{f}!{m}')
                if not f.startswith(LOOSE):
                    body.setdefault(d, (f'{f}!{m}' if m else f, b))

    table = []
    for r in rows:
        loc = {role: sorted(where[d]) for role, d in (('cnf', r['sha256']), ('rup', r['proof_sha256']))}
        assert all(any(p.startswith(LOOSE) for p in v) for v in loc.values())
        other = {role: [p for p in v if not p.startswith(LOOSE)] for role, v in loc.items()}
        cls = ('independent' if other['cnf'] and other['rup'] else 'proof-only' if other['cnf'] else
               'input-only' if other['rup'] else 'split')
        critical = [[role] for role in ('cnf', 'rup') if not other[role]]
        assert critical == morning[r['id']], r['id']                # the morning review's critical roles
        table.append(dict(id=r['id'], sha256=r['sha256'], proof_sha256=r['proof_sha256'], lines=r['lines'], locations=loc,
                          other_locations=other, other_files=sorted({p.split('!')[0] for v in other.values() for p in v}),
                          cls=cls, critical_loose_files=[f"{LOOSE}{r['id']}.{'cnf' if c == ['cnf'] else 'rup.gz'}" for c in critical]))
    by = defaultdict(list)
    for t in table:
        by[t['cls']].append(t['id'])
    assert {k: len(v) for k, v in by.items()} == {'independent': 3, 'proof-only': 2, 'split': 7}

    # isolated replay of the three independent originals
    replays = []
    for t in table:
        if t['cls'] != 'independent':
            continue
        r = next(x for x in rows if x['id'] == t['id'])
        (cp, cb), (rp, rb) = body[r['sha256']], body[r['proof_sha256']]
        out = isolated(r, cb, rb)
        assert out.get('result') == recorded[r['id']] and not out['opened_loose'], out
        assert out['opened_tmp_inputs'] == [r['id'] + '.cnf', r['id'] + '.rup.gz'], out   # the hook does see the reads
        replays.append(dict(id=r['id'], cnf_from=cp, rup_from=rp, result=out['result'], opened_loose=out['opened_loose']))

    # controls
    a, b = [next(x for x in rows if x['id'] == t['id']) for t in table if t['cls'] == 'independent'][:2]
    rb = body[b['proof_sha256']][1]
    swapped = dict(a, proof_sha256=b['proof_sha256'], lines=len(rb.splitlines()))
    sw = isolated(swapped, body[a['sha256']][1], rb)
    assert sw.get('error') == 'AssertionError' and 'check_rup(formula,lines)' in sw['code'] and not sw['opened_loose'], sw
    s = next(x for x in rows if x['id'] == by['split'][0])
    sp = isolated(s)
    assert sp.get('error') == 'FileNotFoundError' and sp['file'].endswith(s['id'] + '.cnf') and not sp['opened_loose'], sp
    po = next(x for x in rows if x['id'] == by['proof-only'][0])
    pr = isolated(po, body[po['sha256']][1], None)
    assert pr.get('error') == 'FileNotFoundError' and pr['file'].endswith(po['id'] + '.rup.gz') and not pr['opened_loose'], pr

    summary = dict(
        records=12, classes={k: sorted(v) for k, v in sorted(by.items())},
        independent_other_files=sorted({f for t in table if t['cls'] == 'independent' for f in t['other_files']}),
        proof_only=[dict(id=t['id'], cnf_elsewhere=t['other_locations']['cnf'], critical=t['critical_loose_files'])
                    for t in table if t['cls'] == 'proof-only'],
        split=[dict(id=t['id'], critical=t['critical_loose_files']) for t in table if t['cls'] == 'split'],
        isolated_replays=[dict(id=x['id'], accepted=x['result']['positive'], sat_control_rejected=x['result']['sat_control_rejected'],
                               bare_empty_rejected=x['result']['bare_empty_rejected'], loose_files_opened=len(x['opened_loose']))
                          for x in replays],
        controls=dict(swapped_pair=dict(cnf_of=a['id'], rup_of=b['id'], rejected_at=sw['code'].strip()),
                      split_with_loose_files_excluded=dict(id=s['id'], result='unavailable (FileNotFoundError)'),
                      proof_only_without_rup=dict(id=po['id'], result='unavailable (FileNotFoundError)')),
        equals_morning_review_critical_roles=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'bare_proofs.json').write_text(json.dumps(dict(summary=summary, records=table, replays=replays),
                                                     indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
