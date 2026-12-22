"""L22-06: K22-01's saved negative transcripts re-classified with explicit checker identities (separate classifier).
Input: K22-01's verdicts.json (16 copies: the full copy and 15 one-file omissions), its saved transcripts only (rc,
stdout, stderr per call); nothing is re-run. Every transcript is bound to a checker by its 'kind' through a fixed table:
  cert   verifier/verify_certificate_v11.py FILE (its CLI): stdout exactly 'ACCEPT\\n' with exit 0, or one line
         'REJECT: <reason>' with exit 1; stderr empty;
  model  H22-11's MODEL one-liner around verifier/verify_model.py's verify(): stdout exactly 'None\\n' with exit 0, or one
         of verify()'s documented reasons with exit 1; stderr empty.
A kind outside the table has no checker identity, and its transcript is 'unknown: no checker identity'. A response that
fits the OTHER kind's protocol but not its own is 'unknown: other protocol's response'.
A negative counts as an explicit rejection only when, in the same copy:
  1. its own protocol's rejection is matched exactly (one stdout line, exit 1, empty stderr);
  2. it is a swapped-source call (source_from present and different from the witness);
  3. a positive of the same checker and witness is accepted by the same protocol (exactly).
Otherwise it is unknown, with the first failing condition; the unknowns are then split by the stderr evidence into
'checker unavailable' (No module named / can't open file), 'proof file missing' (FileNotFoundError naming a .rup) and
other. Unique pairs are (checker, witness, replacement source); a pair repeated within one copy is counted once there and
flagged as a duplicate swap.
Fixtures (copies of the full copy's transcripts): unknown kind, exchanged protocol (a certificate transcript carrying the
model checker's rejection text, and the reverse), absent positive, a duplicated swap, mixed stdout and stderr, a REJECT
line with exit 0, an ACCEPT on a negative, and an extra stdout line.
Output: experiments/results/l22-06-checker-identity/identity.json.
Run from the repository root: python3 -m experiments.claude_l22_06_checker_identity
Written by Opus (Claude Opus 5.5) for todo.md task L22-06.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import re

R = Path('experiments/results')
OUT = R / 'l22-06-checker-identity'
MODEL_REASONS = re.compile(r'(unknown format|cnf hash mismatch|"true" must be a list of positive integers|clause [1-9]\d* falsified)')
CHECKERS = {
    'cert': dict(checker='verifier/verify_certificate_v11.py (CLI)', accept=lambda s: s == 'ACCEPT',
                 reject=lambda s: s.startswith('REJECT: ') and len(s) > len('REJECT: ')),
    'model': dict(checker="H22-11 MODEL one-liner around verifier/verify_model.py's verify()", accept=lambda s: s == 'None',
                  reject=lambda s: MODEL_REASONS.fullmatch(s) is not None)}


def one_line(t):
    return t['stdout'][:-1] if t['stdout'].endswith('\n') and t['stdout'].count('\n') == 1 else None


def response(t):
    """('accept' | 'reject' | 'unknown', why) under the transcript's own checker"""
    p = CHECKERS.get(t['kind'])
    if p is None:
        return 'unknown', 'no checker identity'
    if t['stderr']:
        return 'unknown', 'mixed stdout and stderr' if t['stdout'] else 'stderr only'
    line = one_line(t)
    if line is None:
        return 'unknown', 'not exactly one stdout line'
    if p['accept'](line):
        return ('accept', 'documented acceptance') if t['rc'] == 0 else ('unknown', f"acceptance with exit {t['rc']}")
    if p['reject'](line):
        return ('reject', 'documented rejection') if t['rc'] == 1 else ('unknown', f"rejection with exit {t['rc']}")
    other = [k for k, q in CHECKERS.items() if k != t['kind'] and (q['accept'](line) or q['reject'](line))]
    return 'unknown', "other protocol's response" if other else 'undocumented response'


def stderr_class(t):
    e = t['stderr']
    if 'No module named' in e or "can't open file" in e:
        return 'checker unavailable'
    if 'FileNotFoundError' in e and '.rup' in e:
        return 'proof file missing'
    return 'other' if e else 'no stderr'


def classify_copy(c):
    pos = {}
    for p in c['positives'] or []:
        v, why = response(p)
        pos.setdefault((p['kind'], p['witness']), []).append(v)
    accepted = {k for k, vs in pos.items() if vs and all(v == 'accept' for v in vs)}
    out, seen = [], Counter()
    for n in c['negatives'] or []:
        v, why = response(n)
        key = (CHECKERS.get(n['kind'], {}).get('checker'), n['witness'], n['source_from'])
        if v == 'reject' and not (n['source_from'] and n['source_from'] != n['witness']):
            v, why = 'unknown', 'not a swapped-source call'
        elif v == 'reject' and (n['kind'], n['witness']) not in accepted:
            v, why = 'unknown', 'no accepted positive for this checker and witness in this copy'
        elif v == 'accept':
            v, why = 'accepted (control failed)', why
        seen[key] += v == 'reject'
        out.append(dict(kind=n['kind'], checker=key[0], witness=n['witness'], source_from=n['source_from'], role=n['role'],
                        verdict=v, why=why, stderr_class=stderr_class(n) if v == 'unknown' else None,
                        k22_01_verdict=n.get('verdict'), h22_11_counted_ok=n.get('h22_11_counted_ok')))
    dups = {k: n for k, n in seen.items() if n > 1}
    return out, sorted(accepted), dups


def run(copies):
    per, pairs, dup = [], Counter(), {}
    for c in copies:
        res, acc, dups = classify_copy(c)
        for r in res:
            if r['verdict'] == 'reject':
                pairs[(r['checker'], r['witness'], r['source_from'])] += 0
        for k in {(r['checker'], r['witness'], r['source_from']) for r in res if r['verdict'] == 'reject'}:
            pairs[k] += 1
        if dups:
            dup[c['copy']] = [list(k) + [n] for k, n in dups.items()]
        per.append(dict(copy=c['copy'], check_completed=c['check_completed'], error=c['error'], accepted_positives=[list(a) for a in acc],
                        verdicts=dict(Counter(r['verdict'] for r in res)), unknown_why=dict(Counter(r['why'] for r in res if r['verdict'] == 'unknown')),
                        unknown_stderr=dict(Counter(r['stderr_class'] for r in res if r['verdict'] == 'unknown')), negatives=res))
    allv = [r for p in per for r in p['negatives']]
    return dict(copies=len(per), wrapper_failures=sum(not p['check_completed'] for p in per), negative_calls=len(allv),
                explicit_rejections=sum(r['verdict'] == 'reject' for r in allv),
                unknown=sum(r['verdict'] == 'unknown' for r in allv), accepted_negatives=sum(r['verdict'] == 'accepted (control failed)' for r in allv),
                unknown_why=dict(Counter(r['why'] for r in allv if r['verdict'] == 'unknown')),
                unknown_stderr=dict(Counter(r['stderr_class'] for r in allv if r['verdict'] == 'unknown')),
                unique_pairs=len(pairs), pair_occurrences={f'{k[0].split()[0]} {k[1]} <- {k[2]}': n for k, n in sorted(pairs.items())},
                pairs_by_checker_and_copies=dict(Counter(f'{k[0].split()[0]} x{n}' for k, n in pairs.items())),
                pairs_in_full_copy=sum(1 for r in per[0]['negatives'] if r['verdict'] == 'reject'),
                duplicate_swaps=dup,
                agrees_with_k22_01=sum((r['verdict'] == 'reject') == (r['k22_01_verdict'] == 'reject') for r in allv)), per


def fixtures(full):
    out = []
    n0 = next(i for i, n in enumerate(full['negatives']) if n['kind'] == 'cert' and n['stdout'].startswith('REJECT'))
    m0 = next(i for i, n in enumerate(full['negatives']) if n['kind'] == 'model' and n['stdout'] == 'cnf hash mismatch\n')

    def case(name, edit, idx, expect, expect_why=None):
        c = copy.deepcopy(full)
        edit(c)
        res, _, dups = classify_copy(c)
        r = res[idx] if idx is not None else None
        got = r['verdict'] if r else None
        ok = got == expect and (expect_why is None or r['why'] == expect_why)
        out.append(dict(fixture=name, verdict=got, why=r['why'] if r else None, duplicates=[list(k) + [n] for k, n in dups.items()], ok=ok))
        return res, dups
    case('control: full copy, certificate swap', lambda c: None, n0, 'reject')
    case('control: full copy, model swap', lambda c: None, m0, 'reject')
    case("unknown kind ('drat')", lambda c: c['negatives'][n0].update(kind='drat'), n0, 'unknown', 'no checker identity')
    case("exchanged protocol: certificate transcript with the model checker's 'cnf hash mismatch'",
         lambda c: c['negatives'][n0].update(stdout='cnf hash mismatch\n'), n0, 'unknown', "other protocol's response")
    case("exchanged protocol: model transcript with 'REJECT: cnf hash mismatch'",
         lambda c: c['negatives'][m0].update(stdout='REJECT: cnf hash mismatch\n'), m0, 'unknown', "other protocol's response")
    w = full['negatives'][n0]['witness']
    case('absent positive: the certificate positive for this witness removed',
         lambda c: c.update(positives=[p for p in c['positives'] if not (p['kind'] == 'cert' and p['witness'] == w)]), n0, 'unknown',
         'no accepted positive for this checker and witness in this copy')
    case('positive present but its exit is 1', lambda c: [p.update(rc=1) for p in c['positives'] if p['kind'] == 'cert' and p['witness'] == w],
         n0, 'unknown', 'no accepted positive for this checker and witness in this copy')
    c = copy.deepcopy(full)
    c['negatives'].append(copy.deepcopy(c['negatives'][n0]))
    res, _, dups = classify_copy(c)
    s, _ = run([c])
    out.append(dict(fixture='duplicate swap within one copy', verdict=res[-1]['verdict'], duplicates=[list(k) + [n] for k, n in dups.items()],
                    unique_pairs=s['unique_pairs'], ok=len(dups) == 1 and s['unique_pairs'] == run([full])[0]['unique_pairs']))
    case('mixed stdout and stderr', lambda c: c['negatives'][n0].update(stderr='Traceback ...\n'), n0, 'unknown', 'mixed stdout and stderr')
    case('REJECT line with exit 0', lambda c: c['negatives'][n0].update(rc=0), n0, 'unknown', 'rejection with exit 0')
    case('ACCEPT on a negative', lambda c: c['negatives'][n0].update(stdout='ACCEPT\n', rc=0), n0, 'accepted (control failed)')
    case('extra stdout line before REJECT', lambda c: c['negatives'][n0].update(stdout='note\n' + c['negatives'][n0]['stdout']), n0, 'unknown',
         'not exactly one stdout line')
    case('not a swap: source_from equals the witness', lambda c: c['negatives'][n0].update(source_from=w), n0, 'unknown', 'not a swapped-source call')
    return out


def main():
    d = json.loads((R / 'k22-01-verdict-parser/verdicts.json').read_bytes())
    copies = d['copies']
    summ, per = run(copies)
    fx = fixtures(copies[0])
    assert all(f['ok'] for f in fx), [f for f in fx if not f['ok']]
    review = json.loads((R / 'cnf-opus-dec22-evening-review/audit.json').read_bytes())['controls']
    summ['evening_review'] = dict(explicit=review['explicit'], distinct=review['distinct'], errors=review['errors'],
                                  agrees=review['explicit'] == summ['explicit_rejections'] and review['distinct'] == summ['unique_pairs'])
    summ['fixtures'] = fx
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'identity.json').write_text(json.dumps(dict(summary=summ, checkers={k: v['checker'] for k, v in CHECKERS.items()}, copies=per), indent=1) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'pair_occurrences'}, indent=1))


if __name__ == '__main__':
    main()
