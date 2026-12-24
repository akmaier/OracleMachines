"""Q24-03: test the manifest join for T19-15 on archived copies.
Inputs (read only): at ad0395385 the AS9 manifest and T19-15's run.json (asserted equal to HEAD), and Q24-01's trace.json
(pinned) for the expected mapping. Every alteration is made on an in-memory copy.
  fields     which of position, size n, index k, clue kind, truth, arm and pair (alone and in combination) select exactly
             one manifest entry for every row, and which select exactly one call (entry, pair, arm);
  joins      three join rules, each returning every candidate and never the first match:
               position   manifest[i // 6] by log position (the producer's loop order);
               key        the manifest entries whose (n, k, kind, truth) equal the row's;
               checked    key, plus the producer's structure: 6 rows per entry, in manifest order, pairs 0, 0, 1, 1, 2, 2,
                          arms v7k27 v7k23 v7k23 v7k27 v7k27 v7k23, one row per (entry, pair, arm);
  copies     a shuffled log, a duplicated row, a missing row, and changed manifest entries (an entry's kind flipped, an
             entry's n changed to another entry's, two entries' digests swapped, a duplicated key); per join: rows
             mapped, rows changed against the original mapping, ambiguous rows (listed), unmatched rows, and whether the
             structural checks flag the copy;
  limits     what no join can check without an input digest in the row.
No producer, solver or checker is run.
Output: experiments/results/q24-03-join-copies/join.json
Run from the repository root: python3 -m experiments.claude_q24_03_join_copies
Written by Opus (Claude Opus 5.5) for todo.md task Q24-03.
"""
from collections import Counter
import copy
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess

R = Path('experiments/results')
OUT = Path('experiments/results/q24-03-join-copies')
REV = 'ad0395385'
Q1 = ('q24-01-as9-trace/trace.json', 'f5f4b5aa8c1487991d6b95f6d1b04fc292e59a9078a16ffbbd1e44066466d369')
ARMS = ('v7k27', 'v7k23', 'v7k23', 'v7k27', 'v7k27', 'v7k23')
FIELDS = ('position', 'n', 'k', 'kind', 'truth', 'arm', 'pair')
KEY = ('n', 'k', 'kind', 'truth')


def git_bytes(path):
    return subprocess.run(['git', 'show', f'{REV}:{path}'], capture_output=True, check=True).stdout


def value(row, i, f):
    return i if f == 'position' else i // 6 if f == 'position block' else row[f]


def join_position(log, man):
    return [[man[i // 6]['sha256']] if i // 6 < len(man) else [] for i in range(len(log))]


def join_key(log, man):
    return [[m['sha256'] for m in man if all(m[f] == r[f] for f in KEY)] for r in log]


def structure_flags(log, man, cands):
    """the producer's loop structure, checked on the key join"""
    flags = []
    if len(log) != 6 * len(man):
        flags.append(f'row count {len(log)} != 6 x {len(man)} entries')
    if len({tuple(m[f] for f in KEY) for m in man}) != len(man):
        flags.append('manifest key not unique')
    if len({m['sha256'] for m in man}) != len(man):
        flags.append('manifest digest not unique')
    for i, (r, c) in enumerate(zip(log, cands)):
        if len(c) != 1:
            continue
        if i // 6 >= len(man) or man[i // 6]['sha256'] != c[0]:
            flags.append(f'row {i}: key entry not at manifest position {i // 6}')
        if r['pair'] != (i % 6) // 2 or r['arm'] != ARMS[i % 6]:
            flags.append(f'row {i}: pair / arm out of producer order')
    per = Counter((c[0], r['pair'], r['arm']) for r, c in zip(log, cands) if len(c) == 1)
    flags += [f'call {d[:16]} pair {p} {a} occurs {n} times' for (d, p, a), n in sorted(per.items()) if n > 1]
    per_entry = Counter(c[0] for c in cands if len(c) == 1)
    flags += [f'entry {m["sha256"][:16]} has {per_entry.get(m["sha256"], 0)} rows' for m in man
              if per_entry.get(m['sha256'], 0) != 6]
    return flags


def evaluate(log, man, truth, ids):
    """truth: the original mapping per original row id; ids: the original row id of each copied row"""
    out = {}
    for name, fn in (('position', join_position), ('key', join_key)):
        cands = fn(log, man)
        changed = [dict(row=ids[i], now=c[0][:16], was=truth[ids[i]][:16]) for i, c in enumerate(cands)
                   if len(c) == 1 and c[0] != truth[ids[i]]]
        amb = [dict(row=ids[i], candidates=[x[:16] for x in c]) for i, c in enumerate(cands) if len(c) > 1]
        out[name] = dict(mapped=sum(len(c) == 1 for c in cands), unmatched=[ids[i] for i, c in enumerate(cands) if not c],
                         ambiguous=amb, changed=changed)
    out['position']['label_mismatch'] = [ids[i] for i, r in enumerate(log)
                                         if i // 6 < len(man) and any(man[i // 6][f] != r[f] for f in KEY)]
    cands = join_key(log, man)
    flags = structure_flags(log, man, cands)
    out['checked'] = dict(out['key'], flagged=bool(flags), flags=flags[:12], flag_count=len(flags))
    out['silent_misattribution'] = {k: bool(out[k]['changed']) and not (k == 'checked' and flags) for k in ('position', 'key', 'checked')}
    return out


def main():
    for p in ('as9-futoshiki-large/manifest.json', 't19-15-23/run.json'):
        assert git_bytes(f'{R}/{p}') == (R / p).read_bytes(), p
    q1b = (R / Q1[0]).read_bytes()
    assert sha256(q1b).hexdigest() == Q1[1]
    q1 = json.loads(q1b)
    man = json.loads((R / 'as9-futoshiki-large/manifest.json').read_bytes())
    log = json.loads((R / 't19-15-23/run.json').read_bytes())['T19-15']
    truth = [man[i // 6]['sha256'] for i in range(len(log))]
    assert [q1['entries'][[e['name'] for e in q1['entries']].index(c['name'])]['full_digest'] for c in q1['calls']] == truth
    # fields: which combinations identify the entry / the call on the original
    fields = {}
    for size in range(1, len(FIELDS) + 1):
        for combo in combinations(FIELDS, size):
            ent, call = {}, {}
            for i, r in enumerate(log):
                v = tuple(value(r, i, f) for f in combo)
                ent.setdefault(v, set()).add(truth[i])
                call.setdefault(v, set()).add((truth[i], r['pair'], r['arm']))
            fields[' + '.join(combo)] = dict(entry=all(len(s) == 1 for s in ent.values()),
                                             call=all(len(s) == 1 for s in call.values()))
    minimal = lambda what: sorted(k for k, v in fields.items() if v[what] and not any(
        fields[o][what] and set(o.split(' + ')) < set(k.split(' + ')) for o in fields))
    # the manifest alone: which manifest fields select one entry
    mfields = {}
    for size in range(1, 5):
        for combo in combinations(KEY, size):
            mfields[' + '.join(combo)] = len({tuple(m[f] for f in combo) for m in man}) == len(man)
    truth_by_kind = {m['kind']: m['truth'] for m in man}
    assert len(set(truth_by_kind.values())) == 2 and all(m['truth'] == truth_by_kind[m['kind']] for m in man)
    # copies
    ids = list(range(len(log)))
    res = {'original': evaluate(log, man, truth, ids)}
    assert not res['original']['checked']['flagged'] and not any(res['original']['silent_misattribution'].values())
    rng = random.Random('q24-03')
    order = ids[:]
    rng.shuffle(order)
    res['shuffled log'] = evaluate([log[i] for i in order], man, truth, order)
    dup = ids[:13] + [12] + ids[13:]
    res['duplicated row (row 12 twice)'] = evaluate([log[i] for i in dup], man, truth, dup)
    miss = ids[:20] + ids[21:]
    res['missing row (row 20)'] = evaluate([log[i] for i in miss], man, truth, miss)
    # manifest changes
    def mchange(fn):
        m2 = copy.deepcopy(man)
        fn(m2)
        return m2
    def flip(m2):
        m2[3]['kind'] = 'true_clues' if m2[3]['kind'] == 'reversed_clue' else 'reversed_clue'
        m2[3]['truth'] = not m2[3]['truth']
    res['manifest: entry 3 kind and truth flipped'] = evaluate(log, mchange(flip), truth, ids)
    def kind_only(m2):
        m2[3]['kind'] = 'true_clues' if m2[3]['kind'] == 'reversed_clue' else 'reversed_clue'
    res['manifest: entry 3 kind flipped, truth kept'] = evaluate(log, mchange(kind_only), truth, ids)
    def swap_digest(m2):
        m2[0]['sha256'], m2[1]['sha256'] = m2[1]['sha256'], m2[0]['sha256']
    res['manifest: digests of entries 0 and 1 swapped'] = evaluate(log, mchange(swap_digest), truth, ids)
    def n_change(m2):
        m2[4]['n'] = 9
        m2[4]['k'] = 0
    res['manifest: entry 4 (n, k) set to entry 0/1 values (duplicate key)'] = evaluate(log, mchange(n_change), truth, ids)
    def reorder(m2):
        m2[0], m2[2] = m2[2], m2[0]
    res['manifest: entries 0 and 2 reordered'] = evaluate(log, mchange(reorder), truth, ids)
    # with a swapped digest the remapped rows are 'correct' by key, so report what the digest swap changes per row
    summary = dict(
        revision=REV, rows=len(log), entries=len(man),
        minimal_fields_for_entry=minimal('entry'), minimal_fields_for_call=minimal('call'),
        single_fields={f: fields[f] for f in FIELDS},
        manifest_key_fields_unique={k: v for k, v in mfields.items()},
        truth_is_function_of_kind=True,
        copies={k: dict(position=dict(mapped=v['position']['mapped'], changed=len(v['position']['changed']),
                                      label_mismatch=len(v['position']['label_mismatch']),
                                      ambiguous=len(v['position']['ambiguous']), unmatched=len(v['position']['unmatched'])),
                        key=dict(mapped=v['key']['mapped'], changed=len(v['key']['changed']),
                                 ambiguous=len(v['key']['ambiguous']), unmatched=len(v['key']['unmatched'])),
                        checked_flagged=v['checked']['flagged'], checked_flags=v['checked']['flag_count'],
                        silent_misattribution=v['silent_misattribution'])
                for k, v in res.items()},
        not_checkable_without_a_digest_in_the_row=[
            'that the file read at SCRATCH/as9/src/<name>.cnf had the manifest digest (the producer did not hash it)',
            'that the manifest read at run time equals the committed one (the log holds no manifest digest)',
            'a manifest change that keeps every (n, k, kind, truth) and the order but alters a digest: every join and every '
            'structural check pass and the rows silently take the altered digest',
            'which retained witness belongs to which row, except by the tag in its filename (Q24-01)',
            'that a row was not copied from another run with the same parameters'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'join.json').write_text(json.dumps(dict(summary=summary, fields=fields, copies=res), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
