"""Put back the Part 2 XML that a later Part 1 rerun took out of a country file.

Portugal's Part 2 (written 2026-11-16/17) and Spain's (2026-12-08) were lost when Part 1
was rerun on both files on 2026-12-10: `fm27_fix.py` restarts from the unfixed copy in
`old/`, which has no Part 2. Found 2026-12-21 (Porto's youth-threshold players still in
the squad): 0 of Portugal's 1,152 retirements and 8 of Spain's 904 were in the files.

What it writes, from the plans as they were written (never re-planned):
- "add backdated retirement": every change the file has on him is removed, then no club
  and one retirement on 30/6/2024, exactly as `fm27_part2.py xml` does. A player the file
  already retires is left as he is.
- "drop small changes": only the changes he had in the file BEFORE the players-for-script
  creator merge (`backup/... - before pfs creator 2026-12-21.xml`) are removed. Most of
  these players were placed by that merge, and their creator career stays.
The delete-later entries of these plans are not touched (applied 2026-12-17).

The file is copied to backup/ first ("before part2 reapply <date>").

Usage:
    py -X utf8 scripts/fm27_part2_reapply.py <Country> <plan.json> [<plan.json> ...] [--dry-run]
"""
import argparse
import datetime
import os
import random
import re
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "creator")]

import fm27_part2 as P2  # noqa: E402
import progress          # noqa: E402

PERT = "PErt"


def fourcc(v):
    return int(v).to_bytes(4, "big").decode("latin1")


def rec_key(rec):
    """(uid, property, db_random_id): one change, the same in a copy of the file."""
    u = rec.find('large[@id="db_unique_id"]')
    p = rec.find('unsigned[@id="property"]')
    r = rec.find('integer[@id="db_random_id"]')
    return (u.get("value") if u is not None else None, p.get("value") if p is not None else None,
            r.get("value") if r is not None else None)


def keys_in(path, uids):
    """The change keys a file holds for these uids, read without building the tree."""
    out = set()
    for rec in ET.parse(path).getroot().find('list[@id="db_changes"]'):
        k = rec_key(rec)
        if k[0] in uids:
            out.add(k)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("country")
    ap.add_argument("plans", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    import writer_lock
    writer_lock.hold("fm27_part2_reapply")
    import build
    import fm_names
    import name_rebuilt_records as nrr
    S = fm_names.UID_SCALE

    xml = [x for p in a.plans for x in P2.load_json(p)["xml"]]
    retire = sorted({x[2] for x in xml if x[0] == "add backdated retirement"})
    # a player in both lists is retired: the retirement replaces his small changes (as in
    # `fm27_part2.py xml`), so he is never treated as a drop (Izan Coulibaly, Spain)
    drop = {str(x[2] * S) for x in xml if x[0] == "drop small changes"} - {str(d * S) for d in retire}
    path = P2.country_xml(a.country)
    pre_merge = os.path.join(P2.files_dir(), "backup",
                             "FMPT Legends - %s - target2026 - before pfs creator 2026-12-21.xml" % a.country)
    old_small = keys_in(pre_merge, drop)

    tree = ET.parse(path)
    changes = tree.getroot().find('list[@id="db_changes"]')
    retired_now = set()
    for rec in changes:
        k = rec_key(rec)
        if k[1] and fourcc(k[1]) == PERT:
            retired_now.add(k[0])
    retire = [d for d in retire if str(d * S) not in retired_now]
    retire_uids = {str(d * S) for d in retire}

    gone_r = gone_d = 0
    for rec in list(changes):
        k = rec_key(rec)
        if k[0] in retire_uids:
            changes.remove(rec)
            gone_r += 1
        elif k[0] in drop and k in old_small:
            changes.remove(rec)
            gone_d += 1
    print("%s: %d to retire (%d already retired, left alone), %d changes of theirs removed; "
          "%d small changes removed from %d placed players"
          % (a.country, len(retire), len(retired_now & {str(x[2] * S) for x in xml
                                                        if x[0] == "add backdated retirement"}),
             gone_r, gone_d, len(drop)))
    if a.dry_run:
        return

    docs = nrr.people(retire)
    added = 0
    for d in retire:
        uid = d * S
        rng = random.Random(uid)
        progress.say("retiring %s (no club, retired 30/6/2024)", (docs.get(d) or {}).get("name") or d)
        team = int(((docs.get(d) or {}).get("team") or {}).get("fm_id") or 0)
        if team:
            odvl = ET.Element("record")
            ET.SubElement(odvl, "unsigned", id="id", value="1868854892")
            ET.SubElement(odvl, "integer", id="Ttea", value=str(team))
            changes.append(build.scalar_op(uid, "Pcti", ET.Element("null"), rng, odvl))
            added += 1
        for op in build.retirement_ops(uid, rng, P2.RETIRE_DATE):
            changes.append(op)
            added += 1
    backup = os.path.join(P2.files_dir(), "backup", "FMPT Legends - %s - target2026 - before part2 reapply %s.xml"
                          % (a.country, datetime.date.today().isoformat()))
    if os.path.exists(backup):
        backup = backup[:-4] + datetime.datetime.now().strftime(" %H%M.xml")
    shutil.copy2(path, backup)
    tree.write(path, encoding="unicode", xml_declaration=False)
    print("added %d changes (%d retirements); backup %s" % (added, len(retire), backup))


if __name__ == "__main__":
    main()
