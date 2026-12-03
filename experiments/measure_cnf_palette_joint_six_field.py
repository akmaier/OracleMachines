"""Audit two field pairs on every normalized one- and two-term scalar refinement."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random

from . import measure_cnf_palette_hidden_six_field as prior

six, codes, meter = prior.six, prior.hidden.codes, prior.meter
POWERS = tuple(sorted((1 << i)+(1 << j) for i,j in combinations(range(1,6),2)))
CATALOG = ((),(8,),(16,),(32,),(8,16),(8,32),(16,32),(8,16,32))


def field_arithmetic():
    """Direct polynomial arithmetic for the verifier, independent of production log tables."""
    def multiply(a,b):
        x = 0
        for i in range(6):
            if b & (1 << i):
                x ^= a << i
        while x.bit_length()>6:
            x ^= 67 << (x.bit_length()-7)
        return x
    table = [[multiply(a,b) for b in range(64)] for a in range(64)]
    powers = [[1]*64 for _ in range(64)]
    for t in range(64):
        for e in range(1,64):
            powers[t][e] = table[t][powers[t][e-1]]
    trace = []
    for row in powers:
        value = row[1]^row[2]^row[4]^row[8]^row[16]^row[32]
        if value not in (0,1):
            raise AssertionError('trace must be binary')
        trace.append(value)
    inverse = [0]+[row[62] for row in powers[1:]]
    return table,powers,trace,inverse


def remainder(word,rows,run):
    for bit,value in rows:
        if word & bit:
            word ^= value
    run.visit('audit_binary_remainder',6+8*len(rows))
    return word


def echelon(words,run):
    rows = {}
    for value in words:
        while value:
            bit = value.bit_length()-1
            run.visit('audit_insert_pivot',12)
            if bit not in rows:
                rows[bit] = value
                break
            value ^= rows[bit]
    return tuple((1 << bit,rows[bit]) for bit in sorted(rows,reverse=True))


def census():
    prepare = meter()
    table,powers,trace,inverse = field_arithmetic()
    prepare.reserve(22000)
    prepare.visit('audit_build_polynomial_field',64*64*96)
    phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
    coordinates = [six.truth((1 << j,)) for j in range(6)]
    def columns(values):
        # Vary each binary input coordinate of the right slope separately.
        quotient = [table[v][z] for v,z in zip(values,inverse)]
        words = [sum(trace[table[q][1 << i]] << t for t,q in enumerate(quotient)) for i in range(6)]
        prepare.visit('audit_right_slope_columns',64*6*12)
        return [w & coord for coord in coordinates for w in words]
    common = echelon([six.truth((m,)) for m in range(1,64) if m.bit_count()<=2]
                     +columns([row[4] for row in powers]),prepare)
    if len(common)!=39:
        raise AssertionError('wrong cubic code dimension')
    checks = [(powers[z][21] | (powers[z][27] << 6)) if t else 0 for t,z in enumerate(inverse)]
    def syndrome(word):
        value = 0
        for t in range(1,64):
            if (word >> t) & 1:
                value ^= checks[t]
        prepare.visit('audit_field_coefficient',64*8)
        return value
    if syndrome(phase)!=1:
        raise AssertionError('incorrect normalized forbidden coefficient')
    projected, projected_checks = {}, {}
    for e in set(POWERS) | {8,16,32}:
        for j in range(6):
            words = columns([table[1 << j][row[e]] for row in powers])
            projected[e,j] = tuple(remainder(w,common,prepare) for w in words)
            projected_checks[e,j] = tuple(syndrome(w) for w in words)
    prepare.reserve(len(projected)*36*5)
    fixed = []
    for template in CATALOG:
        words = [0]*36
        for e in template:
            words = [x^y for x,y in zip(words,projected[e,0])]
        fixed.append(words)
    target_words = []
    for weight in range(3):
        by_syndrome = {}
        for labels in combinations(range(1,64),weight):
            word = phase ^ sum(1 << t for t in labels)
            by_syndrome.setdefault(syndrome(word),[]).append(remainder(word,common,prepare))
        target_words.append(by_syndrome)
    prepare.reserve(6*sum(len(v) for row in target_words for v in row.values()))

    classes, required, witnesses, cases = [], {}, sha256(), 0
    totals, attempts, minima = Counter(), Counter(), Counter()
    max_cost = Counter()
    for support in [()]+[(e,) for e in POWERS]+list(combinations(POWERS,2)):
        masks,weights = [],[]
        for scalar in (range(1,64) if len(support)==2 else (1,)):
            run = meter(prepare.live)
            # Build the actual perturbation and its sign columns from its scalar bits.
            basis_parts = [(support[0],0)] if support else []
            if len(support)==2:
                basis_parts.extend((support[1],j) for j in range(6) if scalar & (1 << j))
            base,changes = [0]*36,[0]*36
            for key in basis_parts:
                base = [x^y for x,y in zip(base,projected[key])]
                changes = [x^y for x,y in zip(changes,projected_checks[key])]
            image = {0}
            for change in changes:
                run.visit('audit_span_obstruction',8*len(image))
                image |= {x^change for x in image}
            for weight,group in enumerate(target_words):
                targets = [w for s in image for w in group.get(s,())]
                if targets:
                    break
            run.reserve(1000+3*len(targets))
            mask = 0
            for j,extra in enumerate(fixed):
                rows = echelon([x^y for x,y in zip(base,extra)],run)
                if any(not remainder(w,rows,run) for w in targets):
                    mask |= 1 << j
            masks.append(mask)
            weights.append(str(weight))
            if mask.bit_count()==1:
                required.setdefault(str(CATALOG[mask.bit_length()-1]),
                                    dict(support=support,coefficient=scalar,minimum_misses=weight))

            values = [row[support[0]] if support else 0 for row in powers]
            if len(support)==2:
                values = [v ^ table[scalar][row[support[1]]] for v,row in zip(values,powers)]
            solve = meter(64*4+16)
            fit = codes.solve_refinement(phase,values,2,solve)
            if (fit is None or not fit.joint_template or not mask & (1 << CATALOG.index(fit.joint_template))
                    or len(fit.missed_labels)!=weight or fit.eligible_targets!=len(targets)):
                raise AssertionError(('incorrect joint optimum',support,scalar,mask,weight))
            mark = solve.work
            wrong = []
            for t,defect in enumerate(values):
                slopes = 0
                for j,column in enumerate(fit.slope_basis):
                    if t & (1 << j):
                        slopes ^= column
                point = slopes ^ defect
                sign = ((phase ^ fit.selector_truth) >> t) & 1
                for i in range(2):
                    b,c = (point >> (12*i)) & 63,(point >> (12*i+6)) & 63
                    if t:
                        y = table[b][inverse[t]]
                        if table[t][y]!=b:
                            raise AssertionError('incorrect data solution')
                        sign ^= trace[table[y][c]]
                    elif b or c:
                        raise AssertionError('unmatched flat slice')
                if sign:
                    wrong.append(t)
            solve.visit('audit_physical_field_signs',64*(6*8+2*32))
            if tuple(wrong)!=fit.missed_labels:
                raise AssertionError('physical field signs disagree')
            witnesses.update(bytes([len(support),*support,scalar,mask,weight,*wrong]))
            witnesses.update(fit.selector_truth.to_bytes(8,'little'))
            for column in fit.slope_basis:
                witnesses.update(column.to_bytes(3,'little'))
            cases += 1
            minima[weight] += 1
            attempts[fit.templates_tried] += 1
            totals.update(audit_work=run.work,solver_work=mark,check_work=solve.work-mark)
            max_cost['audit_work'] = max(max_cost['audit_work'],run.work)
            max_cost['solve_and_check_work'] = max(max_cost['solve_and_check_work'],solve.work)
            max_cost['peak_words'] = max(max_cost['peak_words'],run.peak,solve.peak)
        classes.append(dict(support=support,minimum_misses=''.join(weights),template_masks=bytes(masks).hex()))
    masks_seen = {m for row in classes for m in bytes.fromhex(row['template_masks'])}
    for size in range(1,len(CATALOG)+1):
        portfolios = [indices for indices in combinations(range(len(CATALOG)),size)
                      if all(mask & sum(1 << i for i in indices) for mask in masks_seen)]
        if portfolios:
            break
    expected = tuple(i for i,v in enumerate(CATALOG) if v in codes.JOINT_TEMPLATES)
    if portfolios!=[expected]:
        raise AssertionError('the claimed minimum template portfolio differs')
    return dict(cases=cases,minimum_misses=dict(minima),templates_tried=dict(attempts),catalog=CATALOG,
                smallest_portfolios=portfolios,
                unique_template_examples=required,profiles=classes,witness_sha256=witnesses.hexdigest(),
                offline_setup=prior.prior.prior.cost(prepare),sum_of_independent_runs=dict(totals),
                largest_single_run=dict(max_cost))


def three_term_control():
    """Prove all eight unit-coefficient choices fail, then reconstruct a weighted witness."""
    run = meter()
    table,powers,trace,inverse = field_arithmetic()
    run.reserve(22000)
    run.visit('control_build_polynomial_field',64*64*96)
    targets = sum(trace[row[21]] << t for t,row in enumerate(powers))
    values = [row[12] ^ table[5][row[18]] ^ table[51][row[48]] for row in powers]
    failures = []
    for fixed in [tuple((e,1) for e in candidate) for candidate in CATALOG]+[((8,18),(16,18),(32,63))]:
        left = [0]*64
        for exponent,coefficient in fixed:
            left = [v ^ table[coefficient][row[exponent]] for v,row in zip(left,powers)]
        columns,descriptions = [],[]
        for mask in range(1,64):
            if mask.bit_count()<=2:
                columns.append(six.truth((mask,)))
                descriptions.append(('selector',mask))
        for group,effective in enumerate(([v^b for v,b in zip(values,left)],[row[4] for row in powers])):
            for j in range(6):
                for u in range(6):
                    word = sum(trace[table[table[v][inverse[t]]][1 << u]] << t
                               for t,v in enumerate(effective) if t & (1 << j))
                    columns.append(word)
                    descriptions.append((group,j,u))
        run.visit('check_prescribed_field_template',64*len(columns)*18)
        basis = {}
        for j,word in enumerate(columns):
            codes.insert(basis,word,1 << j,run)
        residual,solution = six.reduce_word(targets,basis,run)
        if residual:
            failures.append(dict(rank=len(basis),remainder=residual))
            continue
        if len(failures)!=8:
            raise AssertionError('a simple template already attains the claimed obstruction')
        selector = []
        right = [[0]*6 for _ in range(2)]
        for bit in six.core.set_bits(solution):
            term = descriptions[bit.bit_length()-1]
            if term[0]=='selector':
                selector.append(term[1])
            else:
                group,j,u = term
                right[group][j] ^= 1 << u
        slope_basis = tuple(left[1 << j] | (right[0][j] << 6) | (powers[1 << j][4] << 12)
                            | (right[1][j] << 18) for j in range(6))
        truth = six.truth(selector)
        for t,word in enumerate(codes.binary_sums(slope_basis)):
            point = word ^ values[t]
            sign = ((truth^targets) >> t) & 1
            for group in range(2):
                b,c = (point >> (12*group)) & 63,(point >> (12*group+6)) & 63
                y = next(y for y in range(64) if table[t][y]==b)
                run.visit('check_control_data_equation',72*(2+y))
                sign ^= trace[table[c][y]]
            if sign:
                raise AssertionError('weighted template has a wrong sign')
        return dict(refinement=((12,1),(18,5),(48,51)),phase_exponent=21,
                    failed_templates=failures,weighted_template=fixed,selector_truth=truth,
                    slope_basis=slope_basis,minimum_misses=0,**prior.prior.prior.cost(run))
    raise AssertionError('missing weighted witness')


def physical_cases():
    cases = [prior.physical(2,21,'named',95400,coefficient=0,compare=True)]
    for copies,mode,seed,extra in ((2,'linear',95206,0),(2,'linear',95411,0),
                                   (2,'linear',95412,3),(2,'permutation',95413,0),
                                   (3,'linear',95414,0),(4,'linear',95415,0),
                                   (5,'permutation',95416,0),(5,'linear',95417,0)):
        cases.append(prior.physical(copies,21,mode,seed,refinement=12,extra_bits=extra,
                                    compare=copies==2 and not extra and seed!=95411))
    for e,f,scalar,expected in ((6,24,2,0),(10,12,2,1),(12,36,1,1),(10,34,1,2)):
        terms = set()
        # Send a non-axis-aligned trace functional through an additional dense binary mixing.
        for slot,gain in enumerate((5,11,7,23)):
            terms.symmetric_difference_update(prior.refinement_terms(2,e,gain,slot))
            terms.symmetric_difference_update(prior.refinement_terms(2,f,six.multiply(gain,scalar),slot))
        row = prior.physical(2,21,'linear',95420+e,extra_terms=terms,expected_misses=expected,compare=True)
        row.update(refinement_exponents=(e,f),ratio=scalar,field_direction=(5,11,7,23))
        cases.append(row)
    return cases


def joined_states(catalog):
    """Exact detachable score states for additive updates on one marked data direction."""
    table,powers,trace,inverse = field_arithmetic()
    profiles = {tuple(row['support']):row['minimum_misses'] for row in catalog['profiles']}
    summaries,trees,seen = [],[],set()
    for e,f in combinations(POWERS,2):
        run = meter(3*(1 << 14)+22000)
        # Price this as a fresh compilation, including one logical word per catalog weight.
        run.reserve(catalog['cases'])
        run.visit('compile_join_field_arithmetic',64*64*96)
        run.visit('read_joint_class_catalog',8*catalog['cases'])
        roots = [1]+[next(t for t in range(1,64) if powers[t][21]==v) for v in (1,58,59)]
        scales = [powers[t][(e-f)%63] for t in roots]
        def score(key):
            a,b,g = key & 63,(key >> 6) & 63,key >> 12
            if not g:
                return 0
            if not a or not b:
                support = (e,) if a else ((f,) if b else ())
                return int(profiles[support])
            ratio = table[scales[g]][table[b][inverse[a]]]
            return int(profiles[e,f][ratio-1])
        values = [score(k) for k in range(1 << 14)]
        spectrum = values.copy()
        for i in range(14):
            bit = 1 << i
            for base in range(0,len(values),2*bit):
                for k in range(base,base+bit):
                    a,b = spectrum[k],spectrum[k+bit]
                    spectrum[k],spectrum[k+bit] = a+b,a-b
        run.visit('build_field_score_spectrum',len(values)*(48+7*14))
        rows = [v for _,v in echelon([k for k,x in enumerate(spectrum) if x],run)]
        bits = len(rows)
        if bits!=2+6*len({e,f} & {6,12,18,20,24}):
            raise AssertionError('Fourier quotient differs from the active-coefficient lower bound')
        def encode(key):
            return sum(((key & row).bit_count()%2) << j for j,row in enumerate(rows))
        decoder = [-1]*(1 << bits)
        run.reserve(len(decoder))
        for k,value in enumerate(values):
            state = encode(k)
            if decoder[state] not in (-1,value):
                raise AssertionError('Fourier quotient loses the optimum')
            decoder[state] = value
        run.visit('check_field_score_quotient',len(values)*(10+8*bits))
        if -1 in decoder:
            raise AssertionError('unreachable claimed state')
        verifier_work = 0
        for g,coefficient in enumerate((0,1,32,33)):
            a,b = (e+3*g)%64,(f+7*g)%64
            phase = sum(trace[table[coefficient][row[21]]] << t for t,row in enumerate(powers))
            defect = [table[a][row[e]] ^ table[b][row[f]] for row in powers]
            audit = meter(64*4+16)
            fit = codes.solve_refinement(phase,defect,2,audit)
            if fit is None or len(fit.missed_labels)!=score(a | (b << 6) | (g << 12)):
                raise AssertionError('scaled coefficient quotient disagrees with direct solution')
            verifier_work += audit.work
        summaries.append(dict(support=(e,f),summary_bits=bits,score_states=len(decoder),
                              four_phase_verification_work=verifier_work,
                              character_basis=rows,**prior.prior.prior.cost(run)))
        if bits in seen:
            continue
        seen.add(bits)
        for n in (15,64,255):
            rng = Random(95430+n)
            leaves = [rng.randrange(1 << 14) for _ in range(n)]
            key = 0
            for leaf in leaves:
                key ^= leaf
            for balanced in (True,False):
                visit = meter(n+len(rows)+len(decoder))
                def join(lo,hi):
                    with prior.hidden.sums.workspace(visit):
                        visit.reserve(16)
                        if hi-lo==1:
                            visit.visit('read_shared_refinement_leaf',8+8*bits)
                            return encode(leaves[lo]),0
                        mid = (lo+hi)//2 if balanced else hi-1
                        left,dl = join(lo,mid)
                        right,dr = join(mid,hi)
                        visit.visit('join_shared_refinements',12)
                        return left^right,1+max(dl,dr)
                state,depth = join(0,n)
                if decoder[state]!=score(key):
                    raise AssertionError('shared-direction tree changed the score')
                trees.append(dict(support=(e,f),leaves=n,depth=depth,joins=n-1,summary_bits=bits,
                                  minimum_misses=decoder[state],**prior.prior.prior.cost(visit)))
    return dict(supports=summaries,trees=trees)


def shared_data(reserved_pairs=4, *, joint_slopes=False, marked=(1,8,32,64), proportional=False):
    """Measure additive joins on the *same* marked field data with spare field pairs."""
    table,powers,trace,inverse = field_arithmetic()
    # On a free Y slope c_j*t^(2^j), only these pairs of coefficients reach
    # the two missing orbits. Check the exponent census, including rotations.
    blocks = {}
    for j in range(6):
        for e in POWERS:
            exponent = e+(1 << j)-1
            orbit = {(exponent*(1 << k))%63 for k in range(6)}
            for representative in (21,27):
                if representative in orbit:
                    if exponent!=representative:
                        raise AssertionError('unexpected rotated coefficient')
                    blocks[j,representative] = e
    if blocks!={(1,21):20,(2,21):18,(2,27):24,(3,27):20,(4,21):6,(4,27):12}:
        raise AssertionError('unaccounted obstruction block')
    active = sorted(set(blocks.values()))
    trace4 = [row[1]^row[4]^row[16] for row in powers]
    trace8 = [row[1]^row[8] for row in powers]
    check = {powers[z][21] | (powers[z][27] << 6) for z in inverse[1:]}
    results = []
    for r in marked:
        n = 127
        rng = Random(95480+r)
        leaves = [rng.getrandbits(60*r+2) for _ in range(n)]
        raw = 0
        for leaf in leaves:
            raw ^= leaf
        if r in (1,8):
            # Withhold a long cancellation history ending in a one- or two-miss class.
            exponent = 12 if r==1 else 10
            goal = (1 << (60*r)) | (1 << (60*(r-1)+6*POWERS.index(exponent)))
            leaves[-1] ^= raw ^ goal
            raw = goal
        def compact(word):
            packed = word >> (60*r)
            for i in reversed(range(r)):
                for e in reversed(active):
                    packed = (packed << 6) | ((word >> (60*i+6*POWERS.index(e))) & 63)
            return packed
        def decode(key,run):
            fields = {}
            for i in range(r):
                scalar = {e:(key >> (30*i+6*j)) & 63 for j,e in enumerate(active)}
                for j in (1,2,3,4):
                    a = scalar.get(blocks.get((j,21)),0)
                    b = scalar.get(blocks.get((j,27)),0)
                    for u in range(6):
                        value = trace4[table[a][1 << u]] | (trace8[table[b][1 << u]] << 6)
                        codes.insert(fields,value,0,run)
                run.visit('decode_shared_data_direction',4*6*32)
            gamma = (0,1,58,59)[key >> (30*r)]
            coset = {gamma^v for v in codes.binary_sums([w for w,_ in fields.values()])}
            return 0 if 0 in coset else (1 if coset & check else 2)
        # A separate witness compiler sees the ten-coefficient source on every direction.
        compare = meter(64*(5+(12*(r+reserved_pairs)+63)//64)+22000)
        compare.visit('prepare_shared_data_witness_arithmetic',64*64*96)
        defects = [0]*64
        for i in range(r):
            for j,e in enumerate(POWERS):
                a = (raw >> (60*i+6*j)) & 63
                for t in range(1,64):
                    defects[t] ^= table[a][powers[t][e]] << (12*i)
        compare.visit('expand_shared_data_chart',r*64*10*(12+(12*r+63)//64))
        coefficient = (0,1,32,33)[raw >> (60*r)]
        phase = sum(trace[table[coefficient][row[21]]] << t for t,row in enumerate(powers))
        # Encode GF(4) directly: the field coefficient after absolute trace is its relative trace.
        key = compact(raw)
        actual_gamma = trace4[coefficient]
        if actual_gamma!=(0,1,58,59)[key >> (30*r)]:
            raise AssertionError('mismatched cubic phase')
        fit = codes.solve_refinement(phase,defects,r+reserved_pairs,compare,joint_slopes=joint_slopes)
        if fit is None:
            raise AssertionError('reserved pairs failed to realize the syndrome bound')
        wrong = []
        for t,addition in enumerate(codes.binary_sums(fit.slope_basis)):
            point = addition^defects[t]
            sign = ((phase^fit.selector_truth) >> t) & 1
            for i in range(r+reserved_pairs):
                b,c = (point >> (12*i)) & 63,(point >> (12*i+6)) & 63
                if t:
                    y = table[b][inverse[t]]
                    sign ^= trace[table[y][c]]
                elif b or c:
                    raise AssertionError('unmatched flat slope')
            if sign:
                wrong.append(t)
        compare.visit('check_shared_data_witness',64*(r+reserved_pairs)*(32+(12*r+63)//64))
        if tuple(wrong)!=fit.missed_labels:
            raise AssertionError('named data witness is incorrect')
        for balanced in (True,False):
            limbs = 1+(60*r+63)//64
            run = meter(n*(2+limbs)+22000)
            run.visit('prepare_shared_data_field',64*64*96)
            def visit(lo,hi):
                with prior.hidden.sums.workspace(run):
                    run.reserve(20+2*limbs)
                    if hi-lo==1:
                        run.visit('project_shared_data_leaf',r*5*(12+6*limbs))
                        return compact(leaves[lo]),0
                    mid = (lo+hi)//2 if balanced else hi-1
                    left,ld = visit(lo,mid)
                    right,rd = visit(mid,hi)
                    run.visit('xor_shared_data_summary',8+2*limbs)
                    return left^right,1+max(ld,rd)
            root,depth = visit(0,n)
            comparison = {}
            if proportional:
                # Both score decoders receive the same packed root. The full
                # witness compiler above uses all ten coefficients per direction.
                baseline = meter(run.live)
                expected = decode(root,baseline)
                start = run.work
                run.visit('unpack_marked_coefficients',r*5*(8+limbs))
                directions = [tuple((root >> (30*i+6*j)) & 63 for j in range(5)) for i in range(r)]
                score = codes.shared_data_misses((0,1,58,59)[root >> (30*r)],directions,
                                                six.field_tables(run),run)
                if score!=expected:
                    raise AssertionError('proportionality and syndrome decoders disagree')
                comparison = dict(proportional_decoder_work=run.work-start,span_decoder_work=baseline.work)
            else:
                score = decode(root,run)
            if root!=key or score!=len(wrong):
                raise AssertionError('shared-data score differs from independent witness')
            results.append(dict(marked_directions=r,reserved_pairs=reserved_pairs,summary_bits=30*r+2,
                                leaves=n,depth=depth,joins=n-1,misses=len(wrong),
                                independent_witness=prior.prior.prior.cost(compare),**comparison,
                                **prior.prior.prior.cost(run)))
    return results


def measure():
    catalog = census()
    return dict(census=catalog,physical=physical_cases(),three_term_control=three_term_control(),
                shared_direction=joined_states(catalog),shared_data=shared_data())


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    destination = parser.parse_args().destination
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(measure(),indent=2,sort_keys=True)+'\n')
