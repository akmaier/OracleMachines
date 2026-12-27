"""Replay the submitted A27-08 ledger with and without its current Git tree."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

assert __debug__
rev = "c13325609864634cdd907494d59ff5683966b810"
r = Path("experiments/results")
d = json.loads((r / "a27-08-ledger/dependencies.json").read_bytes())
files = d["files"]
assert len(files) == 108 and len(d["revisions"]) == 38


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
# A27-04 enumerates HEAD under experiments even though no HEAD paths appear in the trace.
trees = {line.split()[2] for line in git("ls-tree", "-r", "-t", rev, "--", "experiments").splitlines()
         if line.split()[1] == "tree"}
extra = (trees | {rev, git("rev-parse", rev + "^{tree}")}) - set(objects)
results = {}
with TemporaryDirectory() as tmp:
    work = Path(tmp) / "reader copy"
    db = Path(tmp) / "history.git"
    git("init", "--bare", "-q", str(db))
    for name in files:
        dest = work / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(name, dest)

    def verify_files():
        assert {str(p.relative_to(work)): dict(bytes=p.stat().st_size, sha256=sha256(p.read_bytes()).hexdigest())
                for p in work.rglob("*") if p.is_file()} == files

    def add(ids):
        data = ("\n".join(sorted(ids)) + "\n").encode()
        pack = subprocess.check_output(["git", "pack-objects", "--stdout"], input=data)
        subprocess.run(["git", "--git-dir", str(db), "index-pack", "--stdin"], input=pack,
                       stdout=subprocess.PIPE, check=True)

    def replay(name, expected):
        verify_files()
        env = dict(os.environ, GIT_DIR=str(db), PYTHONPATH="", GIT_NO_LAZY_FETCH="1")
        proc = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_a27_08_ledger", "--check"],
                              cwd=work, env=env, text=True, capture_output=True)
        lines = proc.stdout.strip().splitlines()
        assert len(lines) == 8 and lines[0].endswith("identical to the committed ledger"), (lines, proc.stderr)
        failed = [s.split(": exit ")[0] for s in lines[1:] if ": exit 0 " not in s]
        results[name] = dict(exit=proc.returncode, failed=failed, ledger_identical=True)
        print(name, results[name], file=sys.stderr, flush=True)
        assert failed == expected and proc.returncode == int(bool(expected)), lines
        verify_files()

    add(objects)
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)
    replay("historical_objects_only", ["A27-04 links"])
    add(extra)
    (db / "HEAD").write_text(rev + "\n")
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects) | extra
    replay("with_reviewed_head_and_trees", [])
print(json.dumps(dict(working_files=len(files), working_bytes=sum(v["bytes"] for v in files.values()),
                      historical_objects=Counter(objects.values()), traced_references=len(d["revisions"]),
                      reviewed_head=rev, distinct_experiments_trees=len(trees), added_objects=len(extra),
                      results=results), sort_keys=True, indent=2))
