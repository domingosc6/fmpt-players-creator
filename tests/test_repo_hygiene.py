"""The repository is public (CLAUDE.md §0): nothing private goes into git, and the
id ledger only ever grows. Rules layer: runs in the pre-commit hook and in CI."""
import json
import os
import re
import subprocess

import pytest
from conftest import ROOT

GOOGLE_ID = re.compile(r"(?<![A-Za-z0-9_-])(1[A-Za-z0-9_-]{43}|0B[A-Za-z0-9_-]{26})(?![A-Za-z0-9_-])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_OK = ("users.noreply.github.com", "example.com", "anthropic.com")
DATA = (".xml", ".fmf", ".dat", ".xlsx", ".pickle", ".pkl", ".bin", ".gz")
DATA_OK = {"creator/template.xml"}
PACKED = (".zip", ".7z", ".rar", ".tar", ".tgz")
ARCHIVE = "archive/fmpt-legends-xml.zip"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def tracked():
    out = git("ls-files", "-co", "--exclude-standard").stdout.splitlines()
    return [f for f in out if os.path.isfile(os.path.join(ROOT, f))]


def text_of(f):
    with open(os.path.join(ROOT, f), "rb") as fh:
        raw = fh.read()
    return None if b"\0" in raw[:4096] else raw.decode("utf-8", "ignore")


def test_no_spreadsheet_or_drive_ids():
    hits = []
    for f in tracked():
        s = text_of(f)
        if s is None:
            continue
        hits += ["%s: %s" % (f, m) for m in GOOGLE_ID.findall(s) if not m.isdigit()]
    assert not hits, "spreadsheet ids belong in work/squad_sheet_ids.json or CLAUDE.local.md: %s" % hits


def test_no_personal_emails():
    hits = []
    for f in tracked():
        s = text_of(f)
        if s is None:
            continue
        hits += ["%s: %s" % (f, m) for m in EMAIL.findall(s) if not m.lower().endswith(EMAIL_OK)]
    assert not hits, hits


def test_no_fm_data_or_work_files():
    bad = [f for f in tracked() if f.startswith("work/") or f == "CLAUDE.local.md"
           or f == ".claude/settings.local.json"
           or (f.lower().endswith(DATA) and f not in DATA_OK and not f.startswith("tests/fixtures/"))]
    assert not bad, bad


def test_the_only_archive_is_the_encrypted_one():
    """The XML archive (user, 2026-12-23) is the one packed file in the public repo,
    and nothing in it may be readable without the password."""
    import xml_archive
    packed = [f for f in tracked() if f.lower().endswith(PACKED)]
    assert set(packed) <= {ARCHIVE}, packed
    for f in packed:
        assert not xml_archive.problems(os.path.join(ROOT, f))


def test_an_unencrypted_archive_is_refused(tmp_path):
    import zipfile
    import xml_archive
    p = tmp_path / "plain.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("FM27/a.xml", "<record/>")
    assert xml_archive.problems(p) == ["not encrypted: FM27/a.xml"]
    with zipfile.ZipFile(p, "w"):
        pass
    assert xml_archive.problems(p) == ["the zip is empty"]


def test_no_hardcoded_install_paths():
    """The Steam library and the Python interpreter are found by creator/fm26_install.py."""
    pat = re.compile(r"steamapps|/opt/homebrew")
    bad = [f for f in tracked() if f.endswith(".py") and f not in ("creator/fm26_install.py",
                                                                   "tests/test_repo_hygiene.py")
           and pat.search(text_of(f) or "")]
    assert not bad, bad


def ledger(rev):
    r = git("show", "%s:creator/ids.json" % rev)
    return json.loads(r.stdout) if r.returncode == 0 else None


@pytest.mark.parametrize("rev", ["HEAD", "HEAD~1"])
def test_id_ledger_only_grows(rev):
    """creator/ids.json is never regenerated: one ledger, every id it ever gave stays."""
    old = ledger(rev)
    if old is None:
        pytest.skip("no %s in this checkout" % rev)
    new = json.load(open(os.path.join(ROOT, "creator", "ids.json"), encoding="utf-8"))
    if rev == "HEAD~1":                       # compare the last commit with the one before
        new = ledger("HEAD")
    lost_keys = [k for k, v in old.get("by_key", {}).items() if new.get("by_key", {}).get(k) != v]
    lost_ids = set(old.get("created", [])) - set(new.get("created", []))
    lost_hi = set(old.get("used_hi", [])) - set(new.get("used_hi", []))
    lost_lo = set(old.get("used_lo", [])) - set(new.get("used_lo", []))
    assert not (lost_keys or lost_ids or lost_hi or lost_lo), (
        "creator/ids.json lost entries against %s (keys %d, ids %d, hi %d, lo %d): keep main's "
        "ledger and rebuild what was made with the other one" % (rev, len(lost_keys), len(lost_ids),
                                                                 len(lost_hi), len(lost_lo)))
