"""Reconstruct independent physical trace targets on the certified width-785 library."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from hashlib import sha256
from itertools import repeat
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from . import cnf_palette_block_relations as block
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_subfield_witness as witness
from . import verify_cnf_palette_wide_witness as verify
from .measure_cnf_palette_block_relations import fixed_blocks


@lru_cache(maxsize=1)
def setup(s,period):
    exterior = block.ExteriorColumns(s,fixed_blocks(s,47101))
    chart = witness.SubfieldChart(exterior,period)
    rng = Random(54071+s)
    triples = [row[:2] for row in chart.layout.orbits]
    targets = [{key:rng.randrange(1,1<<period) for key in rng.sample(triples,min(k,len(triples)))}
               for k in (3,7)]
    return chart,targets


RESULTS = Path(__file__).parent/'results'/'cnf-palette-block-relations'
CACHE = RESULTS/'width-785-recurrences.zip'
WITNESSES = RESULTS/'width-785-witnesses.zip'


def factor_job(job,requested=None):
    s,period,f,path,cache = job
    path = Path(path)
    chart,targets = setup(s,period)
    rhs = [chart.coordinates(t)[1] for t in (targets if requested is None else requested)]
    if f==3:
        answers = list(witness.binary_component(chart.exterior,rhs,path/'binary-border'))
        solutions,binary = zip(*answers)
        record = dict(factor=hex(f),binary=binary)
    else:
        border = block.FactorBorder(chart.exterior,f,path/'cyclic-krylov',52001)
        expected = next(row['attempts'][-1] for row in json.loads((RESULTS/'width-785.json').read_text())['records']
                        if row['factor']==hex(f))
        if cache is None:
            cert = border.certify()
            if cert!=expected:
                raise AssertionError('rank certificate differs from saved width-785 ledger')
            (path/f'{f}.rec').write_bytes(witness.pack(border.recurrence,border.degree))
        else:
            if (not expected['full'] or expected['seed']!=border.seed or expected['border']!=border.n or
                    expected['field']!=hex(border.modulus) or expected['root']!=hex(border.root) or
                    expected['tape_terms']!=border.tape_terms or expected['triangular']!=len(border.pivots)):
                raise AssertionError('cached specialization differs from the prepared border')
            with ZipFile(cache) as archive:
                border.restore(archive.read(f'{f}.rec'),expected['recurrence_sha256'])
            cert = expected
        solutions = witness.factor_solutions(border,rhs)
        record = dict(**cert,serialized_tape_bytes=len(border.tape),
                      recurrence_bytes=len(witness.pack(border.recurrence,border.degree)),
                      setup_applications=2*border.n)
    summaries = []
    for i,solution in enumerate(solutions):
        data = witness.pack(solution,f.bit_length()-1)
        (path/f'{f}-{i}.bin').write_bytes(data)
        applications = 0
        if f!=3 and any(solution[j] for j in border.inactive):
            applications = border.n-1
        summaries.append(dict(component_sha256=sha256(data).hexdigest(),
                              nonzero_coefficients=sum(v!=0 for v in solution),
                              inverse_applications=applications))
    record['solutions'] = summaries
    return record


def solve_components(s,period,path,workers,cache=None,*,targets=None):
    factors = cyclic.rotation_factors(period)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [(s,period,f,str(path),cache) for f in factors]
        return list(pool.map(factor_job,jobs,repeat(targets)))


def write_archive(path,records,destination):
    # Fixed ZIP metadata makes independently rebuilt archives byte-identical.
    with ZipFile(destination,'w') as archive:
        for record in records:
            f = int(record['factor'],16)
            if f!=3:
                name = f'{f}.rec'
                data = (path/name).read_bytes()
                if sha256(data).hexdigest()!=record['recurrence_sha256']:
                    raise AssertionError('recurrence changed after certification')
                archive.writestr(ZipInfo(name),data)


def crt(s,period,path,records,index):
    chart,_ = setup(s,period)
    words = [0]*len(chart.exterior.products)
    if sorted(int(r['factor'],16) for r in records)!=cyclic.rotation_factors(period):
        raise ValueError('incomplete or duplicated rotation factors')
    for record in records:
        f = int(record['factor'],16)
        size = (f.bit_length()+6)//8
        data = (path/f'{f}-{index}.bin').read_bytes()
        if len(data)!=size*len(words) or sha256(data).hexdigest()!=record['solutions'][index]['component_sha256']:
            raise AssertionError('component witness mismatch')
        values = (int.from_bytes(data[i:i+size],'little') for i in range(0,len(data),size))
        witness.add_component(words,values,f,period)
    return words


def ledger(s,period,path,records,*,save_witnesses=None):
    chart,targets = setup(s,period)
    field = verify.normal_chart(s,period)
    rng = Random(54201+s)
    labels = [0,1,2,*[rng.getrandbits(s) for _ in range(5)]]
    checked,seeds = [],[]
    for i,target in enumerate(targets):
        words = crt(s,period,path,records,i)
        checked.append(verify.check_fit(s,period,chart,target,words,field,labels))
        seeds.append(words)
    composition = verify.composition_control(s,period,chart,targets,seeds,field,labels)
    if save_witnesses is not None:
        with TemporaryDirectory(dir=save_witnesses.parent) as temp:
            zipped = Path(temp)/'witnesses.zip'
            with ZipFile(zipped,'w') as archive:
                for i,words in enumerate(seeds):
                    archive.writestr(ZipInfo(f'target-{i}.bin'),witness.pack(words,period))
            zipped.replace(save_witnesses)
    return dict(width=s,period=period,partition_seed=47101,probe_seed=52001,
                mark_count=len(chart.exterior.supports),field_modulus=hex(field[0]),
                coefficient_normal_generator=hex(field[2][0]),physical_labels=list(map(hex,labels)),
                checks=checked,records=records,composition=composition)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--period',type=int,default=785)
    parser.add_argument('--save-witnesses',type=Path,help='save both checked coordinate witnesses')
    parser.add_argument('--rebuild',action='store_true',help='recompute all required scalar sequences')
    parser.add_argument('--save-recurrences',type=Path,help='write the rebuilt recurrence archive')
    args = parser.parse_args()
    if args.save_recurrences and not args.rebuild:
        parser.error('--save-recurrences requires --rebuild')
    with TemporaryDirectory() as temp:
        path = Path(temp)
        block.build_native(path)
        minor.build_native(path)
        records = solve_components(785,args.period,path,args.workers,None if args.rebuild else CACHE)
        result = ledger(785,args.period,path,records,save_witnesses=args.save_witnesses)
        if args.save_recurrences:
            with TemporaryDirectory(dir=args.save_recurrences.parent) as output_dir:
                archive = Path(output_dir)/'recurrences.zip'
                write_archive(path,records,archive)
                archive.replace(args.save_recurrences)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        output = Path(temp)/'result.json'
        output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        output.replace(args.output)
