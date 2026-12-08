"""F86: list the repository files a module opens when run (Python audit hook on 'open').

Usage from the repository root:
  TRACE_OUT=opened.json python3 experiments/claude_f86_trace_opens.py experiments.claude_f82_certificate_replay
Imports served from __pycache__ appear as .pyc paths; F86 maps them back to their .py sources.
Written by Opus (Claude Opus 5.5) for todo.md task F86.
"""
import os, sys, json
root = os.getcwd()
opened = set()
def hook(event, args):
    if event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.path.abspath(os.fsdecode(args[0]))
        if p.startswith(root + os.sep):
            opened.add(os.path.relpath(p, root))
sys.addaudithook(hook)
import runpy
target = sys.argv[1]
argv = sys.argv[2:]
sys.argv = [target] + argv
try:
    runpy.run_module(target, run_name='__main__')
finally:
    with open(os.environ['TRACE_OUT'], 'w') as f:
        json.dump(sorted(opened), f, indent=0)
