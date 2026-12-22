"""The guards behind the hard rules in CLAUDE.md §2 (rules layer)."""
import importlib.util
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


def guard():
    spec = importlib.util.spec_from_file_location("guard", os.path.join(ROOT, ".claude", "hooks", "guard.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("cmd", [
    "grep -n 'def ' scripts/fm27_fix.py",
    'grep -nE "a|b;c" scripts/fm27_fix.py | head -20',
    "cd /c/repo && cat scripts/fm27_finish.py 2>&1 | wc -l",
    "sed -n '1,40p' scripts/fm27_purple.py; ls tests",
    "git diff -- scripts/fm27_fix.py",
    "git -C /c/repo log --oneline scripts/fm27_fix.py",
    "py -X utf8 -m py_compile scripts/fm27_fix.py",
    "Get-Content scripts\\fm27_fix.py -TotalCount 5",
    "py -X utf8 scripts/legends_index.py",
])
def test_reading_a_writer_script_does_not_ask(cmd):
    g = guard()
    assert not g.runs(g.WRITERS, cmd)


@pytest.mark.parametrize("cmd", [
    "py -X utf8 scripts/fm27_fix.py x.xml",
    'py -X utf8 "scripts/fm27_fix.py" x.xml',
    "FMPT_QUIET=1 py scripts\\fm27_purple.py Spain",
    "./scripts/fm27_finish.py Spain",
    "& py scripts/fm27_finish.py Spain",
    "grep x scripts/fm27_fix.py; py scripts/fm27_fix.py x.xml",
    "cat a.txt\npy scripts/fm27_finish.py Spain",
    "for c in Spain Italy; do py scripts/fm27_finish.py $c; done",
    "bash -c 'cd x; py scripts/fm27_finish.py Spain'",
    "echo $(py scripts/fm27_finish.py Spain)",
    "ls scripts/fm27_finish.py | xargs py",
    "cat scripts/fm27_finish.py | py -",
])
def test_running_a_writer_script_still_asks(cmd):
    g = guard()
    assert g.runs(g.WRITERS, cmd)


@pytest.mark.parametrize("cmd,asks", [("cat scripts/fm27_fix.py", False), ("py scripts/fm27_fix.py x.xml", True)])
def test_the_guard_hook_end_to_end(cmd, asks):
    ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": cmd}}
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, ".claude", "hooks", "guard.py")],
                       input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and "guard hook error" not in r.stdout
    assert ('"ask"' in r.stdout) == asks
