"""J22-11: portability comparisons for I22-03 and I22-11 with semantic equality reported separately from raw byte equality.
Raw equality: the bytes of a result file (or of one string field) are identical. Semantic equality: the two results are
equal after a fixed normalisation that removes only what legitimately differs between machines and runs:
  paths          absolute temporary paths ('/private/var/.../T/tmpXXXX/...', '/tmp/...') -> '<tmp>/...'; any copy root
                 (also a left-truncated one) in front of a repository path 'verifier/...' or 'experiments/...' ->
                 '<root>/'; the interpreter prefix of an interpreter message ('/usr/.../python3.15: ') -> '<python>: ';
  diagnostics    Python's suggestion suffix (". Did you mean: '...'?"), caret / source-excerpt lines of a traceback, and
                 a left-truncated exception name (a stored stderr tail starting inside 'ModuleNotFoundError') -> the
                 last line's exception type, completed from its visible suffix, and message.
Everything else -- input IDs, outcome classes, exit statuses, counts, digests, accepted flags -- is compared as is.
Fresh reruns, each in a disposable minimal copy so that the stored results stay untouched:
  I22-03  'python3 -m experiments.claude_i22_03_rup_portable run' in a copy of its 30 dependencies -> portable.json;
  I22-11  'python3 -m experiments.claude_i22_11_dependency_omission' in a copy of its module and H22-11's 15 DEPS.
Each fresh result is compared with the stored one: raw and semantic, per file and per differing field.
Perturbation tests on copies of the stored results (both I22-03 and I22-11): a changed temporary directory name, an
added / removed Python suggestion suffix and caret line, a changed input ID, a changed exit status. Only the first two
may leave the semantic comparison equal; the last two must make it differ. Raw equality must fail for all four.
Output: experiments/results/j22-11-semantic-compare/compare.json.
Run from the repository root: python3 -m experiments.claude_j22_11_semantic_compare
Written by Opus (Claude Opus 5.5) for todo.md task J22-11.
"""
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from experiments.claude_h22_11_x253_portable import DEPS as H22_11_DEPS

R = Path('experiments/results')
OUT = R / 'j22-11-semantic-compare'
I22_03 = R / 'i22-03-rup-portable/portable.json'
I22_11 = R / 'i22-11-dependency-omission/omission.json'
TMP = re.compile(r"[^\s'\"]*(?:/T/tmp\w+|/tmp/tmp\w+)")
PY = re.compile(r"(?:^|(?<=\s))/\S*/python[\d.]*: ")
ROOT = re.compile(r"[^\s'\"]*/(?=(?:verifier|experiments)/)")   # a (possibly left-truncated) copy root before a repository path
SUGGEST = re.compile(r"\. Did you mean: '[^']*'\?")
EXC = re.compile(r"(\w*)(Error|Exception|BadGzipFile)(: |$)")
KNOWN = ('ModuleNotFoundError', 'FileNotFoundError', 'ImportError', 'EOFError', 'AssertionError', 'ValueError', 'OSError', 'BadGzipFile',
         'ZeroDivisionError', 'KeyError', 'TypeError')


def norm_text(s):
    s = ROOT.sub('<root>/', PY.sub('<python>: ', TMP.sub('<tmp>', s)))
    s = SUGGEST.sub('', s)
    if '\n' in s or EXC.search(s):
        lines = [l for l in s.splitlines() if l.strip() and not re.fullmatch(r'\s*[\^~]+\s*', l)]
        if lines and EXC.search(lines[-1]):
            last = lines[-1]
            m = EXC.search(last)
            vis = m.group(1) + m.group(2)
            full = next((k for k in KNOWN if k.endswith(vis)), vis)
            s = full + last[m.end(2):]
        elif lines:
            s = lines[-1].strip()
    return s


def norm(x):
    if isinstance(x, str):
        return norm_text(x)
    if isinstance(x, list):
        return [norm(v) for v in x]
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    return x


def diffs(a, b, path=''):
    if type(a) is not type(b):
        return [path]
    if isinstance(a, dict):
        return [p for k in sorted(set(a) | set(b)) for p in (diffs(a.get(k), b.get(k), f'{path}.{k}') if k in a and k in b else [f'{path}.{k}'])]
    if isinstance(a, list):
        return [f'{path}[len]'] if len(a) != len(b) else [p for i, (x, y) in enumerate(zip(a, b)) for p in diffs(x, y, f'{path}[{i}]')]
    return [] if a == b else [path]


def compare(raw_a, raw_b):
    a, b = json.loads(raw_a), json.loads(raw_b)
    rd, sd = diffs(a, b), diffs(norm(a), norm(b))
    return dict(raw_equal=raw_a == raw_b, raw_field_differences=len(rd), semantic_equal=not sd, semantic_differences=sd[:20],
                raw_only_fields=sorted(set(rd) - set(sd))[:40])


def fresh(files, cmd, out_rel):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / 'copy'
        for f in files:
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d / f)
        subprocess.run(['git', 'init', '-q', str(d)], check=True)
        env = {k: v for k, v in os.environ.items() if k not in ('SCRATCH', 'PYTHONPATH')}
        p = subprocess.run([sys.executable, '-m', *cmd], cwd=d, capture_output=True, text=True, env=env, timeout=3600)
        assert p.returncode == 0, p.stderr[-500:]
        return (d / out_rel).read_bytes()


def find_strings(x, pred, path=''):
    if isinstance(x, str):
        return [path] if pred(x) else []
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in find_strings(v, pred, f'{path}.{k}')]
    if isinstance(x, list):
        return [p for i, v in enumerate(x) for p in find_strings(v, pred, f'{path}[{i}]')]
    return []


def get_set(obj, path, fn):
    parts = re.findall(r'\.([^.\[]+)|\[(\d+)\]', path)
    cur = obj
    for k, i in parts[:-1]:
        cur = cur[k] if k else cur[int(i)]
    k, i = parts[-1]
    key = k if k else int(i)
    cur[key] = fn(cur[key])


def perturb(raw, name):
    """the four perturbations on a copy of a stored result; returns {test: (changed raw, expected semantic equality)}"""
    obj = json.loads(raw)
    out = {}
    tmp_paths = find_strings(obj, lambda s: bool(TMP.search(s)))
    if tmp_paths:
        o = copy.deepcopy(obj)
        for p in tmp_paths:
            get_set(o, p, lambda s: re.sub(r'tmp\w+', 'tmpZZZZ9999', s))
        out['temporary path changed'] = (o, True)
    else:
        o = copy.deepcopy(obj)
        p = find_strings(o, lambda s: 'Error' in s)[0]
        get_set(o, p, lambda s: s + " (in /private/var/folders/xx/T/tmpZZZZ9999/f1/x.py)")
        q = copy.deepcopy(obj)
        get_set(q, p, lambda s: s + " (in /private/var/folders/yy/T/tmpAAAA0000/f1/x.py)")
        obj, out['temporary path changed'] = q, (o, True)
    o = copy.deepcopy(obj)
    sug = find_strings(o, lambda s: bool(SUGGEST.search(s)))
    if sug:
        get_set(o, sug[0], lambda s: SUGGEST.sub('', s))
    else:
        p = find_strings(o, lambda s: 'No module named' in s or 'Error' in s)[0]
        get_set(o, p, lambda s: "    ^^^^^^^^\n" + s + ". Did you mean: 'verify_certificate_v7'?")
    out['Python diagnostic suffix added or removed'] = (o, True)
    o = copy.deepcopy(obj)
    ids = find_strings(o, lambda s: bool(re.search(r'random3__\d+_\d+', s)))
    get_set(o, ids[0], lambda s: re.sub(r'random3__(\d+)_(\d+)', lambda m: f'random3__{m.group(1)}_{int(m.group(2)) + 1}', s, count=1))
    out['input ID changed'] = (o, False)
    o = copy.deepcopy(obj)
    def bump_rc(x):
        if isinstance(x, dict):
            if 'rc' in x and isinstance(x['rc'], int):
                x['rc'] = x['rc'] + 1
                return True
            return any(bump_rc(v) for v in x.values())
        if isinstance(x, list):
            return any(bump_rc(v) for v in x)
        return False
    assert bump_rc(o)
    out['exit status changed'] = (o, False)
    base = json.dumps(obj, indent=1)
    res = {}
    for t, (o, exp) in out.items():
        c = compare(base, json.dumps(o, indent=1))
        res[t] = dict(raw_equal=c['raw_equal'], semantic_equal=c['semantic_equal'], expected_semantic_equal=exp,
                      as_expected=(c['semantic_equal'] == exp) and not c['raw_equal'], semantic_differences=c['semantic_differences'][:3])
    return res


def main():
    i03 = json.loads(I22_03.read_bytes())
    stored03, stored11 = I22_03.read_bytes(), I22_11.read_bytes()
    new03 = fresh(i03['dependencies'], ['experiments.claude_i22_03_rup_portable', 'run'], I22_03)
    new11 = fresh(['experiments/claude_i22_11_dependency_omission.py', *H22_11_DEPS], ['experiments.claude_i22_11_dependency_omission'], I22_11)
    rerun = {'I22-03': compare(stored03, new03), 'I22-11': compare(stored11, new11)}
    tests = {'I22-03': perturb(stored03, 'I22-03'), 'I22-11': perturb(stored11, 'I22-11')}
    assert all(v['as_expected'] for t in tests.values() for v in t.values()), tests
    assert I22_03.read_bytes() == stored03 and I22_11.read_bytes() == stored11
    summ = dict(rerun={k: {f: v[f] for f in ('raw_equal', 'raw_field_differences', 'semantic_equal')} for k, v in rerun.items()},
                raw_only_fields={k: v['raw_only_fields'] for k, v in rerun.items()},
                semantic_differences={k: v['semantic_differences'] for k, v in rerun.items()},
                tests={k: {t: (v['raw_equal'], v['semantic_equal'], v['as_expected']) for t, v in d.items()} for k, d in tests.items()},
                stored_results_untouched=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'compare.json').write_text(json.dumps(dict(summary=summ, rerun=rerun, tests=tests,
                                                     normalisation=dict(paths=[TMP.pattern, ROOT.pattern, PY.pattern], suggestion=SUGGEST.pattern,
                                                                        exception_line=EXC.pattern, known_exception_names=list(KNOWN))), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
