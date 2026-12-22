"""K22-04: I22-05's aggregate index and J22-07's typed locations extended to the December 14 W6 records.
The afternoon review counted the December 14 deposit (cnf-opus-dec14-review, commit 50f7b5ba1: w6-audit.json's
'selected_replay' and source-witnesses.tar.gz) into the checked selection, 305 -> 310, outside I22-05's index. Here:
  trials      every (input, arm) of the six selected inputs, three arms each (v7 = AA1, v7j / v7k = X149), from the stored
              record: completed (certified, with checked_artifact_sha256) or timeout (no file, excluded);
  links       each completed trial by original digest (record sha256 = the X251 W6 ledger's bytes_sha256 for the id = the
              sha256 of the deposited <id>.cnf) and by witness digest (checked_artifact_sha256 = sha256 of the deposited
              <id>__<arm>.{model,cert}.json member; its cnf_sha256 = the original); label from the record = the ledger's;
  repeats     trials sharing one witness digest (identical bytes from different arms) are one file set;
  overlap     each original and witness digest against I22-05's rows / refs and J22-07's 1,275 typed locations;
  locations   J22-07-style typed records for every deposited member (container, layers from the bytes, digest_covers),
              checked with J22-07's unchanged check();
  provenance  the deposit commit, the producing script (check_w6.py: sources regenerated from the generators and
              hash-checked, arms run by aa1.call under 3 threads, alternating arm order, witnesses checked at the time
              with verify_model / verify_certificate(_v4)), and what the record lacks (checker CPU).
The extended aggregate = I22-05's credited sources (integer stage) + the completed December 14 originals, by label, with
the W6 part. 'clean' clones HEAD into a temporary directory, runs this module there and compares the output bytes.
Output: experiments/results/k22-04-dec14-index/index.json (and clean.json from 'clean').
Run from the repository root: python3 -m experiments.claude_k22_04_dec14_index      (then: ... clean)
Written by Opus (Claude Opus 5.5) for todo.md task K22-04.
"""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from experiments.claude_j22_07_typed_locations import check, layers_of

R = Path('experiments/results')
D = R / 'cnf-opus-dec14-review'
TAR = D / 'source-witnesses.tar.gz'
I05 = R / 'i22-05-aggregate-index/index.json'
J07 = R / 'j22-07-typed-locations/locations.json'
W6 = R / 'x251-php-table/w6/run.jsonl'
OUT = R / 'k22-04-dec14-index'
ARMS = ('v7', 'v7j', 'v7k')
ARM_ORIGIN = dict(v7="AA1's ARMS['v7'] (aa1.call)", v7j="X149's ARMS['v7j']", v7k="X149's ARMS['v7k']")


def build():
    i05 = json.loads(I05.read_bytes())
    j07 = json.loads(J07.read_bytes())
    w6 = {r['id']: r for r in map(json.loads, W6.read_text().splitlines())}
    audit = json.loads((D / 'w6-audit.json').read_bytes())['selected_replay']
    raw = TAR.read_bytes()
    lay, inner = layers_of(raw)
    with tarfile.open(fileobj=io.BytesIO(inner), mode='r:') as tf:
        names = tf.getnames()
        body = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    assert len(names) == len(set(names)) == len(body) == 15
    rows05 = {r['source']: r for r in i05['rows']}
    prior = {r['source']: r['label'] for r in i05['rows'] if isinstance(r['stage'], int)}
    assert len(prior) == 305
    ref_wit = {}
    for r in i05['rows']:
        for x in r['refs']:
            for role, d in x['roles'].items():
                if role != 'cnf':
                    ref_wit.setdefault(d, []).append(f"{x['run']}/{x['call']} ({x['status']})")
    j07_by = {}
    for x in j07:
        j07_by.setdefault(x['digest'], []).append(x['container'] + ('!' + x['member'] if x['member'] else ''))
    trials, used = [], set()
    for rec in audit:
        sid, h = rec['id'], rec['sha256']
        label = 'SAT' if rec['truth'] else 'UNSAT'
        cnf_member = sid + '.cnf'
        led = w6[sid]
        assert sha256(body[cnf_member]).hexdigest() == h == led['bytes_sha256'] and rec['truth'] is led['truth']
        used.add(cnf_member)
        for arm in ARMS:
            t = rec[arm]
            row = dict(id=sid, name=rec['name'], arm=arm, arm_origin=ARM_ORIGIN[arm], original_sha256=h, label=label,
                       result=t['result'], worker_cpu=t['cpu'], route=t.get('route'),
                       checker_cpu_recorded=any(k in t for k in ('checker_cpu', 'check_cpu', 'verify_cpu')))
            if t['result'] == 'timeout':
                assert t['answer'] is None and 'checked_artifact_sha256' not in t
                row.update(completed=False, witness_sha256=None, member=None, excluded='timeout: no artifact')
            else:
                assert t['result'] == 'certified' and t['answer'] is rec['truth']
                member = f"{sid}__{arm}.{'model' if rec['truth'] else 'cert'}.json"
                data = body[member]
                wd = sha256(data).hexdigest()
                assert wd == t['checked_artifact_sha256'] and json.loads(data)['cnf_sha256'] == h
                used.add(member)
                row.update(completed=True, witness_sha256=wd, member=member, witness_format=json.loads(data).get('format'),
                           witness_in_i22_05_refs=ref_wit.get(wd, []), witness_in_j22_07=j07_by.get(wd, []))
            trials.append(row)
    assert used == set(body), set(body) - used
    done = [t for t in trials if t['completed']]
    sets = {}
    for t in done:
        sets.setdefault((t['original_sha256'], t['witness_sha256']), []).append(f"{t['id']}__{t['arm']}")
    originals = {}
    for rec in audit:
        h = rec['sha256']
        r5 = rows05.get(h)
        originals[rec['id']] = dict(
            original_sha256=h, label='SAT' if rec['truth'] else 'UNSAT', w6_id=rec['id'],
            completed_trials=[f"{t['id']}__{t['arm']}" for t in done if t['id'] == rec['id']],
            timeouts=[f"{t['id']}__{t['arm']}" for t in trials if t['id'] == rec['id'] and not t['completed']],
            distinct_witnesses=len({t['witness_sha256'] for t in done if t['id'] == rec['id']}),
            in_i22_05=None if r5 is None else dict(stage=r5['stage'], label=r5['label'], refs=[f"{x['run']}/{x['call']} ({x['status']})" for x in r5['refs']]),
            cnf_in_j22_07=j07_by.get(h, []),
            new_to_aggregate=h not in prior)
    # typed locations for every deposited member (J22-07's form), checked with J22-07's unchanged check()
    recs = []
    for name in sorted(body):
        d = sha256(body[name]).hexdigest()
        roles = ['cnf'] if name.endswith('.cnf') else ['model.json' if name.endswith('.model.json') else 'cert.json']
        recs.append(dict(kind='archive member', container=str(TAR), container_size=len(raw), container_sha256=sha256(raw).hexdigest(),
                         layers=lay, member=name, digest=d, digest_covers='member content after removing ' + ' + '.join(lay), roles=roles,
                         also_in_j22_07=[s for s in j07_by.get(d, [])]))
    checked = check(recs)
    for r, c in zip(recs, checked):
        r['check'] = c['verdict']
    # extended aggregate
    extra = {o['original_sha256']: o['label'] for o in originals.values() if o['completed_trials']}
    assert all(prior[h] == extra[h] for h in prior.keys() & extra.keys())
    union = prior | extra
    w6_by_hash = {r['bytes_sha256']: ('SAT' if r['truth'] else 'UNSAT') for r in w6.values()}
    assert all(w6_by_hash[h] == union[h] for h in union.keys() & w6_by_hash.keys())
    lab = lambda keys: dict(sorted(Counter(union[h] for h in keys).items()))
    agg = dict(i22_05_credited=len(prior), i22_05_by_label=lab(prior), dec14_originals_completed=len(extra),
               dec14_already_credited=sorted(o['w6_id'] for o in originals.values() if not o['new_to_aggregate']),
               dec14_added=sorted(o['w6_id'] for o in originals.values() if o['new_to_aggregate'] and o['completed_trials']),
               total=len(union), by_label=lab(union), w6=len(union.keys() & w6_by_hash.keys()), w6_by_label=lab(union.keys() & w6_by_hash.keys()),
               w6_outside=len(w6_by_hash.keys() - union.keys()))
    assert agg['total'] == 310 and agg['by_label'] == {'SAT': 169, 'UNSAT': 141} and agg['w6'] == 221 and agg['w6_by_label'] == {'SAT': 127, 'UNSAT': 94}
    summ = dict(trials=len(trials), completed=len(done), timeouts=len(trials) - len(done),
                originals=len(originals), originals_with_completed_trial=len(extra),
                distinct_witness_digests=len({t['witness_sha256'] for t in done}), file_sets=len(sets),
                repeats={'/'.join(v): k[1][:16] for k, v in sets.items() if len(v) > 1},
                witnesses_already_in_i22_05=sum(bool(t['witness_in_i22_05_refs']) for t in done),
                witnesses_already_in_j22_07=sum(bool(t['witness_in_j22_07']) for t in done),
                originals_already_in_i22_05=[o['w6_id'] for o in originals.values() if o['in_i22_05']],
                members=len(recs), member_checks=dict(Counter(r['check'] for r in recs)),
                checker_cpu_recorded=sum(t['checker_cpu_recorded'] for t in trials),
                aggregate=agg)
    prov = dict(deposit_commit='50f7b5ba1', deposit_files=[str(D / 'w6-audit.json'), str(TAR)],
                producer=str(D / 'check_w6.py'),
                producer_steps=['sources regenerated from the v42 / v54 / v62 generators and hash-checked against the archived W6 digests',
                                "arms v7 (AA1) and v7j / v7k (X149) run through aa1.call, arm order alternating by input index, 3 inputs in parallel",
                                'each certified answer checked at the time: verify_model (SAT) or verify_certificate(_v4) (UNSAT); checked_artifact_sha256 recorded',
                                'worker CPU recorded per trial; no checker CPU'],
                replayed_by='the afternoon review (cnf-opus-dec22-afternoon-review/audit.py): 9 accepted, 9 swapped-source digest mismatches')
    return dict(summary=summ, provenance=prov, originals=originals, trials=trials, file_sets=[dict(original=k[0], witness=k[1], trials=v) for k, v in sets.items()],
                locations=recs)


def main():
    out = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['summary'], indent=1))


def clean():
    """fresh clone of HEAD; the module is run there and its output compared byte for byte with the committed file"""
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'clone'
        subprocess.run(['git', 'clone', '-q', '--no-checkout', f'file://{Path.cwd()}', str(c)], check=True)
        subprocess.run(['git', '-C', str(c), 'checkout', '-q', head], check=True)
        committed = (c / OUT / 'index.json').read_bytes()
        p = subprocess.run([sys.executable, '-m', 'experiments.claude_k22_04_dec14_index'], cwd=c, capture_output=True, text=True, timeout=3600)
        fresh = (c / OUT / 'index.json').read_bytes()
        agg = json.loads(fresh)['summary']['aggregate']
    res = dict(rc=p.returncode, committed_sha256=sha256(committed).hexdigest(), fresh_sha256=sha256(fresh).hexdigest(),
               identical=committed == fresh, total=agg['total'], by_label=agg['by_label'], w6=agg['w6'], w6_by_label=agg['w6_by_label'])
    (OUT / 'clean.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    clean() if sys.argv[1:] == ['clean'] else main()
