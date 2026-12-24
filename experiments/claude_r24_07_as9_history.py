"""R24-07: AS9 mapping consistency against the pre-run revision.
Inputs (read only): the AS9 manifest at its first commit 07577b15e ("frozen before the union run") and at T19-15's
result revision ad0395385 (both asserted equal to HEAD); T19-15's log at ad0395385; the AS9 and T19-15 producers at those
revisions (snippets asserted); Q24-01's trace (pinned) for the expected mapping. Q24-03's join and structural checks are
imported unchanged. Every alteration is made on an in-memory copy.
  copies     Q24-03's digest swap (entries 0 and 1), a suffix-only alteration (one entry's digest changed after the
             16-hex prefix), a label-preserving reorder (entries 0 and 1 exchange name, digest and the other identity
             fields while each position keeps its n, k, kind and truth), and Q24-03's whole-entry reorder (0 and 2);
  checks     per copy: Q24-03's structural check on the key join; the name-prefix rule written by AS9's producer
             (file name = sha256[:16]); field-by-field equality with the manifest committed before the run (07577b15e)
             and byte equality of the copy's canonical serialization with that commit's parsed content;
  worker     what the history establishes about the bytes the worker read: whether T19-15's producer hashes or checks
             the file before the call, and which record could hold that digest.
No producer, solver or checker is run.
Output: experiments/results/r24-07-as9-history/history.json
Run from the repository root: python3 -m experiments.claude_r24_07_as9_history
Written by Opus (Claude Opus 5.5) for todo.md task R24-07.
"""
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from experiments.claude_q24_03_join_copies import KEY, evaluate

R = Path('experiments/results')
OUT = Path('experiments/results/r24-07-as9-history')
MAN = 'as9-futoshiki-large/manifest.json'
LOG = 't19-15-23/run.json'
FROZEN = '07577b15e'           # first commit of the manifest
RUN = 'ad0395385'              # T19-15 result revision
Q1 = ('q24-01-as9-trace/trace.json', 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369')
IDENTITY = ('name', 'sha256', 'canonical_sha256', 'n_clauses', 'clues')
AS9_WRITES = ('experiments/claude_as9_futoshiki_large.py', "(d / f'{h[:16]}.cnf').write_bytes(raw)")
T1915_READS = ('experiments/claude_t19_15_23.py', "p = scratch / 'as9' / 'src' / f\"{m['name']}.cnf\"")


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()


def prefix_flags(man):
    flags = [f"entry {i}: name {m['name']} != sha256[:16] {m['sha256'][:16]}" for i, m in enumerate(man)
             if m['name'] != m['sha256'][:16]]
    if len({m['name'] for m in man}) != len(man):
        flags.append('names not unique')
    return flags


def history_flags(man, frozen):
    flags = []
    if len(man) != len(frozen):
        flags.append(f'{len(man)} entries, frozen {len(frozen)}')
    for i, (a, b) in enumerate(zip(man, frozen)):
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                flags.append(f'entry {i}.{k}')
    return flags


def main():
    head = (R / MAN).read_bytes()
    frozen_b = git('show', f'{FROZEN}:{R}/{MAN}', text=False)
    assert frozen_b == head == git('show', f'{RUN}:{R}/{MAN}', text=False)
    assert git('log', '--diff-filter=A', '--format=%h', '--', str(R / MAN)).strip().splitlines()[-1] == FROZEN
    assert git('show', f'{RUN}:{R}/{LOG}', text=False) == (R / LOG).read_bytes()
    t_frozen = git('log', '-1', '--format=%cI', FROZEN).strip()
    t_run = git('log', '-1', '--format=%cI', RUN).strip()
    assert t_frozen < t_run
    as9_code = git('show', f'{FROZEN}:{AS9_WRITES[0]}')
    assert AS9_WRITES[1] in as9_code
    t_code = git('show', f'{RUN}:{T1915_READS[0]}')
    assert T1915_READS[1] in t_code
    reads_hash = any(s in t_code for s in ('sha256(p.read_bytes())', "hexdigest() == m['sha256']", 'hashlib'))
    frozen = json.loads(frozen_b)
    assert not prefix_flags(frozen)
    log = json.loads((R / LOG).read_bytes())['T19-15']
    q1b = (R / Q1[0]).read_bytes()
    assert sha256(q1b).hexdigest() == Q1[1]
    q1 = json.loads(q1b)
    truth = [q1['entries'][[e['name'] for e in q1['entries']].index(c['name'])]['full_digest'] for c in q1['calls']]
    ids = list(range(len(log)))

    def swap_digest(m):
        m[0]['sha256'], m[1]['sha256'] = m[1]['sha256'], m[0]['sha256']

    def suffix_only(m):
        d = m[5]['sha256']
        m[5]['sha256'] = d[:-1] + ('0' if d[-1] != '0' else '1')

    def label_preserving(m):
        for f in IDENTITY:
            m[0][f], m[1][f] = m[1][f], m[0][f]

    def entry_reorder(m):
        m[0], m[2] = m[2], m[0]
    copies = {'original': lambda m: None, 'Q24-03 digest swap (entries 0, 1)': swap_digest,
              'suffix-only alteration (entry 5, last hex digit)': suffix_only,
              'label-preserving reorder (entries 0, 1 exchange identity fields)': label_preserving,
              'Q24-03 whole-entry reorder (entries 0, 2)': entry_reorder}
    res = {}
    for name, fn in copies.items():
        m = copy.deepcopy(frozen)
        fn(m)
        ev = evaluate(log, m, truth, ids)
        changed = [i for i, r in enumerate(log)
                   if [e['sha256'] for e in m if all(e[f] == r[f] for f in KEY)] != [truth[i]]]
        pf, hf = prefix_flags(m), history_flags(m, frozen)
        res[name] = dict(
            rows_with_another_digest_by_key=len(changed),
            q24_03_structural=dict(flagged=ev['checked']['flagged'], flags=ev['checked']['flags'][:4]),
            name_prefix=dict(flagged=bool(pf), flags=pf),
            history_fields=dict(flagged=bool(hf), flags=hf[:12], count=len(hf)),
            history_bytes_equal=canon(m) == canon(frozen),
            silent_under=[c for c, f in (('Q24-03 structural', ev['checked']['flagged']), ('name prefix', bool(pf)),
                                         ('history', bool(hf))) if not f and changed])
    assert not any(v['history_fields']['flagged'] or v['name_prefix']['flagged'] for k, v in res.items() if k == 'original')
    assert all(v['history_fields']['flagged'] and not v['history_bytes_equal'] for k, v in res.items() if k != 'original')
    sw, sx, lp = (res[k] for k in list(copies)[1:4])
    assert sw['name_prefix']['flagged'] and not sw['q24_03_structural']['flagged']
    assert not sx['name_prefix']['flagged'] and not sx['q24_03_structural']['flagged']
    assert not lp['name_prefix']['flagged'] and not lp['q24_03_structural']['flagged']
    out = dict(
        manifest=dict(path=f'{R}/{MAN}', sha256=sha256(head).hexdigest(), first_commit=FROZEN, committed=t_frozen,
                      equal_at_run_revision=True, run_revision=RUN, run_committed=t_run,
                      names_equal_digest_prefix=True,
                      as9_producer_writes=f'{AS9_WRITES[0]} @ {FROZEN}: {AS9_WRITES[1]}'),
        copies=res,
        worker=dict(
            t19_15_reads=f'{T1915_READS[0]} @ {RUN}: {T1915_READS[1]}',
            t19_15_hashes_the_file_before_the_call=reads_hash,
            log_holds_input_digest=any('sha256' in r for r in log),
            where_the_read_bytes_were_recorded='only in the witness each successful call wrote (cnf_sha256 computed by '
                                               'the worker from the bytes it read); those files were never deposited '
                                               '(Q24-01, R24-01: host only)'),
        reading=dict(
            history_detects='any change of a manifest copy against the bytes committed before the run (07577b15e = '
                            'ad0395385 = HEAD): all four alterations, including the two that pass the name-prefix rule '
                            'and every Q24-03 structural check',
            name_prefix_detects='a digest moved to an entry whose name it does not start (the Q24-03 swap), not a '
                                'change after the 16-hex prefix and not name and digest moved together',
            history_cannot_show='that the file at SCRATCH/as9/src/<name>.cnf had the manifest digest when T19-15 read '
                                'it: the producer does not hash it and the log holds no digest'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'history.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: dict(changed=v['rows_with_another_digest_by_key'], structural=v['q24_03_structural']['flagged'],
                              prefix=v['name_prefix']['flagged'], history=v['history_fields']['count'],
                              silent_under=v['silent_under']) for k, v in res.items()}, indent=1))
    print(json.dumps(out['worker'], indent=1))


if __name__ == '__main__':
    main()
