"""Verify the C27 reader and its status reporting on copies of the saved records."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

assert __debug__
r = Path("experiments/results")
d = json.loads((r / "c27-08-report/manifest.json").read_bytes())
files = d["files"]
assert len(files) == 155 and len(d["revisions"]) == 14


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


objects = {}
for ref in d["revisions"]:
    commit, path = ref.split(":", 1)
    objects[git("rev-parse", commit)] = "commit"
    objects[git("rev-parse", commit + "^{tree}")] = "tree"
    for parent in Path(path).parents:
        if parent.parts:
            objects[git("rev-parse", commit + ":" + str(parent))] = "tree"
    obj = git("rev-parse", ref)
    objects[obj] = git("cat-file", "-t", obj)
assert Counter(objects.values()) == {"commit": 8, "tree": 32, "blob": 13}
# Supply no HEAD commit, index, working-tree dependencies or object alternates from this checkout.
def manifest(root):
    data = {}
    for p in root.rglob("*"):
        if p.is_file():
            b = p.read_bytes()
            data[str(p.relative_to(root))] = dict(bytes=len(b), blob=sha1(b"blob %d\0" % len(b) + b).hexdigest())
    return data


with TemporaryDirectory() as tmp:
    work = Path(tmp) / "reader copy"
    db = Path(tmp) / "history.git"
    git("init", "--bare", "-q", str(db))
    for name in files:
        dest = work / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(name, dest)
    assert manifest(work) == files
    pack = subprocess.check_output(["git", "pack-objects", "--stdout"], input=("\n".join(sorted(objects))+"\n").encode())
    subprocess.run(["git", "--git-dir", str(db), "index-pack", "--stdin"], input=pack,
                   stdout=subprocess.PIPE, check=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON"))}
    env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH="1")
    assert not (db / "index").exists()
    assert subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=work, env=env).returncode
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)

    from concurrent.futures import ThreadPoolExecutor

    name = "experiments/results/b27-06-receipts/summary.json"
    baseline = json.loads((r / "c27-08-report/missing_summary.json").read_bytes())["results"]
    cases = ("complete", "omitted", "missing_total", "changed_split")

    def verify(case):
        root = Path(tmp) / case
        shutil.copytree(work, root)
        target = root / name
        summary = json.loads(target.read_bytes())
        kept = summary["levels"][2]["kept"]
        assert kept == {"total": 213, "SAT": 123, "UNSAT": 90}
        if case == "omitted":
            target.unlink()
        elif case == "missing_total":
            del kept["total"]
            target.write_text(json.dumps(summary))
        elif case == "changed_split":
            kept.update(SAT=90, UNSAT=123)
            target.write_text(json.dumps(summary))
        before = manifest(root)
        proc = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_c27_08_report", "--check"],
                              cwd=root, env=env, text=True, capture_output=True)
        assert before == manifest(root)
        lines = [s for s in proc.stdout.splitlines() if not s.startswith("   ")]
        if case in cases[:2]:
            ref = baseline["complete" if case == "complete" else "b27-06-receipts/summary.json omitted"]
            assert lines == ref["lines"] and not proc.stderr
            assert proc.returncode == ref["exit"] == (0 if case == "complete" else 2)
        else:
            assert proc.returncode == 1
        tail = (proc.stderr.strip().splitlines() or [""])[-1]
        record = dict(exit=proc.returncode, files=len(before), traceback="Traceback" in proc.stderr,
                      last_error=tail, lines=lines)
        print(case, proc.returncode, tail, flush=True, file=sys.stderr)
        return record

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(cases, pool.map(verify, cases)))
    assert not (db / "index").exists()
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)
print(json.dumps(dict(working_bytes=sum(v["bytes"] for v in files.values()),
                      historical_objects=Counter(objects.values()), traced_references=len(d["revisions"]),
                      file=name, cases=results), sort_keys=True, indent=2))
