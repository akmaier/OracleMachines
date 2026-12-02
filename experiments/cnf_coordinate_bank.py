"""Retain checked signed matrices and reuse them as candidates on a later raw CNF."""
from . import cnf_pair_options as rule


def row_key(row, meter):
    """Two signed literals propose a template. The full source decides whether it fits."""
    meter.visit('index_signed_row', 5 * len(row))
    smallest = second = None
    for v in row:
        if type(v) is not int or not v:
            return None
        if smallest is None or v < smallest:
            smallest, second = v, smallest
        elif v != smallest and (second is None or v < second):
            second = v
    return (len(row),smallest,second) if second is not None else None


class CoordinateBank:
    def __init__(self):
        self.proofs = []
        self.rows = {}
        self.words = 4

    def learn(self, source, limits):
        meter = rule.packed.Meter(history=self.words, limits=limits)
        _, answer = rule.decide(source, meter)
        proof = answer.evidence
        if not isinstance(proof,dict) or proof.get('format') != rule.FORMAT:
            return answer.verdict, None, meter
        index = len(self.proofs)
        # Finish charging the index before inserting the template. The matrix is
        # already retained and charged by decide, and can become the stored object.
        with rule.workspace(meter):
            keys = []
            added = 2
            meter.reserve(2)
            for row in proof['matrix']:
                key = row_key(row, meter)
                words = 2 if key in self.rows else 10
                meter.reserve(words + 5)
                added += words
                keys.append(key)
            meter.visit('retain_template_keys', 6 * len(keys))
        meter.reserve(added)
        self.proofs.append(proof)
        for key in keys:
            self.rows.setdefault(key, []).append(index)
        self.words += rule.evidence_words(proof) + added
        return answer.verdict, index, meter

    def probe(self, source, limits):
        """Return the chosen template and a newly checked verdict and placement on a hit."""
        meter = rule.packed.Meter(history=self.words, limits=limits)
        if not source or not self.proofs:
            return None, meter
        order = reversed(source) if isinstance(source[-1],(list,tuple)) and len(source[-1])>2 else source
        for clause in order:
            meter.visit('locate_template_demand', 2)
            if not isinstance(clause,(list,tuple)):
                return None, meter
            if len(clause)>2:
                key = row_key(clause, meter)
                break
        else:
            return None, meter
        meter.visit('retrieve_signed_templates', 3)
        for index in self.rows.get(key, ()):
            try:
                with rule.workspace(meter):
                    verdict, placement = rule.classify(source, self.proofs[index], meter)
            except ValueError:
                continue
            return (index, verdict, placement), meter
        return None, meter
