"""Cross-check the frozen receipts and their populations, without rerunning workers."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / 'experiments/results'
digests = {}


def read(key):
    data = (RESULTS / key).read_bytes()
    digests[key] = sha256(data).hexdigest()
    if key.endswith('.jsonl'):
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def index(rows, *keys):
    keys = keys or ('id',)
    result = {}
    for row in rows:
        k = tuple(row[name] for name in keys)
        k = k[0] if len(k) == 1 else k
        assert k not in result, k
        result[k] = row
    return result


def budgets():
    ledger = index(read('ag1-complement-ledger/ledger.jsonl'))
    table = index(read('d20-06-reconcile/table.json')['rows'])
    assert len(ledger) == 43 and ledger.keys() == table.keys()
    inv = index(read('d20-01-inventory/inventory.json')['rows'], 'run', 'id', 'arm')
    assert len(inv) == 76
    imputed = read('d20-07-upper-audit/imputations.json')
    out = {}
    for name, folder in [('D17-02', 'd17-02-budget'), ('S19-02', 's19-02-quiet')]:
        rows = index(read(folder + '/runs.jsonl'), 'id', 'arm')
        missing = index(imputed[name]['imputations'], 'id', 'arm')
        assert len(rows) == 38
        assert missing.keys() == {k for k, r in rows.items() if r['result'] == 'timeout'}
        checks = {}
        for (i, a), r in rows.items():
            if 'checker_cpu' in r:
                checks.setdefault(i, r['checker_cpu'])
        stats, fitted, pre = Counter(), set(), []
        for i, original in ledger.items():
            assert table[i]['truth'] is original['truth']
            for a, record in original['portfolio'].items():
                cell = table[i][name][a]
                accepted = record['result'] == 'certified' and record.get('replay') in ('model:ok', 'cert:ok')
                assert table[i]['historical'][a] == accepted
                if original['role'] != 'complement' or not accepted:
                    assert cell['cls'] == 'untested' and (i, a) not in rows
                    continue
                row, bundle = rows[i, a], inv[name, i, a]
                assert row['result'] == bundle['recorded_result'] and row['worker_cpu'] == bundle['worker_cpu']
                assert bundle['ledger_sha256'] == original['sha256']
                files = bundle['files']
                if 'cnf' in files:
                    assert files['cnf']['sha256'] == original['sha256']
                if row['result'] == 'timeout':
                    assert cell['cls'] == 'missing final event'
                    item = missing[i, a]
                    assert item['checker_cpu_used'] == checks.get(i, 0)
                    assert item['total'] == round(row['ag1_cpu'] + checks.get(i, 0), 3)
                    assert item['counted'] == (item['total'] <= 10)
                    stats['imputed'] += int(item['counted'])
                    stats['imputed_zero'] += int(item['counted'] and i not in checks)
                    stats['missing_final'] += 1
                    stats['leftover_with_input'] += int('cnf' in files and 'cert.json' in files)
                    continue
                assert bundle['status'] == 'retained' and not bundle['problems']
                assert row['replay'] == ('model:ok' if original['truth'] else 'cert:ok')
                total = round(row['worker_cpu'] + row['checker_cpu'], 3)
                assert total == cell['total'] == row['total_cpu']
                assert cell['cls'] == ('fit' if total <= 10 else 'over budget')
                if total <= 10:
                    fitted.add(i)
                stats[cell['cls']] += 1
                parts = [row[k] for k in ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')]
                assert all(v is None for v in parts) or all(v is not None for v in parts)
                if parts[0] is not None:
                    stats['staged_' + row['route']] += 1
                    stats['pre_largest'] += int(row['worker_cpu'] - sum(parts) > max(parts))
                    pre.append(round(row['worker_cpu'] - sum(parts), 3))
        out[name] = dict(stats, fitting_ids=sorted(fitted), staged=len(pre),
                         pre_route_range=[min(pre), max(pre)] if pre else None)
    return out


def coverage():
    x = index(read('x238-v7k18a/w6/run.jsonl'))
    h = index(read('x251-php-table/w6/run.jsonl'))
    y = index(read('l20-24-v7k54-w6/run.jsonl'))
    assert len(y) == len(h) == len(x) == 3500 and x.keys() == h.keys() == y.keys()
    assert len({r['bytes_sha256'] for r in x.values()}) == len(x)

    def split(ids):
        n = sum(h[i]['truth'] for i in ids)
        return dict(SAT=n, UNSAT=len(ids)-n)

    def full_hit(r, i):
        if r['result'] == 'timeout':
            assert r.get('answer') is None
            return False
        assert r['result'] == 'certified' and r['answer'] is h[i]['truth']
        return True

    def receipt(r, i):
        if not full_hit(r, i):
            return False
        assert r['replay'] == ('model:ok' if h[i]['truth'] else 'cert:ok')
        assert r['total'] == round(r['cpu'] + r['checker_cpu'], 3)
        return True

    for i, r in x.items():
        assert r['bytes_sha256'] == h[i]['bytes_sha256']
        assert r['truth'] is h[i]['truth'] is y[i]['truth']
    old = {i for i in h if not full_hit(h[i]['v7k17'], i)}
    ref = {i for i in x if full_hit(x[i]['v7k18a'], i)}
    new = {i for i in y if receipt(y[i], i)}
    follow = index(read('l20-25-v7k55-w6/run.jsonl'))
    assert follow.keys() == h.keys() and all(r['truth'] is h[i]['truth'] for i, r in follow.items())
    later = {i for i in follow if receipt(follow[i], i)}
    pairs = index(read('l20-26-v7k55-paired/run.json')['rows'], 'id', 'run')
    assert len(pairs) == 81 and len({i for i, _ in pairs}) == 27
    paired = {}
    hits = {}
    assert {i for i, _ in pairs} == ((ref-new) | (new-later))
    for arm in ['v7k55', 'v7k23']:
        counts = Counter()
        for (i, rnd), pair in pairs.items():
            assert rnd in range(3)
            if full_hit(pair[arm], i):
                assert pair[arm]['replay'] == ('model:ok' if h[i]['truth'] else 'cert:ok')
                counts[i] += 1
        hits[arm] = counts
        paired[arm] = dict(successes=sum(counts.values()), originals=split(counts))
    paired['neither'] = split({i for i, _ in pairs} - hits['v7k55'].keys() - hits['v7k23'].keys())
    paired['repeat_only_v7k23'] = sorted(i for i, n in hits['v7k23'].items()
                                         if n >= 2 and not hits['v7k55'][i])
    ag1 = read('cnf-opus-dec20-review/audit.json')
    assert old == ag1['source_sha256'].keys()
    assert all(ag1['source_sha256'][i] == x[i]['bytes_sha256'] for i in old)
    prior = old - set(ag1['mask_ids']['---'])
    assert new < ref and not old & new
    sample = read('cnf-opus-dec20-c7-audit/audit.json')['original_sample_sha256_via_manifest']
    fresh = read('k20-22-replay-cpu/run.json')
    c7 = index(fresh['y2018']['rows'])
    assert c7.keys() == sample.keys() and len(c7) == 200 and not old & sample.keys()
    for i, r in c7.items():
        assert sample[i] == h[i]['bytes_sha256'] and receipt(r, i)
    assert len(fresh['r1901']['rows']) == 9 and all(r['result'] == 'timeout' for r in fresh['r1901']['rows'])
    inventory = read('d20-15-c7-calls/inventory.json')
    initial = index(read('y20-18-c7-union/run.json')['rows'])
    targets = read('w20-correction-c7/run.json')
    for key, records in [('y20_18', initial), ('w20_targeted', targets['rows'] | targets['rows_z3_only'])]:
        items = index(inventory[key])
        assert items.keys() == records.keys()
        for i, item in items.items():
            r = records[i]
            assert item['manifest_sha256'] == sample[i]
            assert item['recorded']['checker_output'] == r.get('replay')
            assert item['recorded']['cpu'] == r['cpu'] and item['recorded']['result'] == r['result']
            if key == 'w20_targeted':
                assert 'witness' in item['missing']
            elif i != '02780':
                assert item['files']['cnf']['sha256'] == sample[i]
                assert item['witness_cnf_matches'] and 'checker time (not recorded)' in item['missing']
    assert later < ref and not old & later
    return dict(followup=split(later), only_followup_vs_latest=split(later-new),
                only_latest_vs_followup=split(new-later), followup_on_old=split(later & old),
                followup_vs_reference=split(later-ref), reference_vs_followup=split(ref-later),
                union_all=split(ref | new | later), paired=paired,
                reference=split(ref), latest=split(new), common=split(ref & new),
                only_latest=split(new-ref), only_reference=split(ref-new),
                union=split(new | ref), neither=split(x.keys()-(new | ref)), latest_misses=split(y.keys()-new),
                old_misses=split(old), latest_on_old=split(old & new), reference_on_old=split(old & ref),
                reference_and_ag1=split(prior & ref), ag1_only_on_old=split(prior-ref),
                reference_only_on_old=sorted((old & ref)-prior), union_on_old=split(prior | (old & ref)),
                still_missing=split(old-prior-ref), fresh_c7=split(c7),
                unvalidated_nominal_fits=dict(followup=sum(follow[i]['total'] <= 10 for i in later),
                                               full=sum(y[i]['total'] <= 10 for i in new),
                                               sample=sum(r['total'] <= 10 for r in c7.values())))


def links():
    linked = read('d20-10-t1924-links/run.json')
    s = index(linked['s19_07'], 'id', 'arm')
    r = index(linked['r19_08'], 'name')
    assert len(s) == 20 and len(r) == 4
    stats = Counter()
    for trial, folder, panel in [('original', 's19-07-wphp-sat', 'r19-08-skyscrapers9'),
                                 ('rerun', 't19-24-quiet/s19-07', 't19-24-quiet/r19-08')]:
        rows = index(read(folder + '/run.json'), 'id', 'arm')
        assert rows.keys() == s.keys()
        for k, row in rows.items():
            for field in ['result', 'route', 'cpu', 'load', 'replay']:
                assert s[k][trial][field] == row.get(field)
            stats['S19-07_' + trial] += int(row['result'] == 'certified')
        manifest = index(read(panel + '/manifest.json'), 'n', 'k', 'kind')
        assert len(manifest) == 4
        seen = set()
        for n, k, kind, truth, size, outcome, route, cpu, replay in read(panel + '/eval.json')['rows']:
            source = manifest[n, k, kind]
            record = r[source['name']]
            assert record['source_sha256'] == source['sha256'] and source['truth'] == truth
            assert size == source['n_clauses'] and source['name'] not in seen
            seen.add(source['name'])
            assert [record[trial][f] for f in ['result', 'route', 'cpu', 'replay']] == [outcome, route, cpu, replay]
            stats['R19-08_' + trial] += int(outcome == 'certified')
        assert seen == r.keys()
    return stats


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    print(json.dumps(dict(budgets=budgets(), coverage=coverage(), links=links(), digests=digests), indent=2, sort_keys=True))
