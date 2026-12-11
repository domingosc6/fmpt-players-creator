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
FM27_DIR = os.path.join(ROOT, "..", "FM 27 converted files")
FM26_DIR = os.path.join(ROOT, "..", "fm_26_xml_files")
STATUS = os.path.join(ROOT, "legends", "fm27_status.csv")
os.environ.setdefault("FMPT_QUIET", "1")


def fm27_file(country):
    return os.path.join(FM27_DIR, "FMPT Legends - %s - target2026.xml" % country)


def need(path):
    if not os.path.exists(path):
        pytest.skip("not on this machine: %s" % os.path.basename(path))
    return path
