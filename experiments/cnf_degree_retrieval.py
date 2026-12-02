"""Nominate stored coordinate templates from a CNF with entirely unrelated names."""
from dataclasses import dataclass

from . import cnf_pair_options as options

packed, workspace = options.packed, options.workspace


@dataclass(frozen=True)
class Profile:
    height: int
    width: int
    size: int
    # (flattened rank, nonzero difference from height-1) in increasing rank order.
    entries: tuple | None

    @property
    def words(self):
        return 6 + 3 * len(self.entries or ())


def first_width(source, meter):
    """Probe the outside records alternately. A nomination still requires verification."""
    n = len(source)
    for i in range(n):
        meter.visit('probe_clause_width', 4)
        clause = source[n - 1 - i // 2 if i % 2 else i // 2]
        if type(clause) not in (tuple, list) or len(clause) < 2:
            return None
        if len(clause) > 2:
            return len(clause)
    return None


def profile(source, meter):
    """Count binary occurrences and sort their degrees within and then across demands."""
    with workspace(meter):
        counts, rows = {}, []
        width = None
        for clause in source:
            meter.visit('read_clause_arity', 2)
            if type(clause) not in (tuple, list) or len(clause) < 2:
                return None
            if len(clause) > 2:
                if width is not None and len(clause) != width:
                    return None
                width = len(clause)
                meter.reserve(1)
                meter.visit('retain_demand')
                rows.append(clause)
                continue
            meter.visit('count_signed_endpoints', 10)
            for literal in clause:
                if type(literal) is not int or not 0 < abs(literal) < 2**63:
                    return None
                if literal not in counts:
                    meter.reserve(5)
                counts[literal] = counts.get(literal, 0) + 1
        if not rows:
            return None

        h, w = len(rows), width
        # The input is borrowed. Charge the scope set, sorted rows, sorting scratch,
        # one transposed column, and headers. Pop each used sign from the count map.
        meter.reserve(7*h*w + 4*(h+w))
        meter.visit('allocate_degree_table', h*w + h)
        scope, ordered = set(), []
        for row in rows:
            meter.visit('validate_and_sort_row', w * (8 + w.bit_length()))
            degrees = []
            for literal in row:
                if type(literal) is not int or not 0 < abs(literal) < 2**63 or abs(literal) in scope:
                    return None
                scope.add(abs(literal))
                degrees.append(counts.pop(-literal, 0))
            ordered.append(sorted(degrees))
        if counts:
            return None

        entries = []
        for rank, column in enumerate(zip(*ordered)):
            meter.visit('sort_degree_rank', h * (4 + h.bit_length()))
            for i, degree in enumerate(sorted(column)):
                deviation = degree - (h-1)
                if deviation:
                    meter.reserve(5)
                    meter.visit('retain_degree_deviation', 4)
                    entries.append((rank*h+i, deviation))
        meter.visit('pack_degree_profile', len(entries) + 1)
        result = Profile(h, w, len(source), tuple(entries))
    meter.reserve(result.words)
    return result


def distance(left, right, meter):
    """L1 distance for two sorted sparse vectors with implicit zeros."""
    a, b = left.entries, right.entries
    i = j = total = 0
    while i < len(a) or j < len(b):
        meter.visit('compare_sparse_degrees', 8)
        if j == len(b) or (i < len(a) and a[i][0] < b[j][0]):
            total += abs(a[i][1])
            i += 1
        elif i == len(a) or b[j][0] < a[i][0]:
            total += abs(b[j][1])
            j += 1
        else:
            total += abs(a[i][1] - b[j][1])
            i += 1
            j += 1
    return total


class Index:
    def __init__(self, base_words):
        self.words = base_words + 4
        self.donors = []

    def learn_size(self, source, matrix, meter):
        """Keep just the dimensions of a previously checked matrix and its source length."""
        meter.reserve(7)
        meter.visit('copy_checked_template_shape', 9)
        self.donors.append(Profile(len(matrix), len(matrix[0]), len(source), None))
        self.words += 7

    def learn(self, source, limits):
        meter = packed.Meter(history=self.words, limits=limits)
        donor = profile(source, meter)
        if donor is None:
            raise ValueError('Training source has no rectangular degree profile')
        meter.reserve(1)
        meter.visit('retain_degree_donor')
        self.donors.append(donor)
        self.words += donor.words + 1
        return meter

    def nominate(self, source, meter, *, degrees):
        """Return every nearest compatible donor, keeping ties and abstaining on empty scope."""
        best, nominees = None, []
        with workspace(meter):
            if degrees:
                query = profile(source, meter)
                width = query.width if query else None
            else:
                width = first_width(source, meter)
            for index, donor in enumerate(self.donors):
                meter.visit('screen_degree_donor', 6)
                if width != donor.width:
                    continue
                if degrees:
                    if donor.entries is None or donor.height != query.height:
                        continue
                    score = distance(query, donor, meter)
                else:
                    score = abs(len(source) - donor.size)
                if best is None or score < best:
                    best, nominees = score, []
                if score == best:
                    meter.reserve(1)
                    nominees.append(index)
        meter.reserve(2 + len(nominees))
        return best, nominees


def probe(bank, source, limits, *, degrees):
    """Use only the nominated dimensions, and check a newly recovered target matrix."""
    meter = packed.Meter(history=bank.words, limits=limits)
    result = dict(stage='nomination', verdict='open')
    certificate = None
    try:
        score, nominees = bank.nominate(source, meter, degrees=degrees)
        result.update(score=score, nominees=nominees, nomination_work=meter.work,
                      nomination_peak=meter.peak, remaining_work=limits.work-meter.work)
        meter.reserve(2*len(nominees)+2)
        meter.visit('read_nominated_dimensions', 3*len(nominees))
        shapes = {(bank.donors[i].height, bank.donors[i].width) for i in nominees}
        if len(shapes) == 1:
            h, w = shapes.pop()
            result['stage'] = 'coordinates'
            with workspace(meter):
                literals = options.slots.ballots.demand_literals(source, h, w, meter)
                proof = options.ballot_matrix(source, literals, h, w, meter) if literals else None
            if proof is not None:
                proof['format'] = options.FORMAT
                words = options.evidence_words(proof)
                meter.reserve(words)
                meter.visit('retain_target_matrix', words)
                result.update(stage='verification', verification_start=meter.work)
                verdict, placement = options.classify(source, proof, meter)
                if verdict in ('sat', 'unsat'):
                    result.update(verdict=verdict, stage='checked')
                    certificate = (proof, placement)
    except packed.LimitReached as stop:
        result.update(stop=stop.resource, required=stop.required)
    except ValueError:
        # A shape or coordinate proposal can fail full-source validation.
        result['rejected'] = True
    return dict(result, work=meter.work, peak=meter.peak), certificate
