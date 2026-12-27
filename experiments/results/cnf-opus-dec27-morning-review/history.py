"""Replay the B27-08 check with only the declared objects and test a missing summary."""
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
d = json.loads((r / "b27-08-record/dependencies.json").read_bytes())
files = d["files"]
assert len(files) == 130 and len(d["revisions"]) == 14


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

    def verify():
        before = manifest(work)
        proc = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_b27_08_record", "--check"],
                              cwd=work, env=env, text=True, capture_output=True)
        assert before == manifest(work)
        lines = [s for s in proc.stdout.splitlines() if not s.startswith(" ")]
        if "FileNotFoundError" in proc.stderr:
            assert name in proc.stderr
        result = dict(exit=proc.returncode, files=len(before), traceback="Traceback" in proc.stderr,
                      file_not_found="FileNotFoundError" in proc.stderr, lines=lines)
        print(result, file=sys.stderr, flush=True)
        return result

    name = "experiments/results/b27-06-receipts/summary.json"
    complete = verify()
    assert complete["exit"] == 0 and not complete["traceback"] and len(complete["lines"]) == 5
    (work / name).rename(Path(tmp) / "held-out.json")
    omitted = verify()
    assert omitted["exit"] != 0
print(json.dumps(dict(working_bytes=sum(v["bytes"] for v in files.values()),
                      historical_objects=Counter(objects.values()), traced_references=len(d["revisions"]),
                      all_declared=complete, omitted=name, without_summary=omitted), sort_keys=True, indent=2))
