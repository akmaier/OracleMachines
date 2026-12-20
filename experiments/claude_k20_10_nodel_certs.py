"""K20-10: separately checked deletion-free v21 certificates for Z20-09's 8 stalled complete z3 logs (02006, 02005, 01897,
01564, 00702, 00774, 00288, 01447: valid under v21's check_drup in-process once deletions are dropped).
Runs K20-09's frozen module (experiments.claude_k20_09_unit_map: Z20-09's driver plus the deletion-free fallback that
writes an oracle-cert-21 drup certificate and checks it with verify_certificate_v21.py in a separate process) on these
8 logs (they map without unit simplification), OUT redirected to experiments/results/k20-10-nodel-certs.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_10_nodel_certs W6DIR WORK LOGDIR
Written by Opus (Claude Opus 5.5) for todo.md task K20-10.
"""
from pathlib import Path
import sys

IDS = ('02006', '02005', '01897', '01564', '00702', '00774', '00288', '01447')

if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    import experiments.claude_k20_09_unit_map as K09
    K09.OUT = Path('experiments/results/k20-10-nodel-certs')
    K09.main(sys.argv[1], sys.argv[2], f"{sys.argv[3]}:{','.join(IDS)}")
