"""Check the K26-06 reader with the recorded working files and K26-05 history only."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import os
import shutil
import subprocess
import sys

assert __debug__
root = Path("experiments/results")
refs = root / "k26-05-history-refs"
trace = json.loads((root / "k26-07-tests/reads.json").read_bytes())
assert len(trace["files"]) == len(set(trace["files"])) == 56
with (refs / "references.csv").open(newline="") as f:
    rows = list(csv.DictReader(f, strict=True))
assert sorted(r["rev"] + ":" + r["path"] for r in rows) == sorted(trace["revisions"])
assert len(rows) == 14


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


commits, trees, blobs = set(), set(), {}
for r in rows:
    rev, path = r["commit"], Path(r["path"])
    assert git("rev-parse", r["rev"]) == rev
    commits.add(rev)
    for p in path.parents:
        trees.add(git("rev-parse", rev + (":" + str(p) if p.parts else "^{tree}")))
    blob = git("rev-parse", rev + ":" + str(path))
    data = subprocess.check_output(["git", "cat-file", "blob", blob])
    assert blob == r["blob"] and sha256(data).hexdigest() == r["sha256"]
    assert len(data) == int(r["size"])
    blobs[blob] = len(data)

objects = sorted(commits | trees | blobs.keys())
counts = dict(commit=len(commits), tree=len(trees), blob=len(blobs))
assert counts == {"commit": 8, "tree": 32, "blob": 13} and len(objects) == 53
assert sum(blobs.values()) == 165782
assert all(git("cat-file", "-t", obj) == kind for kind, group in zip(counts, (commits, trees, blobs))
           for obj in group)
reader = "experiments.claude_k26_06_reader"


def report(cwd, args, extra):
    p = subprocess.run([sys.executable, "-B", "-m", reader, *args], cwd=cwd,
                       env={**os.environ, **extra}, capture_output=True, text=True)
    assert not p.stderr
    return p.returncode, p.stdout.splitlines()[1:]


with TemporaryDirectory() as tmp:
    work = Path(tmp) / "work"
    history = Path(tmp) / "history.git"
    for name in trace["files"]:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(name, path)
    comp = Path(tmp) / "complete"
    shutil.copytree(root / "i26-07-corrected-tables", comp)
    for name in ("tables.json", "changes.csv"):
        shutil.copyfile(root / "k26-01-complete-changes" / name, comp / name)
    git("init", "--bare", "-q", str(history))
    pack = subprocess.check_output(["git", "pack-objects", "--stdout"], input=("\n".join(objects) + "\n").encode())
    subprocess.run(["git", "--git-dir", str(history), "unpack-objects", "-q"], input=pack, check=True)
    assert sorted(git("--git-dir", str(history), "cat-file", "--batch-all-objects",
                      "--batch-check=%(objectname)").splitlines()) == objects
    exits = {}
    for kind, args, want in (("original", [], 4), ("companion", ["--tables", str(comp)], 0)):
        full = report(".", args, {})
        small = report(work, args, {"GIT_DIR": str(history)})
        assert small == full and full[0] == want
        exits[kind] = small[0]
    sizes = {f: (work / f).stat().st_size for f in trace["files"]}
    ids = {f: git("hash-object", str(work / f)) for f in sizes}
    overlap = {f: sizes[f] for f, oid in ids.items() if oid in blobs}
    contents = {**blobs, **{oid: sizes[f] for f, oid in ids.items()}}
    repeated = sorted(f for f, oid in ids.items() if list(ids.values()).count(oid) > 1)
    assert len(set(ids.values())) == 55 and len(overlap) == 8
    assert len(contents) == 60 and sum(contents.values()) == 2855842

print(json.dumps(dict(historical_reads=len(rows), objects=counts, distinct_blob_bytes=sum(blobs.values()),
                      working_files=len(sizes), working_file_bytes=sum(sizes.values()),
                      unique_contents=len(contents), unique_content_bytes=sum(contents.values()),
                      repeated_working_files=repeated,
                      working_files_matching_history=overlap, exits=exits,
                      reader_outputs_equal=True), indent=2, sort_keys=True))
