"""The guards behind the hard rules in CLAUDE.md §2 (rules layer)."""
import json
import os
import subprocess
import sys

import pytest
from conftest import ROOT

import commit_msg_check
import paths
import writer_lock


def test_commit_message_with_an_emoji_is_refused():
    assert commit_msg_check.emojis("feat: fixes \U0001F680 done")
    assert commit_msg_check.emojis("done ✅")
    assert not commit_msg_check.emojis("feat(fm27): repairs run on all 33 country files\n\n"
                                       "Co-Authored-By: Claude <noreply@anthropic.com>")
    assert not commit_msg_check.emojis("plain text\n# \U0001F680 in a comment line")


def test_files_in_old_are_refused(monkeypatch, tmp_path):
    monkeypatch.setenv("FM27_FILES_DIR", str(tmp_path))
    with pytest.raises(SystemExit):
        paths.refuse_old(str(tmp_path / "old" / "FMPT Legends - Italy - target2026 - unfixed.xml"))
    paths.refuse_old(str(tmp_path / "FMPT Legends - Italy - target2026.xml"))
    paths.refuse_old(str(tmp_path / "older" / "x.xml"))


def test_one_writer_at_a_time(monkeypatch, tmp_path):
    lock = tmp_path / ".writer.lock"
    monkeypatch.setattr(writer_lock, "LOCK", str(lock))
    monkeypatch.delenv(writer_lock.ENV, raising=False)
    # a live holder: this test process itself, under another name
    lock.write_text(json.dumps({"pid": os.getpid(), "name": "fm27_fix", "since": "now"}))
    with pytest.raises(SystemExit) as e:
        writer_lock.hold("fm27_repair")
    assert "fm27_fix" in str(e.value)
    # a stale holder (no such process) is taken over
    lock.write_text(json.dumps({"pid": 2 ** 22 + 12345, "name": "crashed", "since": "then"}))
    writer_lock.hold("fm27_repair")
    assert json.loads(lock.read_text())["name"] == "fm27_repair"
    assert os.environ[writer_lock.ENV] == "fm27_repair"
    writer_lock._release()
    assert not lock.exists()


def test_a_child_of_a_writer_does_not_lock_again(monkeypatch, tmp_path):
    monkeypatch.setattr(writer_lock, "LOCK", str(tmp_path / ".writer.lock"))
    monkeypatch.setenv(writer_lock.ENV, "fm27_purple")
    writer_lock.hold("the creator")
    assert not (tmp_path / ".writer.lock").exists()


@pytest.mark.parametrize("cmd", ["plan", "xml"])
def test_part2_is_not_rerun_without_saying_so(cmd):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "scripts", "fm27_part2.py"), cmd, "Spain"],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT,
                       env=dict(os.environ, FMPT_WRITER_LOCK="test"))
    assert r.returncode != 0 and "--rerun" in r.stderr
