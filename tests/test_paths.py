"""Nothing in the repo names one person's folders (user, 2026-12-15)."""
import os, re, subprocess
import paths
from conftest import ROOT


def test_files_sit_next_to_the_repo_unless_told(monkeypatch):
    for v in ("FM27_FILES_DIR", "FM26_FILES_DIR"):
        monkeypatch.delenv(v, raising=False)
    assert os.path.dirname(paths.fm27_dir()) == os.path.dirname(paths.ROOT)
    assert os.path.dirname(paths.fm26_dir()) == os.path.dirname(paths.ROOT)
    monkeypatch.setenv("FM27_FILES_DIR", "elsewhere")
    assert paths.fm27_file("Italy") == os.path.join("elsewhere", "FMPT Legends - Italy - target2026.xml")


def test_no_script_names_a_personal_folder():
    mine = re.compile(r"[A-Za-z]:[\\/]+(DBC|Users)\b|/(Users|home)/\w+/")
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    hits = [f for f in out if f != "tests/test_paths.py" and os.path.isfile(os.path.join(ROOT, f))
            and mine.search(open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read())]
    assert out and not hits, hits
