"""Fill what a finished country file leaves out of a legend: the "fill" decisions of
legends/<country>_decisions.json, written into the FM27 file in place.

    py -X utf8 scripts/fm27_fill.py <Country> [--only UID,UID] [--dry-run]

    "fill": {uid: {"why": ..., "position": "Pdce", "nation": 139, "dob": "20/11/1995",
                   "first": "Tomasz", "second": "Zdebel"}}

position is the FourCC of his main position (written as 20), nation FM's own nation id.
"club" (FM's club id) goes in before his contract dates: setting a club wipes them.
The earlier changes on a filled property go, so running it twice changes nothing more.
--only takes those legends alone: a country already filled is not written again.
The file is copied to backup/ first. Nothing else in it is touched.
"""
import argparse
import datetime
import json
import os
import random
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "creator")]
import build                             # noqa: E402
import fm27_fix as F                     # noqa: E402
import paths                             # noqa: E402
from fm27_delete_later import uid_of     # noqa: E402

PROPS = {"first": "Pfna", "second": "Psna", "nation": "Pnti", "dob": "Pdob"}
CONTRACT = ("Pcjd", "PCNj", "Pcsd", "Pcex", "Pces")
PART_ID = "1853322860"


def fill_ops(uid, want, rng):
    """{property: change} for one legend."""
    out = {}
    for key in ("first", "second"):
        if key in want:
            out[PROPS[key]] = build.scalar_op(uid, PROPS[key], ET.Element("string", value=want[key]), rng,
                                              ET.Element("string", value=""),
                                              [("boolean", {"id": "is_language_field", "value": "true"})])
    if "nation" in want:
        ref = ET.Element("record")
        ET.SubElement(ref, "unsigned", id="id", value=PART_ID)
        ET.SubElement(ref, "large", id="Nnat", value=str(want["nation"] * F.S))
        ET.SubElement(ref, "integer", id="DBID", value=str(want["nation"]))
        out["Pnti"] = build.ref_op(uid, "Pnti", ref, "Nnat", rng)
    if "club" in want:
        out["Pcti"] = build.ref_op(uid, "Pcti", build.team_ref(want["club"]), "Ttea", rng)
    if "dob" in want:
        out["Pdob"] = build.date_op(uid, "Pdob", tuple(int(x) for x in want["dob"].split("/")), rng)
    if "position" in want:
        if want["position"] not in F.POSITIONS:
            raise ValueError("no such position: %s" % want["position"])
        out[want["position"]] = F.position_op(uid, want["position"], 20, rng)
    return out


def fill(changes, wanted):
    """The change list with every legend filled: his new changes follow his last one,
    but the club, which goes ahead of his contract dates."""
    ops = {}
    for uid, want in wanted.items():
        ops[uid] = fill_ops(uid, want, random.Random(int(uid)))
    kept = [r for r in changes if not (uid_of(r) in ops and F.c.rec_prop(r) in ops[uid_of(r)])]
    end, contract = {}, {}
    for i, r in enumerate(kept):
        if uid_of(r) in ops:
            end[uid_of(r)] = i
            if F.c.rec_prop(r) in CONTRACT:
                contract.setdefault(uid_of(r), i)
    missing = [u for u in ops if u not in end]
    if missing:
        raise ValueError("not in the file: %s" % ", ".join(missing))
    at = {i: u for u, i in end.items()}
    first = {i: ops[u].pop("Pcti") for u, i in contract.items() if "Pcti" in ops[u]}
    out = []
    for i, r in enumerate(kept):
        if i in first:
            out.append(first[i])
        out.append(r)
        if i in at:
            out += ops[at[i]].values()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("country")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="record ids, comma separated")
    a = ap.parse_args()
    import writer_lock
    writer_lock.hold('fm27_fill')
    wanted = F.decisions(a.country).get("fill", {})
    if a.only:
        only = a.only.split(",")
        unknown = [u for u in only if u not in wanted]
        if unknown:
            raise SystemExit("no fill decision for %s" % ", ".join(unknown))
        wanted = {u: wanted[u] for u in only}
    path = paths.fm27_file(a.country)
    tree = ET.parse(path)
    lst = tree.getroot().find('list[@id="db_changes"]')
    before = len(lst)
    lst[:] = fill(list(lst), wanted)
    for u, w in wanted.items():
        print("  %s: %s" % (u, ", ".join("%s %s" % kv for kv in w.items() if kv[0] != "why")))
    print("%s: %d legends filled, %d changes, was %d" % (a.country, len(wanted), len(lst), before))
    if a.dry_run or not wanted:
        return
    backup = os.path.join(paths.fm27_dir(), "backup", "FMPT Legends - %s - target2026 - before fill %s.xml"
                          % (a.country, datetime.datetime.now().strftime("%Y-%m-%d %H%M")))
    shutil.copy2(path, backup)
    tree.write(path + ".tmp", encoding="unicode", xml_declaration=False)
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main()
