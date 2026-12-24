"""P24-06: reconcile O23-03's two denominators.
Inputs (read only): O23-03's recorded output (malformed.json: 48 reference copies, 6 trial copies); O23-03's Resolver and
diagnose() (imported unchanged); N23-01's validate_ref, validate_trial, classify and gated (imported unchanged); I22-05's
index and K22-04's trials, from which the same copies are rebuilt in memory with O23-03's eleven malformations (code
snippets asserted in O23-03's module) and checked against the recorded verdicts.
  counts     the 48 reference copies split into 4 unchanged controls and 44 altered copies; per copy, N23-01's file
             verdict and its gated credit, each classed as pass / explicit denial / exception, kept apart; the summary
             keys of O23-03 recomputed over the controls and the altered copies separately;
  trials     the 6 altered Dec 14 trial copies, and the unchanged trial as a control, through validate_trial and through
             gated credit, as their own denominator;
  passes     for each altered copy whose file verdict passed: the role set N23-01 saw, the witness types that role set
             admits (model / structured certificate / certificate + rup / bare rup), the type N23-01's verdict implies,
             the original type, any undeclared role still present in the deposits, and why credit was denied (classify);
             whether the information present identifies the original witness type.
No checker or solver is run; copies are in memory.
Output: experiments/results/p24-06-o23-03-denominators/denominators.json
Run from the repository root: python3 -m experiments.claude_p24_06_o23_03_denominators
Written by Opus (Claude Opus 5.5) for todo.md task P24-06.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from experiments import claude_n23_01_digest_validation as valid
from experiments.claude_o23_03_malformed import Resolver, diagnose

R = Path('experiments/results')
OUT = Path('experiments/results/p24-06-o23-03-denominators')
O3 = Path('experiments/claude_o23_03_malformed.py')
SNIPPETS = ["def m_missing_witness(x):", "def m_missing_witness_keep_location(x):", "def m_contradictory(x):",
            "credit = g['in_completed'] or g['in_inclusive']", "n23_01_credited=sum(c['n23_01_credit'] is True for c in copies)",
            "n23_01_exceptions=sum(c['n23_01_verdict'].startswith('exception') for c in copies)",
            "t0 = next(t for t in k04 if t['completed'] and t['original_sha256'] not in {r['source'] for r in i05})"]
WIT = ('model.json', 'cert.json', 'rup')


def admits(roles, cert_names_proof):
    """witness types a role set admits, read from the roles alone"""
    w = set(roles) & set(WIT)
    out = []
    if 'model.json' in w:
        out.append('model')
    if 'cert.json' in w:
        out.append('certificate + rup' if 'rup' in w else 'structured certificate')
    if w == {'rup'}:
        out.append('bare rup')
    return out


def implied(verdict):
    if verdict == 'verified file, proof bound by record only':
        return 'bare rup'
    if verdict == 'verified file':
        return 'model or certificate'
    return None


def main():
    src3 = O3.read_text()
    for s in SNIPPETS:
        assert s in src3, s
    rec = json.loads((R / 'o23-03-malformed/malformed.json').read_bytes())
    store = Resolver()
    i05 = json.loads((R / 'i22-05-aggregate-index/index.json').read_bytes())['rows']
    k04 = json.loads((R / 'k22-04-dec14-index/index.json').read_bytes())['trials']
    # rebuild the four bases and the copies exactly as O23-03 did
    def pick(f):
        return next((r, x) for r in i05 for x in r['refs'] if f(x, r))
    bases = {
        'model ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'model.json'} and x['run'] == 'K20-22'),
        'certificate + rup ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'cert.json', 'rup'} and x['run'] == 'K20-22'),
        'structured certificate ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'cert.json'} and x['run'] == 'K20-22'),
        'bare rup ref': pick(lambda x, r: set(x['roles']) == {'cnf', 'rup'}),
    }
    original_type = {'model ref': 'model', 'certificate + rup ref': 'certificate + rup',
                     'structured certificate ref': 'structured certificate', 'bare rup ref': 'bare rup'}
    other_cert = next(x for r in i05 for x in r['refs'] if 'cert.json' in x['roles'] and r['label'] == 'UNSAT')
    other_model = next(x for r in i05 for x in r['refs'] if 'model.json' in x['roles'] and r['label'] == 'SAT')
    wit = lambda x: next(k for k in WIT if k in x['roles'])

    def m_contradictory(x):
        if 'model.json' in x['roles']:
            x['roles']['cert.json'], x['deposits']['cert.json'] = other_cert['roles']['cert.json'], list(other_cert['deposits']['cert.json'])
        else:
            x['roles']['model.json'], x['deposits']['model.json'] = other_model['roles']['model.json'], list(other_model['deposits']['model.json'])
    muts = {
        'unmodified': lambda x: None,
        'missing source role': lambda x: (x['roles'].pop('cnf'), x['deposits'].pop('cnf')),
        'missing witness (role and location)': lambda x: (lambda k: (x['roles'].pop(k), x['deposits'].pop(k)))(wit(x)),
        'missing witness role, location kept': lambda x: x['roles'].pop(wit(x)),
        'null location list': lambda x: x['deposits'].__setitem__(wit(x), None),
        'null location entry': lambda x: x['deposits'].__setitem__(wit(x), [None]),
        'null location entry beside a valid one': lambda x: x['deposits'].__setitem__(wit(x), x['deposits'][wit(x)] + [None]),
        'contradictory witness roles': m_contradictory,
        'empty location list': lambda x: x['deposits'].__setitem__(wit(x), []),
        'nonexistent archive member': lambda x: x['deposits'].__setitem__(
            wit(x), [f"{x['deposits'][wit(x)][-1].split('!')[0].split(' (')[0]}!{'0' * 64}"]),
        'nonexistent archive member beside a valid one': lambda x: x['deposits'].__setitem__(
            wit(x), x['deposits'][wit(x)] + [f"{x['deposits'][wit(x)][-1].split('!')[0].split(' (')[0]}!{'0' * 64}"]),
        'nonexistent archive file': lambda x: x['deposits'].__setitem__(
            wit(x), ['experiments/results/o23-03-malformed/absent.tar.gz!' + x['roles'][wit(x)]]),
    }
    recorded = {(c['entry'], c['malformation']): c for c in rec['copies']}
    copies = []
    for bname, (r, x) in bases.items():
        for mname, f in muts.items():
            c = deepcopy(x)
            f(c)
            try:
                v = valid.validate_ref(c, r['source'], store)[0]
                vclass = 'pass' if v.startswith('verified file') else 'explicit denial'
            except Exception as e:
                v, vclass = f'exception {type(e).__name__}', 'exception'
            try:
                g = valid.gated([dict(source=r['source'], refs=[c])], [], store)[0][0]
                credit = g['in_completed'] or g['in_inclusive']
                cclass = 'credited' if credit else 'explicit denial'
                gated_detail = dict(ref_credit=g['credit'], source_verdict=g['verdict'])
            except Exception as e:
                credit, cclass = f'exception {type(e).__name__}', 'exception'
                gated_detail = None
            try:
                cl = valid.classify(c)
                cl = dict(result=cl['result'], role=cl['role'], status=cl['status'])
            except Exception as e:
                cl = f'exception {type(e).__name__}'
            rc = recorded[(bname, mname)]
            assert rc['n23_01_verdict'].split(':')[0] == v.split(':')[0], (bname, mname, v, rc['n23_01_verdict'])
            assert (rc['n23_01_credit'] is True) == (credit is True), (bname, mname)
            entry = dict(entry=bname, malformation=mname, control=mname == 'unmodified', file_verdict=v,
                         file_class=vclass, credit_class=cclass, classify=cl, gated=gated_detail,
                         recorded_diagnostics=rc['diagnostics'])
            if vclass == 'pass' and mname != 'unmodified':
                cert_names_proof = None
                types = admits(c['roles'], cert_names_proof)
                undeclared = sorted(k for k in c['deposits'] if k not in c['roles'])
                entry.update(
                    roles_seen=sorted(c['roles']), admitted_types=types, n23_01_implied_type=implied(v),
                    original_type=original_type[bname], undeclared_deposit_roles=undeclared,
                    identifies_original=('yes' if types == [original_type[bname]] else
                                         'no: several witness types admitted' if len(types) > 1 else
                                         'no: the role set admits only another type'
                                         + (' (an undeclared deposit role still names the original)' if undeclared else '')))
            copies.append(entry)
    ctrl = [c for c in copies if c['control']]
    alt = [c for c in copies if not c['control']]
    assert len(ctrl) == 4 and len(alt) == 44
    # trials: the six altered copies and the unchanged trial, as their own denominator
    t0 = next(t for t in k04 if t['completed'] and t['original_sha256'] not in {r['source'] for r in i05})
    tmuts = {'unmodified': lambda t: None,
             'missing source (original digest null)': lambda t: t.update(original_sha256=None),
             'missing witness (digest and member null)': lambda t: t.update(witness_sha256=None, member=None),
             'null member': lambda t: t.update(member=None), 'empty member': lambda t: t.update(member=''),
             'nonexistent member': lambda t: t.update(member='absent.model.json'),
             'witness digest of another trial': lambda t: t.update(witness_sha256='0' * 64)}
    trec = {c['malformation']: c for c in rec['trial_copies']}
    trials = []
    for mname, f in tmuts.items():
        c = deepcopy(t0)
        f(c)
        try:
            v = valid.validate_trial(c, store)
            vclass = 'pass' if v == 'verified file' else 'explicit denial'
        except Exception as e:
            v, vclass = f'exception {type(e).__name__}', 'exception'
        src = c['original_sha256'] or t0['original_sha256']
        try:
            g = next(g for g in valid.gated([], [c], store)[0] if g['source'] == src)
            credit = g['in_completed'] or g['in_inclusive']
            cclass = 'credited' if credit else 'explicit denial'
        except StopIteration:
            cclass = 'no row for the source (trial filed under a null digest)'
        except Exception as e:
            cclass = f'exception {type(e).__name__}'
        if mname != 'unmodified':
            assert trec[mname]['n23_01_verdict'] == v, (mname, v)
        trials.append(dict(malformation=mname, control=mname == 'unmodified', file_verdict=v, file_class=vclass,
                           credit_class=cclass))
    passes = [c for c in alt if c['file_class'] == 'pass']
    summary = dict(
        reference_copies=dict(total=len(copies), controls=len(ctrl), altered=len(alt)),
        o23_03_keys_split=dict(
            n23_01_credited=dict(recorded=rec['summary']['n23_01_credited'],
                                 controls=sum(c['credit_class'] == 'credited' for c in ctrl),
                                 altered=sum(c['credit_class'] == 'credited' for c in alt)),
            n23_01_exceptions=dict(recorded=rec['summary']['n23_01_exceptions'],
                                   controls=sum(c['file_class'] == 'exception' for c in ctrl),
                                   altered=sum(c['file_class'] == 'exception' for c in alt))),
        altered_file_verdict=dict(Counter(c['file_class'] for c in alt)),
        altered_credit=dict(Counter(c['credit_class'] for c in alt)),
        altered_file_by_credit=dict(Counter(f"file {c['file_class']} / credit {c['credit_class']}" for c in alt)),
        controls={c['entry']: f"file {c['file_class']} ({c['file_verdict']}) / credit {c['credit_class']}" for c in ctrl},
        exceptions=dict(Counter(f"{c['malformation']}: {c['file_verdict']}" for c in alt if c['file_class'] == 'exception')),
        trial_copies=dict(total=len(trials), controls=1, altered=len(trials) - 1,
                          file=dict(Counter(f"{t['file_class']}" for t in trials if not t['control'])),
                          credit=dict(Counter(t['credit_class'] for t in trials if not t['control'])),
                          control=f"file {trials[0]['file_class']} / credit {trials[0]['credit_class']}"),
        file_passes=[dict(entry=c['entry'], malformation=c['malformation'], verdict=c['file_verdict'], roles_seen=c['roles_seen'],
                          admitted=c['admitted_types'], implied=c['n23_01_implied_type'], original=c['original_type'],
                          undeclared=c['undeclared_deposit_roles'], identifies_original=c['identifies_original'],
                          classify=c['classify'], gated=c['gated'],
                          denied_by=('source verdict None (label conflict between the witness types)'
                                     if c['gated']['ref_credit'] != 'none' else 'ref not credited (classify role: '
                                     + c['classify']['role'] + ')')) for c in passes],
        file_passes_identifying_original=sum(c['identifies_original'] == 'yes' for c in passes))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'denominators.json').write_text(json.dumps(dict(summary=summary, copies=copies, trials=trials), indent=1,
                                                      sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
