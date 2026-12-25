"""B25-04: the five K20-13 control names that A25-02 could not bind to a digest.
Inputs (read only, pinned): K20-13's tracked records (run.json, manifest.json) and its producer at the run commit
7262c7f35 (git show); AH4's tracked manifest and eval log (Dec 16, read by AK6.sources() during the run); the later
F21-11 provenance run and G22-04 retention manifest and bundle; A25-02's links; B25-03's replay inventory.
  K20-13 itself  every field of the five control rows and of the manifest is searched for the full digest and its
                 16-hex prefix; the producer source at 7262c7f35 shows what a control row keeps (name, truth, certified,
                 the gate's first event) and that the digest appears only in the gate's final event, which is not kept;
  name structure the name is kind_graph_colours_index. For kind ah4, AH4's manifest (written before the run) has one
                 entry per (graph, colours): its full sha256, truth, vertices and clauses. The row's own truth and gate
                 info (levels = graph order - 2, k0 = colours - levels) must agree with that entry; m7 has no entry;
  later records  F21-11 and G22-04 give the full source digest by the scratch file name SCRATCH/k2013/src/<tag>.cnf,
                 measured after the run (F21-11's own docstring);
  checking       the cnf and certificate held in G22-04's bundle: digest of the cnf, the certificate's cnf_sha256, the
                 cnf header against AH4's vertices x colours and clause count; and B25-03's record of the accepted replay
                 reading them. Checking a file is kept separate from identifying the K20-13 execution;
  controls       on copies of the records only: (1) the four ah4 names rotated: a name-only lookup returns four wrong
                 digests, and the row's own truth and info reject all four; (2) ah4_M3_2_0 renamed to the SAT entry
                 ah4_M3_3_1: rejected by truth and k0; (3) m7_M7_6_8 renamed ah4_M7_6_8: no entry, no match;
                 (4) two source tags swapped in a copy of G22-04's manifest: the tag lookup follows the swap while each
                 certificate still binds its own cnf, so a file check cannot detect a wrong name.
No producer, generator, solver or checker is run.
Output: experiments/results/b25-04-short-names/short_names.json
Run from the repository root: python3 -m experiments.claude_b25_04_short_names
Written by Opus (Claude Opus 5.5) for todo.md task B25-04.
"""
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile

R = Path('experiments/results')
OUT = R / 'b25-04-short-names'
RUN = '7262c7f35'
PINS = {'k20-13-base-gate/run.json': 'fbd56873d770ce4835d269e0e3f7c8881053aa999244e83c5084af2ac839fe84',
        'k20-13-base-gate/manifest.json': '502a99231616e9f2aae5fdea7d901a2b323e2dadaea87d1a3676b2060619f2ff',
        'ah4-mycielski/manifest.json': '0b4e93d2d71c645f1f293898ca6c017522a95c9687fee4a25d6b4e06024c5557',
        'ah4-mycielski/eval.jsonl': 'f66b2b006227bf32c2e6992c9a01e92ab4c76c1a65e694c314ba639c6de65a38',
        'f21-11-panel-provenance/run.json': 'a60a2fc694815b8dae593abf9ca86eefd9c7221e27fe1562177534bf40bf0fc2',
        'g22-04-k2013-retention/manifest.json': '67736023e92b49e202953afe25f5ac1dccb9a60034e1cb24917e043634506a08',
        'g22-04-k2013-retention/k2013-objects.tar.gz': 'd744f6a5185c06e8b30e2fd60210fb4fa24962b9532ee122bc683fb8ed6ef427',
        'h22-10-k2013-membership/membership.json': '6e84ef8e974e93f3a31392cc93d5eb5a6b3c790974148cb9b8f30978e21acdf5',
        'a25-02-record-links/links.json': '7226634336a8f0ce2882d6f255df9a9f2bf37767953adf504ebf5147f2d136a1',
        'b25-03-replay-inventory/inventory.json': '76eed5607d96f215fc3fbd45eb4460e54acae76fea8ebc142d3eb483fdf0e0b4'}


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def js(p):
    return json.loads(raw(p))


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def order(g):
    """vertices of the Mycielski graph M_g (M2 = K2)"""
    return 3 * 2 ** (g - 2) - 1


def parse(name):
    m = re.fullmatch(r'(ah4|m7|control_remove|control_add)_M(\d+)_(\d+)_(\d+)', name)
    return dict(kind=m.group(1), graph=f'M{m.group(2)}', g=int(m.group(2)), colours=int(m.group(3)), index=int(m.group(4)))


def structural_link(row, ah4):
    """the AH4 manifest entry a control row names, if its own truth and gate info agree with it"""
    p = parse(row['name'])
    if p['kind'] != 'ah4':
        return None, f"kind {p['kind']} has no AH4 manifest entry"
    e = [x for x in ah4 if x['graph'] == p['graph'] and x['colours'] == p['colours']]
    if not e:
        return None, f"no AH4 entry for {p['graph']} at {p['colours']} colours"
    e = e[0]
    info = row['info'] or {}
    why = []
    if row['truth'] != e['truth']:
        why.append(f"truth {row['truth']} vs AH4 {e['truth']}")
    if info.get('levels') != p['g'] - 2:
        why.append(f"levels {info.get('levels')} vs {p['g'] - 2}")
    if info.get('k0') != p['colours'] - (p['g'] - 2):
        why.append(f"k0 {info.get('k0')} vs {p['colours'] - (p['g'] - 2)}")
    if e['vertices'] != order(p['g']):
        why.append('vertices')
    return (e if not why else None), ('; '.join(why) or 'agrees')


def main():
    run = js('k20-13-base-gate/run.json')
    k13_manifest = raw('k20-13-base-gate/manifest.json').decode()
    ah4 = js('ah4-mycielski/manifest.json')
    ah4_eval = [json.loads(l) for l in raw('ah4-mycielski/eval.jsonl').decode().splitlines()]
    f21 = {r['source_tag']: r for r in js('f21-11-panel-provenance/run.json')['k20_13']}
    g22 = {}
    for c in js('g22-04-k2013-retention/manifest.json')['calls']:
        g22[c['call']] = dict(c, roles={k: v['sha256'] for k, v in c['files'].items()}, source_sha256=c['source']['sha256'])
    h22 = {r['call']: r for r in js('h22-10-k2013-membership/membership.json')['records']}
    raw('g22-04-k2013-retention/k2013-objects.tar.gz')
    with tarfile.open(R / 'g22-04-k2013-retention/k2013-objects.tar.gz') as t:
        bundle = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    unresolved = [r for r in js('a25-02-record-links/links.json')['links']['strongest'] if not r['ok']]
    assert len(unresolved) == 5
    inventory = {r['id']: r for r in js('b25-03-replay-inventory/inventory.json')['rows']}

    # the producer at the run commit: what a control row keeps
    src = git('show', f'{RUN}:experiments/claude_k20_13_base_gate.py')
    assert "ctl.append(dict(name=name, truth=meta.get('truth'), certified=ok, info=ev[0] if ev else None))" in src
    assert "final='certified', route='mycielski_base', answer=False, sha256=h" in src
    assert "attempt='mycielski_base'" in src
    for p in ('k20-13-base-gate/run.json', 'k20-13-base-gate/manifest.json'):
        assert git('log', '--format=%h', '--', str(R / p)).split() == [RUN], p     # unchanged since the run
    dates = {c: git('log', '-1', '--format=%aI', c).strip() for c in (RUN, 'a74855c0e', '15e25f1f4')}
    assert dates['a74855c0e'] < dates[RUN] < dates['15e25f1f4']

    rows = []
    for link in sorted(unresolved, key=lambda r: r['id']):
        i = int(re.search(r'controls\[(\d+)\]', link['link']).group(1))
        row = run['controls'][i]
        call = 'ak6_' + row['name']
        assert link['call'] == call
        tag = f21[call]
        full = tag['source_sha256']
        assert full[:16] == link['id']
        # 1 K20-13's own records: no digest anywhere
        own = json.dumps(row) + k13_manifest
        in_own = full in own or full[:16] in own or full[:8] in own
        assert not in_own
        # 2 structure against AH4's manifest
        entry, why = structural_link(row, ah4)
        p = parse(row['name'])
        ah4_eval_row = next((e for e in ah4_eval if entry and e['name'] == entry['name']), None)
        # 3 later records, by scratch file name
        g = g22[call]
        assert g['source_tag'] == call and g['source_sha256'] == full and g['roles']['cnf'] == full
        # 4 checking the retained files
        cnf, cert = bundle[g['roles']['cnf']], bundle[g['roles']['cert.json']]
        assert sha256(cnf).hexdigest() == full and sha256(cert).hexdigest() == g['roles']['cert.json']
        c = json.loads(cert)
        assert c['cnf_sha256'] == full
        hdr = next(l for l in cnf.decode().splitlines() if l.startswith('p cnf')).split()
        V, C = int(hdr[2]), int(hdr[3])
        assert V == order(p['g']) * p['colours']
        if entry:
            assert (entry['sha256'], entry['clauses'], entry['vertices'] * entry['colours']) == (full, C, V), (entry, full, C, V)
        inv = inventory[link['id']]
        replay = [x for x in inv['reads'] if x['file'] == 'g22-04-k2013-retention/k2013-objects.tar.gz']
        assert {x['sha256'] for x in replay} == {full, g['roles']['cert.json']}
        rows.append(dict(
            id=link['id'], source=full, call=call, a25_02_link=link['link'], k20_13_row=f'k20-13-base-gate/run.json $.controls[{i}]',
            k20_13_fields=sorted(row), k20_13_info=row['info'], digest_in_k20_13_records=in_own,
            in_k20_13_manifest=False,
            name=p, ah4_manifest=dict(entry=entry['name'] if entry else None, check=why,
                                      truth=entry['truth'] if entry else None, clauses=entry['clauses'] if entry else None,
                                      eval_record=bool(ah4_eval_row), written=dates['a74855c0e']) if entry else dict(entry=None, check=why),
            later_records=dict(f21_11=dict(source_sha256=full, basis='SCRATCH/k2013/src/<tag>.cnf, measured after the run',
                                           written=dates['15e25f1f4']),
                               g22_04=dict(source_sha256=full, source_file=g['source']['name'],
                                           k20_13_manifest=g['source_equals_k20_13_manifest']),
                               h22_10=dict(anchor=h22[call]['anchor'])),
            checkable=dict(bundle='g22-04-k2013-retention/k2013-objects.tar.gz', cnf_header=dict(variables=V, clauses=C),
                           cert_format=c['format'], cert_binds_cnf=True,
                           accepted_replay=sorted({x['part'] for x in replay})),
            identification=('full digest in the AH4 generator manifest (pre-run), reached by name structure; no digest in K20-13'
                            if entry else 'none before the run; only the post-run scratch file name (F21-11, G22-04)')))

    # controls on copies
    certified = {r['name']: r for r in run['controls'] if r['certified']}
    ah4_names = sorted(n for n in certified if n.startswith('ah4_'))
    assert len(ah4_names) == 4
    rot = copy.deepcopy([certified[n] for n in ah4_names])
    for r, n in zip(rot, ah4_names[1:] + ah4_names[:1]):
        r['name'] = n
    c1 = []
    for r, orig in zip(rot, ah4_names):
        p = parse(r['name'])
        name_only = next(x['sha256'] for x in ah4 if x['graph'] == p['graph'] and x['colours'] == p['colours'])
        entry, why = structural_link(r, ah4)
        right = f21['ak6_' + orig]['source_sha256']
        assert name_only != right and entry is None
        c1.append(dict(row_of=orig, renamed=r['name'], name_only_match=name_only, correct=right, structural=why))
    r2 = copy.deepcopy(certified['ah4_M3_2_0'])
    r2['name'] = 'ah4_M3_3_1'
    e2, why2 = structural_link(r2, ah4)
    name_only2 = next(x['sha256'] for x in ah4 if x['graph'] == 'M3' and x['colours'] == 3)
    assert e2 is None and 'truth' in why2 and 'k0' in why2
    r3 = copy.deepcopy(certified['m7_M7_6_8'])
    r3['name'] = 'ah4_M7_6_8'
    e3, why3 = structural_link(r3, ah4)
    assert e3 is None
    g_copy = copy.deepcopy(g22)
    a, b = 'ak6_ah4_M3_2_0', 'ak6_ah4_M4_3_2'
    g_copy[a]['source_tag'], g_copy[b]['source_tag'] = g_copy[b]['source_tag'], g_copy[a]['source_tag']
    by_tag = {v['source_tag']: v for v in g_copy.values()}
    c4 = []
    for tag in (a, b):
        hit = by_tag[tag]
        cert = json.loads(bundle[hit['roles']['cert.json']])
        binds = cert['cnf_sha256'] == hit['roles']['cnf']
        wrong = hit['source_sha256'] != f21[tag]['source_sha256']
        assert binds and wrong
        c4.append(dict(tag=tag, returned=hit['source_sha256'][:16], correct=f21[tag]['source_sha256'][:16],
                       cert_binds_its_cnf=binds))
    controls = dict(
        rotated_ah4_names=c1,
        renamed_to_sat_entry=dict(row_of='ah4_M3_2_0', renamed='ah4_M3_3_1', name_only_match=name_only2, structural=why2),
        m7_renamed_ah4=dict(renamed='ah4_M7_6_8', structural=why3),
        swapped_g22_04_tags=c4)

    summary = dict(
        originals=len(rows), digest_in_k20_13_records=sum(r['digest_in_k20_13_records'] for r in rows),
        k20_13_control_fields=sorted({f for r in rows for f in r['k20_13_fields']}),
        pre_run_structural_link=sorted(r['id'] for r in rows if r['ah4_manifest']['entry']),
        no_pre_run_link=sorted(r['id'] for r in rows if not r['ah4_manifest']['entry']),
        checkable_files=len(rows), replayed=len(rows),
        explicit_execution_link=0,
        dates=dict(ah4_manifest=dates['a74855c0e'], k20_13_run=dates[RUN], f21_11=dates['15e25f1f4']),
        a25_02_links='kept unresolved: no K20-13 record maps a control name to a digest')
    out = dict(summary=summary, rows=rows, controls=controls)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'short_names.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, controls=controls), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
