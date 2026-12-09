"""Timer-safe monkeypatching for code that runs inside trial() / run_slice().

trial() and V93.run_slice() stop a computation by raising from a SIGPROF
handler. If the signal arrives between 'set attribute' and 'restore
attribute' in a context manager's __exit__ -- before the restore runs -- the
patch leaks into every later call. (Observed in W37: after a timeout inside
W13.installed(), V74.find_pass stayed patched; later guard calls silently
returned False.) `patched` sets and restores with SIGPROF blocked, so the
pending signal is delivered after the restore.

Written by Opus (Claude Opus 5.5) after W37.
"""
from contextlib import contextmanager
import signal


@contextmanager
def patched(obj, attr, value):
    old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGPROF})
    try:
        saved = getattr(obj, attr)
        setattr(obj, attr, value)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
    try:
        yield saved
    finally:
        old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGPROF})
        try:
            setattr(obj, attr, saved)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
