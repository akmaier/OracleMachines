"""M23-09: the 26 reported successes on five X251 misses (02186, 02535, 03116, 03201, 03231), traced record by record.
Input: L22-05's trace.json (the 26 success records with file, locator and first commit; the 22 misses with their
strongest class), read only. Each record is re-read from its file at the locator.
Per record:
  digest     whether the row carries the input's full sha256 (and under which key), or reaches it only by id / name;
  readings   per reported arm: result, route, CPU (and checker / replay fields if present) -- the arm's fingerprint;
  identity   records of one input are ordered by first commit; an arm whose CPU reading equals an earlier record's arm
             (result compatible, route equal or not recorded; the arm may be renamed) is a copy of that record; an arm whose fingerprint is new is an independent execution
             (its own CPU reading); a record is 'copy' if all its success arms are copies, 'independent' if all are new,
             'mixed' otherwise;
  artifacts  every field naming a witness (a 64-hex artifact digest, an artifact path): named digests are searched in
             the tracked text at the base (git grep), named paths are looked up in the tracked tree; 'stored' needs the
             bytes in the tree, 'named only' a name without bytes.
Per input: earliest report by exact digest, records, independent executions, copies, stored witnesses. The other 17
misses (5 offline-label only, 12 timeout) are carried unchanged from L22-05.
Output: experiments/results/m23-09-success-trace/trace.json.
Run from the repository root: python3 -m experiments.claude_m23_09_success_trace
Written by Opus (Claude Opus 5.5) for todo.md task M23-09.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'm23-09-success-trace'
BASE = '201eab4cb'
HEX = re.compile(r'\b[0-9a-f]{64}\b')


def git(*a, check=True):
    p = subprocess.run(['git', *a], capture_output=True, text=True)
    if check and p.returncode not in (0, 1):
        raise RuntimeError(p.stderr)
    return p.stdout


def read(path, at):
    m = re.fullmatch(r'line (\d+) (\$.*)', at)
    if m:
        node, expr = json.loads(Path(path).read_text().splitlines()[int(m.group(1)) - 1]), m.group(2)
    else:
        node, expr = json.loads(Path(path).read_bytes()), at
    for k, i in re.findall(r'\.([A-Za-z_0-9-]+)|\[(\d+)\]', expr[1:]):
        node = node[k] if k else node[int(i)]
    return node


def arm_readings(row, arm):
    if arm == '(record)':
        a = row
    elif isinstance(row.get(arm), dict):
        a = row[arm]
    elif isinstance(row.get('status'), dict) and arm in row['status']:
        a = dict(result=row['status'][arm], cpu=(row.get('budget') or {}).get(f'{arm}_cpu'), replay=(row.get('replay') or {}).get(arm.split('_')[0]))
    else:
        a = {}
    return dict(result=a.get('result'), route=a.get('route'), cpu=a.get('cpu'), checker=a.get('checker_cpu', a.get('check_cpu')),
                replay=a.get('replay'), lines=a.get('lines'))


def named_artifacts(row):
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f'{path}.{k}')
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{path}[{i}]')
        elif isinstance(o, str):
            key = path.rsplit('.', 1)[-1]
            if 'artifact' in key or key in ('witness', 'proof') or o.endswith(('.cert.json', '.model.json', '.rup', '.rup.gz')):
                out.append(dict(field=path[1:], value=o, kind='digest' if HEX.fullmatch(o) else 'path'))
    walk(row, '')
    return out


def main():
    l05 = json.loads((R / 'l22-05-miss-trace/trace.json').read_bytes())
    tracked = set(git('ls-tree', '-r', '--name-only', BASE).split())
    recs = []
    for x in l05['inputs']:
        for s in x['reported_success']:
            row = read(s['file'], s['at'])
            flat = json.dumps(row)
            keys = sorted(k for k, v in row.items() if v == x['sha256']) if isinstance(row, dict) else []
            arms = {a: arm_readings(row, a) for a in sorted(s['arms'])}
            recs.append(dict(w6_id=x['w6_id'], name=x['name'], sha256=x['sha256'], file=s['file'], at=s['at'], first_commit=s['first_commit'],
                             exact_digest=x['sha256'] in flat, digest_keys=keys, reported=s['arms'], arms=arms, artifacts=named_artifacts(row)))
    digests = sorted({a['value'] for r in recs for a in r['artifacts'] if a['kind'] == 'digest'})
    hits = defaultdict(list)
    if digests:
        for line in git('grep', '-l', '-E', '|'.join(digests), BASE).splitlines():
            path = line.split(':', 1)[1]
            txt = git('show', f'{BASE}:{path}')
            for dg in digests:
                if dg in txt:
                    hits[dg].append(path)
    for r in recs:
        for a in r['artifacts']:
            if a['kind'] == 'digest':
                a['mentioned_in_tracked_text'] = sorted(hits.get(a['value'], []))
                a['stored'] = 'named only (bytes not located; L22-05 located no witness file for the 22 misses)'
            else:
                cands = [t for t in tracked if t.endswith('/' + a['value']) or t == a['value'] or t.endswith(a['value'])]
                a['tracked_paths'] = sorted(cands)
                a['stored'] = 'stored' if cands else 'named only (path not in the tracked tree)'
    by_input = defaultdict(list)
    for r in recs:
        by_input[r['w6_id']].append(r)
    for w, rs in by_input.items():
        rs.sort(key=lambda r: (r['first_commit'][1], r['file'], r['at']))
        seen = []
        for r in rs:
            kinds = []
            for a, v in r['arms'].items():
                v['over_10_s'] = isinstance(v['cpu'], (int, float)) and v['cpu'] > 10
                prior = [(pa, pv, loc) for pa, pv, loc in seen if v['cpu'] is not None and pv['cpu'] == v['cpu']
                         and str(v['result']).startswith(str(pv['result'])) and (v['route'] in (None, pv['route']))]
                if prior:
                    v['identity'], v['copy_of'] = 'copy', f"{prior[0][2]} arm {prior[0][0]}" + ('' if prior[0][0] == a else f' (here named {a})')
                else:
                    v['identity'] = 'independent execution' if v['cpu'] is not None else 'no CPU reading (cannot be told apart)'
                if v['cpu'] is not None:
                    seen.append((a, v, f"{r['file']} {r['at']}"))
                kinds.append(v['identity'])
            r['identity'] = 'copy' if set(kinds) == {'copy'} else 'independent' if set(kinds) == {'independent execution'} else 'mixed: ' + ', '.join(sorted(set(kinds)))
    per = {}
    for w, rs in sorted(by_input.items()):
        exact = [r for r in rs if r['exact_digest']]
        per[w] = dict(name=rs[0]['name'], records=len(rs), exact_digest=len(exact),
                      earliest_exact=dict(file=exact[0]['file'], at=exact[0]['at'], commit=exact[0]['first_commit']) if exact else None,
                      record_identity=dict(Counter(r['identity'] for r in rs)),
                      success_arms=sum(len(r['arms']) for r in rs),
                      independent_arm_executions=sum(v['identity'] == 'independent execution' for r in rs for v in r['arms'].values()),
                      copied_arms=sum(v['identity'] == 'copy' for r in rs for v in r['arms'].values()),
                      artifacts_named=sum(len(r['artifacts']) for r in rs),
                      artifacts_stored=sum(a['stored'] == 'stored' for r in rs for a in r['artifacts']))
    others = [dict(w6_id=x['w6_id'], name=x['name'], label=x['label'], strongest=sorted(x['classes'])) for x in l05['inputs'] if not x['reported_success']]
    summ = dict(records=len(recs), inputs=len(per), exact_digest=sum(r['exact_digest'] for r in recs),
                record_identity=dict(Counter(r['identity'] for r in recs)),
                arm_identity=dict(Counter(v['identity'] for r in recs for v in r['arms'].values())),
                copies=[dict(file=r['file'], at=r['at'], arm=a, copy_of=v['copy_of']) for r in recs for a, v in r['arms'].items() if v.get('copy_of')],
                certified_over_10_s=[dict(file=r['file'], at=r['at'], arm=a, cpu=v['cpu']) for r in recs for a, v in r['arms'].items() if v.get('over_10_s')],
                artifacts=dict(Counter(f"{a['kind']}: {a['stored']}" for r in recs for a in r['artifacts'])),
                per_input=per, remaining_misses=dict(total=len(others), by_strongest=l05['summary']['inputs_by_strongest_class']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trace.json').write_text(json.dumps(dict(summary=summ, records=recs, other_misses=others), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
