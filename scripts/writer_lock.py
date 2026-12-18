"""One writer of the shared state at a time (CLAUDE.md §2).

The creator, fm27_fix, fm27_purple, fm27_finish, fm27_repair, Part 2, the
delete-later pass and the Comparativo builders all touch creator/ids.json, the
names cache or a country file. Each takes this lock at the start of its run:

    import writer_lock
    writer_lock.hold("fm27_fix")

A second writer started while the first runs stops at once and says which one
holds the lock. The lock is a file, work/.writer.lock, holding the owner's pid
and name; it goes when the process ends. A lock left by a process that is no
longer running (a crash, a killed terminal) is taken over.

A writer started BY a writer (fm27_purple runs the creator) inherits the lock
through FMPT_WRITER_LOCK and does not take it again. The slow tests check the
same file and skip while a writer runs (tests/conftest.py).
"""
import atexit
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = os.path.join(ROOT, "work", ".writer.lock")
ENV = "FMPT_WRITER_LOCK"


def _alive(pid):
    if pid <= 0:
        return False
    if os.name == "nt":
        # os.kill(pid, 0) is not a probe on Windows: signal 0 is CTRL_C_EVENT
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259        # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def holder():
    """The running writer as {"pid", "name", "since"}, or None."""
    try:
        with open(LOCK, encoding="utf-8") as fh:
            info = json.load(fh)
    except (OSError, ValueError):
        return None
    return info if _alive(int(info.get("pid", 0))) else None


def _release():
    try:
        with open(LOCK, encoding="utf-8") as fh:
            mine = json.load(fh).get("pid") == os.getpid()
    except (OSError, ValueError):
        return
    if mine:
        try:
            os.remove(LOCK)
        except OSError:
            pass


def hold(name):
    """Take the lock for this process, or exit if another writer holds it."""
    if os.environ.get(ENV):
        return
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    info = {"pid": os.getpid(), "name": name, "since": time.strftime("%Y-%m-%d %H:%M:%S")}
    for _ in range(2):
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            other = holder()
            if other:
                sys.exit("%s: another writer is running - %s (pid %s, since %s). "
                         "Run writers one after another." % (name, other.get("name"), other.get("pid"),
                                                              other.get("since")))
            try:                                       # stale: its process is gone
                os.remove(LOCK)
            except OSError:
                pass
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(info, fh)
        os.environ[ENV] = name
        atexit.register(_release)
        return
    sys.exit("%s: could not take %s" % (name, LOCK))
