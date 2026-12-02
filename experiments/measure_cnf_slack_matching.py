"""Replay the slack row-matching bound and its physical-column and link boundaries."""
from pathlib import Path
import sys

from . import measure_cnf_paired_columns as paired
from . import measure_cnf_weighted_sharing as weighted

binary, rule, stars, io = paired.binary, paired.rule, paired.stars, paired.io
PARENT = Path('experiments/results/cnf-paired-columns')
FILES = (*paired.FILES, 'experiments/cnf_rectangle_matching.py', 'experiments/cnf_partner_search.py',
         'experiments/measure_cnf_weighted_sharing.py', 'experiments/measure_cnf_sharing_rank.py',
         'experiments/measure_cnf_slack_matching.py', 'solver/test_cnf_slack_matching.py')
MOTIFS = ('two-hubs', 'shared-column', 'signed-link', 'column-triangle')


def variants(motif, h, w, seed, small=False):
    stop = 2 if small else 43
    if motif == 'two-hubs':
        groups = [(j, (j%2, r)) for j in range(stop) for r in range(2, 6)]
        groups.append((stop, (2, 3)))
        witness = [(0, (0, 4)), (1, (1, 5)), (stop, (2, 3))]
        edits = dict(critical=((stop,2),(stop,3)), neutral=((stop,2),(0,3)))
    else:
        groups = [(j, (0, r)) for j in range(stop) for r in (1, 2, 3)]
        witness = [(0, (0, 1))]
        if motif == 'shared-column':
            groups += [(stop, (4, 5)), (stop, (6, 7)), (stop+1, (6, 7))]
            witness += [(stop, (4, 5)), (stop+1, (6, 7))]
            edits = dict(critical=((stop+1,6),(stop+1,7)), neutral=((stop,4),(0,6)))
        elif motif == 'signed-link':
            groups += [(stop, (4, 5)), (stop+1, (6, 7))]
            witness += [(stop, (4, 5)), (stop+1, (6, 7))]
            edits = dict(critical=((stop,4),(stop+1,6)), neutral=((stop,4),(0,6)))
        elif motif == 'column-triangle':
            groups.append((stop, (4, 5, 6)))
            witness.append((stop, (4, 5, 6)))
            edits = dict(critical=((stop,4),(stop,5)), neutral=((stop,4),(0,5)))
        else:
            raise ValueError('Unknown slack motif')
    padding = [(stop+2+i, (10+2*i, 11+2*i)) for i in range(h-w-3)]
    for edit, raw, matrix in binary.shuffled_edits(h,w,seed,groups+padding,[],edits):
        yield edit, raw, matrix, None if edit=='critical' else witness+padding


def panel(spec, small=False):
    for i, motif in enumerate(MOTIFS):
        for w in ([5] if small else spec['widths']):
            h = w+3 if small else 70
            for sample in range(1 if small else spec['seeds']):
                seed = spec['seed'] + 1000*i + 10*w + sample
                for edit, raw, matrix, witness in variants(motif,h,w,seed,small):
                    yield f'{motif}/{h}x{w}/{sample}/{edit}', raw, matrix, witness


def sources(spec):
    archive = io.bound(spec['build'])['cases']
    outcomes = io.bound(spec['replay'])['cases']
    seen = set()
    for key, raw, matrix, _, _ in paired.sources(io.bound(spec['recipe'])):
        before = archive[key]
        if stars.old.rectangles.digest(raw) != before['source']:
            raise ValueError(f'Archived source differs on {key}')
        seen.add(key)
        yield key, raw, matrix, None, outcomes[key]['expected'], before
    if seen != archive.keys():
        raise ValueError('Missing archived case')
    for key, raw, matrix, witness in panel(spec):
        yield 'matching/'+key, raw, matrix, witness, 'unsat' if witness is None else 'sat', None


def saved_matrices(spec):
    return paired.saved_matrices(io.bound(spec['recipe'])) | io.bound(spec['proofs'])


def training_recipe(spec):
    old = io.bound(spec['recipe'])
    binary_recipe = io.bound(io.bound(old['recipe'])['recipe'])
    _, weighted_recipe = binary.ancestors(binary_recipe)
    return weighted_recipe


def build(dest, spec):
    weighted_recipe = training_recipe(spec)
    catalog, _ = stars.catalog(io.bound(weighted_recipe['recipe']))
    limits = rule.packed.Limits(**spec['limits'])
    saved = saved_matrices(spec)
    cases, proofs = {}, {}
    for key, raw, _, _, expected, before in sources(spec):
        if before is None:
            before, _ = rule.probe(catalog, raw, limits, paired=True)
        run, cert = rule.probe(catalog, raw, limits, slack=True)
        if (run['verdict'] not in (expected, 'open') or
                before['verdict'] not in ('open', run['verdict'])):
            raise ValueError(f'Changed prior decision or failed reference on {key}')
        run.update(baseline=before['verdict'], baseline_work=before['work'], source=stars.old.rectangles.digest(raw))
        if cert is not None:
            binary.retain(raw, cert, run, saved, proofs)
        cases[key] = run
    controls = binary.triangle_controls(catalog, limits, weighted_recipe, io.bound(spec['build'])['controls'], slack=True)
    io.write(dest/'build.json', dict(bank_words=catalog.words, cases=cases, controls=controls))
    io.write(dest/'proofs.json', proofs)


def replay(dest, spec):
    ledger = io.load(dest/'build.json')
    new = io.load(dest/'proofs.json')
    saved = saved_matrices(spec) | new
    cases, small, used = {}, {}, set()
    for key, raw, matrix, witness, expected, _ in sources(spec):
        row = ledger['cases'][key]
        if row['source'] != stars.old.rectangles.digest(raw):
            raise ValueError(f'Source digest differs on {key}')
        audit = dict(expected=expected)
        if key.startswith(('matching/', 'wide-slack/')):
            maximum = weighted.source_bound(raw, matrix)
            if ('sat' if maximum >= len(matrix)-len(matrix[0]) else 'unsat') != expected:
                raise ValueError(f'Independent column packing differs on {key}')
            audit['reference_maximum'] = maximum
            if witness is not None:
                binary.previous.generator_model(raw,matrix,witness)
        if row['verdict'] != 'open':
            audit.update(binary.cold_check(raw,matrix,row,expected,saved,ledger['bank_words'],spec,rule.SLACK_FORMAT))
            used.add(row['payload'])
        cases[key] = audit
    if cases.keys() != ledger['cases'].keys() or not new.keys() <= used:
        raise ValueError('Incomplete slack-matching replay')
    for key, raw, matrix, witness in panel(spec, small=True):
        count = weighted.model_count(raw, matrix)
        if bool(count) != (witness is not None):
            raise ValueError(f'Exhaustive placements differ on {key}')
        meter, stats = rule.packed.Meter(), {}
        lower, links = rule.options.slots.relations(raw, matrix, meter)
        result, placement = rule.slack_placement(lower, links, range(len(lower)), meter, stats)
        if result not in ('open', 'sat' if count else 'unsat'):
            raise ValueError(f'Small slack verdict differs on {key}')
        if placement is not None:
            stars.old.parent.verify_model(raw, matrix, placement)
        small[key] = dict(placements=count, verdict=result, **stats)
    io.write(dest/'replay.json', dict(cases=cases, small=small))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        paired.parent.run(dest,parent=PARENT,files=FILES,seed=625314,module=__spec__.name)
    else:
        spec = io.load(dest/'protocol.json')
        if any(io.sha(k)!=v for k,v in spec['sources'].items()):
            raise ValueError('Experiment source changed')
        io.bound(spec['parent'])
        {'build':build,'replay':replay}[sys.argv[2]](dest,spec)
