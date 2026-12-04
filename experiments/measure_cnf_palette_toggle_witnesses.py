"""Find a full-rank balanced one-edit library for each feasible axis up to reflection."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import measure_cnf_palette_binomial_profiles as sparse
from . import measure_cnf_palette_cyclic_minor as prior_minor
from .cnf_palette_toggle_obstructions import intrinsic_loss


@lru_cache(maxsize=2)
def orbit_layout(s):
    return cyclic.OrbitLayout(s)


def verify_factors(executable,rows,s,seed):
    """Verify a shifted full-degree recurrence and a nonzero test solve at each factor."""
    factors = []
    for f in cyclic.rotation_factors(s)[1:]:
        rng = Random(seed+f)
        rhs = [rng.randrange(1 << (f.bit_length()-1)) for _ in rows]
        result = minor.probe(executable,rows,s,f,rhs)
        verified = result['solution'] is not None
        factors.append(dict(factor=hex(f),degree=f.bit_length()-1,complexity=result['complexity'],
                            verified=verified,recurrence_sha256=sparse.prior.digest(result['recurrence'])))
        if not verified:
            break
    return factors


def certify_axis(job):
    s,h,candidates,executable = job
    layout = orbit_layout(s)
    attempts = []
    for axis,seed in candidates:
        parts,_ = minor.partition_edits(s,0,seed)
        parts[0] = tuple(sorted(set(parts[0])^{axis}))
        selected,missing = minor.constant_minor(layout,parts)
        if missing:
            raise AssertionError('saved constant-residue witness failed replay')
        rows = minor.minor_rows(layout,parts,selected)
        factors = verify_factors(executable,rows,s,48901+s+axis)
        attempts.append(dict(seed=seed,edit=axis,minor_rows=len(rows),sparse_terms=sum(map(len,rows)),
                             selected_sha256=sparse.prior.digest(selected),factors=factors))
        if all(r['verified'] for r in factors):
            return dict(width=s,axis_pair=[h,s-h],certified=True,attempts=attempts)
    return dict(width=s,axis_pair=[h,s-h],certified=False,attempts=attempts)


def measure(screens,executable,workers):
    jobs = []
    for screen in screens:
        s = screen['width']
        for h in range(2,s//2+1):
            if intrinsic_loss(s,h):
                continue
            candidates = [(axis,t['seed']) for t in screen['trials'] for axis in (h,s-h)
                          if axis in t['passing']]
            jobs.append((s,h,candidates,str(executable)))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        certificates = list(pool.map(certify_axis,jobs))
    return dict(axis_certificates=certificates,reflected_witness=reflected_control(certificates,screens,executable))


def reflected_control(certificates,screens,executable):
    s = 191
    original = next(row for row in screens if row['width'] == s)['trials'][0]
    for row in certificates:
        if row['width'] != s or not row['certified']:
            continue
        witness = row['attempts'][-1]
        h = s-witness['edit']
        if h not in original['passing'] and witness['seed'] != original['seed']:
            break
    else:
        raise ValueError('no reflected repair of a previously failed axis')
    parts,_ = minor.partition_edits(s,0,witness['seed'])
    reflected = [tuple(sorted(s-d for d in support)) for support in parts]
    reflected[0] = tuple(sorted(set(reflected[0])^{h}))
    modulus,law = sparse.prior.first_field(s)
    chart = minor.MinorChart(s,reflected,law,executable)
    target = prior_minor.planted_target(s)
    fit = chart.solve(target)
    checked = prior_minor.verify_coefficients(s,chart.profiles,target,fit,law)
    return dict(width=s,seed=witness['seed'],edit=h,reflect_partition=True,field=hex(modulus),
                target=target,checked_coefficients=checked,terms=sum(map(len,reflected)),
                witness_sha256=sparse.prior.digest(fit))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('screens',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    screens = json.loads(args.screens.read_text())['partition_screens']
    with TemporaryDirectory() as temp:
        result = measure(screens,minor.build_native(temp),args.workers)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
