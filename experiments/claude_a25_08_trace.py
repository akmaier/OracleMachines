"""A25-08: three worked traces for the offline guide, using only tracked records and existing tools.
Tools: the Dec 23 noon replay's payload() and verify() (experiments/results/cnf-opus-dec23-noon-review/replay.py, loaded
unchanged with runpy), which call the unchanged verifier/verify_model.py and verifier/verify_certificate_v11.py; A25-02's
link resolver.
Inputs (read only, pinned): A25-01's companion CSV; T24-02's table; I22-05's index; A25-06's sets; A25-07's omissions.
  SAT      02583: table row -> supporting link (K20-20 line 10, the worker's final event with the source digest) ->
           a matched position with files (D17-02 line 10) -> I22-05's locations -> bytes from the tracked deposit ->
           sha256 of every role -> verify_model.py; then its file dependency (A25-06 / A25-07);
  UNSAT    a2e7b373... (K20-21): table row -> supporting link ($.rows[1].name against R19-08's manifest) -> the witness
           digest written at execution ($.rows[1].witness_sha256) -> the certificate, its external proof and the input
           from E21-01's k20-21.tar.gz -> verify_certificate_v11.py;
  unmatched 02583's T19-23 call ($.T19-23[0]): a qualifying position with no indexed witness of its own run; the trace
           stops at T24-02 (empty roles) and only the intended path names the input;
  control  the SAT model checked against another original's input is rejected by verify() (cnf digest mismatch).
The verifiers run serially, once per example, in temporary directories. No producer or solver is run.
Output: experiments/results/a25-08-guide/trace.json
Run from the repository root: python3 -m experiments.claude_a25_08_trace
Written by Opus (Claude Opus 5.5) for todo.md task A25-08.
"""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy

from experiments.claude_a25_02_record_links import get

R = Path('experiments/results')
OUT = R / 'a25-08-guide'
REPLAY = R / 'cnf-opus-dec23-noon-review/replay.py'
PINS = {'a25-01-auditable-table/archive_table_links.csv': 'ffab545cd776c8b4092647b18e73c60c876c79c0b040909d0dd7ecf592eb0396',
        't24-02-positions-table/positions.json': '110867f3cc8350914b0c4c37b3d0f21c4e31a81c7266bf17bab32c37beaf3c41',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba',
        'a25-06-single-file/single_file.json': '9428483138f2705b6419c12a5fb9099da0e1740264ea7fedb352b916308579f2',
        'a25-07-missing-file/missing.json': '400f7f830b4545a9a0da5540475e841aa0a82063e22c0adb34685cc827b62ad5'}


def raw(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def at(link):
    """resolve 'file line N $path' or 'file $path' from the tracked file"""
    f, rest = link.split(' ', 1)
    b = (R / f).read_bytes()
    if rest.startswith('line '):
        _, n, path = rest.split(' ', 2)
        return get(json.loads(b.splitlines()[int(n) - 1]), path)
    return get(json.loads(b), rest)


def main():
    rp = runpy.run_path(str(REPLAY))
    table = {r['id']: r for r in csv.DictReader(io.StringIO(raw('a25-01-auditable-table/archive_table_links.csv').decode()))}
    pos = {r['position']: r for r in json.loads(raw('t24-02-positions-table/positions.json'))['table']}
    index = json.loads(raw('i22-05-aggregate-index/index.json'))['rows']
    sets = json.loads(raw('a25-06-single-file/single_file.json'))['rows']
    miss = json.loads(raw('a25-07-missing-file/missing.json'))['summary']['originals_lost_by_some_single_omission']['originals']

    def ref_of(position):
        i, j = map(int, re.fullmatch(r'\$\.rows\[(\d+)\]\.refs\[(\d+)\]', pos[position]['index_ref']).groups())
        return index[i]['refs'][j]

    def check(row, position):
        ref = ref_of(position)
        bodies = {k: rp['payload'](locs[-1].replace(' (gzip)', '')) for k, locs in ref['deposits'].items()}
        res = rp['verify'](row['source'], row['verdict'], bodies, ref['roles'])
        return ref, bodies, dict(verifier=res['verifier'], accepted=True,
                                 files={k: locs[-1].replace(' (gzip)', '').removeprefix('experiments/results/')
                                        for k, locs in ref['deposits'].items()},
                                 sha256={k: v[:16] for k, v in res['hashes'].items()})

    def deps(h):
        mine = [s for s in sets if s['source'] == h]
        return dict(sets=[dict(kind=s['kind'], complete_in=s['complete_in']) for s in mine],
                    lost_by_omitting=miss.get(h[:16], []))

    # SAT: 02583
    sat = table['02583']
    assert sat['qualifying_class'] == 'digest in own row' and sat['first_link_supports_class'] == 'False'
    link = sat['first_supporting_record']
    assert at(link) == sat['source']
    matched = 'd17-02-budget/runs.jsonl line 10 $'
    ref, bodies, verdict = check(sat, matched)
    sat_trace = dict(
        id='02583', source=sat['source'], verdict='SAT', table='a25-01-auditable-table/archive_table_links.csv',
        qualifying_class=sat['qualifying_class'], first_qualifying_record=sat['first_qualifying_record'],
        supporting_link=link, supporting_value=at(link),
        matched_position=matched, matched_call=f"{ref['run']} {ref['call']}", roles=ref['roles'],
        replay=verdict, dependency=deps(sat['source']))

    # control: the SAT model against another original's input
    other = table['02807']
    oref = ref_of('d17-01-ag1-repeats/runs.jsonl line 10 $')
    swapped = dict(bodies, cnf=rp['payload'](oref['deposits']['cnf'][-1].replace(' (gzip)', '')))
    try:
        rp['verify'](sat['source'], 'SAT', swapped, ref['roles'])
        rejected = False
    except AssertionError:
        rejected = True
    assert rejected and other['source'] != sat['source']

    # UNSAT: a2e7b373... (K20-21)
    uid = next(i for i in table if i.startswith('a2e7b37318ba'))
    un = table[uid]
    assert un['verdict'] == 'UNSAT' and un['qualifying_class'] == 'pre-call table and check'
    p = 'k20-21-r1908-fresh/run.json $.rows[1]'
    assert at(p + '.name') == un['source'][:16]
    wd = at(p + '.witness_sha256')
    ref, bodies, verdict = check(un, p)
    assert sha256(bodies['cert.json']).hexdigest() == wd           # the digest written at execution
    proof = json.loads(bodies['cert.json']).get('proof')
    unsat_trace = dict(
        id=uid, source=un['source'], verdict='UNSAT', qualifying_class=un['qualifying_class'],
        supporting_link=p + '.name', supporting_value=at(p + '.name'),
        witness_digest_at_execution=dict(link=p + '.witness_sha256', value=wd[:16], equals_cert=True),
        proof_member=proof, proof_digest_at_execution=False,
        strongest_class=un['strongest_class'], matched_call=f"{ref['run']} {ref['call']}", roles=ref['roles'],
        replay=verdict, dependency=deps(un['source']))

    # unsupported match: 02583's T19-23 call
    u = 't19-15-23/run.json $.T19-23[0]'
    row = pos[u]
    assert not row['roles'] and row['index_ref'] is None and row['source'] == sat['source']
    rec = at(u)
    unsupported = dict(position=u, call=row['producer_tag'], record={k: rec[k] for k in ('id', 'run', 'arm', 'result', 'replay')},
                       t24_02_roles=row['roles'], index_ref=row['index_ref'],
                       input='intended path only (w6/src/02583.cnf, not hashed at launch; A25-02)',
                       witness='no indexed file from this run; the replay recorded in the row cannot be traced to bytes',
                       same_original_traceable_via=matched)

    out = dict(tools=dict(payload_and_verify=str(REPLAY), verifiers=['verifier/verify_model.py', 'verifier/verify_certificate_v11.py'],
                          resolver='experiments/claude_a25_02_record_links.py get()'),
               sat=sat_trace, unsat=unsat_trace, unsupported=unsupported,
               control=dict(model_of='02583', input_of='02807', rejected=rejected,
                            by='verify(): sha256 of the cnf body differs from the expected roles'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'trace.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
