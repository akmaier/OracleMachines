"""O23-03: malformed evidence made visible.
Inputs (read only): I22-05's index (307 originals, 661 refs), K22-04's Dec 14 trials, the deposits they name, and
N23-01's validate_ref / validate_trial / gated (imported, unchanged).
  diagnose   a separate checker that reports every problem of a ref or trial as an explicit diagnostic instead of
             stopping at the first, and never raises on malformed input: role mapping, source role, digest form,
             location list (missing / null / empty / null entry), location resolution (archive absent / member absent /
             file absent), bytes, witness roles (none / contradictory / against the verdict), witness binding, sidecar,
             locations without a role;
  originals  diagnose over all 661 refs and 18 Dec 14 trials, against N23-01's verdicts;
  copies     disposable copies of four N23-01 entries (a model ref, a certificate + rup ref, a structured certificate
             ref, a bare rup ref) and of one completed Dec 14 trial, each with one malformation: missing source role,
             missing witness, null location (list and entry), contradictory witness roles, empty location list,
             nonexistent archive member and file. For each copy: the diagnostics, N23-01's verdict (or the exception it
             raises) and N23-01's gated credit;
  inputs     the 307 index originals and the 6 inputs of the 9 completed Dec 14 trials, compared by full digest, with
             the shared input listed explicitly.
No record, deposit or checker is changed. No checker or solver is run; bytes and digests only.
Output: experiments/results/o23-03-malformed/malformed.json
Run from the repository root: python3 -m experiments.claude_o23_03_malformed
Written by Opus (Claude Opus 5.5) for todo.md task O23-03.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re

from experiments import claude_n23_01_digest_validation as valid

R = Path('experiments/results')
OUT = Path('experiments/results/o23-03-malformed')
HEX = re.compile(r'[0-9a-f]{64}')
WIT = ('model.json', 'cert.json')


class Resolver(valid.Store):
    """N23-01's store, plus the reason a location does not resolve"""
    def why(self, loc):
        if not isinstance(loc, str):
            return 'null location' if loc is None else 'location not a string'
        f, sep, m = loc.partition('!')
        f = f.split(' (')[0]
        if not Path(f).is_file():
            return 'archive absent' if sep else 'file absent'
        if sep:
            self.get(loc)
            if m not in self.tars[f]:
                return 'member absent in archive'
        return None


def digest_problem(d):
    if d is None:
        return 'digest null'
    if d == '':
        return 'digest empty'
    if not isinstance(d, str) or not HEX.fullmatch(d):
        return 'digest not 64-hex'
    return None


def diagnose(x, src, label, store):
    out = []
    roles, deps = x.get('roles'), x.get('deposits')
    if not isinstance(roles, dict):
        return ['roles missing or not a mapping']
    if not isinstance(deps, dict):
        out.append('deposits missing or not a mapping')
        deps = {}
    if 'cnf' not in roles:
        out.append('source role missing')
    body = {}
    for role in sorted(roles):
        d = roles[role]
        p = digest_problem(d)
        if p:
            out.append(f'{role}: {p}')
        if role not in deps:
            out.append(f'{role}: no location list')
            continue
        locs = deps[role]
        if locs is None:
            out.append(f'{role}: location list null')
            continue
        if not isinstance(locs, list):
            out.append(f'{role}: location list not a list')
            continue
        if not locs:
            out.append(f'{role}: location list empty')
            continue
        got = []
        for loc in locs:
            w = store.why(loc)
            if w:
                out.append(f'{role}: {w}')
            else:
                got.append(store.get(loc))
        hs = {sha256(b).hexdigest() for b in got}
        if got and not p and hs != {d}:
            out.append(f'{role}: bytes do not match digest' if d not in hs else f'{role}: conflicting locations')
        if got and not p and hs == {d}:
            body[role] = got[0]
    for role in sorted(set(deps) - set(roles)):
        out.append(f'{role}: location without a role')
    if 'cnf' in roles and roles['cnf'] != src:
        out.append('source role is not the original')
    wit = [r for r in WIT if r in roles]
    if len(wit) > 1:
        out.append('contradictory witness roles: model.json and cert.json')
    for r in wit:
        if label and (r == 'model.json') != (label == 'SAT'):
            out.append(f'{r}: witness role contradicts the verdict {label}')
    proof_file = False
    for r in wit:
        if r not in body:
            continue
        try:
            w = json.loads(body[r])
        except ValueError:
            out.append(f'{r}: not JSON')
            continue
        if not isinstance(w, dict) or w.get('cnf_sha256') != src:
            out.append(f'{r}: cnf_sha256 differs from the original')
        if isinstance(w, dict) and isinstance(w.get('proof'), str):
            proof_file = True
            if 'rup' not in roles:
                out.append(f'{r}: names a proof file, rup role absent')
    if not wit:
        out.append('no witness role' + ('; rup bound to the source by the record only' if 'rup' in roles else ''))
    elif 'rup' in roles and not proof_file and all(r in body for r in wit):
        out.append('rup role not named by the witness')
    return out


def diagnose_trial(t, store):
    out = []
    if not t.get('completed'):
        out.append('not completed')
    for k in ('witness_sha256', 'original_sha256'):
        p = digest_problem(t.get(k))
        if p:
            out.append(f'{k}: {p}')
    m = t.get('member')
    if m is None:
        out.append('member null')
    elif m == '':
        out.append('member empty')
    names = {'witness': f'{valid.DEC14}!{m}' if m else None, 'cnf': f"{valid.DEC14}!{t.get('id')}.cnf"}
    body = {}
    for k, loc in names.items():
        if loc is None:
            continue
        w = store.why(loc)
        if w:
            out.append(f'{k}: {w}')
        else:
            body[k] = store.get(loc)
    if 'witness' in body and sha256(body['witness']).hexdigest() != t.get('witness_sha256'):
        out.append('witness: bytes do not match digest')
    if 'cnf' in body and sha256(body['cnf']).hexdigest() != t.get('original_sha256'):
        out.append('cnf: bytes do not match digest')
    if 'witness' in body:
        try:
            if json.loads(body['witness']).get('cnf_sha256') != t.get('original_sha256'):
                out.append('witness: cnf_sha256 differs from the original')
        except (ValueError, AttributeError):
            out.append('witness: not a JSON object')
    return out


def n23_01(x, src, store):
    try:
        v = valid.validate_ref(x, src, store)[0]
    except Exception as e:
        v = f'exception {type(e).__name__}: {str(e)[:80]}'
    try:
        g = valid.gated([dict(source=src, refs=[x])], [], store)[0][0]
        credit = g['in_completed'] or g['in_inclusive']
    except Exception as e:
        credit = f'exception {type(e).__name__}: {str(e)[:80]}'
    return v, credit


def n23_01_trial(t, store):
    try:
        return valid.validate_trial(t, store)
    except Exception as e:
        return f'exception {type(e).__name__}: {str(e)[:80]}'


def main():
    store = Resolver()
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    k04 = json.loads((R / 'k22-04-dec14-index/index.json').read_bytes())['trials']
    # originals
    orig = Counter()
    for r in i05:
        for x in r['refs']:
            d = diagnose(x, r['source'], r['label'], store)
            v = valid.validate_ref(x, r['source'], store)[0]
            orig[(v, ' | '.join(d) or 'no diagnostic')] += 1
    torig = Counter((n23_01_trial(t, store), ' | '.join(diagnose_trial(t, store)) or 'no diagnostic')
                    for t in k04)
    # copies
    def pick(f):
        r, x = next((r, x) for r in i05 for x in r['refs'] if f(x, r))
        return r, x
    bases = {
        'model ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'model.json'} and x['run'] == 'K20-22'),
        'certificate + rup ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'cert.json', 'rup'} and x['run'] == 'K20-22'),
        'structured certificate ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'cert.json'} and x['run'] == 'K20-22'),
        'bare rup ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'rup'}),
    }
    for name, (r, x) in bases.items():
        assert not diagnose(x, r['source'], r['label'], store) or name == 'bare rup ref', name
    other_cert = next(x for r in i05 for x in r['refs'] if 'cert.json' in x['roles'] and r['label'] == 'UNSAT')
    other_model = next(x for r in i05 for x in r['refs'] if 'model.json' in x['roles'] and r['label'] == 'SAT')

    def wit(x):
        return next((k for k in ('model.json', 'cert.json', 'rup') if k in x['roles']))

    def m_missing_source(x):
        del x['roles']['cnf']
        del x['deposits']['cnf']

    def m_missing_witness(x):
        k = wit(x)
        del x['roles'][k]
        del x['deposits'][k]

    def m_missing_witness_keep_location(x):
        del x['roles'][wit(x)]

    def m_null_list(x):
        x['deposits'][wit(x)] = None

    def m_null_entry(x):
        x['deposits'][wit(x)] = [None]

    def m_null_entry_beside_valid(x):
        x['deposits'][wit(x)] = x['deposits'][wit(x)] + [None]

    def m_contradictory(x):
        if 'model.json' in x['roles']:
            x['roles']['cert.json'], x['deposits']['cert.json'] = other_cert['roles']['cert.json'], list(other_cert['deposits']['cert.json'])
        else:
            x['roles']['model.json'], x['deposits']['model.json'] = other_model['roles']['model.json'], list(other_model['deposits']['model.json'])

    def m_empty(x):
        x['deposits'][wit(x)] = []

    def m_no_member(x):
        loc = x['deposits'][wit(x)][-1].split('!')[0].split(' (')[0]
        x['deposits'][wit(x)] = [f'{loc}!{"0" * 64}']

    def m_no_member_beside_valid(x):
        loc = x['deposits'][wit(x)][-1].split('!')[0].split(' (')[0]
        x['deposits'][wit(x)] = x['deposits'][wit(x)] + [f'{loc}!{"0" * 64}']

    def m_no_file(x):
        x['deposits'][wit(x)] = ['experiments/results/o23-03-malformed/absent.tar.gz!' + x['roles'][wit(x)]]

    cases = [('unmodified', lambda x: None),
             ('missing source role', m_missing_source),
             ('missing witness (role and location)', m_missing_witness),
             ('missing witness role, location kept', m_missing_witness_keep_location),
             ('null location list', m_null_list),
             ('null location entry', m_null_entry),
             ('null location entry beside a valid one', m_null_entry_beside_valid),
             ('contradictory witness roles', m_contradictory),
             ('empty location list', m_empty),
             ('nonexistent archive member', m_no_member),
             ('nonexistent archive member beside a valid one', m_no_member_beside_valid),
             ('nonexistent archive file', m_no_file)]
    copies = []
    for bname, (r, x) in bases.items():
        base_d = diagnose(x, r['source'], r['label'], store)
        for cname, f in cases:
            c = deepcopy(x)
            f(c)
            v, credit = n23_01(c, r['source'], store)
            d = diagnose(c, r['source'], r['label'], store)
            copies.append(dict(entry=bname, ref=f"{x['run']} {x['call']}", source=r['source'], label=r['label'],
                               malformation=cname, diagnostics=d, n23_01_verdict=v, n23_01_credit=credit,
                               visible=cname == 'unmodified' or d != base_d))
    t0 = next(t for t in k04 if t['completed'] and t['original_sha256'] not in {r['source'] for r in i05})
    tcases = [('missing source (original digest null)', lambda t: t.update(original_sha256=None)),
              ('missing witness (digest and member null)', lambda t: t.update(witness_sha256=None, member=None)),
              ('null member', lambda t: t.update(member=None)),
              ('empty member', lambda t: t.update(member='')),
              ('nonexistent member', lambda t: t.update(member='absent.model.json')),
              ('witness digest of another trial', lambda t: t.update(witness_sha256='0' * 64))]
    tcopies = []
    for cname, f in tcases:
        c = deepcopy(t0)
        f(c)
        tcopies.append(dict(entry=f"Dec 14 trial {t0['id']} {t0['arm']}", malformation=cname,
                            diagnostics=diagnose_trial(c, store), n23_01_verdict=n23_01_trial(c, store)))
    # inputs by digest
    idx = {r['source'] for r in i05}
    done = [t for t in k04 if t['completed']]
    d14 = {t['original_sha256'] for t in done}
    shared = sorted(idx & d14)
    inputs = dict(index_originals=len(idx), dec14_completed_trials=len(done), dec14_inputs=len(d14),
                  dec14_only=len(d14 - idx), shared=[dict(source=s, label=next(r['label'] for r in i05 if r['source'] == s),
                                                          index_refs=[f"{x['run']} {x['call']}" for r in i05 if r['source'] == s for x in r['refs']],
                                                          dec14_trials=[f"{t['id']} {t['arm']}" for t in done if t['original_sha256'] == s])
                                                     for s in shared],
                  union=len(idx | d14),
                  dec14_only_inputs=[dict(source=s, id=i, label=l) for s, i, l in
                                     sorted({(t['original_sha256'], t['id'], t['label']) for t in done if t['original_sha256'] not in idx})])
    summary = dict(
        originals=dict(refs=sum(orig.values()), outcomes={f'{a} || {b}': n for (a, b), n in sorted(orig.items())}),
        dec14_trials={f'{a} || {b}': n for (a, b), n in sorted(torig.items())},
        copies=sum(c['malformation'] != 'unmodified' for c in copies),
        copies_with_new_diagnostic=sum(c['visible'] for c in copies if c['malformation'] != 'unmodified'),
        n23_01_exceptions=sum(c['n23_01_verdict'].startswith('exception') for c in copies),
        n23_01_credited=sum(c['n23_01_credit'] is True for c in copies),
        n23_01_silent=[f"{c['entry']} / {c['malformation']}: {c['n23_01_verdict']}" for c in copies
                       if c['malformation'] != 'unmodified' and c['n23_01_verdict'].startswith('verified file')],
        n23_01_verdicts=dict(Counter(c['n23_01_verdict'].split(':')[0] if c['n23_01_verdict'].startswith('exception')
                                     else c['n23_01_verdict'] for c in copies if c['malformation'] != 'unmodified')),
        trial_copies=len(tcopies), inputs=inputs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'malformed.json').write_text(json.dumps(dict(summary=summary, copies=copies, trial_copies=tcopies),
                                                  indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
