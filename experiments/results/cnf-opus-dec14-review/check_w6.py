"""Compare both W6 ledgers by original bytes and replay all within/between-run verdict changes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

from experiments import claude_aa1_w6_transfer as aa1
from experiments import claude_aa17_cost_gate as k
from experiments import claude_x105_policy_v7 as v
from experiments import claude_x125_policy_v7i as j
from experiments import claude_x149_v7k_w6 as x149

w = Path(sys.argv[1])
sys.path.insert(0, 'verifier')
import verify_certificate
import verify_certificate_v4
import verify_model


def rows(p):
    entries = [json.loads(l) for l in p.read_text().splitlines()]
    assert len(entries) == len({r['id'] for r in entries}) == 3500
    return {r['id']: r for r in entries}


def verdict(row):
    if row['result'] == 'certified':
        assert type(row['answer']) is bool
        return row['answer']
    assert row['result'] in ('timeout', 'open') and row['answer'] is None
    return None


for policy in (v, j, k):
    for file, expected in json.loads(policy.MANIFEST.read_bytes())['files'].items():
        assert sha256(Path(file).read_bytes()).hexdigest() == expected
a, x = (rows(m.OUT/'run.jsonl') for m in (aa1, x149))
selection, residual, totals = [], [], {}
sources = {r['id']: r for l in Path('experiments/results/y3-identity-join/sources.jsonl').read_text().splitlines()
           if (r := json.loads(l))['panel'] == 'w6'}
assert a.keys() == x.keys() == sources.keys()
assert len({r['bytes_sha256'] for r in a.values()}) == 3500
for sid, first in a.items():
    second = x[sid]
    digest = sources[sid]['byte_sha256']
    assert first['bytes_sha256'] == second['bytes_sha256'] == digest
    truth = first['truth']
    assert truth is second['truth'] is sources[sid]['truth'] and type(truth) is bool
    vals = [verdict(first['v7']), verdict(first['v7j']), verdict(second['v7j']), verdict(second['v7k'])]
    assert all(s in (None, truth) for s in vals)
    for name, val in zip(('aa1_v7','aa1_v7j','x149_v7j','x149_v7k'), vals):
        key = f"{name}_{'SAT' if truth else 'UNSAT'}"
        totals[key] = totals.get(key, 0) + int(val is not None)
    ident = dict(id=sid, name=first['name'], sha256=digest, truth=truth)
    if len(set(vals)) > 1:
        selection.append(dict(**ident, archived=vals))
    if vals[-1] is None:
        residual.append(ident)

# Rebuild the paired differences directly, preserving each generator's RNG stream.
from experiments import claude_v42_certified as v42
from experiments import claude_v54_shaped_hall as v54
from experiments import claude_v62_encoded_capacity as v62
from experiments import claude_w6_cold_union as w6
inputs = w/'selected'
inputs.mkdir(exist_ok=True)
by_name = {r['name']: r for r in selection}
named = [(name, raw) for _, _, name, raw, _ in v42.new_families() if name in by_name]
named += [(f'{f}_{n}_{rate}_{seed}', raw) for f,n,rate,seed,raw,_ in v54.instances()
          if f'{f}_{n}_{rate}_{seed}' in by_name]
named.append(('wphp_sinz_5_64', v62.wphp(5,64,False,'sinz')))
assert set(name for name,_ in named) == by_name.keys()
for name, raw in named:
    data = w6.dimacs(raw).encode()
    assert sha256(data).hexdigest() == by_name[name]['sha256'], name
    (inputs/(by_name[name]['id']+'.cnf')).write_bytes(data)

policies = {'v7': aa1.ARMS['v7'], **x149.ARMS}
out = w/'certs'
out.mkdir(exist_ok=True)


def pair(item):
    index, source = item
    sid = source['id']
    src = inputs/(sid+'.cnf')
    record = dict(source)
    for name in list(policies)[::1 if index % 2 == 0 else -1]:
        prefix = sid+'__'+name
        result = aa1.call(policies[name], src, out, prefix)
        value = verdict(result)
        assert value is None or value is source['truth']
        if value is not None:
            assert (out/(prefix+'.cnf')).read_bytes() == src.read_bytes()
            cert = out/(prefix+('.model.json' if value else '.cert.json'))
            body = json.loads(cert.read_bytes())
            assert body['cnf_sha256'] == source['sha256']
            if value:
                check = verify_model.verify
                trues = set(body['true'])
                assert all(any((abs(lit) in trues)==(lit>0) for lit in clause) for clause in verify_model.read_dimacs(src.read_bytes()))
            else:
                check = (verify_certificate_v4 if body['format']=='oracle-cert-4' else verify_certificate).verify
            ok, reason = check(cert)
            assert ok, reason
            result['checked_artifact_sha256'] = sha256(cert.read_bytes()).hexdigest()
        record[name] = result
    return record

with ThreadPoolExecutor(3) as pool:
    replay = list(pool.map(pair, enumerate(selection)))
data = dict(archived_counts=totals, selected_replay=replay, v7k_archived_residual=residual,
            archived_identity_joins=len(sources), regenerated_changed_sources=len(named), archived_order=['aa1_v7','aa1_v7j','x149_v7j','x149_v7k'])
(w/'w6-audit.json').write_text(json.dumps(data, indent=2,sort_keys=True)+'\n')
