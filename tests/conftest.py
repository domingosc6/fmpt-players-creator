"""Shared paths and markers. Three kinds of test:
  (plain)  rules - pure functions, no data, run everywhere (pre-commit, CI);
  data     needs the FM27 files / caches on this machine; skipped when absent;
  slow     whole-file checks, run by hand or after a country run.
py -X utf8 -m pytest            -> rules + data (skipping what is missing)
py -X utf8 -m pytest -m "not data" -> rules only (what CI and the hook run)"""
import os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "creator"), os.path.join(ROOT, "tests")]
import paths
FM27_DIR = paths.fm27_dir()
FM26_DIR = paths.fm26_dir()
STATUS = os.path.join(ROOT, "legends", "fm27_status.csv")
os.environ.setdefault("FMPT_QUIET", "1")


def fm27_file(country):
    return os.path.join(FM27_DIR, "FMPT Legends - %s - target2026.xml" % country)


def need(path):
    if not os.path.exists(path):
        pytest.skip("not on this machine: %s" % os.path.basename(path))
    return path


def pytest_collection_modifyitems(config, items):
    """The slow layer reads whole country files: never while a writer is running
    (CLAUDE.md §2). The writers hold work/.writer.lock (scripts/writer_lock.py)."""
    import writer_lock
    other = writer_lock.holder()
    if not other:
        return
    why = pytest.mark.skip(reason="a writer is running: %s (pid %s)" % (other.get("name"), other.get("pid")))
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(why)
