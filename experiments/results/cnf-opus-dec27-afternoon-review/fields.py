"""Replay the D27 field reader in isolation on a valid archive and three altered copies."""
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
d = json.loads((r / "d27-02-types/manifest.json").read_bytes())
files = d["files"]
assert len(files) == 158 and len(d["revisions"]) == 14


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

    cases = ("complete", "missing_total", "absent_source", "absent_source_and_changed_report")

    def verify(case):
        root = Path(tmp) / case
        shutil.copytree(work, root)
        if case == "missing_total":
            target = root / r / "b27-06-receipts/summary.json"
            data = json.loads(target.read_bytes())
            assert data["levels"][2]["kept"].pop("total") == 213
            target.write_text(json.dumps(data))
        if case.startswith("absent_source"):
            (root / r / "c27-04-selected/summary.json").unlink()
        if case.endswith("changed_report"):
            saved = root / r / "c27-08-report/report.md"
            old = "| checked originals | 312 | 169 | 143 |"
            text = saved.read_text()
            assert text.count(old) == 1
            saved.write_text(text.replace(old, old.replace("312", "313")))
        before = manifest(root)
        proc = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_d27_02_types", "--check"],
                              cwd=root, env=env, text=True, capture_output=True)
        assert before == manifest(root) and not proc.stderr
        lines = proc.stdout.splitlines()
        assert lines[-1].startswith("D27-02 final status: exit ")
        required = 0 if case == "complete" else 2 if case == "absent_source" else 1
        print(case, proc.returncode, file=sys.stderr, flush=True)
        return dict(exit=proc.returncode, required=required, files=len(before), lines=lines)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(cases, pool.map(verify, cases)))
    assert not (db / "index").exists()
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)
    assert results["complete"]["exit"] == 0 and results["missing_total"]["exit"] == 1
    assert "levels[2].kept.total" in str(results["missing_total"]["lines"])
print(json.dumps(dict(working_bytes=sum(v["bytes"] for v in files.values()),
                      historical_objects=Counter(objects.values()), traced_references=len(d["revisions"]),
                      saved_edit_visible=results[cases[-2]]["lines"] != results[cases[-1]]["lines"],
                      cases=results), sort_keys=True, indent=2))
