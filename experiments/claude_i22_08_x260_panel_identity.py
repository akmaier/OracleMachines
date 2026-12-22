"""I22-08: X260's panel items traced to original byte digests from existing manifests (no regeneration, no runs).
How the harness chose its items (code at X260's freeze, unchanged since): X260.pair -> X249.pair -> X248.pair -> X240.pair.
  panel sets   for each argument '<res>=<dir>': rows of experiments/results/<res>/run.jsonl with family 'wphp' (X248's
               replacement of X240's adder_chain filter); set = res.split('-')[0]; before the run the harness asserts
               sha256(<dir>/src/<id>.cnf) == the row's sha256, so a completed run used bytes with the manifest digest;
  x246 grid    rows of x246-wphp-stops/run.jsonl (every encoding: X249 turned X248's order/sinz filter into 'if True'),
               id '<enc>_<k>_<n>', with the same pre-run assertion against the row's sha256.
The panel rows (panels.jsonl) carry set and id but no digest. Here: for every set, every tracked run.jsonl under
experiments/results/<set>-* is a candidate manifest; the one whose wphp id list equals the panel's initial item list
is selected (uniqueness reported; when several qualify their digests are compared); then every one of the 270 panel
keys gets its digest. The three repeated differences (stable gains x195:wphp__bubble_2_80, x215:wphp__commander_3_52,
x246:bubble_2_80) are spelled out, and similarly named records -- the same (encoding, k, n) across sets, ids that differ
only by the 'wphp__' prefix -- are compared by digest. When a key cannot be resolved, the bound and the missing
evidence are stated.
Output: experiments/results/i22-08-x260-panel-identity/identity.json.
Run from the repository root: python3 -m experiments.claude_i22_08_x260_panel_identity
Written by Opus (Claude Opus 5.5) for todo.md task I22-08.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'i22-08-x260-panel-identity'
PANELS = R / 'x260-lazy-split/panels.jsonl'


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def harness_text():
    """the selection code, quoted from the modules X260 executes"""
    t = {m: Path(f'experiments/{m}.py').read_text() for m in ('claude_x240_v7k19', 'claude_x248_gate_slice', 'claude_x249_shape_first', 'claude_x260_lazy_split')}
    return dict(x240_filter="if r['family'] == 'adder_chain':" in t['claude_x240_v7k19'],
                x240_assert="assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']" in t['claude_x240_v7k19'],
                x248_to_wphp="(\"if r['family'] == 'adder_chain':\", \"if r['family'] == 'wphp':\")" in t['claude_x248_gate_slice'],
                x248_x246_assert="assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']" in t['claude_x248_gate_slice'],
                x249_all_encodings="replace(\"if r['enc'] in ('order', 'sinz'):\", \"if True:\")" in t['claude_x249_shape_first'],
                x260_uses_x249_pair="Path('experiments/claude_x249_shape_first.py').read_text()" in t['claude_x260_lazy_split'],
                unchanged_since_x260_freeze={m: not subprocess.run(['git', 'diff', '--quiet', 'ad98e86aa', 'HEAD', '--', f'experiments/{m}.py']).returncode
                                             for m in t})


def norm(set_, id_):
    """(encoding, k, n) for a wphp id: 'wphp__bubble_2_80', 'wphp__bubble_sat_2_20', x246 'bubble_2_80'"""
    s = id_[6:] if id_.startswith('wphp__') else id_
    m = re.fullmatch(r'([a-z]+)(_sat)?_(\d+)_(\d+)', s)
    return (m.group(1), bool(m.group(2)), int(m.group(3)), int(m.group(4))) if m else None


def main():
    rows = jl(PANELS)
    init = [r for r in rows if r['run'] == '']
    sets = defaultdict(list)
    for r in init:
        sets[r['set']].append(r['id'])
    tracked = subprocess.run(['git', 'ls-files', 'experiments/results/*run.jsonl'], capture_output=True, text=True).stdout.split()
    resolved, manifests = {}, {}
    for s, ids in sorted(sets.items()):
        cands = []
        for p in tracked:
            if not p.startswith(f'experiments/results/{s}-'):
                continue
            try:
                man = jl(p)
            except ValueError:
                continue
            if s == 'x246':
                got = {f"{r['enc']}_{r['k']}_{r['n']}": r for r in man if 'enc' in r and 'sha256' in r}
            else:
                got = {r['id']: r for r in man if r.get('family') == 'wphp' and 'sha256' in r}
            n_ids = len([r for r in man if (s == 'x246' and 'enc' in r) or r.get('family') == 'wphp'])
            cands.append(dict(path=p, wphp_rows=n_ids, unique_ids=len(got) == n_ids, equals_panel=sorted(got) == sorted(ids), rows=got))
        match = [c for c in cands if c['equals_panel'] and c['unique_ids']]
        digests_agree = len({json.dumps({k: v['sha256'] for k, v in c['rows'].items()}, sort_keys=True) for c in match}) == 1 if match else None
        manifests[s] = dict(candidates=[{k: v for k, v in c.items() if k != 'rows'} for c in cands], selected=[c['path'] for c in match],
                            unique=len(match) == 1, digests_agree_across_matches=digests_agree, panel_items=len(ids))
        if match:
            for i in ids:
                r = match[0]['rows'][i]
                resolved[(s, i)] = dict(sha256=r['sha256'], manifest=match[0]['path'], truth=r.get('truth'))
    keys = [(r['set'], r['id']) for r in init]
    unresolved = [k for k in keys if k not in resolved]
    for r in init:
        k = (r['set'], r['id'])
        if k in resolved:
            assert resolved[k]['truth'] in (None, r['truth']), k
    summ_p = json.loads((R / 'x260-lazy-split/panels.json').read_bytes())
    gains = summ_p['stable_gains']
    spelled = {}
    for g in gains:
        s, i = g.split(':', 1)
        rec = resolved.get((s, i))
        reps = {x['run']: {a: x[a]['result'] for a in ('v7k22e', 'v7k22g')} for x in rows if (x['set'], x['id']) == (s, i)}
        spelled[g] = dict(rec or {}, runs=reps, normalised=norm(s, i))
    # similarly named records: the same (encoding, sat, k, n) under different keys
    groups = defaultdict(list)
    for k, v in resolved.items():
        n = norm(*k)
        if n:
            groups[n].append((f'{k[0]}:{k[1]}', v['sha256']))
    similar = {f'{e}{"_sat" if sat else ""}_{kk}_{n}': dict(keys=sorted(k for k, _ in v), digests=dict(sorted(v)), distinct_digests=len({d for _, d in v}),
                                                           identical=len({d for _, d in v}) == 1)
               for (e, sat, kk, n), v in sorted(groups.items()) if len(v) > 1}
    by_digest = defaultdict(list)
    for k, v in resolved.items():
        by_digest[v['sha256']].append(f'{k[0]}:{k[1]}')
    shared = {d: sorted(v) for d, v in by_digest.items() if len(v) > 1}
    gains_similar = {g: {n: v for n, v in similar.items() if g in v['keys']} for g in gains}
    gains_shared = {g: [v for d, v in shared.items() if g in v] for g in gains}
    summ = dict(panel_keys=len(keys), distinct_keys=len(set(keys)), sets=len(sets), resolved=len(resolved), unresolved=unresolved,
                manifests_unique=sum(m['unique'] for m in manifests.values()),
                manifests_ambiguous={s: m['selected'] for s, m in manifests.items() if not m['unique']},
                distinct_digests=len({v['sha256'] for v in resolved.values()}),
                keys_sharing_a_digest=dict(groups=len(shared), keys=sum(len(v) for v in shared.values())),
                similarly_named_groups=len(similar), similarly_named_identical=sum(v['identical'] for v in similar.values()),
                stable_gains=spelled, gains_similar_names=gains_similar, gains_sharing_digest=gains_shared,
                gains_distinct_originals=len({spelled[g].get('sha256') for g in gains}) if all(spelled[g].get('sha256') for g in gains) else None,
                harness=harness_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'identity.json').write_text(json.dumps(dict(summary=summ, manifests=manifests, similar=similar, shared_digests=shared,
                                                      keys={f'{k[0]}:{k[1]}': v for k, v in sorted(resolved.items())}), indent=1, default=str) + '\n')
    print(json.dumps(summ, indent=1, default=str))


if __name__ == '__main__':
    main()
