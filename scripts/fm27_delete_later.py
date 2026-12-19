"""Apply the delete-later list: the changes Part 2 found on squad players in files
they do not belong to (legends/part2_delete_later.json) go out of those files.

    py scripts/fm27_delete_later.py [--dry-run] [Country ...]
    py scripts/fm27_delete_later.py --decisions [--dry-run] [Country ...]
    py scripts/fm27_delete_later.py --kept-elsewhere [--dry-run] [--also id,id] [--history] [Country ...]

With --decisions it applies the user's "remove" decisions (legends/<country>_decisions.json)
to the finished files instead, without rerunning Part 1: the record goes with its creation,
and its row in legends/fm27_status.csv reads "dropped" with the reason.

With --kept-elsewhere a legend kept in one country's file is changed by that file alone:
what the others change on him (5 changes or fewer, old squad clean-up such as a
retirement) goes. More than 5 is listed and left for the user; --also takes the ids the user
has looked at and wants out whatever the count (Perica, Neymar, Sancho - user, 2026-12-19).
--history also counts as kept the records whose playing history a file writes
(legends/players_index.csv, "legend" yes) that have no status: current players Part 2 placed,
such as Ukra, whom Other Nations still touched (user, 2026-12-19).

A record is left alone, and listed, when it is a kept legend in that file or when it
no longer has the number of changes it had when it was listed. Each file is copied to
backup/ ("before delete-later <date>") before it is written. Records already gone are
counted and skipped, so it can be run again.
"""
import argparse
import csv
import datetime
import json
import os
import shutil
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

import paths
from fm_names import UID_SCALE

SMALL = 5               # Part 2's own limit for a squad clean-up
ADDR = str(int.from_bytes(b"ADDR", "big"))


def listed(entries):
    """{file: {record id: (name, {numbers of changes it was listed with})}}"""
    out = defaultdict(dict)
    for e in entries:
        uid = str(e["dbid"] * UID_SCALE)
        counts = out[e["file"]].get(uid, (None, set()))[1]
        out[e["file"]][uid] = (e["name"], counts | {sum(e["changes"].values())})
    return out


def choose(want, have, kept):
    """(ids to remove, already gone, [(id, why it is left alone)])"""
    drop, gone, left = set(), set(), []
    for uid, (_, counts) in want.items():
        if not have.get(uid):
            gone.add(uid)
        elif uid in kept:
            left.append((uid, "a kept legend in this file"))
        elif have[uid] not in counts:
            left.append((uid, "%d changes now, listed with %s" % (have[uid], sorted(counts))))
        else:
            drop.add(uid)
    return drop, gone, left


def added_id(rec):
    """The id of the record an ADDR change creates, None for any other change."""
    if rec.find('unsigned[@id="property"]').get("value") != ADDR:
        return None
    e = rec.find('record[@id="new_value"]/large[@id="db_unique_id"]')
    return e.get("value") if e is not None else None


def without(changes, drop):
    """The changes left once these records, and the ADDR changes creating them, are out."""
    return [r for r in changes if uid_of(r) not in drop and added_id(r) not in drop]


def write_file(country, tree, changes, drop, tag):
    """Copy the file to backup/, then write it without these records."""
    path = paths.fm27_file(country)
    backup = os.path.join(paths.fm27_dir(), "backup", "FMPT Legends - %s - target2026 - before %s %s.xml"
                          % (country, tag, datetime.datetime.now().strftime("%Y-%m-%d %H%M")))
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    shutil.copy2(path, backup)
    changes[:] = without(changes, drop)
    tree.write(path + ".tmp", encoding="unicode", xml_declaration=False)
    os.replace(path + ".tmp", path)


def small_changes(have, here, elsewhere, limit=SMALL, also=()):
    """(ids whose changes go, ids with more than the limit, left) among the legends another
    file keeps and this one does not. An id in `also` goes whatever its count."""
    mine = {u for u in have if u in elsewhere and u not in here}
    return ({u for u in mine if have[u] <= limit or u in also},
            {u for u in mine if have[u] > limit and u not in also})


def history_owners(index_rows):
    """{file: record ids whose playing history that file writes} from players_index.csv."""
    out = defaultdict(set)
    for r in index_rows:
        if r["legend"] == "yes":
            out[r["file"]].add(r["uid"])
    return out


def apply_kept_elsewhere(countries, dry_run, skip=(), also=(), history=False):
    kept, names = defaultdict(set), {}
    with open(os.path.join(paths.ROOT, "legends", "fm27_status.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        if r["status"] != "dropped":
            kept[r["file"]].add(r["uid"])
            names[r["uid"]] = "%s, kept in %s" % (r["name"], r["file"])
    if history:
        with open(os.path.join(paths.ROOT, "legends", "players_index.csv"), encoding="utf-8") as fh:
            idx = list(csv.DictReader(fh))
        dropped = {(r["file"], r["uid"]) for r in rows if r["status"] == "dropped"}
        for f, ids in history_owners(idx).items():
            for u in ids:
                if (f, u) not in dropped:
                    kept[f].add(u)
                    names.setdefault(u, "%s, history written in %s" % (next(
                        (r["name"] for r in idx if r["uid"] == u and r["file"] == f), u), f))
    total = Counter()
    for country in countries or sorted({r["file"] for r in rows}):
        tree = ET.parse(paths.fm27_file(country))
        changes = tree.getroot().find('list[@id="db_changes"]')
        have = Counter(uid_of(r) for r in changes if uid_of(r))
        elsewhere = set().union(*(v for f, v in kept.items() if f != country))
        drop, more = small_changes(have, kept[country], elsewhere - set(skip), also=set(also))
        n = sum(have[u] for u in drop)
        print("%s: %d legends of other files, %d changes out" % (country, len(drop), n), flush=True)
        for u in sorted(more):
            print("   left: %s (%s), %d changes here" % (names[u], u, have[u]))
        total.update(legends=len(drop), changes=n, left=len(more))
        if drop and not dry_run:
            write_file(country, tree, changes, drop, "kept-elsewhere")
    print("in all:", dict(total), "(dry run, nothing written)" if dry_run else "")


def apply_decisions(countries, dry_run):
    import glob
    legends = os.path.join(paths.ROOT, "legends")
    status = os.path.join(legends, "fm27_status.csv")
    with open(status, encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        cols, rows = rd.fieldnames, list(rd)
    files = {os.path.basename(p)[:-len("_decisions.json")]: p
             for p in glob.glob(os.path.join(legends, "*_decisions.json"))}
    for country in countries or sorted({r["file"] for r in rows}):
        if country.lower() not in files:
            continue
        with open(files[country.lower()], encoding="utf-8") as fh:
            remove = json.load(fh).get("remove", {})
        if not remove:
            continue
        tree = ET.parse(paths.fm27_file(country))
        changes = tree.getroot().find('list[@id="db_changes"]')
        here = {uid_of(r) for r in changes} | {added_id(r) for r in changes}
        drop = set(remove) & here
        for r in rows:
            if r["file"] == country and r["uid"] in remove and r["status"] != "dropped":
                print("  %s: %s (%s), was %s" % (country, r["name"], r["uid"], r["status"]))
                r["status"], r["obs"] = "dropped", remove[r["uid"]]
        print("%s: %d records out, %d changes" % (country, len(drop), len(changes) - len(without(changes, drop))), flush=True)
        if drop and not dry_run:
            write_file(country, tree, changes, drop, "decisions")
    if not dry_run:
        with open(status, "w", encoding="utf-8", newline="") as fh:
            out = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
            out.writeheader()
            out.writerows(rows)


def uid_of(rec):
    e = rec.find('large[@id="db_unique_id"]')
    return e.get("value") if e is not None else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("countries", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--decisions", action="store_true", help="apply the \"remove\" decisions instead of the list")
    ap.add_argument("--kept-elsewhere", action="store_true", help="drop small changes on legends another file keeps")
    ap.add_argument("--skip", default=[], type=lambda v: v.split(","), help="record ids to leave alone (--kept-elsewhere)")
    ap.add_argument("--history", action="store_true", help="also count records whose history a file writes as kept there (--kept-elsewhere)")
    ap.add_argument("--also", default=[], type=lambda v: v.split(","), help="record ids whose changes go whatever their count (--kept-elsewhere)")
    a = ap.parse_args()
    import writer_lock
    writer_lock.hold('fm27_delete_later')
    if a.kept_elsewhere:
        return apply_kept_elsewhere(a.countries, a.dry_run, a.skip, a.also, a.history)
    if a.decisions:
        return apply_decisions(a.countries, a.dry_run)
    legends = os.path.join(paths.ROOT, "legends")
    with open(os.path.join(legends, "part2_delete_later.json"), encoding="utf-8") as fh:
        todo = listed(json.load(fh))
    kept = defaultdict(set)
    with open(os.path.join(legends, "fm27_status.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["status"] != "dropped":
                kept[r["file"]].add(r["uid"])
    total = Counter()
    for country in a.countries or sorted(todo):
        tree = ET.parse(paths.fm27_file(country))
        changes = tree.getroot().find('list[@id="db_changes"]')
        have = Counter(uid_of(r) for r in changes)
        drop, gone, left = choose(todo[country], have, kept[country])
        out = [r for r in changes if uid_of(r) in drop]
        print("%s: %d players (%d changes) removed, %d already gone, %d left alone"
              % (country, len(drop), len(out), len(gone), len(left)), flush=True)
        for uid, why in left:
            print("   left: %s (%s): %s" % (todo[country][uid][0], uid, why))
        total.update(players=len(drop), changes=len(out), gone=len(gone), left=len(left))
        if a.dry_run or not drop:
            continue
        write_file(country, tree, changes, drop, "delete-later")
    print("in all:", dict(total), "(dry run, nothing written)" if a.dry_run else "")


if __name__ == "__main__":
    main()
