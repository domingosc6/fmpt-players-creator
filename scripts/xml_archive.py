"""Pack the main XML files of every edition into one password-protected zip,
archive/fmpt-legends-xml.zip, with one folder per edition inside.

    py -X utf8 scripts/xml_archive.py            build it (asks for the password twice)
    py -X utf8 scripts/xml_archive.py --test     open every file in it with the password
    py -X utf8 scripts/xml_archive.py --list     what would go in, nothing written

The repository is public, so the zip is encrypted with AES-256. 7-Zip itself asks
for the password: it is never an argument, never stored, and never seen by this
script. Anyone can download the zip and try passwords on it for as long as they
like, so use a long one. File names and sizes stay readable without the password.

Needs 7-Zip, to build and to open (Windows Explorer cannot open AES zips reliably).
Older editions go in by themselves once their folder exists (EDITIONS below).
Only the main country files are taken: no backup/, no old/, no probes."""
import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile

import paths

ARCHIVE = os.path.join(paths.ROOT, "archive", "fmpt-legends-xml.zip")
MANIFEST = os.path.join(paths.ROOT, "archive", "contents.csv")
GITHUB_LIMIT = 100 * 1024 * 1024          # GitHub refuses a bigger file
AES = 99                                  # the zip method number of an AES entry


def editions():
    """[(edition, folder, file name pattern)], oldest first."""
    older = [("FM%d" % n, os.path.join(paths.ROOT, "FM %d XML Files" % n), r"FMPT Legends.*\.xml$")
             for n in (17, 18, 19, 24)]
    return older + [("FM26", paths.fm26_dir(), r"FMPT Legends - .+ - Squads\.xml$"),
                    ("FM27", paths.fm27_dir(), r"FMPT Legends - .+ - target2026\.xml$")]


def main_files(eds=None):
    """[(edition, path)] of every main file on this machine, top level of each folder only."""
    out = []
    for ed, folder, pat in eds or editions():
        if os.path.isdir(folder):
            out += [(ed, os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if re.match(pat, f)]
    return out


def problems(path):
    """Why this zip must not be committed ([] when it may): each file in it has to
    be AES encrypted, and the zip has to fit in GitHub. Needs no password."""
    bad = []
    if os.path.getsize(path) >= GITHUB_LIMIT:
        bad.append("the zip is over GitHub's 100 MB limit for one file")
    with zipfile.ZipFile(path) as z:
        entries = [i for i in z.infolist() if not i.is_dir()]
    if not entries:
        bad.append("the zip is empty")
    bad += ["not encrypted: %s" % i.filename for i in entries
            if not (i.flag_bits & 1 and i.compress_type == AES)]
    return bad


def seven_zip():
    exe = shutil.which("7z") or shutil.which("7zz")
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        cand = os.path.join(base, "7-Zip", "7z.exe") if base else ""
        if not exe and os.path.isfile(cand):
            exe = cand
    if not exe:
        raise SystemExit("7-Zip not found: install it from 7-zip.org")
    return exe


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def build(files, archive=ARCHIVE, manifest=MANIFEST, stdin=lambda: None):
    stage = os.path.join(paths.WORK, "xml_archive")
    tmp = os.path.join(paths.WORK, "xml_archive.zip")
    shutil.rmtree(stage, ignore_errors=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    want, rows = {}, []
    for ed, src in files:
        dst = os.path.join(stage, ed, os.path.basename(src))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            os.link(src, dst)             # same disk: no copy of 2 GB
        except OSError:
            shutil.copyfile(src, dst)
        want["%s/%s" % (ed, os.path.basename(src))] = os.path.getsize(src)
        rows.append([ed, os.path.basename(src), os.path.getsize(src), sha256(src)])
    try:
        # LZMA keeps the zip small enough for GitHub; -p with no value makes 7-Zip ask
        r = subprocess.run([seven_zip(), "a", "-tzip", "-mm=LZMA", "-mx=5", "-mem=AES256", "-p",
                            tmp, "*"], cwd=stage, stdin=stdin())
        if r.returncode:
            raise SystemExit("7-Zip stopped with code %d: the archive was not changed" % r.returncode)
        bad = problems(tmp)
        with zipfile.ZipFile(tmp) as z:
            got = {i.filename: i.file_size for i in z.infolist() if not i.is_dir()}
        if got != want:
            bad.append("the files in the zip are not the ones asked for")
        if bad:
            raise SystemExit("the archive was not changed:\n  " + "\n  ".join(bad))
        # 7-Zip asks only once when packing: a typo there would lock everyone out.
        # No -p here: on a test it would mean an empty password, not "ask"
        print("\nThe same password again, to check the zip opens with it.", flush=True)
        if subprocess.run([seven_zip(), "t", "-bse0", tmp], stdin=stdin()).returncode:
            raise SystemExit("the zip does not open with that password: the archive was not changed")
        os.makedirs(os.path.dirname(archive), exist_ok=True)
        os.replace(tmp, archive)
        with open(manifest, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["edition", "file", "bytes", "sha256"])
            w.writerows(rows)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        if os.path.exists(tmp):
            os.remove(tmp)
    print("%s: %d files, %.1f MB" % (archive, len(rows), os.path.getsize(archive) / 1048576))


def main():
    if "--test" in sys.argv:
        raise SystemExit(subprocess.run([seven_zip(), "t", ARCHIVE]).returncode)
    files = main_files()
    for ed, folder, _ in editions():
        n = sum(1 for e, _ in files if e == ed)
        print("%s: %s" % (ed, "%d files" % n if n else "no files (looked in %s)" % folder))
    if not files:
        raise SystemExit("nothing to archive")
    if "--list" not in sys.argv:
        import writer_lock
        writer_lock.hold("xml_archive")   # no country file may change while it is packed
        build(files)


if __name__ == "__main__":
    main()
