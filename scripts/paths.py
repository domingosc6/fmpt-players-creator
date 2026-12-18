"""Where the country files are, for every script: worked out from this repository's
own place on the disk, so nothing names one person's folders.

By default both folders sit next to the repository:
    <parent>/FM 27 converted files/    the FM27 files (old/ and backup/ inside)
    <parent>/fm_26_xml_files/          the FM26 files they were converted from
Kept somewhere else? Set FM27_FILES_DIR / FM26_FILES_DIR."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")


def fm27_dir():
    return os.environ.get("FM27_FILES_DIR") or os.path.join(os.path.dirname(ROOT), "FM 27 converted files")


def fm26_dir():
    return os.environ.get("FM26_FILES_DIR") or os.path.join(os.path.dirname(ROOT), "fm_26_xml_files")


def refuse_old(path):
    """Stop a script given a file inside the FM27 old/ folder: those are the unfixed
    copies, never written (CLAUDE.md §0)."""
    old = os.path.normcase(os.path.join(os.path.abspath(fm27_dir()), "old")) + os.sep
    if os.path.normcase(os.path.abspath(path)).startswith(old):
        raise SystemExit("refusing %s: the files in old/ are the unfixed copies and are never written" % path)


def fm27_file(country):
    return os.path.join(fm27_dir(), "FMPT Legends - %s - target2026.xml" % country)


def fm27_countries():
    """Every country with an FM27 file, from the file names."""
    import re
    return sorted(m.group(1) for f in os.listdir(fm27_dir())
                  for m in [re.match(r"FMPT Legends - (.+) - target2026\.xml$", f)] if m)


def fm26_file(country):
    return os.path.join(fm26_dir(), "FMPT Legends - %s - Squads.xml" % country)
